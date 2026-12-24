/*
    All apps: a button on the taskbar that shows every installed app as a
    grid over the whole screen, with a field to type a name in.

    The taskbar itself holds no pinned apps, so this is the quick way to any
    app; the start menu stays what it is. The widget has no key of its own.

    The list of apps comes from Plasma's own launcher library
    (org.kde.plasma.private.kicker), the one behind the start menu, and so
    does the window that covers the screen. This file holds the list and the
    button; AppGrid.qml draws the grid.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: root

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical

    // The flat, sorted list of every app; null until the menus are read.
    property var appsModel: null
    // The window with the grid; made once, when the widget is loaded.
    property AppGrid grid: null

    function toggle() {
        if (grid) {
            grid.toggle();
        }
    }

    Plasmoid.icon: "nozaos-all-apps"
    // The grid is a window of its own, so there is no panel for the desktop
    // to open next to the button: the widget's one view is the button.
    preferredRepresentation: fullRepresentation
    activationTogglesExpanded: false

    // For someone who gives the button a key of their own.
    Connections {
        target: Plasmoid
        function onActivated() {
            root.toggle();
        }
    }

    Kicker.RootModel {
        id: rootModel
        autoPopulate: false
        // Lets "Pin to taskbar" find the taskbar this button sits on.
        appletInterface: root
        flat: true
        sorted: true
        showSeparators: false
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false
        showFavoritesPlaceholder: false
        onRefreshed: root.appsModel = modelForRow(0)
    }

    Component {
        id: gridComponent

        AppGrid {
            launcher: root
        }
    }

    fullRepresentation: PlasmaCore.ToolTipArea {
        id: button

        Layout.minimumWidth: root.vertical ? 0 : height
        Layout.maximumWidth: root.vertical ? Infinity : height
        Layout.minimumHeight: root.vertical ? width : 0
        Layout.maximumHeight: root.vertical ? width : Infinity

        mainText: Plasmoid.title
        subText: Plasmoid.metaData.description
        // No hint while the grid covers the screen.
        active: !root.grid || !root.grid.visible

        MouseArea {
            id: mouse

            anchors.fill: parent
            hoverEnabled: true
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: Plasmoid.title
            Accessible.description: Plasmoid.metaData.description
            Accessible.onPressAction: root.toggle()

            onClicked: root.toggle()
            Keys.onReturnPressed: root.toggle()
            Keys.onEnterPressed: root.toggle()
            Keys.onSpacePressed: root.toggle()

            Kirigami.Icon {
                anchors.fill: parent
                source: Plasmoid.icon
                active: mouse.containsMouse
            }
        }
    }

    Component.onCompleted: {
        rootModel.refresh();
        // The button is what the window opens on: the same screen.
        grid = gridComponent.createObject(root, { visualParent: root });
    }
}
