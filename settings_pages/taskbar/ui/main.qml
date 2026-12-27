/*
    Settings > Personalization > Taskbar.

    When the taskbar hides, and which buttons it shows. In the Minimal look the
    first is about the dock. The work is done by the nozaos-taskbar program;
    this page shows what it says.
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

    // What the program answered about the search button: "shown", "hidden", or
    // "none" where there is no NozaOS start menu for it to stand next to.
    // Empty until it has answered.
    property string search: ""
    // When the bar hides: "never", "covered", "always", "other" for a way set
    // by hand, or "none" where the bar is not one NozaOS made.
    property string hiding: ""
    property bool working: false
    property bool failed: false

    function run(what: string) {
        page.working = true;
        commands.connectSource("nozaos-taskbar " + what);
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: ["nozaos-taskbar search get", "nozaos-taskbar hide get"]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (!source.startsWith("nozaos-taskbar ")) {
                return;
            }
            page.working = false;
            page.failed = data["exit code"] !== 0;
            if (!page.failed) {
                if (source.startsWith("nozaos-taskbar hide ")) {
                    page.hiding = data.stdout.trim();
                } else {
                    page.search = data.stdout.trim();
                }
            }
            // The click has already moved the switch; it goes by the answer.
            searchSwitch.checked = page.search === "shown";
            for (const button of hideWays.buttons) {
                button.checked = (button as HideWay).way === page.hiding;
            }
        }
    }

    QQC2.ButtonGroup {
        id: hideWays
    }

    component HideWay: QQC2.RadioButton {
        id: option

        required property string way
        required property string about
        // The round mark is on the side where the language begins.
        readonly property real markWidth: indicator.width + spacing

        Layout.fillWidth: true
        QQC2.ButtonGroup.group: hideWays
        enabled: !page.working && page.hiding !== ""
        Accessible.description: about
        onClicked: page.run("hide " + way)
        contentItem: ColumnLayout {
            spacing: 0
            QQC2.Label {
                Layout.fillWidth: true
                Layout.leftMargin: option.mirrored ? 0 : option.markWidth
                Layout.rightMargin: option.mirrored ? option.markWidth : 0
                text: option.text
                wrapMode: Text.WordWrap
            }
            QQC2.Label {
                Layout.fillWidth: true
                Layout.leftMargin: option.mirrored ? 0 : option.markWidth
                Layout.rightMargin: option.mirrored ? option.markWidth : 0
                text: option.about
                wrapMode: Text.WordWrap
                opacity: 0.8
            }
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
            visible: page.search === "none" && page.hiding === "none"
            type: Kirigami.MessageType.Information
            text: i18n("This taskbar is not one NozaOS made, so it is not changed from here.")
        }

        Kirigami.AbstractCard {
            Layout.fillWidth: true
            visible: page.hiding !== "none"

            contentItem: ColumnLayout {
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    text: i18n("Hide the taskbar")
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: i18n("A hidden taskbar comes back when you push the mouse against the bottom edge of the screen. In the Minimal look this is about the dock: push in the middle, where it was.")
                }

                HideWay {
                    way: "never"
                    text: i18n("Never")
                    about: i18n("It always stays, and windows stop above it.")
                }

                HideWay {
                    way: "covered"
                    text: i18n("When a window needs the room")
                    about: i18n("Windows can use the whole height of the screen.")
                }

                HideWay {
                    way: "always"
                    text: i18n("Always")
                    about: i18n("It only shows while the mouse is at the bottom edge.")
                }
            }
        }

        Kirigami.AbstractCard {
            Layout.fillWidth: true
            // The Minimal look has its search at the top, and no start menu.
            visible: page.search !== "none"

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
                    onToggled: page.run("search " + (checked ? "show" : "hide"))
                }
            }
        }
    }
}
