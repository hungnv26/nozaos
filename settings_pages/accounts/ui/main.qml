/*
    Settings > Accounts.

    Shows who is signed in and leads to the pages where accounts, signing in
    and locking are set. Those pages are KDE's and sit in other groups; this
    page brings them together where a Windows user looks for them.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.coreaddons as KCoreAddons
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.components as KirigamiComponents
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

    // Opens another page of Settings in this window.
    function openPage(name) {
        commands.connectSource("systemsettings " + name);
    }

    KCoreAddons.KUser {
        id: user
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        onNewData: (source, data) => disconnectSource(source)
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.AbstractCard {
            Layout.fillWidth: true

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                KirigamiComponents.Avatar {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.huge
                    Layout.preferredHeight: Kirigami.Units.iconSizes.huge
                    source: user.faceIconUrl
                    name: user.fullName || user.loginName
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        Layout.fillWidth: true
                        level: 2
                        elide: Text.ElideRight
                        text: user.fullName || user.loginName
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        opacity: 0.8
                        text: i18n("Signed in as %1", user.loginName)
                    }
                }
            }
        }

        ActionRow {
            iconName: "preferences-desktop-user"
            title: i18n("Your info and other people")
            detail: i18n("Change your name, picture or password, and add or remove accounts for other people.")
            buttonText: i18n("Open")
            onActivated: page.openPage("kcm_users")
        }

        ActionRow {
            iconName: "preferences-system-login"
            title: i18n("Sign-in screen")
            detail: i18n("What the screen you sign in on looks like, and whether an account signs in by itself.")
            buttonText: i18n("Open")
            onActivated: page.openPage("kcm_plasmalogin")
        }

        ActionRow {
            iconName: "preferences-desktop-user-password"
            title: i18n("Locking")
            detail: i18n("When the screen locks by itself, and the key that locks it (Win+L).")
            buttonText: i18n("Open")
            onActivated: page.openPage("kcm_screenlocker")
        }

        ActionRow {
            iconName: "preferences-online-accounts"
            title: i18n("Online accounts")
            detail: i18n("Accounts with online services that apps on this PC can use.")
            buttonText: i18n("Open")
            onActivated: page.openPage("kcm_kaccounts")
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
