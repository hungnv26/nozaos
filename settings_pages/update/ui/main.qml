/*
    Settings > Update.

    NozaOS is replaced as a whole when it updates: the new version is
    downloaded beside the running one and takes over at the next restart, and
    the one before it is kept so that it can be gone back to.

    This page shows which version is running, fetches a new one, restarts
    into it, and goes back to the previous one. It reads and drives the
    system's own update service through its "rpm-ostree" command.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.kde.plasma.plasma5support as P5Support

KCM.SimpleKCM {
    id: page

    // Opens the assistant, which is told which page this is.
    actions: [
        Kirigami.Action {
            text: i18n("Ask about this page")
            icon.name: "dialog-messages"
            onTriggered: assistantOpener.connectSource("nozaos-ai panel page '" + page.title.replace(/'/g, "'\\''") + "'")
        }
    ]

    P5Support.DataSource {
        id: assistantOpener
        engine: "executable"
        onNewData: (source, data) => disconnectSource(source)
    }

    // From "rpm-ostree status": the version in use, one that is downloaded
    // and waiting for a restart, and the one that was in use before.
    property var running: null
    property var waiting: null
    property var previous: null
    // "NozaOS 0.1", as the system names itself.
    property string systemName: "NozaOS"

    // What the page is busy with: "", "check", "back".
    property string busy: ""
    // The outcome of the last button pressed, shown under the buttons.
    property string note: ""
    property bool noteIsError: false

    readonly property string statusCommand: "rpm-ostree status --json"
    readonly property string nameCommand: "sed -n 's/^PRETTY_NAME=//p' /etc/os-release | tr -d '\"'"
    readonly property string checkCommand: "rpm-ostree upgrade 2>&1"
    readonly property string backCommand: "rpm-ostree rollback 2>&1"
    // Which versions this PC follows: "stable", "testing", or "other" for a
    // PC that somebody pointed at another image by hand. See
    // /usr/libexec/nozaos-channel.
    property string channel: ""
    readonly property string channelCommand: "/usr/libexec/nozaos-channel show 2>/dev/null"
    readonly property string toStableCommand: "/usr/libexec/nozaos-channel set stable 2>&1"
    readonly property string toTestingCommand: "/usr/libexec/nozaos-channel set testing 2>&1"
    readonly property string restartCommand: "busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptReboot"

    function readStatus(text) {
        let status;
        try {
            status = JSON.parse(text);
        } catch (error) {
            return;
        }
        let nowRunning = null;
        let nowWaiting = null;
        let nowPrevious = null;
        for (const version of status.deployments) {
            if (version.booted)
                nowRunning = version;
            else if (version.staged)
                nowWaiting = version;
            else if (nowRunning !== null && nowPrevious === null)
                // Versions are listed newest first: the first one after the
                // running one is the one to go back to.
                nowPrevious = version;
            else if (nowRunning === null && nowWaiting === null)
                // Listed before the running one without being "staged": it
                // was chosen with "go back" and starts at the next restart.
                nowWaiting = version;
        }
        running = nowRunning;
        waiting = nowWaiting;
        previous = nowPrevious;
    }

    // "latest.20261222-96dfc66" reads better as "22 December 2026 (96dfc66)".
    function versionName(version) {
        if (version === null)
            return "";
        const parts = /(\d{4})(\d{2})(\d{2})(?:[.-](\w+))?$/.exec(version.version ?? "");
        if (parts === null)
            return version.version ?? i18n("Unknown");
        const day = new Date(Number(parts[1]), Number(parts[2]) - 1, Number(parts[3]));
        const name = day.toLocaleDateString(Qt.locale(), "d MMMM yyyy");
        return parts[4] ? i18n("%1 (%2)", name, parts[4]) : name;
    }

    function run(command) {
        commands.connectSource(command);
    }

    function finished(command, output, exitCode) {
        if (command === checkCommand) {
            if (exitCode !== 0) {
                note = i18n("The update could not be fetched: %1", lastLine(output));
                noteIsError = true;
            } else if (output.includes("No upgrade available") || output.includes("No updates available")) {
                note = i18n("NozaOS is up to date.");
            } else {
                note = i18n("A new version is ready. Restart to start using it.");
            }
        } else if (command === backCommand) {
            if (exitCode !== 0) {
                note = i18n("Going back did not work: %1", lastLine(output));
                noteIsError = true;
            } else {
                note = i18n("The previous version starts at the next restart.");
            }
        }
        else if (command === toStableCommand || command === toTestingCommand) {
            const stable = command === toStableCommand;
            if (exitCode !== 0 && (output.includes("manifest unknown") || output.includes("not found"))) {
                note = stable ? i18n("There is no stable release yet. This PC keeps getting the testing versions.") : i18n("The testing versions could not be found: %1", lastLine(output));
                noteIsError = true;
            } else if (exitCode !== 0) {
                note = i18n("The change could not be made: %1", lastLine(output));
                noteIsError = true;
            } else {
                note = stable ? i18n("This PC now follows the stable versions. Restart to start using the newest one.") : i18n("This PC now follows the testing versions. Restart to start using the newest one.");
            }
            run(channelCommand);
        }
        busy = "";
        run(statusCommand);
    }

    function follow(wanted) {
        note = "";
        noteIsError = false;
        busy = "channel";
        run(wanted === "stable" ? toStableCommand : toTestingCommand);
    }

    function lastLine(text) {
        const lines = text.trim().split("\n");
        return lines[lines.length - 1];
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: [page.statusCommand, page.nameCommand, page.channelCommand]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === page.statusCommand)
                page.readStatus(data.stdout);
            else if (source === page.nameCommand)
                page.systemName = data.stdout.trim() || "NozaOS";
            else if (source === page.channelCommand)
                page.channel = data.stdout.trim().split(" ")[0];
            else if (source !== page.restartCommand)
                page.finished(source, data.stdout, data["exit code"]);
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        // What is installed, with the main button beside it.
        Kirigami.AbstractCard {
            Layout.fillWidth: true

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Icon {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.huge
                    Layout.preferredHeight: Kirigami.Units.iconSizes.huge
                    source: page.waiting !== null ? "system-reboot-update" : "nozaos-start-here"
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        Layout.fillWidth: true
                        level: 2
                        wrapMode: Text.WordWrap
                        text: page.waiting !== null ? i18n("Restart to finish updating") : page.busy === "check" ? i18n("Looking for updates…") : page.systemName
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        text: page.running === null ? "" : i18n("In use: %1, built %2", page.systemName, page.versionName(page.running))
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        visible: page.waiting !== null
                        wrapMode: Text.WordWrap
                        text: i18n("Ready to start: the version built %1", page.versionName(page.waiting))
                    }
                }

                QQC2.BusyIndicator {
                    visible: page.busy !== ""
                    running: visible
                }

                QQC2.Button {
                    visible: page.waiting !== null
                    icon.name: "system-reboot"
                    text: i18n("Restart now")
                    onClicked: page.run(page.restartCommand)
                }

                QQC2.Button {
                    visible: page.waiting === null
                    enabled: page.busy === ""
                    icon.name: "view-refresh"
                    text: i18n("Check for updates")
                    onClicked: {
                        page.note = "";
                        page.noteIsError = false;
                        page.busy = "check";
                        page.run(page.checkCommand);
                    }
                }
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: page.note !== ""
            type: page.noteIsError ? Kirigami.MessageType.Error : Kirigami.MessageType.Positive
            text: page.note
        }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.8
            text: i18n("NozaOS looks for updates by itself every day and downloads them in the background. An update never interrupts your work: it starts the next time the PC is restarted.")
        }

        // Going back.
        Kirigami.AbstractCard {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Icon {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                    Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                    source: "edit-undo"
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        Layout.fillWidth: true
                        level: 4
                        text: i18n("Go back to the previous version")
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        opacity: 0.8
                        text: page.previous !== null ? i18n("If something stopped working after an update, start %1 again. Your files and apps stay as they are.", page.versionName(page.previous)) : page.waiting !== null ? i18n("Available after the restart: the version in use now is then kept as the previous one.") : i18n("No previous version is kept on this PC yet. One is kept after the first update.")
                    }
                }

                QQC2.Button {
                    enabled: page.previous !== null && page.busy === ""
                    text: i18n("Go back")
                    onClicked: {
                        page.note = "";
                        page.noteIsError = false;
                        page.busy = "back";
                        page.run(page.backCommand);
                    }
                }
            }
        }

        // Stable or testing.
        Kirigami.AbstractCard {
            Layout.fillWidth: true
            visible: page.channel === "stable" || page.channel === "testing"

            contentItem: ColumnLayout {
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    text: i18n("Which versions this PC gets")
                }

                QQC2.RadioButton {
                    Layout.fillWidth: true
                    enabled: page.busy === ""
                    checked: page.channel === "stable"
                    text: i18n("Stable: versions released after they were tested. Recommended.")
                    onClicked: if (page.channel !== "stable") page.follow("stable")
                }

                QQC2.RadioButton {
                    Layout.fillWidth: true
                    enabled: page.busy === ""
                    checked: page.channel === "testing"
                    text: i18n("Testing: every new version as soon as it is built. For people who help test NozaOS.")
                    onClicked: if (page.channel !== "testing") page.follow("testing")
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: i18n("Changing this downloads the other version; it starts at the next restart, and the version in use now is kept as the one to go back to.")
                }
            }
        }
    }
}
