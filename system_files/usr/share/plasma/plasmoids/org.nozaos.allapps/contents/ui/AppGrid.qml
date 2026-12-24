/*
    The grid of every app, over the whole screen.

    A field to type in at the top, the apps underneath, A to Z. Typing
    narrows the grid to the apps whose name holds what was typed, or whose
    kind ("web browser") has a word that starts with it; tone marks do not
    matter, so "tep" finds "Tệp" (match.js). The field keeps the keyboard
    the whole time: the arrow keys and Tab move the marked app, Enter opens
    it, Esc empties the field and then closes the grid. A click beside the
    apps closes it too. A right-click on an app offers to pin it to the
    taskbar.

    The window is the one Plasma's own full-screen launcher uses: it covers
    the screen the button is on and stays out of the window switcher.
*/
pragma ComponentBehavior: Bound

import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.kitemmodels as KItemModels
import org.kde.plasma.private.kicker as Kicker
import "match.js" as Match

Kicker.DashboardWindow {
    id: grid

    // The widget this window belongs to (main.qml); it holds the list.
    required property var launcher

    // What is in the field, with the word still being put together by an
    // input method (Vietnamese Telex, for one).
    readonly property string typed: field.displayText
    // The same in the form names are compared in (match.js).
    readonly property string wanted: Match.plain(typed.trim())

    readonly property real cellWidth: Kirigami.Units.gridUnit * 9
    readonly property real cellHeight: Kirigami.Units.iconSizes.huge + Kirigami.Units.gridUnit * 5
    readonly property real pad: Kirigami.Units.gridUnit * 3

    // Where the pointer was last seen; see pointerMoved().
    property point lastPointer
    property bool pointerSeen: false

    // True if the pointer has moved since it was last seen. The grid moves
    // under a resting pointer as letters are typed; the marked app, the one
    // Enter opens, must not follow a pointer nobody is moving.
    function pointerMoved(position: point): bool {
        const moved = pointerSeen && (position.x !== lastPointer.x || position.y !== lastPointer.y);
        lastPointer = position;
        pointerSeen = true;
        return moved;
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
    // mark, which Enter opens. The grid itself stays in A to Z order, so
    // "sys" marks "System Monitor" although an app of the kind "System
    // Information" comes before it.
    function best(): int {
        let found = 0;
        let lowest = 99;
        for (let i = 0; i < shown.count && lowest > 0; i++) {
            const rank = Match.rank(wanted, nameAt(i), kindAt(i));
            if (rank >= 0 && rank < lowest) {
                lowest = rank;
                found = i;
            }
        }
        return found;
    }

    // Opens the app at place `index` of the grid, then closes the grid.
    function run(index: int) {
        if (index < 0 || index >= view.count) {
            return;
        }
        launcher.appsModel.trigger(sourceRow(index), "", null);
        close();
    }

    function reset() {
        field.clear();
        pointerSeen = false;
        view.currentIndex = 0;
        view.positionViewAtBeginning();
        field.forceActiveFocus(Qt.OtherFocusReason);
    }

    title: Plasmoid.title
    keyEventProxy: field
    // The dark sheet is drawn below; a colour given to the window itself
    // spills into the blur behind it.
    backgroundColor: "transparent"

    onKeyEscapePressed: {
        if (typed.length > 0) {
            field.clear();
        } else {
            close();
        }
    }
    // Another window came to the front (a key opened the start menu, say).
    onActiveChanged: {
        if (!active && visible) {
            close();
        }
    }
    onVisibleChanged: {
        if (visible) {
            reset();
        }
    }
    onWantedChanged: {
        shown.invalidateFilter();
        view.currentIndex = best();
        view.positionViewAtIndex(view.currentIndex, GridView.Contain);
    }

    // Offers "Pin to taskbar" for the app at place `index`, unless it is
    // pinned already or this button sits on something that is no taskbar:
    // the list says which, by offering its own pin action or not.
    function openTileMenu(tile: Item, index: int) {
        const actions = shown.data(shown.index(index, 0), shown.KItemModels.KRoleNames.role("actionList")) ?? [];
        let canPin = false;
        for (const action of actions) {
            canPin = canPin || action.actionId === "addToTaskManager";
        }
        if (!canPin) {
            return;
        }
        tileMenu.row = sourceRow(index);
        tileMenu.visualParent = tile;
        tileMenu.openRelative();
    }

    mainItem: MouseArea {
        id: sheet

        anchors.fill: parent
        onClicked: grid.close()

        // White on dark whatever the theme: the sheet is always dark.
        Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
        Kirigami.Theme.inherit: false

        LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
        LayoutMirroring.childrenInherit: true

        KItemModels.KSortFilterProxyModel {
            id: shown

            sourceModel: grid.launcher.appsModel
            filterRowCallback: function (row, parent) {
                const index = sourceModel.index(row, 0, parent);
                // An app's name, and its kind ("Web Browser").
                return Match.matches(grid.wanted, sourceModel.data(index, Qt.DisplayRole),
                                     sourceModel.data(index, sourceModel.KItemModels.KRoleNames.role("description")));
            }
        }

        PlasmaExtras.Menu {
            id: tileMenu

            // The line of the full list the menu was opened on.
            property int row: -1

            placement: PlasmaExtras.Menu.RightPosedTopAlignedPopup

            PlasmaExtras.MenuItem {
                text: i18n("Pin to taskbar")
                icon: "window-pin"
                onClicked: grid.launcher.appsModel.trigger(tileMenu.row, "addToTaskManager", null)
            }
        }

        Rectangle {
            anchors.fill: parent
            color: "black"
            opacity: 0.74
        }

        // The field to type a name in.
        Rectangle {
            id: fieldFrame

            anchors.top: parent.top
            anchors.topMargin: grid.pad
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(Kirigami.Units.gridUnit * 30, parent.width - 2 * grid.pad)
            height: Kirigami.Units.gridUnit * 2.75
            radius: height / 2
            color: Qt.alpha(Kirigami.Theme.textColor, 0.1)
            border.width: 1
            border.color: field.activeFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.2)

            // A click in the frame is not a click beside the apps.
            MouseArea {
                anchors.fill: parent
                onClicked: field.forceActiveFocus(Qt.MouseFocusReason)
            }

            Kirigami.Icon {
                id: fieldIcon
                anchors.left: parent.left
                anchors.leftMargin: Kirigami.Units.gridUnit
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

                Keys.onLeftPressed: view.moveCurrentIndexLeft()
                Keys.onRightPressed: view.moveCurrentIndexRight()
                Keys.onUpPressed: view.moveCurrentIndexUp()
                Keys.onDownPressed: view.moveCurrentIndexDown()
                // Tab does not leave the field: it is the next app.
                Keys.onTabPressed: view.moveCurrentIndexRight()
                Keys.onBacktabPressed: view.moveCurrentIndexLeft()
                Keys.onReturnPressed: grid.run(view.currentIndex)
                Keys.onEnterPressed: grid.run(view.currentIndex)
            }
        }

        PlasmaComponents.ScrollView {
            id: scroll

            // As many whole columns as fit, in the middle of the screen.
            readonly property int columns: Math.max(1, Math.min(8, Math.floor((sheet.width - 2 * grid.pad) / grid.cellWidth)))

            anchors.top: fieldFrame.bottom
            anchors.topMargin: grid.pad * 0.75
            anchors.bottom: parent.bottom
            anchors.bottomMargin: grid.pad
            anchors.horizontalCenter: parent.horizontalCenter
            width: columns * grid.cellWidth

            GridView {
                id: view

                clip: true
                cellWidth: grid.cellWidth
                cellHeight: grid.cellHeight
                model: shown
                currentIndex: 0
                keyNavigationWraps: false
                highlightMoveDuration: 0
                boundsBehavior: Flickable.StopAtBounds

                // Under the tiles: a click on an empty place of the grid
                // closes it, like a click beside it.
                MouseArea {
                    parent: view
                    anchors.fill: parent
                    z: -1
                    onClicked: grid.close()
                }

                delegate: AppTile {
                    required property int index
                    required property var model

                    width: view.cellWidth
                    height: view.cellHeight
                    current: GridView.isCurrentItem
                    text: model.display ?? ""
                    icon: model.decoration
                    onHovered: position => {
                        if (grid.pointerMoved(position)) {
                            view.currentIndex = index;
                        }
                    }
                    onActivated: grid.run(index)
                    onMenuRequested: grid.openTileMenu(this, index)
                }
            }
        }

        PlasmaComponents.Label {
            anchors.top: fieldFrame.bottom
            anchors.topMargin: grid.pad * 2
            anchors.horizontalCenter: parent.horizontalCenter
            visible: view.count === 0 && grid.launcher.appsModel !== null
            opacity: 0.7
            text: i18n("No app found")
        }
    }
}
