/*
    The result of a PC check-up: its title and what it found, each finding
    with a mark for "fine", "worth knowing" or "problem" and, where there is
    one, advice. A check-up is ordinary code on this PC and needs no AI.

    Under the card, "Explain this" asks the assistant to explain the result.
    For that the facts of the check-up are sent to the AI service, so the
    first time they are shown and the user is asked. Next to it, "Helped"
    and "Did not help" say whether the check-up itself was of use.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.nozaos.menus as Menus
import org.kde.plasma.components as PlasmaComponents

Column {
    id: card

    required property int key
    required property string title
    // The findings as JSON text: [{ level, text, advice }].
    required property string findings
    // What would be sent to the AI service, as JSON text.
    required property string facts
    required property string error
    // The check-up is still running.
    required property bool busy
    // The user is being asked whether the facts may be sent.
    required property bool asking
    // "" until the user said whether the check-up helped, then "helped" or
    // "not_helped", and the line of thanks that goes with it.
    required property string feedback
    required property string thanks

    // An AI service is set up, so there is something that can explain.
    property bool canExplain: false
    // The assistant is in the middle of another answer.
    property bool waiting: false

    readonly property real pad: Kirigami.Units.largeSpacing
    readonly property var found: {
        try {
            return JSON.parse(findings);
        } catch (problem) {
            return [];
        }
    }

    signal explain()
    signal consent(bool agreed)
    signal rated(bool helped)

    function mark(level) {
        return level === "problem" ? "data-warning" : level === "note" ? "data-information" : "data-success";
    }

    spacing: Kirigami.Units.smallSpacing

    Rectangle {
        width: parent.width
        height: content.implicitHeight + 2 * card.pad
        radius: Menus.Look.corner(Kirigami.Units.cornerRadius * 2)
        color: Kirigami.Theme.backgroundColor
        border.width: 1
        border.color: Qt.alpha(Kirigami.Theme.textColor, 0.2)

        ColumnLayout {
            id: content
            x: card.pad
            y: card.pad
            width: parent.width - 2 * card.pad
            spacing: Kirigami.Units.largeSpacing

            Kirigami.Heading {
                Layout.fillWidth: true
                level: 4
                text: card.title
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
            }

            RowLayout {
                visible: card.busy
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.BusyIndicator {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.small
                    Layout.preferredHeight: Kirigami.Units.iconSizes.small
                    running: card.busy
                }

                PlasmaComponents.Label {
                    text: i18n("Checking…")
                    textFormat: Text.PlainText
                    opacity: 0.65
                }
            }

            Repeater {
                model: card.error !== "" ? [{ "level": "problem", "text": card.error, "advice": "" }] : card.found

                RowLayout {
                    id: finding

                    required property var modelData

                    Layout.fillWidth: true
                    spacing: Kirigami.Units.largeSpacing

                    Kirigami.Icon {
                        Layout.alignment: Qt.AlignTop
                        Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                        Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                        source: card.mark(finding.modelData.level)
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0

                        Kirigami.SelectableLabel {
                            Layout.fillWidth: true
                            text: finding.modelData.text ?? ""
                            textFormat: TextEdit.PlainText
                            wrapMode: TextEdit.Wrap
                        }

                        Kirigami.SelectableLabel {
                            Layout.fillWidth: true
                            visible: text !== ""
                            text: finding.modelData.advice ?? ""
                            textFormat: TextEdit.PlainText
                            wrapMode: TextEdit.Wrap
                            font: Kirigami.Theme.smallFont
                            opacity: 0.7
                        }
                    }
                }
            }
        }
    }

    PlasmaComponents.Button {
        visible: card.canExplain && !card.busy && !card.asking && card.error === ""
        enabled: !card.waiting
        text: i18n("Explain this")
        icon.name: "help-hint"
        onClicked: card.explain()
    }

    FeedbackRow {
        width: parent.width
        visible: !card.busy && !card.asking && card.error === ""
        given: card.feedback
        thanks: card.thanks
        onChosen: helped => card.rated(helped)
    }

    // Shown before anything about this PC is sent for the first time.
    ColumnLayout {
        width: parent.width
        visible: card.asking
        spacing: Kirigami.Units.smallSpacing

        PlasmaComponents.Label {
            Layout.fillWidth: true
            text: i18n("To explain this, the assistant sends these facts about your PC to your AI service. Nothing has been sent yet.")
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
        }

        PlasmaComponents.ScrollView {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 9

            PlasmaComponents.TextArea {
                readOnly: true
                text: card.facts
                textFormat: TextEdit.PlainText
                wrapMode: TextEdit.NoWrap
                font: Kirigami.Theme.fixedWidthFont
            }
        }

        PlasmaComponents.Label {
            Layout.fillWidth: true
            text: i18n("If you agree, later check-ups are sent without asking again. You can switch this off in Settings > AI.")
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            font: Kirigami.Theme.smallFont
            opacity: 0.65
        }

        RowLayout {
            spacing: Kirigami.Units.smallSpacing

            PlasmaComponents.Button {
                text: i18n("Send to the assistant")
                icon.name: "document-send"
                enabled: !card.waiting
                onClicked: card.consent(true)
            }

            PlasmaComponents.Button {
                text: i18n("Don't send")
                icon.name: "dialog-cancel"
                onClicked: card.consent(false)
            }
        }
    }
}
