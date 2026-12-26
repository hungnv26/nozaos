/*
    Search, in the middle of the screen: the start menu of the NozaOS Minimal
    look.

    The widget is a button for the top bar. A click on it or the Windows key
    opens a window of its own with a field to type in. Until something is
    typed it shows the apps opened most; after that, apps, files and settings
    that fit, from the same search the start menu uses. SearchWindow.qml draws
    the window; this file holds the lists.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker
import org.nozaos.menus as Menus

PlasmoidItem {
    id: root

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical

    // The flat, sorted list of every app; null until the menus are read.
    property var appsModel: null
    readonly property alias runnerModel: runnerModel
    readonly property alias mostUsed: mostUsed
    readonly property alias choices: choices
    // The window; made once, as the widget starts.
    property var searchWindow: null

    Plasmoid.icon: "search"
    // The button is the widget's one view: there is no popup next to it.
    preferredRepresentation: fullRepresentation
    activationTogglesExpanded: false

    function toggle() {
        if (searchWindow) {
            searchWindow.toggle();
        }
    }

    // The Windows key, or a key the person gave the widget.
    Connections {
        target: Plasmoid
        function onActivated() {
            root.toggle();
        }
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
        onRefreshed: root.appsModel = modelForRow(0)
    }

    Kicker.RunnerModel {
        id: runnerModel
        appletInterface: root
        mergeResults: true
    }

    Menus.MenuChoices {
        id: choices
    }

    Menus.MostUsed {
        id: mostUsed
        apps: root.appsModel
        wanted: choices.mostUsed
        limit: 6
    }

    Component {
        id: windowComponent

        SearchWindow {
            launcher: root
        }
    }

    fullRepresentation: MouseArea {
        id: button

        Layout.minimumWidth: root.vertical ? 0 : height
        Layout.maximumWidth: root.vertical ? Infinity : height
        Layout.minimumHeight: root.vertical ? width : 0
        Layout.maximumHeight: root.vertical ? width : Infinity

        // The window closes by itself as soon as the bar is pressed, so what
        // counts is how it was before that.
        property bool wasOpen: false

        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: Plasmoid.title
        Accessible.onPressAction: root.toggle()
        onPressed: wasOpen = root.searchWindow?.closedJustNow() ?? false
        onClicked: {
            if (!wasOpen) {
                root.toggle();
            }
        }
        Keys.onReturnPressed: root.toggle()
        Keys.onEnterPressed: root.toggle()
        Keys.onSpacePressed: root.toggle()

        PlasmaCore.ToolTipArea {
            anchors.fill: parent
            mainText: Plasmoid.title
            subText: i18n("Search apps, files, and settings")
        }

        Kirigami.Icon {
            anchors.centerIn: parent
            width: Math.min(parent.height - Kirigami.Units.smallSpacing, Kirigami.Units.iconSizes.smallMedium)
            height: width
            source: Plasmoid.icon
            active: button.containsMouse
        }
    }

    Component.onCompleted: {
        rootModel.refresh();
        searchWindow = windowComponent.createObject(root);
    }
}
