/*
    Settings > Language.

    The language of this account, the formats of its dates and numbers, and
    the language of the whole PC. Everything is done by the nozaos-language
    program, the one the assistant uses too; this page shows what it says.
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

    // [{ code, name }], and what "nozaos-language get" answered.
    property var languages: []
    property var current: null
    property bool working: false
    property string problem: ""

    readonly property string listCommand: "nozaos-language list"
    readonly property string getCommand: "nozaos-language get"

    readonly property var chosen: languages.find(entry => current && entry.code === current.language) ?? null

    function change(what: string) {
        working = true;
        problem = "";
        commands.connectSource("nozaos-language " + what);
    }

    function choose(code: string) {
        change("set " + code + (current.formats_follow ? " --formats" : ""));
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: [page.listCommand, page.getCommand]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === page.listCommand) {
                page.languages = data.stdout.trim().split("\n").map(line => ({ code: line.split("\t")[0], name: line.split("\t")[1] }));
            } else if (source === page.getCommand) {
                page.working = false;
                try {
                    page.current = JSON.parse(data.stdout);
                } catch (error) {
                    page.problem = i18n("The language settings could not be read.");
                }
            } else if (source.startsWith("nozaos-language set")) {
                if (data["exit code"] !== 0) {
                    page.problem = i18n("That could not be changed.");
                }
                connectSource(page.getCommand);
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: page.problem.length > 0
            type: Kirigami.MessageType.Error
            text: page.problem
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: page.current !== null && page.current.sign_out_needed
            type: Kirigami.MessageType.Information
            text: i18n("Sign out and in again to see the change.")
            actions: [
                Kirigami.Action {
                    text: i18n("Sign out…")
                    icon.name: "system-log-out"
                    // The desktop's own question, with its Cancel button.
                    onTriggered: commands.connectSource("busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptLogout")
                }
            ]
        }

        Kirigami.AbstractCard {
            Layout.fillWidth: true

            contentItem: ColumnLayout {
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    level: 4
                    text: i18n("Language")
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: i18n("The language of the desktop, Settings and the apps, for your account.")
                }

                Repeater {
                    model: page.languages

                    delegate: QQC2.RadioButton {
                        required property var modelData

                        text: modelData.name
                        enabled: page.current !== null && !page.working
                        checked: page.current !== null && page.current.language === modelData.code
                        onClicked: page.choose(modelData.code)
                    }
                }
            }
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
                        text: i18n("Formats follow the language")
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        opacity: 0.8
                        text: i18n("How the clock, dates, numbers and money are written. Switched off, they stay as they are when the language changes.")
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        visible: page.current !== null
                        wrapMode: Text.WordWrap
                        text: {
                            if (!page.current) {
                                return "";
                            }
                            const locale = Qt.locale(page.current.formats);
                            const today = new Date();
                            return i18n("Now: %1, %2", today.toLocaleDateString(locale, Locale.ShortFormat), today.toLocaleTimeString(locale, Locale.ShortFormat));
                        }
                    }
                }

                QQC2.Switch {
                    enabled: page.current !== null && !page.working
                    checked: page.current !== null && page.current.formats_follow
                    Accessible.name: i18n("Formats follow the language")
                    onToggled: {
                        if (checked) {
                            page.change("set-formats " + page.current.language);
                        } else {
                            // Nothing to write: they stay as they are.
                            page.current = Object.assign({}, page.current, { formats_follow: false });
                        }
                    }
                }
            }
        }

        Kirigami.AbstractCard {
            Layout.fillWidth: true
            visible: page.chosen !== null

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        Layout.fillWidth: true
                        level: 4
                        text: i18n("Login screen and new accounts")
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        opacity: 0.8
                        text: page.current !== null && page.chosen !== null && page.current.pc === page.chosen.code
                              ? i18n("They are in your language too.")
                              : i18n("They are in another language. Changing it takes an administrator's password and shows after a restart.")
                    }
                }

                QQC2.Button {
                    visible: page.current !== null && page.chosen !== null && page.current.pc !== page.chosen.code
                    enabled: !page.working
                    icon.name: "security-high-symbolic"
                    text: page.chosen !== null ? i18n("Change to %1", page.chosen.name) : ""
                    onClicked: page.change("set-pc " + page.chosen.code)
                }
            }
        }

        QQC2.Button {
            icon.name: "configure"
            text: i18n("More settings")
            onClicked: commands.connectSource("systemsettings kcm_regionandlang")
        }
    }
}
