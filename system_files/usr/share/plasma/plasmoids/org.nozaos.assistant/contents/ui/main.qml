/*
    The NozaOS Assistant.

    A box on the taskbar to type a question into ("Ask NozaOS…"), and a panel
    with a conversation, the PC check-ups and a field to type in. This file
    holds what the panel shows and talks to the AI core; AskBox.qml draws the
    box, AssistantPanel.qml and the files it uses draw the panel.

    The panel can also be opened from outside (a file's right-click menu, a
    Settings page, a notice that offers help): the AI core passes such a
    request on as its signal "Opened"; see handle() and nozaos_ai/panel.py.

    The AI core is a service of its own (docs/ai-interface.md). Every call to
    it takes strings and gives one string back, most of them JSON. An answer
    is fetched by asking for it again and again (Poll) until it is complete.
    Nothing here talks to a model or changes the PC by itself.
*/
pragma ComponentBehavior: Bound

import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.workspace.dbus as DBus

PlasmoidItem {
    id: root

    // "starting" until the service has answered once, then "ready" or
    // "unreachable".
    property string service: "starting"
    // What GetSettings returned last.
    property var settings: ({})
    readonly property bool configured: settings.configured === true
    // The level of control (1 to 4) and its name, as Settings > AI has it.
    readonly property int level: settings.level ?? 2
    readonly property string levelName: {
        const found = (settings.levels ?? []).find(entry => entry.level === level);
        return found ? found.name : "";
    }
    // One entry per check-up: { name, title, about }.
    property var checkups: []
    // The same as the service sent it, to see whether it has changed.
    property string checkupsText: ""
    // How many check-ups are running right now.
    property int checking: 0

    // The conversation at the service; empty until one is needed.
    property string conversation: ""
    // The answer being fetched: its id at the service, and its line here.
    property string request: ""
    property int answerKey: -1
    // A question has been sent and its id has not come back yet.
    property bool asking: false
    property bool pollPending: false
    property bool refreshing: false
    readonly property bool answering: asking || request !== ""
    // The question with Allow and Don't allow that is open, if any.
    property string confirmId: ""
    property int confirmKey: -1

    // What came with a request from outside the panel (see handle()):
    // what the person was looking at, which goes along with their next
    // question and is shown above the field until then;
    property string about: ""
    // words for the field, which the panel takes as soon as it is there;
    property string draft: ""
    // and a question, or a check-up, that waits for the service.
    property string waitingQuestion: ""
    property string waitingCheckup: ""

    // Talking to the assistant (nozaos_ai/speech.py): what the service says
    // about it. "offered" is false on most PCs, and then none of it shows.
    property var speech: ({})
    readonly property bool canTalk: speech.offered === true && speech.installed === true
    // "", "listening" while the button is held, "hearing" while what was
    // said is turned into words.
    property string talking: ""
    // Why nothing came of it, for the person to read.
    property string talkNote: ""
    property double talkSince: 0
    // The service has answered "start"; until then "stop" has to wait.
    property bool talkStarted: false
    // Its name, when it is a Bluetooth or USB microphone.
    property string talkMicrophone: ""
    property bool talkEnding: false
    // The words in "draft" were spoken: they join what is in the field.
    property bool draftSpoken: false
    // They are there to be typed over.
    property bool draftSelected: false
    // The next question, and the one being answered, were spoken.
    property bool nextSpoken: false
    property bool spoken: false
    // The newest question, when it was spoken: its line, its words, what the
    // person was looking at, and the id of its answer. It can be corrected
    // until something else is asked.
    property int spokenKey: -1
    property string spokenText: ""
    property string spokenAbout: ""
    property string lastRequest: ""
    // It is being corrected: its words are in the field.
    property bool correcting: false
    // The words in the field may be wrong, and the recogniser said so.
    property bool unsure: false
    readonly property bool canCorrect: spokenKey >= 0 && !correcting && !asking && service === "ready"
    // An answer is being read aloud.
    property bool speaking: false

    property int lastKey: 0
    readonly property alias messages: messages

    // A line was added to the conversation.
    signal added()
    // What is in the field was said again and is on its way.
    signal replaced()

    switchWidth: Kirigami.Units.gridUnit * 14
    switchHeight: Kirigami.Units.gridUnit * 14

    // Calls the AI core. "args" are strings; "onReply" gets the string that
    // comes back. Without "onError", a call that fails marks the service as
    // not running. The signature says "all strings"; without it every call
    // would first ask the service what its methods take.
    function call(member, args, onReply, onError) {
        DBus.SessionBus.asyncCall({
            "service": "org.nozaos.AI",
            "path": "/org/nozaos/AI",
            "iface": "org.nozaos.AI1",
            "member": member,
            "arguments": args.map(text => new DBus.string(text)),
            "signature": args.length > 0 ? "(" + "s".repeat(args.length) + ")" : ""
        }, reply => {
            if (root.service === "unreachable")
                root.service = "ready";
            if (onReply)
                onReply(String(reply.value?.value ?? ""));
        }, reply => {
            if (onError)
                onError(String(reply.error?.message ?? ""));
            else
                root.lost();
        });
    }

    function parse(text) {
        try {
            return JSON.parse(text);
        } catch (error) {
            return null;
        }
    }

    // The conversation is a list of lines. "kind" says what a line is:
    // "user", "assistant", "confirm" or "checkup". Lines are found by "key",
    // which never changes; their place in the list can.
    function append(kind, values) {
        lastKey += 1;
        messages.append(Object.assign({
            "key": lastKey,
            "kind": kind,
            "text": "",
            "steps": "[]",
            "error": "",
            "busy": false,
            "title": "",
            "detail": "",
            "admin": false,
            "choice": "",
            "name": "",
            "findings": "[]",
            "facts": "",
            "asking": false,
            "misheard": false,
            "answerId": "",
            "feedback": "",
            "thanks": ""
        }, values));
        added();
        return lastKey;
    }

    function find(key) {
        for (let row = 0; row < messages.count; row += 1) {
            if (messages.get(row).key === key)
                return row;
        }
        return -1;
    }

    function change(key, values) {
        const row = find(key);
        if (row < 0)
            return;
        const line = messages.get(row);
        for (const name in values) {
            if (line[name] !== values[name])
                messages.setProperty(row, name, values[name]);
        }
    }

    // Reads the settings again. Called when the panel opens, because the user
    // may have just been to Settings > AI. Nothing is asked of the service
    // before that, so that it only starts when the assistant is used.
    function refresh() {
        if (refreshing)
            return;
        refreshing = true;
        call("GetSettings", [], text => {
            refreshing = false;
            const reply = parse(text);
            if (reply === null) {
                lost();
                return;
            }
            settings = reply;
            service = "ready";
            refreshSpeech();
            // Every time, because the service words them: it may have started
            // anew, in another language, since they were last asked for.
            call("Checkups", [], list => {
                if (list !== checkupsText) {
                    checkupsText = list;
                    checkups = parse(list) ?? [];
                }
                tryWaiting();
            });
            tryWaiting();
        });
    }

    // Also at every press: the panel can stay open while Settings changes.
    function refreshSpeech(done) {
        call("Speech", [], state => {
            speech = parse(state) ?? {};
            if (done)
                done();
        }, () => speech = {});
    }

    // A request from outside the panel, or from the box on the taskbar:
    // { ask, fill, about, checkup }, each of them optional. The panel opens.
    function handle(request) {
        if (typeof request.about === "string" && request.about !== "")
            about = request.about;
        if (typeof request.fill === "string" && request.fill !== "")
            draft = request.fill;
        if (typeof request.checkup === "string" && request.checkup !== "")
            waitingCheckup = request.checkup;
        if (typeof request.ask === "string" && request.ask !== "")
            waitingQuestion = request.ask;
        expanded = true;
        if (service === "ready")
            tryWaiting();
        refresh();
    }

    // Asks the question, and runs the check-up, that a request left waiting.
    function tryWaiting() {
        if (service !== "ready")
            return;
        if (waitingCheckup !== "" && checkups.length > 0) {
            const wanted = checkups.find(entry => entry.name === waitingCheckup);
            waitingCheckup = "";
            if (wanted)
                runCheckup(wanted.name, wanted.title ?? wanted.name);
        }
        if (waitingQuestion === "" || answering)
            return;
        const question = waitingQuestion;
        waitingQuestion = "";
        // Not set up: the question stays in the field, under the notice
        // that says what is missing.
        if (!send(question))
            draft = question;
    }

    function retry() {
        service = "starting";
        refresh();
    }

    // The service did not answer: nothing that was waiting will arrive.
    function lost() {
        pollTimer.stop();
        const message = i18n("The AI service is not running on this PC.");
        for (let row = 0; row < messages.count; row += 1) {
            if (messages.get(row).busy) {
                messages.setProperty(row, "busy", false);
                messages.setProperty(row, "error", message);
            }
        }
        closeConfirm();
        request = "";
        answerKey = -1;
        asking = false;
        pollPending = false;
        refreshing = false;
        talking = "";
        speaking = false;
        checking = 0;
        service = "unreachable";
    }

    // The button to talk, or its key, went down.
    function talkPress() {
        // Right after signing in the panel has not asked the service yet; then
        // the key was held, which there is only where talking works.
        if (speech.offered !== undefined && !canTalk) {
            refreshSpeech(() => {
                if (!canTalk)
                    openSettings();
            });
            return;
        }
        // It was only tapped before, so this press is the end.
        if (talking === "listening") {
            talkEnd();
            return;
        }
        if (talking !== "")
            return;
        talking = "listening";
        talkNote = "";
        talkSince = Date.now();
        talkStarted = false;
        talkEnding = false;
        speaking = false;
        call("Listen", ["start"], text => {
            const reply = parse(text) ?? {};
            if (talking !== "listening")
                return;
            if (reply.ok !== true) {
                talking = "";
                talkNote = String(reply.message ?? "");
                return;
            }
            talkMicrophone = String(reply.microphone ?? "");
            talkStarted = true;
            // The time to hold it counts from when it listens.
            const waited = Date.now() - talkSince;
            talkSince = Date.now();
            refreshSpeech();
            if (talkEnding && reply.ready === true && waited > 900) {
                // Let go before the microphone was on: what was said is lost.
                talkCancel();
                talkNote = i18n("The microphone was not on yet. Speak when it says that it is listening.");
            } else if (talkEnding)
                talkEnd();
        });
    }

    // It was let go. A short tap keeps listening until the next press, for
    // people who click a button and do not think of holding it.
    function talkRelease() {
        if (talking === "listening" && Date.now() - talkSince > 350)
            talkEnd();
    }

    function talkEnd() {
        if (!talkStarted) {
            talkEnding = true;
            return;
        }
        talking = "hearing";
        call("Listen", ["stop"], text => {
            const reply = parse(text) ?? {};
            if (talking !== "hearing")
                return;
            talking = "";
            if (reply.ok !== true) {
                talkNote = String(reply.message ?? "");
                return;
            }
            const words = String(reply.text);
            const again = correcting || unsure;
            nextSpoken = true;
            if (speech.send === true && reply.sure !== false) {
                if (answering) {
                    // Said while the last answer is still coming.
                    waitingQuestion = words;
                    talkNote = i18n("“%1” is asked as soon as this answer is finished.", words);
                    return;
                }
                if (send(words)) {
                    if (again)
                        replaced();
                    return;
                }
            }
            // Said again, it takes the place of what was there.
            draftSpoken = !again;
            draftSelected = false;
            unsure = reply.sure === false;
            if (unsure)
                talkNote = i18n("I am not sure that I heard this right. Press Enter to send it, or say it again.");
            draft = words;
        });
    }

    // "Not what I said": the answer ends, and the words come back into the
    // field, to be typed over or said again. What they changed on the PC is
    // put back when the right ones are sent (Correct in the AI core).
    function correct() {
        if (!canCorrect)
            return;
        waitingQuestion = "";
        stop();
        hush();
        talkNote = "";
        correcting = true;
        about = spokenAbout;
        draftSpoken = false;
        draftSelected = true;
        draft = spokenText;
    }

    function keepIt() {
        correcting = false;
        about = "";
    }

    function talkCancel() {
        if (talking !== "")
            call("Listen", ["cancel"], null, () => {});
        talking = "";
        talkNote = "";
    }

    function hush() {
        if (speaking)
            call("Say", [""], null, () => {});
        speaking = false;
    }

    function openSettings() {
        commands.connectSource("systemsettings kcm_nozaos_ai");
    }

    function newChat() {
        if (request !== "")
            call("Cancel", [request], null, () => {});
        endAnswer("");
        hush();
        messages.clear();
        spokenKey = -1;
        correcting = false;
        unsure = false;
        waitingQuestion = "";
        about = "";
        conversation = "";
        if (service === "ready")
            call("NewConversation", [], id => conversation = id);
    }

    // Sends what the user typed. Returns true when it was taken.
    function send(text) {
        const question = text.trim();
        if (question === "" || answering || !configured || service !== "ready")
            return false;
        // What the person was looking at goes first, on a line of its own.
        const seen = about;
        const whole = seen !== "" ? i18n("About: %1", seen) + "\n" + question : question;
        about = "";
        talkNote = "";
        hush();
        // Corrected by hand it still began as speech.
        spoken = nextSpoken || correcting;
        nextSpoken = false;
        unsure = false;
        const wrong = correcting ? lastRequest : null;
        // With everything that came of it.
        for (let row = correcting ? find(spokenKey) : messages.count; row >= 0 && row < messages.count; row += 1) {
            if (messages.get(row).kind !== "checkup")
                messages.setProperty(row, "misheard", true);
        }
        correcting = false;
        const key = append("user", { "text": whole });
        spokenKey = spoken ? key : -1;
        spokenText = question;
        spokenAbout = seen;
        if (wrong !== null)
            startAnswer("Correct", () => [wrong, conversation, whole], null);
        else
            startAnswer("Ask", () => [conversation, whole], null);
        return true;
    }

    // Starts an answer: adds its line, sends the request and begins to fetch.
    // "args" is a function, because the conversation may only get its id on
    // the way. "refused" may take a reply that holds no request id; when it
    // returns true the line is taken away again.
    function startAnswer(member, args, refused) {
        const key = append("assistant", { "busy": true });
        answerKey = key;
        asking = true;
        if (member === "ExplainCheckup")
            spokenKey = -1;

        const begin = () => {
            if (key !== answerKey)
                return;
            call(member, args(), text => {
                const reply = parse(text) ?? {};
                const id = String(reply.request ?? "");
                if (key !== answerKey) {
                    // A new chat was started in the meantime.
                    if (id !== "")
                        call("Cancel", [id], null, () => {});
                    return;
                }
                asking = false;
                if (id !== "") {
                    request = id;
                    lastRequest = id;
                    // The answer's id stays with its line: it is what
                    // "Helped" and "Did not help" are about.
                    change(key, { "answerId": id });
                    pollTimer.start();
                    return;
                }
                answerKey = -1;
                if (refused && refused(reply)) {
                    messages.remove(find(key));
                    return;
                }
                change(key, {
                    "busy": false,
                    "error": String(reply.error || i18n("The AI service gave an answer that could not be read."))
                });
            });
        };

        if (conversation !== "") {
            begin();
        } else {
            call("NewConversation", [], id => {
                if (conversation === "")
                    conversation = id;
                begin();
            });
        }
    }

    // Fetches the answer as far as it has come.
    function poll() {
        if (request === "" || pollPending)
            return;
        const id = request;
        pollPending = true;
        call("Poll", [id], text => {
            pollPending = false;
            if (id !== request)
                return;
            const reply = parse(text);
            if (reply === null) {
                endAnswer(i18n("The AI service gave an answer that could not be read."));
                return;
            }
            change(answerKey, {
                "text": String(reply.text ?? ""),
                "steps": JSON.stringify(Array.isArray(reply.steps) ? reply.steps : [])
            });
            showConfirm(reply.confirm ?? null);
            if (reply.done === true) {
                const failed = reply.ok === false;
                if (!failed && spoken && speech.answers === true)
                    call("Say", [String(reply.text ?? "")], null, () => {});
                spoken = false;
                endAnswer(failed ? String(reply.error || i18n("The assistant could not answer.")) : "");
            }
        });
    }

    function endAnswer(error) {
        pollTimer.stop();
        closeConfirm();
        change(answerKey, { "busy": false, "error": error });
        request = "";
        answerKey = -1;
        asking = false;
        tryWaiting();
    }

    function stop() {
        if (request === "")
            return;
        call("Cancel", [request], null, () => {});
        const row = find(answerKey);
        if (row >= 0 && messages.get(row).text === "")
            messages.setProperty(row, "text", i18n("Stopped."));
        // Half an answer is not one to say "Helped" about.
        if (row >= 0)
            messages.setProperty(row, "answerId", "");
        endAnswer("");
    }

    // Shows the question the assistant has to ask before it changes
    // something. There is only ever one.
    function showConfirm(confirm) {
        if (confirm !== null && String(confirm.id) === confirmId)
            return;
        closeConfirm();
        if (confirm === null)
            return;
        confirmId = String(confirm.id);
        confirmKey = append("confirm", {
            "title": String(confirm.title ?? ""),
            "detail": String(confirm.detail ?? ""),
            "admin": confirm.kind === "admin"
        });
    }

    // A question that was not answered here (its time ran out, or the answer
    // was stopped) loses its buttons.
    function closeConfirm() {
        const row = find(confirmKey);
        if (row >= 0 && messages.get(row).choice === "")
            messages.setProperty(row, "choice", "none");
        confirmKey = -1;
        confirmId = "";
    }

    function answer(key, allow) {
        if (key !== confirmKey)
            return;
        change(key, { "choice": allow ? "yes" : "no" });
        call("Answer", [confirmId, allow ? "yes" : "no"], null);
    }

    // "Helped" or "Did not help" under an answer or a check-up. The AI core
    // keeps it on this PC and says in a sentence what it did with it.
    function rate(key, helped) {
        const row = find(key);
        if (row < 0)
            return;
        const line = messages.get(row);
        if (line.feedback !== "")
            return;
        const about = line.kind === "checkup" ? { "helped": helped, "checkup": line.name }
            : { "helped": helped, "conversation": conversation, "answer": line.answerId };
        change(key, { "feedback": helped ? "helped" : "not_helped", "thanks": i18n("Thanks.") });
        call("Feedback", [JSON.stringify(about)], text => {
            const reply = parse(text);
            if (reply !== null && typeof reply.message === "string" && reply.message !== "")
                change(key, { "thanks": reply.message });
        }, () => {});
    }

    function runCheckup(name, title) {
        const key = append("checkup", { "name": name, "title": title, "busy": true });
        checking += 1;
        call("RunCheckup", [name], text => {
            checking = Math.max(0, checking - 1);
            const reply = parse(text);
            if (reply === null || !Array.isArray(reply.findings)) {
                change(key, {
                    "busy": false,
                    "error": String(reply?.error || reply?.message || i18n("This check-up could not be run."))
                });
                return;
            }
            change(key, {
                "busy": false,
                "title": String(reply.title || title),
                "findings": JSON.stringify(reply.findings),
                "facts": JSON.stringify(reply.facts ?? {}, null, 2)
            });
        });
    }

    // "Explain this" under a check-up. The first time, the user is shown what
    // would be sent and has to agree.
    function explain(key) {
        if (answering)
            return;
        if (settings.share_checkups === true)
            sendExplain(key);
        else
            change(key, { "asking": true });
    }

    function consent(key, agreed) {
        change(key, { "asking": false });
        if (!agreed)
            return;
        call("SetSettings", [JSON.stringify({ "share_checkups": true })], text => {
            const reply = parse(text);
            if (reply?.ok !== true) {
                append("assistant", {
                    "error": String(reply?.message || i18n("The setting could not be saved."))
                });
                return;
            }
            settings = reply.settings ?? Object.assign({}, settings, { "share_checkups": true });
            sendExplain(key);
        });
    }

    function sendExplain(key) {
        const row = find(key);
        if (row < 0 || answering)
            return;
        const name = messages.get(row).name;
        startAnswer("ExplainCheckup", () => [conversation, name], reply => {
            if (reply.needs_consent !== true)
                return false;
            // Sharing was switched off in Settings in the meantime: ask again.
            settings = Object.assign({}, settings, { "share_checkups": false });
            change(key, { "asking": true });
            return true;
        });
    }

    ListModel {
        id: messages
    }

    Timer {
        id: pollTimer
        interval: 150
        repeat: true
        onTriggered: root.poll()
    }

    // The service keeps no more than a minute of what is said.
    Timer {
        interval: 58000
        running: root.talking === "listening"
        onTriggered: root.talkEnd()
    }

    // Runs a command; used to open Settings.
    P5Support.DataSource {
        id: commands
        engine: "executable"
        onNewData: (source, data) => disconnectSource(source)
    }

    // "Opened": something outside the panel asks for it (panel.py).
    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.nozaos.AI"
        path: "/org/nozaos/AI"
        iface: "org.nozaos.AI1"

        function dbusOpened(request) {
            root.handle(root.parse(String(request)) ?? {});
        }

        // The assistant is about to take a picture of the screen, which the
        // person allowed: the panel is not to be in it.
        function dbusAside(what) {
            root.expanded = String(what) !== "hide";
        }

        function dbusSpeaking(what) {
            root.speaking = String(what) === "yes";
        }
    }

    // The key to hold for talking (nozaos_ai/talk_key.py). The desktop says
    // when it goes down and when it is let go.
    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.kde.kglobalaccel"
        path: "/component/org_nozaos_assistant"
        iface: "org.kde.kglobalaccel.Component"

        function dbusglobalShortcutPressed(owner, name, time) {
            if (String(name) !== "talk")
                return;
            root.expanded = true;
            root.talkPress();
        }

        function dbusglobalShortcutReleased(owner, name, time) {
            if (String(name) === "talk")
                root.talkRelease();
        }
    }

    compactRepresentation: AskBox {
        assistant: root
    }

    fullRepresentation: AssistantPanel {
        assistant: root
    }

    onExpandedChanged: expanded => {
        if (expanded)
            refresh();
        else if (talking === "listening")
            talkCancel();
    }

    Component.onDestruction: pollTimer.stop()
}
