/*
    What the start menu shows.

    Three views share the middle of the menu, and exactly one is visible:
      home     the pinned apps and the files opened last
      apps     every installed app, A to Z
      results  what the search found, while there is text in the search field

    The search field keeps the keyboard focus the whole time. The arrow keys
    move the marked line of the visible list, and Enter opens it.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.components as KirigamiComponents
import org.kde.coreaddons as KCoreAddons

FocusScope {
    id: menu

    // The widget this menu belongs to (main.qml); it holds the lists.
    required property var launcher

    readonly property int columns: 5
    readonly property int pinnedRows: 3
    readonly property int recentCount: 4
    readonly property real tileWidth: Kirigami.Units.gridUnit * 6
    readonly property real tileHeight: Kirigami.Units.gridUnit * 5.5
    readonly property real pad: Kirigami.Units.gridUnit * 1.25

    property bool showAllApps: false
    property bool powerOpen: false
    // Where the pointer was last seen; see pointerMoved().
    property point lastPointer
    property bool pointerSeen: false
    // What is in the search field, with the word still being put together by
    // an input method (Vietnamese Telex, for one): "text" alone lags a word
    // behind for someone typing that way.
    readonly property string typed: searchField.displayText
    readonly property bool searching: typed.length > 0
    readonly property string view: searching ? "results" : showAllApps ? "apps" : "home"
    // The list the arrow keys act on, if the visible view has one.
    readonly property ListView activeList: view === "results" ? resultsList : view === "apps" ? appsList : null

    Layout.minimumWidth: columns * tileWidth + 2 * pad
    Layout.preferredWidth: Layout.minimumWidth
    Layout.maximumWidth: Layout.minimumWidth
    Layout.minimumHeight: Kirigami.Units.gridUnit * 35
    Layout.preferredHeight: Layout.minimumHeight
    Layout.maximumHeight: Layout.minimumHeight

    function reset() {
        searchField.text = "";
        showAllApps = false;
        powerOpen = false;
        pointerSeen = false;
        appsList.positionViewAtBeginning();
        searchField.forceActiveFocus();
    }

    function close() {
        launcher.expanded = false;
    }

    // True if the pointer has moved since it was last seen. A list reports
    // the pointer whenever its lines move under it, also while the pointer
    // rests: a search result must not become the marked one, the one Enter
    // opens, just because it appeared under a pointer nobody is moving.
    function pointerMoved(position: point): bool {
        const moved = pointerSeen && (position.x !== lastPointer.x || position.y !== lastPointer.y);
        lastPointer = position;
        pointerSeen = true;
        return moved;
    }

    // Opens line `index` of `model`, then closes the menu.
    function run(model, index) {
        model.trigger(index, "", null);
        close();
    }

    function togglePinned(favoriteId) {
        const pinned = launcher.pinnedModel;
        if (pinned.isFavorite(favoriteId)) {
            pinned.removeFavorite(favoriteId);
        } else {
            pinned.addFavorite(favoriteId);
        }
    }

    function openItemMenu(item, favoriteId) {
        if (!favoriteId) {
            return;
        }
        itemMenu.favoriteId = favoriteId;
        itemMenu.pinned = launcher.pinnedModel.isFavorite(favoriteId);
        itemMenu.visualParent = item;
        itemMenu.openRelative();
    }

    Connections {
        target: menu.launcher
        function onExpandedChanged() {
            if (menu.launcher.expanded) {
                menu.reset();
            }
        }
    }

    Binding {
        target: menu.launcher.runnerModel
        property: "query"
        value: menu.typed
    }

    KCoreAddons.KUser {
        id: user
    }

    PlasmaExtras.Menu {
        id: itemMenu

        property string favoriteId
        property bool pinned

        placement: PlasmaExtras.Menu.RightPosedTopAlignedPopup
        // The menu is a window of its own. Without this, the start menu
        // would close the moment that window takes the focus.
        onStatusChanged: menu.launcher.hideOnWindowDeactivate = status !== PlasmaExtras.Menu.Open

        PlasmaExtras.MenuItem {
            text: itemMenu.pinned ? i18n("Unpin from Start") : i18n("Pin to Start")
            icon: itemMenu.pinned ? "window-unpin" : "window-pin"
            onClicked: menu.togglePinned(itemMenu.favoriteId)
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // Search field.
        Rectangle {
            Layout.fillWidth: true
            Layout.margins: menu.pad
            Layout.bottomMargin: Kirigami.Units.largeSpacing
            implicitHeight: Kirigami.Units.gridUnit * 2.5
            radius: height / 2
            color: Qt.alpha(Kirigami.Theme.textColor, 0.06)
            border.width: 1
            border.color: searchField.activeFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.12)

            Kirigami.Icon {
                id: searchIcon
                anchors.left: parent.left
                anchors.leftMargin: Kirigami.Units.gridUnit * 0.9
                anchors.verticalCenter: parent.verticalCenter
                width: Kirigami.Units.iconSizes.smallMedium
                height: width
                source: "search"
            }

            PlasmaComponents.TextField {
                id: searchField
                anchors.left: searchIcon.right
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                anchors.leftMargin: Kirigami.Units.smallSpacing
                anchors.rightMargin: Kirigami.Units.gridUnit * 0.75
                focus: true
                background: null
                clearButtonShown: true
                placeholderText: i18n("Search apps, files, and settings")
                Accessible.name: placeholderText

                onTextChanged: menu.powerOpen = false

                Keys.onDownPressed: {
                    const list = menu.activeList;
                    if (list && list.currentIndex < list.count - 1) {
                        list.currentIndex += 1;
                    }
                }
                Keys.onUpPressed: {
                    const list = menu.activeList;
                    if (list && list.currentIndex > 0) {
                        list.currentIndex -= 1;
                    }
                }
                Keys.onReturnPressed: activateCurrent()
                Keys.onEnterPressed: activateCurrent()
                Keys.onEscapePressed: {
                    if (menu.powerOpen) {
                        menu.powerOpen = false;
                    } else if (text.length > 0) {
                        text = "";
                    } else if (menu.showAllApps) {
                        menu.showAllApps = false;
                    } else {
                        menu.close();
                    }
                }

                function activateCurrent() {
                    const list = menu.activeList;
                    if (list && list.count > 0) {
                        menu.run(list.model, Math.max(0, list.currentIndex));
                    }
                }
            }
        }

        // Home: pinned apps, then recent files.
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            visible: menu.view === "home"
            spacing: 0

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    font.weight: Font.DemiBold
                    text: i18n("Pinned")
                }

                PlasmaComponents.ToolButton {
                    text: i18n("All apps ›")
                    onClicked: {
                        menu.showAllApps = true;
                        searchField.forceActiveFocus();
                    }
                }
            }

            GridView {
                id: pinnedGrid
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.smallSpacing
                Layout.preferredHeight: Math.min(menu.pinnedRows, Math.max(1, Math.ceil(count / menu.columns))) * cellHeight
                cellWidth: menu.tileWidth
                cellHeight: menu.tileHeight
                interactive: false
                clip: true
                model: menu.launcher.pinnedModel

                delegate: TileDelegate {
                    required property int index
                    required property var model

                    width: pinnedGrid.cellWidth
                    height: pinnedGrid.cellHeight
                    text: model.display ?? ""
                    icon: model.decoration
                    onActivated: menu.run(pinnedGrid.model, index)
                    onMenuRequested: menu.openItemMenu(this, model.favoriteId)
                }
            }

            Kirigami.Separator {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                Layout.bottomMargin: Kirigami.Units.largeSpacing
                opacity: 0.6
            }

            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                level: 4
                font.weight: Font.DemiBold
                text: i18n("Recent")
            }

            ListView {
                id: recentList
                Layout.fillWidth: true
                Layout.fillHeight: true
                interactive: false
                clip: true
                model: menu.launcher.recentModel

                delegate: RowDelegate {
                    required property int index
                    required property var model

                    width: recentList.width
                    visible: index < menu.recentCount
                    large: true
                    text: model.display ?? ""
                    note: model.description ?? ""
                    icon: model.decoration
                    onActivated: menu.run(recentList.model, index)
                }

                PlasmaComponents.Label {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: Kirigami.Units.largeSpacing
                    visible: recentList.count === 0
                    opacity: 0.65
                    wrapMode: Text.Wrap
                    text: i18n("Files you open will show up here.")
                }
            }
        }

        // All apps.
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            visible: menu.view === "apps"
            spacing: Kirigami.Units.smallSpacing

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    font.weight: Font.DemiBold
                    text: i18n("All apps")
                }

                PlasmaComponents.ToolButton {
                    text: i18n("‹ Back")
                    onClicked: {
                        menu.showAllApps = false;
                        searchField.forceActiveFocus();
                    }
                }
            }

            PlasmaComponents.ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true

                ListView {
                    id: appsList
                    clip: true
                    model: menu.launcher.allAppsModel
                    currentIndex: 0
                    highlightMoveDuration: 0

                    delegate: RowDelegate {
                        required property int index
                        required property var model

                        width: appsList.width
                        current: ListView.isCurrentItem
                        text: model.display ?? ""
                        icon: model.decoration
                        hoverHighlight: false
                        onHovered: position => {
                            if (menu.pointerMoved(position)) {
                                appsList.currentIndex = index;
                            }
                        }
                        onActivated: menu.run(appsList.model, index)
                        onMenuRequested: menu.openItemMenu(this, model.favoriteId)
                    }
                }
            }
        }

        // Search results.
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            visible: menu.view === "results"

            PlasmaComponents.ScrollView {
                anchors.fill: parent

                ListView {
                    id: resultsList
                    clip: true
                    // With merged results the search has one list, in row 0.
                    model: menu.launcher.runnerModel.count > 0 ? menu.launcher.runnerModel.modelForRow(0) : null
                    currentIndex: 0
                    highlightMoveDuration: 0
                    onCountChanged: currentIndex = 0

                    delegate: RowDelegate {
                        required property int index
                        required property var model

                        width: resultsList.width
                        current: ListView.isCurrentItem
                        large: true
                        text: model.display ?? ""
                        note: model.description ?? ""
                        icon: model.decoration
                        hoverHighlight: false
                        onHovered: position => {
                            if (menu.pointerMoved(position)) {
                                resultsList.currentIndex = index;
                            }
                        }
                        onActivated: menu.run(resultsList.model, index)
                        onMenuRequested: menu.openItemMenu(this, model.favoriteId)
                    }
                }
            }

            PlasmaComponents.Label {
                anchors.centerIn: parent
                visible: resultsList.count === 0 && !menu.launcher.runnerModel.querying
                opacity: 0.65
                text: i18n("No results")
            }
        }

        // The user and the power button.
        Kirigami.Separator {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            opacity: 0.6
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            Layout.topMargin: Kirigami.Units.largeSpacing
            Layout.bottomMargin: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.largeSpacing

            KirigamiComponents.Avatar {
                Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                source: user.faceIconUrl
                name: user.fullName || user.loginName
            }

            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: user.fullName || user.loginName
                textFormat: Text.PlainText
                elide: Text.ElideRight
            }

            PlasmaComponents.ToolButton {
                id: powerButton
                icon.name: "system-shutdown"
                checked: menu.powerOpen
                Accessible.name: i18n("Power")
                PlasmaComponents.ToolTip.text: i18n("Power")
                PlasmaComponents.ToolTip.visible: hovered && !menu.powerOpen
                PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                onClicked: menu.powerOpen = !menu.powerOpen
            }
        }
    }

    // Power actions: a small list that opens above the power button.
    MouseArea {
        anchors.fill: parent
        visible: menu.powerOpen
        onClicked: menu.powerOpen = false
    }

    Rectangle {
        id: powerList
        visible: menu.powerOpen
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: menu.pad
        anchors.bottomMargin: Kirigami.Units.gridUnit * 3.25
        width: Kirigami.Units.gridUnit * 13
        height: powerColumn.implicitHeight + Kirigami.Units.smallSpacing * 2
        radius: Kirigami.Units.cornerRadius * 2
        color: Kirigami.Theme.backgroundColor
        border.width: 1
        border.color: Qt.alpha(Kirigami.Theme.textColor, 0.2)

        // Swallows clicks between the lines, so they do not close the list.
        MouseArea {
            anchors.fill: parent
        }

        Column {
            id: powerColumn
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: Kirigami.Units.smallSpacing

            Repeater {
                model: menu.launcher.systemModel

                delegate: RowDelegate {
                    required property int index
                    required property var model

                    width: powerColumn.width
                    text: model.display ?? ""
                    icon: model.decoration
                    onActivated: menu.run(menu.launcher.systemModel, index)
                }
            }
        }
    }

    Component.onCompleted: searchField.forceActiveFocus()
}
