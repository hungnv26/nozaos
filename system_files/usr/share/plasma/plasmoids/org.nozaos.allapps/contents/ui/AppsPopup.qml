/*
    The popup of the All apps button.

    A field to type in at the top, then the apps opened most, then every app,
    A to Z. Typing leaves only the apps whose name holds what was typed, or
    whose kind ("web browser") has a word that starts with it; tone marks do
    not matter, so "tep" finds "Tệp" (org.nozaos.menus, match.js). The field
    keeps the keyboard the whole time: the arrow keys and Tab move the marked
    app through both parts, Enter opens it, Esc empties the field and then
    closes the popup. A right-click on an app offers the same as in the start
    menu.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.kitemmodels as KItemModels
import org.nozaos.menus as Menus

FocusScope {
    id: popup

    // The widget this popup belongs to (main.qml); it holds the lists.
    required property var launcher

    readonly property int columns: 7
    readonly property int rows: 4
    readonly property real tileWidth: Kirigami.Units.gridUnit * 6.75
    readonly property real tileHeight: Kirigami.Units.gridUnit * 5.75
    readonly property real pad: Kirigami.Units.gridUnit * 1.25

    // What is in the field, with the word still being put together by an
    // input method (Vietnamese Telex, for one).
    readonly property string typed: field.displayText
    // The same in the form names are compared in (match.js).
    readonly property string wanted: Menus.Match.plain(typed.trim())
    readonly property bool usedShown: launcher.mostUsed.shown && wanted === ""
    readonly property int usedCount: usedShown ? launcher.mostUsed.entries.length : 0

    // The marked app, the one Enter opens: a place among the most used
    // apps, or -1 when it is the current one of the grid.
    property int usedIndex: -1

    // Where the pointer was last seen; see pointerMoved().
    property point lastPointer
    property bool pointerSeen: false

    // Never more than the screen has room for beside a taskbar.
    Layout.preferredWidth: Math.min(columns * tileWidth + 2 * pad + Kirigami.Units.gridUnit * 1.5, Screen.width - Kirigami.Units.gridUnit * 2)
    Layout.minimumWidth: Layout.preferredWidth
    Layout.maximumWidth: Layout.preferredWidth
    Layout.preferredHeight: Math.min(Kirigami.Units.gridUnit * 10.5 + (rows + 1) * tileHeight, Screen.height - Kirigami.Units.gridUnit * 5)
    Layout.minimumHeight: Layout.preferredHeight
    Layout.maximumHeight: Layout.preferredHeight

    // True if the pointer has moved since it was last seen. The grid moves
    // under a resting pointer as letters are typed; the marked app must not
    // follow a pointer nobody is moving.
    function pointerMoved(position: point): bool {
        const moved = pointerSeen && (position.x !== lastPointer.x || position.y !== lastPointer.y);
        lastPointer = position;
        pointerSeen = true;
        return moved;
    }

    function close() {
        launcher.expanded = false;
    }

    // The line of the full list behind place `index` of the grid.
    function sourceRow(index: int): int {
        return shown.mapToSource(shown.index(index, 0)).row;
    }

    // An app's name, and its kind ("Web Browser"), at place `index`.
    function nameAt(index: int): string {
        return shown.data(shown.index(index, 0), Qt.DisplayRole) ?? "";
    }
    function kindAt(index: int): string {
        return shown.data(shown.index(index, 0), shown.KItemModels.KRoleNames.role("description")) ?? "";
    }

    // The place of the app that answers best what was typed: the one to
    // mark. The grid itself stays in A to Z order, so "sys" marks "System
    // Monitor" although an app of the kind "System Information" comes before
    // it.
    function best(): int {
        let found = 0;
        let lowest = 99;
        for (let i = 0; i < shown.count && lowest > 0; i++) {
            const rank = Menus.Match.rank(wanted, nameAt(i), kindAt(i));
            if (rank >= 0 && rank < lowest) {
                lowest = rank;
                found = i;
            }
        }
        return found;
    }

    function markFirst() {
        view.currentIndex = best();
        usedIndex = usedShown ? 0 : -1;
        if (wanted === "") {
            view.positionViewAtBeginning();
        } else {
            view.positionViewAtIndex(view.currentIndex, GridView.Contain);
        }
    }

    // Moves the mark by one: across, or up and down. The two parts follow
    // each other as if they were one grid.
    function across(by: int) {
        if (usedIndex >= 0) {
            const next = usedIndex + by;
            if (next >= usedCount) {
                usedIndex = -1;
                view.currentIndex = 0;
            } else if (next >= 0) {
                usedIndex = next;
            }
        } else if (by < 0 && view.currentIndex <= 0 && usedShown) {
            usedIndex = usedCount - 1;
        } else {
            view.currentIndex = Math.max(0, Math.min(view.count - 1, view.currentIndex + by));
        }
    }

    function down() {
        if (usedIndex >= 0) {
            view.currentIndex = Math.min(usedIndex, view.count - 1);
            usedIndex = -1;
        } else {
            view.moveCurrentIndexDown();
        }
    }

    function up() {
        if (usedIndex < 0 && usedShown && view.currentIndex < view.perRow) {
            usedIndex = Math.min(view.currentIndex, usedCount - 1);
        } else if (usedIndex < 0) {
            view.moveCurrentIndexUp();
        }
    }

    function openUsed(id: string) {
        launcher.mostUsed.open(id);
        close();
    }

    // Opens the app at place `index` of the grid.
    function openAt(index: int) {
        if (index >= 0 && index < view.count) {
            launcher.appsModel.trigger(sourceRow(index), "", null);
            close();
        }
    }

    function openMarked() {
        if (usedIndex >= 0) {
            openUsed(launcher.mostUsed.entries[usedIndex].id);
        } else {
            openAt(view.currentIndex);
        }
    }

    function reset() {
        launcher.choices.load();
        launcher.mostUsed.refresh();
        field.clear();
        pointerSeen = false;
        markFirst();
        field.forceActiveFocus(Qt.OtherFocusReason);
    }

    onWantedChanged: {
        shown.invalidateFilter();
        markFirst();
    }
    // An app was taken out of the most used ones.
    onUsedCountChanged: usedIndex = Math.min(usedIndex, usedCount - 1)

    Connections {
        target: popup.launcher
        function onExpandedChanged() {
            if (popup.launcher.expanded) {
                popup.reset();
            }
        }
    }

    KItemModels.KSortFilterProxyModel {
        id: shown

        sourceModel: popup.launcher.appsModel
        filterRowCallback: function (row, parent) {
            const index = sourceModel.index(row, 0, parent);
            // An app's name, and its kind ("Web Browser").
            return Menus.Match.matches(popup.wanted, sourceModel.data(index, Qt.DisplayRole),
                                       sourceModel.data(index, sourceModel.KItemModels.KRoleNames.role("description")));
        }
    }

    Menus.AppActions {
        id: appMenu
        apps: popup.launcher.appsModel
        // A window of its own: without this the popup would close the moment
        // it takes the focus.
        onStatusChanged: popup.launcher.hideOnWindowDeactivate = status !== PlasmaExtras.Menu.Open
        onStoreOpened: popup.close()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: popup.pad
        spacing: 0

        // The field to type a name in.
        Rectangle {
            Layout.fillWidth: true
            Layout.bottomMargin: Kirigami.Units.largeSpacing
            implicitHeight: Kirigami.Units.gridUnit * 2.5
            radius: Menus.Look.corner(height / 2)
            color: Qt.alpha(Kirigami.Theme.textColor, 0.06)
            border.width: 1
            border.color: field.activeFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.12)

            Kirigami.Icon {
                id: fieldIcon
                anchors.left: parent.left
                anchors.leftMargin: Kirigami.Units.gridUnit * 0.9
                anchors.verticalCenter: parent.verticalCenter
                width: Kirigami.Units.iconSizes.smallMedium
                height: width
                source: "search"
            }

            PlasmaComponents.TextField {
                id: field

                anchors.left: fieldIcon.right
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                anchors.leftMargin: Kirigami.Units.smallSpacing
                anchors.rightMargin: Kirigami.Units.gridUnit * 0.75
                focus: true
                background: null
                clearButtonShown: true
                placeholderText: i18n("Type an app's name")
                Accessible.name: placeholderText

                Keys.onLeftPressed: popup.across(-1)
                Keys.onRightPressed: popup.across(1)
                Keys.onUpPressed: popup.up()
                Keys.onDownPressed: popup.down()
                // Tab does not leave the field: it is the next app.
                Keys.onTabPressed: popup.across(1)
                Keys.onBacktabPressed: popup.across(-1)
                Keys.onReturnPressed: popup.openMarked()
                Keys.onEnterPressed: popup.openMarked()
                Keys.onEscapePressed: {
                    if (popup.typed.length > 0) {
                        clear();
                    } else {
                        popup.close();
                    }
                }
            }
        }

        Kirigami.Heading {
            Layout.leftMargin: Kirigami.Units.largeSpacing
            Layout.bottomMargin: Kirigami.Units.smallSpacing
            visible: popup.usedShown
            level: 4
            font.weight: Font.DemiBold
            text: i18n("Most used")
        }

        Row {
            visible: popup.usedShown

            Repeater {
                model: popup.launcher.mostUsed.entries

                delegate: Menus.AppTile {
                    required property int index
                    required property var modelData

                    width: view.cellWidth
                    height: popup.tileHeight
                    // What the popup has no column for on a small screen.
                    visible: index < view.perRow
                    current: popup.usedIndex === index
                    hoverHighlight: false
                    text: modelData.name
                    icon: modelData.icon
                    onHovered: position => {
                        if (popup.pointerMoved(position)) {
                            popup.usedIndex = index;
                        }
                    }
                    onActivated: popup.openUsed(modelData.id)
                    onMenuRequested: appMenu.openFor(this, modelData.id, text, popup.launcher.mostUsed)
                }
            }
        }

        Kirigami.Separator {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            Layout.bottomMargin: Kirigami.Units.largeSpacing
            visible: popup.usedShown
            opacity: 0.6
        }

        Kirigami.Heading {
            Layout.leftMargin: Kirigami.Units.largeSpacing
            Layout.bottomMargin: Kirigami.Units.smallSpacing
            visible: popup.wanted === ""
            level: 4
            font.weight: Font.DemiBold
            text: i18n("All apps")
        }

        PlasmaComponents.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true

            GridView {
                id: view

                readonly property int perRow: Math.max(1, Math.floor(width / cellWidth))

                clip: true
                cellWidth: Math.min(popup.tileWidth, Math.floor(width / Math.max(1, Math.floor(width / popup.tileWidth))))
                cellHeight: popup.tileHeight
                model: shown
                currentIndex: 0
                keyNavigationWraps: false
                highlightMoveDuration: 0
                boundsBehavior: Flickable.StopAtBounds

                delegate: Menus.AppTile {
                    required property int index
                    required property var model

                    width: view.cellWidth
                    height: view.cellHeight
                    current: popup.usedIndex < 0 && GridView.isCurrentItem
                    hoverHighlight: false
                    text: model.display ?? ""
                    icon: model.decoration
                    onHovered: position => {
                        if (popup.pointerMoved(position)) {
                            popup.usedIndex = -1;
                            view.currentIndex = index;
                        }
                    }
                    onActivated: popup.openAt(index)
                    onMenuRequested: appMenu.openFor(this, model.favoriteId ?? "", text, null)
                }

                PlasmaComponents.Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: Kirigami.Units.gridUnit * 2
                    visible: view.count === 0 && popup.launcher.appsModel !== null
                    opacity: 0.7
                    text: i18n("No app found")
                }
            }
        }
    }

    Component.onCompleted: reset()
}
