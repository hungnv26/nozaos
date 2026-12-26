/*
    The left end of the top bar in the NozaOS Minimal look: the NozaOS logo,
    which opens a menu, and the name of the app in use.

    The menus of that app (File, Edit, ...) come after it, from Plasma's own
    widget for them. Not every app hands its menus over (Settings, Firefox and
    LibreOffice keep them in their window); then the name is all there is.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    // The app whose window is in front; empty while none is.
    property string appName: ""

    Plasmoid.icon: "nozaos-start-here"
    preferredRepresentation: compactRepresentation
    activationTogglesExpanded: true
    toolTipMainText: ""
    toolTipSubText: ""

    function readApp() {
        const active = tasks.activeTask;
        appName = active.valid ? (tasks.data(active, TaskManager.AbstractTasksModel.AppName) ?? "") : "";
    }

    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
        sortMode: TaskManager.TasksModel.SortDisabled
        onActiveTaskChanged: root.readApp()
        onDataChanged: root.readApp()
        onCountChanged: root.readApp()
    }

    compactRepresentation: RowLayout {
        id: bar

        spacing: Kirigami.Units.smallSpacing

        MouseArea {
            id: button

            // The menu closes when the button takes the focus from it;
            // without this, the click that should close it would open it again.
            property bool wasExpanded: false

            Layout.fillHeight: true
            Layout.fillWidth: root.vertical
            Layout.preferredWidth: root.vertical ? -1 : height * 1.3
            hoverEnabled: true
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: i18n("NozaOS menu")
            Accessible.onPressAction: root.expanded = !root.expanded
            onPressed: wasExpanded = root.expanded
            onClicked: root.expanded = !wasExpanded
            Keys.onReturnPressed: root.expanded = !root.expanded
            Keys.onEnterPressed: root.expanded = !root.expanded
            Keys.onSpacePressed: root.expanded = !root.expanded

            Rectangle {
                anchors.fill: parent
                color: Kirigami.Theme.textColor
                opacity: root.expanded ? 0.14 : button.containsMouse ? 0.08 : 0
            }

            Kirigami.Icon {
                anchors.centerIn: parent
                width: Math.min(parent.height - Kirigami.Units.smallSpacing, Kirigami.Units.iconSizes.smallMedium)
                height: width
                source: Plasmoid.icon
                active: button.containsMouse
            }
        }

        PlasmaComponents.Label {
            Layout.fillHeight: true
            Layout.maximumWidth: Kirigami.Units.gridUnit * 14
            Layout.leftMargin: Kirigami.Units.smallSpacing
            Layout.rightMargin: Kirigami.Units.smallSpacing
            visible: !root.vertical && root.appName !== ""
            text: root.appName
            textFormat: Text.PlainText
            font.weight: Font.DemiBold
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter

            // The name is no button: the menu belongs to the logo.
            MouseArea {
                anchors.fill: parent
            }
        }
    }

    fullRepresentation: LogoMenu {
        launcher: root
    }
}
