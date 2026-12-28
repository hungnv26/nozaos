/*
    What the assistant's panel shows, from top to bottom: the title with
    "New chat" and the settings button, the conversation, the PC check-ups,
    and the field to type in.

    While the conversation is empty its place explains what to do next: set
    the assistant up, try again when the service is not running, or just ask.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Qt.labs.qmlmodels
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras
import org.nozaos.menus as Menus

PlasmaExtras.Representation {
    id: panel

    // The widget this panel belongs to (main.qml); it holds the conversation.
    required property var assistant

    readonly property bool ready: assistant.service === "ready"
    readonly property bool unreachable: assistant.service === "unreachable"
    readonly property bool empty: assistant.messages.count === 0

    Layout.minimumWidth: Kirigami.Units.gridUnit * 18
    Layout.minimumHeight: Kirigami.Units.gridUnit * 20
    Layout.preferredWidth: Kirigami.Units.gridUnit * 26
    Layout.preferredHeight: Kirigami.Units.gridUnit * 34
    collapseMarginsHint: true

    function submit() {
        if (assistant.send(input.text))
            input.clear();
    }

    // Typing always lands in the field, also after a click on an answer or a
    // button took the cursor away from it. (Keys come here when nothing
    // with the cursor wanted them.)
    Keys.onPressed: event => {
        const shortcut = event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier);
        if (!input.enabled || input.activeFocus || shortcut || event.text.trim() === "" || event.text < " " || event.key === Qt.Key_Delete)
            return;
        event.accepted = true;
        input.forceActiveFocus();
        input.insert(input.cursorPosition, event.text);
    }

    // Words that came from outside the panel go into the field.
    function takeDraft() {
        if (assistant.draft === "")
            return;
        // What was said joins what was typed; anything else takes its place.
        const before = assistant.draftSpoken ? input.text.trim() : "";
        input.text = before === "" ? assistant.draft : before + " " + assistant.draft;
        assistant.draftSpoken = false;
        input.cursorPosition = input.length;
        if (assistant.draftSelected)
            input.selectAll();
        assistant.draftSelected = false;
        assistant.draft = "";
        input.forceActiveFocus();
    }

    Window.onVisibilityChanged: {
        if (Window.visibility !== Window.Hidden)
            assistant.refresh();
    }

    // The settings may have changed while the user was in another window.
    Window.onActiveChanged: {
        if (Window.active) {
            assistant.refresh();
            input.forceActiveFocus();
        }
    }

    Connections {
        target: panel.assistant

        function onAdded() {
            conversation.follow = true;
            conversation.toEnd();
        }

        function onDraftChanged() {
            panel.takeDraft();
        }

        function onReplaced() {
            input.clear();
        }
    }

    Kirigami.Action {
        id: retryAction
        text: i18n("Retry")
        icon.name: "view-refresh"
        onTriggered: panel.assistant.retry()
    }

    Kirigami.Action {
        id: settingsAction
        text: i18n("Open Settings > AI")
        icon.name: "configure"
        onTriggered: panel.assistant.openSettings()
    }

    header: PlasmaExtras.PlasmoidHeading {
        contentItem: RowLayout {
            spacing: Kirigami.Units.smallSpacing

            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.smallSpacing
                level: 3
                text: i18n("NozaOS Assistant")
                textFormat: Text.PlainText
                elide: Text.ElideRight
            }

            // Shown while nothing is asked before the assistant acts
            // (levels 3 and 4 of control).
            PlasmaComponents.Label {
                visible: panel.assistant.level >= 3 && text !== ""
                text: panel.assistant.levelName
                textFormat: Text.PlainText
                font: Kirigami.Theme.smallFont
                color: panel.assistant.level >= 4 ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.neutralTextColor

                PlasmaComponents.ToolTip.text: i18n("The assistant acts without asking first. You can change this in Settings > AI.")
                PlasmaComponents.ToolTip.visible: levelHover.hovered
                PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay

                HoverHandler {
                    id: levelHover
                }
            }

            PlasmaComponents.ToolButton {
                text: i18n("New chat")
                icon.name: "list-add"
                enabled: !panel.empty
                onClicked: {
                    panel.assistant.newChat();
                    input.forceActiveFocus();
                }
            }

            PlasmaComponents.ToolButton {
                text: i18n("Settings")
                icon.name: "configure"
                display: PlasmaComponents.AbstractButton.IconOnly
                onClicked: panel.assistant.openSettings()

                PlasmaComponents.ToolTip.text: text
                PlasmaComponents.ToolTip.visible: hovered
                PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: 0

        // The service went away in the middle of a conversation.
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            visible: panel.unreachable && !panel.empty
            type: Kirigami.MessageType.Error
            text: i18n("The AI service is not running on this PC.")
            actions: [retryAction]
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            PlasmaComponents.ScrollView {
                id: scroll
                anchors.fill: parent
                PlasmaComponents.ScrollBar.horizontal.policy: PlasmaComponents.ScrollBar.AlwaysOff

                Flickable {
                    id: conversation

                    // True while the view should stay at the newest line: it
                    // is, until the user scrolls up to read something older.
                    property bool follow: true
                    property bool placing: false

                    function toEnd() {
                        placing = true;
                        contentY = Math.max(0, contentHeight - height);
                        placing = false;
                    }

                    clip: true
                    contentWidth: width
                    contentHeight: lines.height
                    boundsBehavior: Flickable.StopAtBounds

                    onContentYChanged: {
                        if (!placing)
                            follow = contentY >= contentHeight - height - Kirigami.Units.gridUnit;
                    }
                    onContentHeightChanged: {
                        if (follow)
                            toEnd();
                    }
                    onHeightChanged: {
                        if (follow)
                            toEnd();
                    }

                    Column {
                        id: lines

                        readonly property real lineWidth: width - 2 * padding

                        width: conversation.width
                        padding: Kirigami.Units.largeSpacing
                        spacing: Kirigami.Units.largeSpacing

                        Repeater {
                            model: panel.assistant.messages

                            delegate: DelegateChooser {
                                role: "kind"

                                DelegateChoice {
                                    roleValue: "confirm"

                                    ConfirmCard {
                                        width: lines.lineWidth
                                        onAnswered: allow => panel.assistant.answer(key, allow)
                                    }
                                }

                                DelegateChoice {
                                    roleValue: "checkup"

                                    CheckupCard {
                                        width: lines.lineWidth
                                        canExplain: panel.assistant.configured && panel.ready
                                        waiting: panel.assistant.answering
                                        onExplain: panel.assistant.explain(key)
                                        onConsent: agreed => panel.assistant.consent(key, agreed)
                                        onRated: helped => panel.assistant.rate(key, helped)
                                    }
                                }

                                // "user" and "assistant".
                                DelegateChoice {
                                    MessageBubble {
                                        width: lines.lineWidth
                                        waitingText: panel.assistant.confirmKey >= 0 ? i18n("Waiting for your answer…") : i18n("Thinking…")
                                        onRated: helped => panel.assistant.rate(key, helped)
                                        correctable: panel.assistant.canCorrect && key === panel.assistant.spokenKey
                                        onCorrected: panel.assistant.correct()
                                    }
                                }
                            }
                        }
                    }
                }
            }

            PlasmaComponents.BusyIndicator {
                anchors.centerIn: parent
                visible: panel.empty && panel.assistant.service === "starting"
                running: visible
            }

            ColumnLayout {
                id: welcome

                // In a panel that was made small, the suggestions leave first
                // and then the picture; they would lie over what is around them.
                readonly property bool roomy: parent.height >= Kirigami.Units.gridUnit * 18
                readonly property bool cramped: parent.height < Kirigami.Units.gridUnit * 13

                anchors.centerIn: parent
                width: parent.width - Kirigami.Units.gridUnit * 4
                visible: panel.empty && panel.assistant.service !== "starting"
                spacing: Kirigami.Units.largeSpacing

            PlasmaExtras.PlaceholderMessage {
                Layout.fillWidth: true
                iconName: welcome.cramped ? ""
                    : panel.unreachable ? "data-warning" : "dialog-messages"
                text: panel.unreachable ? i18n("The AI service is not running on this PC.")
                    : panel.assistant.configured ? i18n("How can I help?")
                    : i18n("The assistant is not set up yet.")
                explanation: panel.unreachable ? ""
                    : panel.assistant.configured ? i18n("Ask a question about this PC, or pick a check-up below.")
                    : i18n("It needs an AI service to answer; the PC check-ups below work without one.")
                helpfulAction: panel.unreachable ? retryAction : panel.assistant.configured ? null : settingsAction
            }

                // Three things to try, for someone who has not asked yet.
                Repeater {
                    model: welcome.roomy && panel.ready && panel.assistant.configured
                        ? [i18n("Turn on dark mode"), i18n("Why is my PC slow?"), i18n("Open Files")] : []

                    PlasmaComponents.Button {
                        required property string modelData

                        Layout.alignment: Qt.AlignHCenter
                        text: modelData
                        icon.name: "go-next"
                        enabled: !panel.assistant.answering
                        onClicked: panel.assistant.send(modelData)
                    }
                }
            }
        }

        // The PC check-ups. They need no AI service.
        ColumnLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            Layout.topMargin: Kirigami.Units.smallSpacing
            visible: panel.assistant.checkups.length > 0
            spacing: Kirigami.Units.smallSpacing

            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: i18n("PC check-ups")
                textFormat: Text.PlainText
                font: Kirigami.Theme.smallFont
                opacity: 0.65
            }

            Flow {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Repeater {
                    model: panel.assistant.checkups

                    Kirigami.Chip {
                        id: chip

                        required property var modelData

                        text: modelData.title ?? ""
                        closable: false
                        Component.onCompleted: {
                            if (Menus.Look.square) {
                                (background as Rectangle).radius = 0;
                            }
                        }
                        checkable: false
                        enabled: panel.ready && panel.assistant.checking === 0
                        onClicked: panel.assistant.runCheckup(modelData.name, text)

                        PlasmaComponents.ToolTip.text: modelData.about ?? ""
                        PlasmaComponents.ToolTip.visible: hovered && (modelData.about ?? "") !== ""
                        PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                    }
                }
            }
        }
    }

    footer: PlasmaExtras.PlasmoidHeading {
        position: PlasmaComponents.ToolBar.Footer

        contentItem: ColumnLayout {
            spacing: Kirigami.Units.smallSpacing

            // What the person was looking at when they asked for the
            // assistant; it goes along with the next question.
            RowLayout {
                Layout.fillWidth: true
                visible: panel.assistant.about !== ""
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Label {
                    Layout.fillWidth: true
                    text: i18n("About: %1", panel.assistant.about)
                    textFormat: Text.PlainText
                    font: Kirigami.Theme.smallFont
                    elide: Text.ElideMiddle
                    opacity: 0.75
                }

                PlasmaComponents.ToolButton {
                    icon.name: "dialog-close"
                    text: i18n("Leave this out")
                    display: PlasmaComponents.AbstractButton.IconOnly
                    onClicked: panel.assistant.about = ""

                    PlasmaComponents.ToolTip.text: text
                    PlasmaComponents.ToolTip.visible: hovered
                    PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
            }

            // What was heard wrong is in the field.
            RowLayout {
                Layout.fillWidth: true
                visible: panel.assistant.correcting && panel.assistant.talking === ""
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Label {
                    Layout.fillWidth: true
                    text: i18n("Correct the words and press Enter, or hold the button and say it again.")
                    textFormat: Text.PlainText
                    font: Kirigami.Theme.smallFont
                    wrapMode: Text.Wrap
                    Accessible.role: Accessible.AlertMessage
                    Accessible.name: text
                }

                PlasmaComponents.ToolButton {
                    icon.name: "dialog-close"
                    text: i18n("Never mind")
                    display: PlasmaComponents.AbstractButton.IconOnly
                    onClicked: {
                        panel.assistant.keepIt();
                        input.clear();
                    }

                    PlasmaComponents.ToolTip.text: text
                    PlasmaComponents.ToolTip.visible: hovered
                    PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
            }

            // Talking: what is going on, or why nothing came of it.
            RowLayout {
                Layout.fillWidth: true
                visible: panel.assistant.talking !== "" || panel.assistant.talkNote !== "" || panel.assistant.speaking
                spacing: Kirigami.Units.smallSpacing

                Rectangle {
                    id: listeningDot
                    visible: panel.assistant.talking === "listening" && panel.assistant.talkStarted
                    implicitWidth: Kirigami.Units.iconSizes.small / 2
                    implicitHeight: implicitWidth
                    radius: width / 2
                    color: Kirigami.Theme.negativeTextColor

                    SequentialAnimation on opacity {
                        running: listeningDot.visible && Kirigami.Units.longDuration > 0
                        loops: Animation.Infinite
                        alwaysRunToEnd: true
                        NumberAnimation { to: 0.3; duration: 600 }
                        NumberAnimation { to: 1; duration: 600 }
                    }
                }

                PlasmaComponents.BusyIndicator {
                    visible: panel.assistant.talking === "hearing"
                    running: visible
                    implicitWidth: Kirigami.Units.iconSizes.small
                    implicitHeight: implicitWidth
                }

                PlasmaComponents.Label {
                    Layout.fillWidth: true
                    text: panel.assistant.talking === "listening" ? (!panel.assistant.talkStarted ? i18n("Wait a moment, the microphone is being switched on…")
                            : panel.assistant.talkMicrophone !== "" ? i18n("Listening with %1… Let go when you have finished.", panel.assistant.talkMicrophone)
                            : i18n("Listening… Let go when you have finished."))
                        : panel.assistant.talking === "hearing" ? i18n("Writing down what you said…")
                        : panel.assistant.speaking ? i18n("Reading the answer aloud")
                        : panel.assistant.talkNote
                    textFormat: Text.PlainText
                    font: Kirigami.Theme.smallFont
                    wrapMode: Text.Wrap
                    Accessible.role: Accessible.AlertMessage
                    Accessible.name: text
                }

                PlasmaComponents.ToolButton {
                    icon.name: panel.assistant.speaking ? "media-playback-stop" : "dialog-close"
                    text: panel.assistant.speaking ? i18n("Stop reading") : panel.assistant.talking !== "" ? i18n("Never mind") : i18n("Close")
                    display: PlasmaComponents.AbstractButton.IconOnly
                    onClicked: {
                        if (panel.assistant.speaking)
                            panel.assistant.hush();
                        else
                            panel.assistant.talkCancel();
                    }

                    PlasmaComponents.ToolTip.text: text
                    PlasmaComponents.ToolTip.visible: hovered
                    PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
            }

          RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            PlasmaComponents.ScrollView {
                Layout.fillWidth: true
                Layout.maximumHeight: Kirigami.Units.gridUnit * 7

                PlasmaComponents.TextArea {
                    id: input

                    enabled: panel.ready && panel.assistant.configured
                    wrapMode: TextEdit.Wrap
                    // It could not take the cursor before the service had
                    // answered.
                    onEnabledChanged: {
                        if (enabled)
                            forceActiveFocus();
                    }
                    placeholderText: panel.assistant.configured || !panel.ready ? i18n("Ask about this PC")
                        : i18n("Set up the assistant in Settings > AI to ask questions")

                    // Enter sends; Shift+Enter starts a new line.
                    Keys.onPressed: event => {
                        const enter = event.key === Qt.Key_Return || event.key === Qt.Key_Enter;
                        if (enter && !(event.modifiers & Qt.ShiftModifier)) {
                            event.accepted = true;
                            panel.submit();
                        }
                    }
                }
            }

            // Hold to talk. Only on PCs that can do it; before it is set up it
            // leads to where that is done.
            PlasmaComponents.Button {
                id: talkButton

                Layout.alignment: Qt.AlignBottom
                visible: panel.ready && panel.assistant.configured && panel.assistant.speech.offered === true
                enabled: panel.assistant.talking !== "hearing"
                down: pressed || panel.assistant.talking === "listening"
                icon.name: "audio-input-microphone"
                text: i18n("Hold to talk")
                display: PlasmaComponents.AbstractButton.IconOnly
                onPressed: panel.assistant.talkPress()
                onReleased: panel.assistant.talkRelease()
                onCanceled: panel.assistant.talkRelease()

                PlasmaComponents.ToolTip.text: !panel.assistant.canTalk ? i18n("Talk to the assistant: set this up in Settings > AI")
                    : (panel.assistant.speech.key ?? "") !== "" ? i18n("Hold to talk, or hold %1", panel.assistant.speech.key) : text
                PlasmaComponents.ToolTip.visible: hovered && !pressed
                PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
            }

            PlasmaComponents.Button {
                Layout.alignment: Qt.AlignBottom
                text: panel.assistant.answering ? i18n("Stop") : i18n("Send")
                icon.name: panel.assistant.answering ? "media-playback-stop" : "document-send"
                // "Stop" has nothing to stop until the question has an id.
                enabled: panel.assistant.answering ? panel.assistant.request !== ""
                    : input.enabled && input.text.trim() !== ""
                onClicked: {
                    if (panel.assistant.answering)
                        panel.assistant.stop();
                    else
                        panel.submit();
                    input.forceActiveFocus();
                }
            }
          }
        }
    }

    Component.onCompleted: {
        input.forceActiveFocus();
        takeDraft();
    }
}
