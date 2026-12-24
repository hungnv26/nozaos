/*
    Settings > Personalization > Taskbar.

    Which buttons the taskbar shows. The work is done by the nozaos-taskbar
    program; this page shows what it says.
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
            onTriggered: commands.connectSource("nozaos-ai panel page '" + page.title.replace(/'/g, "'\\''") + "'")
        }
    ]

    // What the program answered: "shown", "hidden", or "none" where the
    // taskbar is not the one NozaOS made. Empty until it has answered.
    property string search: ""
    property bool working: false
    property bool failed: false

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: ["nozaos-taskbar search get"]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (!source.startsWith("nozaos-taskbar ")) {
                return;
            }
            page.working = false;
            page.failed = data["exit code"] !== 0;
            if (!page.failed) {
                page.search = data.stdout.trim();
            }
            // The click has already moved the switch; it goes by the answer.
            searchSwitch.checked = page.search === "shown";
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: page.failed
            type: Kirigami.MessageType.Error
            text: i18n("The taskbar did not answer. Try again in a moment.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: page.search === "none"
            type: Kirigami.MessageType.Information
            text: i18n("This taskbar has no NozaOS start menu, so its buttons are not changed from here.")
        }

        Kirigami.AbstractCard {
            Layout.fillWidth: true

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        Layout.fillWidth: true
                        level: 4
                        text: i18n("Search")
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        opacity: 0.8
                        text: i18n("A search button next to the start button. Without it you can still search in the start menu, or with Win+S.")
                    }
                }

                QQC2.Switch {
                    id: searchSwitch
                    enabled: !page.working && (page.search === "shown" || page.search === "hidden")
                    Accessible.name: i18n("Show the search button on the taskbar")
                    onToggled: {
                        page.working = true;
                        commands.connectSource("nozaos-taskbar search " + (checked ? "show" : "hide"));
                    }
                }
            }
        }
    }
}
