/*
    A page NozaOS adds to the Tips app (KDE's Welcome Center): where the things
    a Windows user looks for are, each with its keyboard shortcut and a button
    that opens it.

    The text is looked up in NozaOS's own translation file, nozaos-tips
    (translations/<language>/own/nozaos-tips.po), which is why every text is
    wrapped in i18nd with that name: the plain form would search the Tips
    app's own translations.
*/
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.welcome as Welcome

Welcome.ScrollablePage {
    id: page

    heading: i18nd("nozaos-tips", "Where things are")
    description: i18nd("nozaos-tips", "The parts of NozaOS you will use most, and the keys that open them.")

    // app: the name of the app's desktop file, without ".desktop".
    readonly property list<var> places: [
        { name: i18nd("nozaos-tips", "Start menu"), keys: i18nd("nozaos-tips", "Windows key"), icon: "nozaos-start-here", app: "",
          text: i18nd("nozaos-tips", "Your pinned apps, recent files and search. The power button is at its bottom right.") },
        { name: i18nd("nozaos-tips", "Files"), keys: "Win + E", icon: "system-file-manager", app: "org.kde.dolphin",
          text: i18nd("nozaos-tips", "Your folders and drives. USB sticks and other disks appear in the list on the left.") },
        { name: i18nd("nozaos-tips", "Settings"), keys: "Win + I", icon: "preferences-system", app: "systemsettings",
          text: i18nd("nozaos-tips", "Display, sound, network, the look of the desktop and everything else.") },
        { name: i18nd("nozaos-tips", "Task Manager"), keys: "Ctrl + Shift + Esc", icon: "utilities-system-monitor", app: "org.kde.plasma-systemmonitor",
          text: i18nd("nozaos-tips", "What is running, how busy the computer is, and a way to stop an app that hangs.") },
        { name: i18nd("nozaos-tips", "Store"), keys: "", icon: "plasmadiscover", app: "org.kde.discover",
          text: i18nd("nozaos-tips", "Install apps and get updates. Apps come from Flathub, the app store shared by most Linux systems.") },
        { name: i18nd("nozaos-tips", "Windows apps"), keys: "", icon: "nozaos-windows-apps", app: "nozaos-windows-apps",
          text: i18nd("nozaos-tips", "Many Windows programs and games run on NozaOS: open an .exe or .msi file to start it, or manage them here. Not every one works. Games whose anti-cheat runs inside Windows itself do not, and neither do some recent versions of large office and design suites.") },
        { name: i18nd("nozaos-tips", "Quick panel"), keys: "Win + A", icon: "configure", app: "",
          text: i18nd("nozaos-tips", "Network, sound, Bluetooth and battery, in the corner of the taskbar. Win + N shows your notifications.") },
        { name: i18nd("nozaos-tips", "Backups"), keys: "", icon: "kup", app: "kcm_kup",
          text: i18nd("nozaos-tips", "Copies your own files to another drive on a schedule. NozaOS can undo a system update by itself, but your documents and pictures are only safe if they exist in a second place. Nothing is backed up until you set it up here.") },
        { name: i18nd("nozaos-tips", "Phone"), keys: "", icon: "kdeconnect", app: "org.kde.kdeconnect.app",
          text: i18nd("nozaos-tips", "Links your phone to this PC over your home network: send files and photos both ways, see the phone's notifications here, share the clipboard. The phone needs the KDE Connect app from its app store.") },
        { name: i18nd("nozaos-tips", "Games"), keys: "", icon: "applications-games", app: "nozaos-games",
          text: i18nd("nozaos-tips", "Steam runs a large part of its Windows catalogue on NozaOS. It is not installed to begin with; this offers to get it from the Store.") }
    ]

    // The page scrolls whatever is set as its view. The column inside is as
    // wide as the window, so that long text wraps and the buttons stay in
    // sight.
    view: Flickable {
        id: flick

        contentWidth: width
        contentHeight: column.implicitHeight + 2 * Kirigami.Units.largeSpacing
        clip: true

        ColumnLayout {
            id: column

            x: Kirigami.Units.largeSpacing
            y: Kirigami.Units.largeSpacing
            width: flick.width - 2 * Kirigami.Units.largeSpacing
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
                            text: i18nd("nozaos-tips", "Open")
                            onClicked: Welcome.Utils.launchApp(card.modelData.app)
                        }
                    }
                }
            }
        }
    }
}
