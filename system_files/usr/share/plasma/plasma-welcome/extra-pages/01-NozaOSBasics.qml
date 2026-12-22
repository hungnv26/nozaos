/*
    A page NozaOS adds to the Tips app (KDE's Welcome Center): where the things
    a Windows user looks for are, each with its keyboard shortcut and a button
    that opens it.
*/
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.welcome as Welcome

Welcome.ScrollablePage {
    id: page

    heading: i18n("Where things are")
    description: i18n("The parts of NozaOS you will use most, and the keys that open them.")

    // app: the name of the app's desktop file, without ".desktop".
    readonly property list<var> places: [
        { name: i18n("Start menu"), keys: i18n("Windows key"), icon: "nozaos-start-here", app: "",
          text: i18n("Your pinned apps, recent files and search. The power button is at its bottom right.") },
        { name: i18n("Files"), keys: "Win + E", icon: "system-file-manager", app: "org.kde.dolphin",
          text: i18n("Your folders and drives. USB sticks and other disks appear in the list on the left.") },
        { name: i18n("Settings"), keys: "Win + I", icon: "preferences-system", app: "systemsettings",
          text: i18n("Display, sound, network, the look of the desktop and everything else.") },
        { name: i18n("Task Manager"), keys: "Ctrl + Shift + Esc", icon: "utilities-system-monitor", app: "org.kde.plasma-systemmonitor",
          text: i18n("What is running, how busy the computer is, and a way to stop an app that hangs.") },
        { name: i18n("Store"), keys: "", icon: "plasmadiscover", app: "org.kde.discover",
          text: i18n("Install apps and get updates. Apps come from Flathub, the app store shared by most Linux systems.") },
        { name: i18n("Windows apps"), keys: "", icon: "nozaos-windows-apps", app: "nozaos-windows-apps",
          text: i18n("Many Windows programs and games run on NozaOS: open an .exe or .msi file to start it, or manage them here. Not every one works. Games whose anti-cheat runs inside Windows itself do not, and neither do some recent versions of large office and design suites.") },
        { name: i18n("Games"), keys: "", icon: "applications-games", app: "nozaos-games",
          text: i18n("Steam runs a large part of its Windows catalogue on NozaOS. It is not installed to begin with; this offers to get it from the Store.") }
    ]

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Repeater {
            model: page.places

            delegate: Kirigami.AbstractCard {
                id: card

                required property var modelData

                Layout.fillWidth: true

                contentItem: RowLayout {
                    spacing: Kirigami.Units.largeSpacing

                    Kirigami.Icon {
                        Layout.preferredWidth: Kirigami.Units.iconSizes.large
                        Layout.preferredHeight: Kirigami.Units.iconSizes.large
                        source: card.modelData.icon
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Kirigami.Units.smallSpacing

                        RowLayout {
                            spacing: Kirigami.Units.largeSpacing

                            Kirigami.Heading {
                                level: 4
                                text: card.modelData.name
                            }

                            QQC2.Label {
                                visible: card.modelData.keys.length > 0
                                text: card.modelData.keys
                                opacity: 0.7
                                font: Kirigami.Theme.smallFont
                            }
                        }

                        QQC2.Label {
                            Layout.fillWidth: true
                            text: card.modelData.text
                            wrapMode: Text.Wrap
                        }
                    }

                    QQC2.Button {
                        visible: card.modelData.app.length > 0
                        text: i18n("Open")
                        onClicked: Welcome.Utils.launchApp(card.modelData.app)
                    }
                }
            }
        }
    }
}
