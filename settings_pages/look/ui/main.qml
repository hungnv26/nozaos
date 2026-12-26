/*
    Settings > Personalization > Look.

    Which of the two looks the desktop has, light or dark, and for the Minimal
    look its accent colour. The work is done by the nozaos-look program; this
    page shows what it says. It acts at once, there is nothing to apply.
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

    // What the program answered. Empty until it has.
    property string look: ""
    property string mode: ""
    property string accent: ""
    property string seeThrough: ""
    // What is being changed to, shown as chosen while the program works.
    property string wanted: ""
    property string problem: ""
    readonly property bool ready: look !== "" && wanted === ""

    readonly property list<var> looks: [
        { name: "nozaos", label: i18n("Standard"), about: i18n("A taskbar at the bottom with the start menu, and round corners.") },
        { name: "minimal", label: i18n("Minimal"), about: i18n("A bar at the top, a dock below, and square corners.") }
    ]
    readonly property list<var> modes: [
        { name: "light", label: i18n("Light") },
        { name: "dark", label: i18n("Dark") }
    ]
    // The colours are those of /usr/share/nozaos/accents.json.
    readonly property list<var> accents: [
        { name: "blue", label: i18n("Blue"), light: "#2b5c97", dark: "#93bdee" },
        { name: "graphite", label: i18n("Graphite"), light: "#444c57", dark: "#cdd3db" },
        { name: "pine", label: i18n("Pine"), light: "#2c6a56", dark: "#86c9b1" },
        { name: "copper", label: i18n("Copper"), light: "#96522a", dark: "#e6ac84" }
    ]

    function change(word: string) {
        if (!ready || word === look || word === mode || word === accent) {
            return;
        }
        problem = "";
        wanted = word;
        commands.connectSource("nozaos-look set " + word);
    }

    function picture(look: string, mode: string): url {
        return "file:///usr/share/plasma/look-and-feel/org.nozaos." + (look === "minimal" ? "minimal." : "") + mode + ".desktop/contents/previews/preview.png";
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: ["nozaos-look get", "nozaos-look see-through get"]
        onNewData: (source, data) => {
            disconnectSource(source);
            const failed = data["exit code"] !== 0;
            if (source.startsWith("nozaos-look see-through")) {
                if (!failed) {
                    page.seeThrough = data.stdout.trim();
                }
                // The click has already moved the switch; it goes by the answer.
                seeThroughSwitch.checked = page.seeThrough === "on";
            } else if (source.startsWith("nozaos-look ")) {
                const words = data.stdout.trim().split(" ");
                page.wanted = "";
                if (failed || words.length !== 3) {
                    page.problem = source === "nozaos-look get" ? i18n("The desktop did not answer. Try again in a moment.")
                                                                : i18n("The look was not changed. Everything is as it was.");
                    return;
                }
                [page.look, page.mode, page.accent] = words;
                // The first change to Minimal can switch this off on a slow PC.
                connectSource("nozaos-look see-through get");
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: page.problem !== ""
            type: Kirigami.MessageType.Error
            text: page.problem
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.largeSpacing
            uniformCellSizes: true

            Repeater {
                model: page.looks

                QQC2.ItemDelegate {
                    id: card

                    required property var modelData
                    readonly property bool chosen: (["nozaos", "minimal"].includes(page.wanted) ? page.wanted : page.look) === modelData.name

                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    Layout.maximumWidth: Kirigami.Units.gridUnit * 22
                    padding: Kirigami.Units.largeSpacing
                    highlighted: chosen
                    enabled: page.ready || chosen
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.label
                    Accessible.description: modelData.about
                    Accessible.checked: chosen
                    onClicked: page.change(modelData.name)

                    contentItem: ColumnLayout {
                        spacing: Kirigami.Units.smallSpacing

                        Image {
                            Layout.fillWidth: true
                            Layout.preferredHeight: width * 9 / 16
                            source: page.picture(card.modelData.name, page.mode === "dark" ? "dark" : "light")
                            sourceSize.width: 800
                            fillMode: Image.PreserveAspectFit
                            asynchronous: true
                        }

                        RowLayout {
                            spacing: Kirigami.Units.smallSpacing

                            Kirigami.Heading {
                                Layout.fillWidth: true
                                level: 4
                                text: card.modelData.label
                                color: card.highlighted ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
                            }

                            QQC2.BusyIndicator {
                                Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                                Layout.preferredHeight: width
                                visible: page.wanted === card.modelData.name
                                running: visible
                            }
                        }

                        QQC2.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            text: card.modelData.about
                            color: card.highlighted ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
                        }
                    }
                }
            }
        }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.8
            text: i18n("Changing the look takes a few seconds; open windows stay open. Each look keeps its own pinned apps, and a wallpaper you chose yourself stays.")
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true

            RowLayout {
                Kirigami.FormData.label: i18n("Mode:")
                spacing: Kirigami.Units.largeSpacing

                Repeater {
                    model: page.modes

                    QQC2.RadioButton {
                        required property var modelData
                        readonly property bool chosen: (["light", "dark"].includes(page.wanted) ? page.wanted : page.mode) === modelData.name

                        text: modelData.label
                        checked: chosen
                        enabled: page.ready || chosen
                        // A click must not break the tie to the answer.
                        onClicked: {
                            checked = Qt.binding(() => chosen);
                            page.change(modelData.name);
                        }
                    }
                }
            }

            RowLayout {
                Kirigami.FormData.label: i18n("Accent color:")
                visible: page.look === "minimal"
                spacing: Kirigami.Units.smallSpacing

                Repeater {
                    model: page.accents

                    QQC2.AbstractButton {
                        id: swatch

                        required property var modelData
                        readonly property bool chosen: (page.accents.some(one => one.name === page.wanted) ? page.wanted : page.accent) === modelData.name

                        implicitWidth: Kirigami.Units.gridUnit * 2
                        implicitHeight: implicitWidth
                        enabled: page.ready || chosen
                        hoverEnabled: true
                        text: modelData.label
                        Accessible.role: Accessible.RadioButton
                        Accessible.checked: chosen
                        onClicked: page.change(modelData.name)

                        QQC2.ToolTip.text: text
                        QQC2.ToolTip.visible: hovered || visualFocus
                        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay

                        contentItem: Item {}
                        background: Rectangle {
                            color: "transparent"
                            border.width: swatch.chosen || swatch.visualFocus ? 2 : 0
                            border.color: Kirigami.Theme.textColor

                            Rectangle {
                                anchors.fill: parent
                                anchors.margins: 4
                                color: page.mode === "dark" ? swatch.modelData.dark : swatch.modelData.light
                                opacity: swatch.hovered || swatch.chosen ? 1 : 0.85
                            }
                        }
                    }
                }
            }

            QQC2.Switch {
                id: seeThroughSwitch
                Kirigami.FormData.label: i18n("See-through bars:")
                enabled: page.seeThrough !== ""
                text: i18n("Let the desktop show through bars and menus")
                onToggled: commands.connectSource("nozaos-look see-through " + (checked ? "on" : "off"))
            }

            QQC2.Label {
                Layout.fillWidth: true
                Layout.maximumWidth: Kirigami.Units.gridUnit * 24
                wrapMode: Text.WordWrap
                opacity: 0.8
                text: i18n("Switch it off if windows move slowly on this PC.")
            }
        }
    }
}
