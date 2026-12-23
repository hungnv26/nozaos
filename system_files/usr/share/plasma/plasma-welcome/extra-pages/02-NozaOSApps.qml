/*
    A page NozaOS adds to the Tips app: well-known apps that are not part of
    NozaOS, each with a button that opens it in the Store. Nothing is
    installed from here: the Store shows the app, and the person decides.

    The apps keep their makers' names and get a general icon, not their logo.
    Each "id" is the app's name on Flathub; they were looked up on 2026-12-23.

    The text is looked up in nozaos-tips, as on the first page.
*/
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.welcome as Welcome

Welcome.ScrollablePage {
    id: page

    heading: i18nd("nozaos-tips", "Choose your apps")
    description: i18nd("nozaos-tips", "Apps many people install first. None of them is part of NozaOS: each comes from the Store, from its own maker, and some are not free software. \"Show in Store\" opens the app's page there; nothing is installed until you choose to.")

    // id: the app's name in the Store. link: a web page, for what has no app.
    readonly property list<var> groups: [
        { title: i18nd("nozaos-tips", "Web browsers"), icon: "internet-web-browser", apps: [
            { name: "Google Chrome", id: "com.google.Chrome", link: "",
              text: i18nd("nozaos-tips", "Google's browser, with your Google account, bookmarks and extensions.") },
            { name: "Brave", id: "com.brave.Browser", link: "",
              text: i18nd("nozaos-tips", "A browser built on the same base as Chrome that blocks ads and trackers.") }
        ] },
        { title: i18nd("nozaos-tips", "Chat and calls"), icon: "dialog-messages", apps: [
            { name: "Zalo", id: "", link: "https://chat.zalo.me",
              text: i18nd("nozaos-tips", "Zalo has no app for Linux. It works in the web browser, where you sign in with your phone.") },
            { name: "Telegram", id: "org.telegram.desktop", link: "",
              text: i18nd("nozaos-tips", "Messages, groups and calls, in step with your phone.") },
            { name: "Viber", id: "com.viber.Viber", link: "",
              text: i18nd("nozaos-tips", "Messages and calls, linked to the Viber app on your phone.") },
            { name: "Zoom", id: "us.zoom.Zoom", link: "",
              text: i18nd("nozaos-tips", "Video meetings.") },
            { name: "Discord", id: "com.discordapp.Discord", link: "",
              text: i18nd("nozaos-tips", "Voice and text chat for groups and games.") }
        ] },
        { title: i18nd("nozaos-tips", "Music and video"), icon: "applications-multimedia", apps: [
            { name: "Spotify", id: "com.spotify.Client", link: "",
              text: i18nd("nozaos-tips", "Music and podcasts from your Spotify account.") },
            { name: "OBS Studio", id: "com.obsproject.Studio", link: "",
              text: i18nd("nozaos-tips", "Records the screen and streams it live.") },
            { name: "Kdenlive", id: "org.kde.kdenlive", link: "",
              text: i18nd("nozaos-tips", "Cuts and joins video clips, with titles, sound and effects.") }
        ] },
        { title: i18nd("nozaos-tips", "Pictures and office"), icon: "applications-graphics", apps: [
            { name: "GIMP", id: "org.gimp.GIMP", link: "",
              text: i18nd("nozaos-tips", "Edits photos and pictures in depth: layers, retouching, cut-outs.") },
            { name: "ONLYOFFICE", id: "org.onlyoffice.desktopeditors", link: "",
              text: i18nd("nozaos-tips", "An office suite laid out like the one most Windows users know. NozaOS already has LibreOffice; some people prefer this one.") }
        ] },
        { title: i18nd("nozaos-tips", "Games"), icon: "applications-games", apps: [
            { name: "Steam", id: "com.valvesoftware.Steam", link: "",
              text: i18nd("nozaos-tips", "The game store. It runs a large part of its Windows catalogue on NozaOS.") }
        ] }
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
                model: page.groups

                delegate: ColumnLayout {
                    id: group

                    required property var modelData

                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    RowLayout {
                        Layout.topMargin: Kirigami.Units.largeSpacing
                        spacing: Kirigami.Units.smallSpacing

                        Kirigami.Icon {
                            Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                            Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                            source: group.modelData.icon
                        }

                        Kirigami.Heading {
                            level: 3
                            text: group.modelData.title
                        }
                    }

                    Repeater {
                        model: group.modelData.apps

                        delegate: Kirigami.AbstractCard {
                            id: card

                            required property var modelData

                            Layout.fillWidth: true

                            contentItem: RowLayout {
                                spacing: Kirigami.Units.largeSpacing

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: Kirigami.Units.smallSpacing

                                    Kirigami.Heading {
                                        level: 4
                                        text: card.modelData.name
                                    }

                                    QQC2.Label {
                                        Layout.fillWidth: true
                                        text: card.modelData.text
                                        wrapMode: Text.Wrap
                                    }
                                }

                                QQC2.Button {
                                    text: card.modelData.id.length > 0 ? i18nd("nozaos-tips", "Show in Store") : i18nd("nozaos-tips", "Open in browser")
                                    onClicked: Qt.openUrlExternally(card.modelData.id.length > 0 ? "appstream://" + card.modelData.id : card.modelData.link)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
