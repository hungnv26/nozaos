/*
    Settings > Privacy & security > Security.

    Answers "is this PC protected?" in one place: the firewall, updates, disk
    encryption and Secure Boot, each with a line that says how it stands and
    a coloured mark (green: on; amber: not on, or something to do; red: off
    and best switched on). Below those, what NozaOS does and does not do
    about viruses, and the way to the screen-locking page.

    The page reads everything from /usr/libexec/nozaos-security-status, which
    needs no password. The one thing it changes is the firewall, through
    /usr/libexec/nozaos-security-helper: the system's own password dialog
    comes first.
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

    // What nozaos-security-status printed, or null until it has answered.
    property var protection: null
    // True while the status script is running, and whether to run it once
    // more when it has answered: what it is reading may be changing.
    property bool reading: true
    property bool readAgain: false
    // True while the firewall is being switched.
    property bool switching: false
    // Why the firewall could not be switched, shown under its row.
    property string note: ""

    readonly property string statusCommand: "/usr/libexec/nozaos-security-status"
    readonly property string firewallOnCommand: "pkexec /usr/libexec/nozaos-security-helper firewall on 2>&1"
    readonly property string firewallOffCommand: "pkexec /usr/libexec/nozaos-security-helper firewall off 2>&1"
    // In a session of its own, so that it stays open when Settings closes.
    readonly property string firewallSettingsCommand: "setsid --fork firewall-config > /dev/null 2>&1"

    // The firewall counts as on when it is running and starts with the PC.
    // Running for now only, it shows as not on: switching it on makes it stay.
    readonly property bool firewallOn: protection !== null && protection.firewall !== undefined && protection.firewall.state === "on" && protection.firewall.starts_with_pc !== false
    readonly property bool firewallInstalled: protection !== null && protection.firewall !== undefined && (protection.firewall.state === "on" || protection.firewall.state === "off")

    readonly property var firewallRow: describeFirewall(protection)
    readonly property var updatesRow: describeUpdates(protection)
    readonly property var encryptionRow: describeEncryption(protection)
    readonly property var secureBootRow: describeSecureBoot(protection)

    // Something may have changed while another window was in front (the
    // firewall's own settings, an update): read again on coming back.
    readonly property bool inFront: Application.state === Qt.ApplicationActive
    onInFrontChanged: {
        if (inFront)
            refresh();
    }

    function refresh() {
        if (reading) {
            readAgain = true;
            return;
        }
        reading = true;
        commands.connectSource(statusCommand);
    }

    // Opens another page of Settings in this window.
    function openPage(name) {
        commands.connectSource("systemsettings " + name);
    }

    function switchFirewall(on) {
        note = "";
        switching = true;
        commands.connectSource(on ? firewallOnCommand : firewallOffCommand);
    }

    function readStatus(text) {
        try {
            protection = JSON.parse(text);
        } catch (error) {
            // An empty answer: every row then says it could not be read.
            protection = {};
        }
        reading = false;
        if (readAgain) {
            readAgain = false;
            refresh();
        }
    }

    function firewallSwitched(output, exitCode) {
        // 126: the password dialog was closed, which needs no explaining.
        if (exitCode === 127)
            note = i18n("The firewall was not changed: administrator rights were not given.");
        else if (exitCode !== 0 && exitCode !== 126)
            note = i18n("The firewall could not be switched: %1", lastLine(output));
        switching = false;
        refresh();
    }

    function lastLine(text) {
        const lines = text.trim().split("\n");
        return lines[lines.length - 1];
    }

    // 1797981151, seconds since 1970, as "23/12/2026 10:12".
    function when(seconds) {
        return new Date(seconds * 1000).toLocaleString(Qt.locale(), Locale.ShortFormat);
    }

    // Each of the four functions below gives a row its mark ("good",
    // "attention", "bad", or "" for none), its status line and its detail.
    function waiting() {
        return {
            "level": "",
            "statusLine": i18n("Checking…"),
            "detail": ""
        };
    }

    function describeFirewall(protection) {
        if (protection === null)
            return waiting();
        const firewall = protection.firewall ?? {};
        if (firewall.state === "on" && firewall.starts_with_pc !== false)
            return {
                "level": "good",
                "statusLine": i18n("On"),
                "detail": i18n("The firewall decides which connections from other devices on the network may reach this PC.")
            };
        if (firewall.state === "on")
            return {
                "level": "attention",
                "statusLine": i18n("On until the PC restarts"),
                "detail": i18n("The firewall is running now, but it is set not to start with the PC. Switch it on here to keep it on.")
            };
        if (firewall.state === "off" && firewall.starts_with_pc === true)
            return {
                "level": "bad",
                "statusLine": i18n("Off until the PC restarts"),
                "detail": i18n("The firewall has been stopped. It starts again with the PC; switch it on here to start it now.")
            };
        if (firewall.state === "off")
            return {
                "level": "bad",
                "statusLine": i18n("Off"),
                "detail": i18n("Nothing decides which connections from other devices on the network may reach this PC. Switch the firewall on unless you have a reason not to.")
            };
        if (firewall.state === "missing")
            return {
                "level": "attention",
                "statusLine": i18n("Not installed"),
                "detail": i18n("This PC has no firewall installed.")
            };
        return {
            "level": "",
            "statusLine": i18n("Could not be read"),
            "detail": i18n("The firewall decides which connections from other devices on the network may reach this PC.")
        };
    }

    function describeUpdates(protection) {
        if (protection === null)
            return waiting();
        const updates = protection.updates ?? {};
        const checked = typeof updates.last_check === "number";
        let row;
        if (updates.state === "up_to_date")
            row = {
                "level": "good",
                "statusLine": i18n("Up to date"),
                "detail": checked ? i18n("NozaOS last looked for updates by itself on %1.", when(updates.last_check)) : ""
            };
        else if (updates.state === "restart")
            row = {
                "level": "attention",
                "statusLine": i18n("Restart to finish updating"),
                "detail": i18n("A new version is downloaded. It starts the next time the PC is restarted.")
            };
        else if (updates.state === "available")
            row = {
                "level": "attention",
                "statusLine": i18n("An update is available"),
                "detail": i18n("A new version of NozaOS has been found. Open NozaOS Update to get it.")
            };
        else if (updates.state === "not_checked")
            row = {
                "level": "attention",
                "statusLine": i18n("Not checked lately"),
                "detail": checked ? i18n("NozaOS last looked for updates by itself on %1. To look now, open NozaOS Update.", when(updates.last_check)) : i18n("NozaOS has not looked for updates by itself yet, or could not reach the internet when it tried. To look now, open NozaOS Update.")
            };
        else
            row = {
                "level": "",
                "statusLine": i18n("Could not be read"),
                "detail": i18n("Open NozaOS Update to see the installed version and look for a new one.")
            };
        if (updates.automatic === false) {
            row.level = row.level === "good" ? "attention" : row.level;
            row.detail = (row.detail + " " + i18n("NozaOS is set not to look for updates by itself on this PC.")).trim();
        }
        return row;
    }

    function describeEncryption(protection) {
        if (protection === null)
            return waiting();
        const encryption = protection.encryption ?? {};
        const chosen = i18n("Encryption is chosen when NozaOS is installed. It cannot be switched on or off here.");
        if (encryption.state === "on")
            return {
                "level": "good",
                "statusLine": i18n("On"),
                "detail": i18n("The disk NozaOS is installed on is encrypted: taken out of this PC, it cannot be read without its password.") + " " + chosen
            };
        if (encryption.state === "off")
            return {
                "level": "attention",
                "statusLine": i18n("Off"),
                "detail": i18n("The disk NozaOS is installed on is not encrypted: someone who has the PC or its disk in their hands can read the files on it without your password.") + " " + chosen
            };
        return {
            "level": "",
            "statusLine": i18n("Could not be read"),
            "detail": chosen
        };
    }

    function describeSecureBoot(protection) {
        if (protection === null)
            return waiting();
        const secureBoot = protection.secure_boot ?? {};
        const where = i18n("Secure Boot is a setting of the PC itself, in its BIOS or UEFI set-up screen. It cannot be switched on or off here.");
        if (secureBoot.state === "on")
            return {
                "level": "good",
                "statusLine": i18n("On"),
                "detail": i18n("Each time the PC starts, it checks that the software NozaOS starts with is signed and has not been changed.") + " " + where
            };
        if (secureBoot.state === "off")
            return {
                "level": "attention",
                "statusLine": i18n("Off"),
                "detail": i18n("When the PC starts, it does not check the software NozaOS starts with.") + " " + where
            };
        if (secureBoot.state === "unsupported")
            return {
                "level": "",
                "statusLine": i18n("Not available on this PC"),
                "detail": i18n("This PC, or the way it starts, has no Secure Boot.")
            };
        return {
            "level": "",
            "statusLine": i18n("Could not be read"),
            "detail": where
        };
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: [page.statusCommand]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === page.statusCommand)
                page.readStatus(data.stdout);
            else if (source === page.firewallOnCommand || source === page.firewallOffCommand)
                page.firewallSwitched(data.stdout, data["exit code"]);
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: i18n("What protects this PC, and whether it is switched on.")
        }

        StatusRow {
            iconName: "preferences-security-firewall"
            title: i18n("Firewall")
            level: page.firewallRow.level
            statusLine: page.firewallRow.statusLine
            detail: page.firewallRow.detail

            QQC2.BusyIndicator {
                Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                visible: page.switching
                running: visible
            }

            QQC2.Switch {
                id: firewallSwitch
                visible: page.firewallInstalled
                enabled: !page.switching
                checked: page.firewallOn
                Accessible.name: i18n("Firewall")
                onToggled: {
                    const wanted = checked;
                    // Keep showing how things are, not what was asked for:
                    // the switch moves once the firewall really has changed.
                    checked = Qt.binding(() => page.firewallOn);
                    page.switchFirewall(wanted);
                }
            }

            QQC2.Button {
                visible: page.firewallInstalled
                text: i18n("Firewall settings")
                onClicked: commands.connectSource(page.firewallSettingsCommand)
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: page.note !== ""
            type: Kirigami.MessageType.Error
            text: page.note
        }

        StatusRow {
            iconName: "system-software-update"
            title: i18n("Updates")
            level: page.updatesRow.level
            statusLine: page.updatesRow.statusLine
            detail: page.updatesRow.detail

            QQC2.Button {
                text: i18n("Open")
                Accessible.name: i18n("Open NozaOS Update")
                onClicked: page.openPage("kcm_nozaos_update")
            }
        }

        StatusRow {
            iconName: "drive-harddisk-encrypted"
            title: i18n("Disk encryption")
            level: page.encryptionRow.level
            statusLine: page.encryptionRow.statusLine
            detail: page.encryptionRow.detail
        }

        StatusRow {
            iconName: "computer"
            title: i18n("Secure Boot")
            level: page.secureBootRow.level
            statusLine: page.secureBootRow.statusLine
            detail: page.secureBootRow.detail
        }

        StatusRow {
            iconName: "dialog-information"
            title: i18n("Viruses")
            detail: i18n("NozaOS has no antivirus built in. Its system files are read-only and signed, so a program cannot change them, and apps from the Store run in a sandbox that limits what they can reach. What that does not cover: a Windows program run through the compatibility layer, like anything else you download and run yourself, can still read and change your own files. Run only programs from places you trust.")
        }

        StatusRow {
            iconName: "system-lock-screen"
            title: i18n("Sign-in and locking")
            detail: i18n("A locked screen asks for your password before anyone can use the PC. Choose when it locks by itself; Win+L locks it at once.")

            QQC2.Button {
                text: i18n("Open")
                Accessible.name: i18n("Open the screen locking page")
                onClicked: page.openPage("kcm_screenlocker")
            }
        }
    }

    // One row: what it is, how it stands, and what can be done about it.
    // Controls written inside a row go at its right-hand end.
    component StatusRow: Kirigami.AbstractCard {
        id: row

        property string iconName
        property string title
        // "good", "attention" or "bad"; empty for a row without a mark.
        property string level: ""
        property string statusLine: ""
        property string detail: ""
        default property alias controls: controlsRow.data

        Layout.fillWidth: true

        contentItem: RowLayout {
            spacing: Kirigami.Units.largeSpacing

            Kirigami.Icon {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                source: row.iconName
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    wrapMode: Text.WordWrap
                    text: row.title
                }

                RowLayout {
                    Layout.fillWidth: true
                    visible: row.statusLine !== ""
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Icon {
                        Layout.preferredWidth: Kirigami.Units.iconSizes.small
                        Layout.preferredHeight: Kirigami.Units.iconSizes.small
                        visible: row.level !== ""
                        source: row.level === "good" ? "emblem-success" : row.level === "bad" ? "emblem-error" : "emblem-warning"
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        font.weight: Font.DemiBold
                        color: row.level === "good" ? Kirigami.Theme.positiveTextColor : row.level === "bad" ? Kirigami.Theme.negativeTextColor : row.level === "attention" ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.textColor
                        text: row.statusLine
                    }
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    visible: row.detail !== ""
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: row.detail
                }
            }

            RowLayout {
                id: controlsRow
                spacing: Kirigami.Units.smallSpacing
            }
        }
    }
}
