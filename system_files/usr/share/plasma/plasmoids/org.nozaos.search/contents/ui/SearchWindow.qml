/*
    The search window: a field, and under it the apps opened most or what the
    search found.

    The field keeps the keyboard the whole time. The arrow keys move the
    marked app or result, Enter opens it, Esc empties the field and then
    closes the window. So does a click anywhere else.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.layershell as LayerShell
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.plasmoid
import org.nozaos.menus as Menus

PlasmaCore.Window {
    id: search

    // The widget this window belongs to (main.qml); it holds the lists.
    required property var launcher

    // What is in the field, with the word still being put together by an
    // input method (Vietnamese Telex, for one).
    readonly property string typed: field.displayText
    readonly property bool searching: typed.trim().length > 0
    readonly property var used: launcher.mostUsed.shown ? launcher.mostUsed.entries : []

    // The marked app among the most used ones.
    property int usedIndex: 0
    // Where the pointer was last seen; see pointerMoved().
    property point lastPointer
    property bool pointerSeen: false
    // When the window closed last, in milliseconds.
    property real closedAt: 0
    readonly property real contentWidth: Math.min(Kirigami.Units.gridUnit * 36, Screen.width - Kirigami.Units.gridUnit * 4)

    title: Plasmoid.title
    flags: Qt.FramelessWindowHint
    visible: false
    width: contentWidth + leftPadding + rightPadding
    height: content.implicitHeight + topPadding + bottomPadding

    // On top of the other windows, in the middle, a little above the centre;
    // on the screen the person is working on.
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.scope: "nozaos-search"
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop
    LayerShell.Window.margins.top: Math.round(Screen.height * 0.2)
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.exclusionZone: -1

    function toggle() {
        if (visible) {
            close();
        } else {
            reset();
            show();
            requestActivate();
            field.forceActiveFocus(Qt.OtherFocusReason);
        }
    }

    // True if the click that is being handled is the one that closed it.
    function closedJustNow(): bool {
        return visible || Date.now() - closedAt < 300;
    }

    function reset() {
        field.clear();
        pointerSeen = false;
        usedIndex = 0;
        launcher.choices.load();
        launcher.mostUsed.refresh();
    }

    // True if the pointer has moved since it was last seen: a result must
    // not become the marked one because it appeared under a resting pointer.
    function pointerMoved(position: point): bool {
        const moved = pointerSeen && (position.x !== lastPointer.x || position.y !== lastPointer.y);
        lastPointer = position;
        pointerSeen = true;
        return moved;
    }

    function across(by: int) {
        if (!searching && used.length > 0) {
            usedIndex = (usedIndex + by + used.length) % used.length;
        }
    }

    function openMarked() {
        if (!searching) {
            openUsed(usedIndex);
        } else if (results.count > 0) {
            openResult(Math.max(0, results.currentIndex));
        }
    }

    function openUsed(index: int) {
        if (index < used.length) {
            launcher.mostUsed.open(used[index].id);
            close();
        }
    }

    function openResult(index: int) {
        results.model.trigger(index, "", null);
        close();
    }

    onActiveChanged: {
        if (!active && visible && appMenu.status !== PlasmaExtras.Menu.Open) {
            close();
        }
    }
    onVisibleChanged: {
        if (!visible) {
            closedAt = Date.now();
        }
    }

    readonly property Binding queryBinding: Binding {
        target: search.launcher.runnerModel
        property: "query"
        value: search.typed
    }

    mainItem: FocusScope {
        focus: true

        Menus.AppActions {
            id: appMenu
            apps: search.launcher.appsModel
            onStoreOpened: search.close()
        }

        ColumnLayout {
            id: content
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            spacing: 0

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.gridUnit
                Layout.rightMargin: Kirigami.Units.gridUnit
                Layout.preferredHeight: Kirigami.Units.gridUnit * 3.25
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Icon {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                    Layout.preferredHeight: Layout.preferredWidth
                    source: "search"
                }

                PlasmaComponents.TextField {
                    id: field

                    Layout.fillWidth: true
                    focus: true
                    background: null
                    clearButtonShown: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.5
                    placeholderText: i18n("Search apps, files, and settings")
                    Accessible.name: placeholderText

                    Keys.onDownPressed: search.searching ? results.incrementCurrentIndex() : search.across(1)
                    Keys.onUpPressed: search.searching ? results.decrementCurrentIndex() : search.across(-1)
                    Keys.onTabPressed: search.searching ? results.incrementCurrentIndex() : search.across(1)
                    Keys.onBacktabPressed: search.searching ? results.decrementCurrentIndex() : search.across(-1)
                    Keys.onReturnPressed: search.openMarked()
                    Keys.onEnterPressed: search.openMarked()
                    Keys.onEscapePressed: {
                        if (search.typed.length > 0) {
                            clear();
                        } else {
                            search.close();
                        }
                    }
                    // In an empty field the arrows across have nothing to
                    // move through but the apps below.
                    Keys.onLeftPressed: event => {
                        event.accepted = !search.searching;
                        search.across(-1);
                    }
                    Keys.onRightPressed: event => {
                        event.accepted = !search.searching;
                        search.across(1);
                    }
                }
            }

            Kirigami.Separator {
                Layout.fillWidth: true
                visible: search.searching || search.used.length > 0
                opacity: 0.6
            }

            // The apps opened most.
            ColumnLayout {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                visible: !search.searching && search.used.length > 0
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    Layout.leftMargin: Kirigami.Units.largeSpacing
                    level: 4
                    font.weight: Font.DemiBold
                    text: i18n("Most used")
                }

                Row {
                    id: tiles
                    Layout.fillWidth: true

                    Repeater {
                        model: search.used

                        delegate: Menus.AppTile {
                            required property int index
                            required property var modelData

                            width: Math.floor(tiles.width / search.used.length)
                            height: Kirigami.Units.gridUnit * 5.75
                            iconSize: Kirigami.Units.iconSizes.large
                            current: search.usedIndex === index
                            hoverHighlight: false
                            text: modelData.name
                            icon: modelData.icon
                            onHovered: position => {
                                if (search.pointerMoved(position)) {
                                    search.usedIndex = index;
                                }
                            }
                            onActivated: search.openUsed(index)
                            onMenuRequested: appMenu.openFor(this, modelData.id, text, search.launcher.mostUsed)
                        }
                    }
                }
            }

            // What the search found.
            PlasmaComponents.ScrollView {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.smallSpacing
                Layout.preferredHeight: Math.min(Screen.height * 0.45, Math.max(results.contentHeight, Kirigami.Units.gridUnit * 3))
                visible: search.searching

                ListView {
                    id: results
                    clip: true
                    // With merged results the search has one list, in row 0.
                    model: search.launcher.runnerModel.count > 0 ? search.launcher.runnerModel.modelForRow(0) : null
                    currentIndex: 0
                    highlightMoveDuration: 0
                    boundsBehavior: Flickable.StopAtBounds
                    onCountChanged: currentIndex = 0

                    delegate: Menus.ListRow {
                        required property int index
                        required property var model

                        width: results.width
                        current: ListView.isCurrentItem
                        large: true
                        text: model.display ?? ""
                        note: model.description ?? ""
                        icon: model.decoration
                        hoverHighlight: false
                        onHovered: position => {
                            if (search.pointerMoved(position)) {
                                results.currentIndex = index;
                            }
                        }
                        onActivated: search.openResult(index)
                        onMenuRequested: appMenu.openFor(this, model.favoriteId ?? "", text, null)
                    }

                    PlasmaComponents.Label {
                        anchors.centerIn: parent
                        visible: results.count === 0 && !search.launcher.runnerModel.querying
                        opacity: 0.65
                        text: i18n("No results")
                    }
                }
            }
        }
    }
}
