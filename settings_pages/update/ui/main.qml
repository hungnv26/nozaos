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
        busy = "";
        run(statusCommand);
    }

    function lastLine(text) {
        const lines = text.trim().split("\n");
        return lines[lines.length - 1];
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: [page.statusCommand, page.nameCommand]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === page.statusCommand)
                page.readStatus(data.stdout);
            else if (source === page.nameCommand)
                page.systemName = data.stdout.trim() || "NozaOS";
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
    }
}
