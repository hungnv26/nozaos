/*
    One message in the conversation: what the user wrote, on the right, or
    what the assistant answered, on the left. Under an answer, in small grey
    lines, what the assistant said and did on the way to it. When the answer
    is finished they fold away behind "Steps taken", and "Helped" and "Did not
    help" come under it.

    An answer is shown as Markdown; everything else is plain text.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.nozaos.menus as Menus
import org.kde.plasma.components as PlasmaComponents

Item {
    id: bubble

    required property int key
    required property string kind
    required property string text
    // What was said and done on the way, in order, as JSON:
    // [{"kind": "said" or "did", "text"}].
    required property string steps
    required property string error
    required property bool busy
    // The id the answer has at the AI core; empty for what the user wrote
    // and for an answer that was stopped.
    required property string answerId
    // "" until the user said whether the answer helped, then "helped" or
    // "not_helped", and the line of thanks that goes with it.
    required property string feedback
    required property string thanks
    // It was spoken, heard wrong, and said or typed again since.
    required property bool misheard
    // It was spoken and can still be corrected.
    property bool correctable: false
    // What to show while the answer has no text yet.
    property string waitingText

    readonly property bool mine: kind === "user"
    // A whole answer that arrived can be said to have helped or not.
    readonly property bool finished: !mine && !misheard && !busy && error === "" && text !== "" && answerId !== ""
    readonly property var stepList: JSON.parse(steps)
    // One thing that was done is as short as the line that would hide it.
    readonly property bool folds: !busy && (stepList.length > 1 || (stepList.length === 1 && stepList[0].kind === "said"))
    property bool unfolded: false
    readonly property real pad: Kirigami.Units.largeSpacing
    readonly property real widest: Math.round(width * 0.9)

    signal rated(bool helped)
    signal corrected()

    implicitHeight: parts.implicitHeight
    height: implicitHeight

    // An answer can repeat text from a web page or a file, and Markdown can
    // ask for a picture from the internet: fetching it would tell a stranger
    // whatever was put in its address. So no picture is ever fetched: every
    // "![" is taken apart, in a way that also holds where this function and
    // the Markdown reader disagree about what is code. HTML is shown as the
    // text it is. Code keeps its "<" as written.
    function tame(markdown) {
        const apart = "!\u200B[";
        // The marks that opened the block of code we are in, if any.
        let fence = "";
        return markdown.split("\n").map(line => {
            const marks = /^\s*(`{3,}|~{3,})(.*)$/.exec(line);
            if (fence !== "") {
                if (marks !== null && marks[1][0] === fence[0] && marks[1].length >= fence.length && marks[2].trim() === "")
                    fence = "";
                return line.replace(/!\[/g, apart);
            }
            if (marks !== null && !(marks[1][0] === "`" && marks[2].includes("`"))) {
                fence = marks[1];
                return line.replace(/!\[/g, apart);
            }
            // Outside a block, `code` sits between other text.
            return line.split(/(`[^`]*`)/).map((part, index) => {
                return index % 2 === 1 ? part.replace(/!\[/g, apart)
                    : part.replace(/</g, "&lt;").replace(/!\[/g, "!\\[");
            }).join("");
        }).join("\n");
    }

    Column {
        id: parts
        width: parent.width
        spacing: Kirigami.Units.smallSpacing

        Rectangle {
            id: box

            x: bubble.mine ? parent.width - width : 0
            width: Math.min(bubble.widest, Math.ceil(inner.implicitWidth) + 2 * bubble.pad)
            height: inner.implicitHeight + 2 * bubble.pad
            radius: Menus.Look.corner(Kirigami.Units.cornerRadius * 2)
            opacity: bubble.misheard ? 0.55 : 1
            color: bubble.error !== "" ? Kirigami.Theme.negativeBackgroundColor
                : bubble.mine ? Qt.alpha(Kirigami.Theme.highlightColor, 0.22)
                : Qt.alpha(Kirigami.Theme.textColor, 0.06)
            border.width: bubble.error !== "" ? 1 : 0
            border.color: Qt.alpha(Kirigami.Theme.negativeTextColor, 0.5)

            ColumnLayout {
                id: inner
                x: bubble.pad
                y: bubble.pad
                width: box.width - 2 * bubble.pad
                spacing: Kirigami.Units.smallSpacing

                Kirigami.SelectableLabel {
                    Layout.fillWidth: true
                    visible: bubble.text !== ""
                    text: bubble.mine ? bubble.text : bubble.tame(bubble.text)
                    textFormat: bubble.mine ? TextEdit.PlainText : TextEdit.MarkdownText
                    wrapMode: TextEdit.Wrap
                    font.strikeout: bubble.misheard && bubble.mine
                    onLinkActivated: link => {
                        if (/^https?:\/\//i.test(link))
                            Qt.openUrlExternally(link);
                    }
                }

                RowLayout {
                    visible: bubble.busy && bubble.text === ""
                    spacing: Kirigami.Units.smallSpacing

                    PlasmaComponents.BusyIndicator {
                        Layout.preferredWidth: Kirigami.Units.iconSizes.small
                        Layout.preferredHeight: Kirigami.Units.iconSizes.small
                        running: parent.visible
                    }

                    PlasmaComponents.Label {
                        text: bubble.waitingText
                        textFormat: Text.PlainText
                        opacity: 0.65
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    visible: bubble.error !== ""
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Icon {
                        Layout.alignment: Qt.AlignTop
                        Layout.preferredWidth: Kirigami.Units.iconSizes.small
                        Layout.preferredHeight: Kirigami.Units.iconSizes.small
                        source: "data-error"
                    }

                    PlasmaComponents.Label {
                        Layout.fillWidth: true
                        text: bubble.error
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                    }
                }
            }
        }

        PlasmaComponents.ToolButton {
            visible: bubble.correctable
            x: parent.width - width
            text: i18n("Not what I said")
            icon.name: "document-edit"
            font: Kirigami.Theme.smallFont
            opacity: 0.8
            onClicked: bubble.corrected()

            PlasmaComponents.ToolTip.text: i18n("Correct the words. What they changed is put back where that can be done.")
            PlasmaComponents.ToolTip.visible: hovered
            PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
        }

        PlasmaComponents.ToolButton {
            visible: bubble.folds
            text: i18n("Steps taken (%1)", bubble.stepList.length)
            icon.name: bubble.unfolded ? "arrow-down" : LayoutMirroring.enabled ? "arrow-left" : "arrow-right"
            font: Kirigami.Theme.smallFont
            opacity: 0.8
            Accessible.role: Accessible.Button
            Accessible.checkable: true
            Accessible.checked: bubble.unfolded
            onClicked: bubble.unfolded = !bubble.unfolded
        }

        Repeater {
            model: bubble.folds && !bubble.unfolded ? [] : bubble.stepList

            PlasmaComponents.Label {
                required property var modelData

                x: Kirigami.Units.smallSpacing + (modelData.kind === "did" ? Kirigami.Units.largeSpacing : 0)
                width: bubble.widest - x
                text: modelData.text
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.family: Kirigami.Theme.smallFont.family
                font.pointSize: Kirigami.Theme.smallFont.pointSize
                font.italic: modelData.kind === "said"
                opacity: 0.65
            }
        }

        FeedbackRow {
            width: bubble.widest
            visible: bubble.finished
            given: bubble.feedback
            thanks: bubble.thanks
            onChosen: helped => bubble.rated(helped)
        }
    }
}
