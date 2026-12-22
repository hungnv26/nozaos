/*
    The NozaOS start menu.

    The button in the taskbar opens a menu with a search field, the pinned
    apps, the files opened last, and the user's name with a power button.
    "All apps" swaps the pinned apps for the full list; typing swaps them for
    search results.

    The lists of apps, files, results and power actions come from Plasma's own
    launcher library (org.kde.plasma.private.kicker), the one behind its stock
    menus. This file holds those lists; StartMenu.qml draws them.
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
    property var allAppsModel: null
    readonly property alias pinnedModel: pinnedModel
    readonly property alias runnerModel: runnerModel
    readonly property alias recentModel: recentModel
    readonly property alias systemModel: systemModel

    Plasmoid.icon: Plasmoid.configuration.icon
    // A button that opens the menu, except when the widget is placed on the
    // desktop itself, where the menu is shown as it is.
    preferredRepresentation: Plasmoid.formFactor === PlasmaCore.Types.Planar ? fullRepresentation : compactRepresentation
    activationTogglesExpanded: true
    toolTipMainText: ""
    toolTipSubText: ""

    Kicker.SimpleFavoritesModel {
        id: pinnedModel
        // Set once below, and after that only saved: a binding here would
        // rebuild the list every time it is saved.
        onFavoritesChanged: Plasmoid.configuration.favoriteApps = favorites
    }

    Kicker.RootModel {
        id: rootModel
        autoPopulate: false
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
        onRefreshed: root.allAppsModel = modelForRow(0)
    }

    Kicker.RunnerModel {
        id: runnerModel
        appletInterface: root
        favoritesModel: pinnedModel
        mergeResults: true
    }

    Kicker.RecentUsageModel {
        id: recentModel
        shownItems: Kicker.RecentUsageModel.OnlyDocs
    }

    Kicker.SystemModel {
        id: systemModel
    }

    compactRepresentation: MouseArea {
        id: button

        Layout.minimumWidth: root.vertical ? 0 : height
        Layout.maximumWidth: root.vertical ? Infinity : height
        Layout.minimumHeight: root.vertical ? width : 0
        Layout.maximumHeight: root.vertical ? width : Infinity

        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: Plasmoid.title
        Accessible.onPressAction: root.expanded = !root.expanded

        onClicked: root.expanded = !root.expanded
        Keys.onReturnPressed: root.expanded = !root.expanded
        Keys.onSpacePressed: root.expanded = !root.expanded

        Kirigami.Icon {
            anchors.fill: parent
            source: Plasmoid.icon
            active: button.containsMouse
        }
    }

    fullRepresentation: StartMenu {
        launcher: root
    }

    Component.onCompleted: {
        pinnedModel.favorites = Plasmoid.configuration.favoriteApps;
        rootModel.refresh();
    }
}
