/*
    The menu under the logo: this PC, the programs that look after it, power,
    and leaving. The arrow keys move the marked line, Enter opens it.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import org.nozaos.menus as Menus

FocusScope {
    id: menu

    // The widget this menu belongs to (main.qml).
    required property var launcher

    // The marked line; -1 until the pointer or a key marks one.
    property int current: -1
    readonly property string updateCommand: "test -e /run/ostree/staged-deployment && echo waits"

    readonly property var parts: [
        [
            { text: i18n("About this PC"), icon: "help-about", run: () => menu.start("systemsettings kcm_about-distro") },
            { text: i18n("Settings"), icon: "systemsettings", run: () => menu.start("systemsettings") },
            { text: i18n("Store"), icon: "plasmadiscover", run: () => menu.start("plasma-discover") },
            { text: i18n("Task Manager"), icon: "utilities-system-monitor", run: () => menu.start("plasma-systemmonitor") }
        ],
        actions.power,
        actions.account
    ]
    // All lines in one row, each knowing whether a new part starts with it.
    readonly property var lines: {
        const all = [];
        parts.forEach((part, number) => part.forEach((line, place) => all.push({
            text: line.text, icon: line.icon, run: line.run, first: number > 0 && place === 0
        })));
        return all;
    }

    Layout.minimumWidth: Kirigami.Units.gridUnit * 14
    Layout.preferredWidth: Layout.minimumWidth
    Layout.maximumWidth: Layout.minimumWidth
    Layout.minimumHeight: column.implicitHeight
    Layout.preferredHeight: Layout.minimumHeight
    Layout.maximumHeight: Layout.minimumHeight

    focus: true
    Keys.onDownPressed: current = (current + 1) % lines.length
    Keys.onUpPressed: current = (Math.max(current, 0) + lines.length - 1) % lines.length
    Keys.onReturnPressed: open(current)
    Keys.onEnterPressed: open(current)

    // Closes the menu first, so that it is not in the picture when the PC
    // wakes up or the screen is unlocked.
    function open(index: int) {
        if (index < 0) {
            return;
        }
        launcher.expanded = false;
        lines[index].run();
    }

    // Starts a program and leaves it to run by itself.
    function start(command: string) {
        commands.connectSource(command + " > /dev/null 2>&1 &");
    }

    function reset() {
        current = -1;
        commands.connectSource(updateCommand);
        forceActiveFocus();
    }

    Menus.PowerActions {
        id: actions
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === menu.updateCommand) {
                actions.updateWaits = data.stdout.trim() === "waits";
            }
        }
    }

    Connections {
        target: menu.launcher
        function onExpandedChanged() {
            if (menu.launcher.expanded) {
                menu.reset();
            }
        }
    }

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        spacing: 0

        Repeater {
            model: menu.lines

            delegate: ColumnLayout {
                id: entry

                required property int index
                required property var modelData

                Layout.fillWidth: true
                spacing: 0

                Kirigami.Separator {
                    Layout.fillWidth: true
                    Layout.margins: Kirigami.Units.smallSpacing
                    visible: entry.modelData.first
                    opacity: 0.6
                }

                Menus.ListRow {
                    Layout.fillWidth: true
                    implicitHeight: Kirigami.Units.gridUnit * 1.75
                    text: entry.modelData.text
                    icon: entry.modelData.icon
                    current: menu.current === entry.index
                    hoverHighlight: false
                    onHovered: menu.current = entry.index
                    onActivated: menu.open(entry.index)
                }
            }
        }
    }

    Component.onCompleted: reset()
}
