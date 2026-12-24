/*
    All apps: a button on the taskbar that opens a popup with every installed
    app, the ones opened most on top, and a field to type a name in.

    The taskbar itself holds no pinned apps, so this is the quick way to any
    app; the start menu stays what it is. The widget has no key of its own.

    The list of apps comes from Plasma's own launcher library
    (org.kde.plasma.private.kicker), the one behind the start menu. This file
    holds the lists and the button; AppsPopup.qml draws the popup. What the
    popup shares with the start menu is in the org.nozaos.menus module.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.kicker as Kicker
import org.nozaos.menus as Menus

PlasmoidItem {
    id: root

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical

    // The flat, sorted list of every app; null until the menus are read.
    property var appsModel: null
    readonly property alias mostUsed: mostUsed
    readonly property alias choices: choices

    Plasmoid.icon: "nozaos-all-apps"
    preferredRepresentation: compactRepresentation
    activationTogglesExpanded: true
    toolTipMainText: Plasmoid.title
    toolTipSubText: Plasmoid.metaData.description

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

    Menus.MenuChoices {
        id: choices
    }

    Menus.MostUsed {
        id: mostUsed
        apps: root.appsModel
        wanted: choices.mostUsed
        limit: 7
    }

    compactRepresentation: MouseArea {
        id: button

        Layout.minimumWidth: root.vertical ? 0 : height
        Layout.maximumWidth: root.vertical ? Infinity : height
        Layout.minimumHeight: root.vertical ? width : 0
        Layout.maximumHeight: root.vertical ? width : Infinity

        // The popup closes when the button takes the focus from it; without
        // this, the click that should close it would open it again.
        property bool wasExpanded: false

        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: Plasmoid.title
        Accessible.description: Plasmoid.metaData.description
        Accessible.onPressAction: root.expanded = !root.expanded

        onPressed: wasExpanded = root.expanded
        onClicked: root.expanded = !wasExpanded
        Keys.onReturnPressed: root.expanded = !root.expanded
        Keys.onEnterPressed: root.expanded = !root.expanded
        Keys.onSpacePressed: root.expanded = !root.expanded

        Kirigami.Icon {
            anchors.fill: parent
            source: Plasmoid.icon
            active: button.containsMouse
        }
    }

    fullRepresentation: AppsPopup {
        launcher: root
    }

    Component.onCompleted: rootModel.refresh()
}
