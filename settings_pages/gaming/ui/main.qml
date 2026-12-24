/*
    Settings > Gaming.

    Says whether Steam, which runs many Windows games on NozaOS, is installed,
    and leads to it and to the controller settings.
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

    property bool steamInstalled: false
    property bool steamChecked: false

    readonly property string steamCommand: "flatpak info com.valvesoftware.Steam > /dev/null 2>&1; echo $?"

    function run(command) {
        commands.connectSource(command);
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: [page.steamCommand]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === page.steamCommand) {
                page.steamInstalled = data.stdout.trim() === "0";
                page.steamChecked = true;
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        ActionRow {
            iconName: "applications-games"
            title: i18n("Games")
            detail: !page.steamChecked ? "" : page.steamInstalled ? i18n("Steam is installed. It runs a large part of its Windows catalogue on NozaOS.") : i18n("Steam, the games store and launcher, is not installed. It runs a large part of its Windows catalogue on NozaOS.")
            buttonText: page.steamInstalled || !page.steamChecked ? i18n("Open") : i18n("Get it from the Store")
            onActivated: page.run("nozaos-games")
        }

        ActionRow {
            iconName: "input-gamepad"
            title: i18n("Controllers")
            detail: i18n("Test a game controller and see what its buttons and sticks send.")
            buttonText: i18n("Open")
            onActivated: page.run("systemsettings kcm_gamecontroller")
        }

        ActionRow {
            iconName: "nozaos-windows-apps"
            title: i18n("Windows games from outside Steam")
            detail: i18n("Games with an installer of their own are installed and run through Windows apps.")
            buttonText: i18n("Windows apps")
            onActivated: page.run("systemsettings kcm_nozaos_windowsapps")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            visible: true
            type: Kirigami.MessageType.Information
            text: i18n("Games whose anti-cheat runs inside Windows itself do not work on NozaOS. This includes several large online shooters.")
        }
    }

    // One row: what it is for, and a button.
    component ActionRow: Kirigami.AbstractCard {
        id: row

        property string iconName
        property string title
        property string detail
        property string buttonText
        property bool available: true
        signal activated

        Layout.fillWidth: true

        contentItem: RowLayout {
            spacing: Kirigami.Units.largeSpacing

            Kirigami.Icon {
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
                    text: row.title
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: row.detail
                }
            }

            QQC2.Button {
                enabled: row.available
                text: row.buttonText
                onClicked: row.activated()
            }
        }
    }
}
