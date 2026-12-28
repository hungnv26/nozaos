/*
    Settings > AI.

    Where the assistant's answers come from (nowhere, an online service, a
    model on this PC, or another computer on the user's own network), what the assistant may do,
    what it has noted about this PC, and what it has done lately.

    The page keeps nothing itself. It reads and changes everything through
    the AI service on the session bus, which docs/ai-interface.md describes:
    every argument and every answer there is one string, with JSON inside.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import org.kde.kcmutils as KCM
import org.kde.plasma.workspace.dbus as DBus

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

    // Does the AI service answer? "": not asked yet, "yes", "no".
    property string service: ""
    // The settings as the service last gave them.
    property var saved: ({
            "kind": "off",
            "url": "",
            "model": "",
            "share_checkups": false,
            "allow_actions": true,
            "level": 2,
            "levels": [],
            "keep_notes": true,
            "notices": true,
            "has_key": false,
            "configured": false
        })
    // The choice on screen, which may not be saved yet: "off", "online", "local", "network".
    property string kind: "off"
    // The model on this PC, as the service describes it (docs/ai-interface.md):
    // null with a service from before it, and the choice is not shown then.
    property var localModel: null
    // The online services offered by name, as the AI service lists them:
    // [{name, url}]. Empty with a service from before the list, and then
    // the address is typed as it always was.
    property list<var> services: []
    // What the page is waiting for: "", "save", "test", "models", "key", "local".
    property string busy: ""
    // The outcome of the last button pressed, shown under the buttons.
    property string note: ""
    property bool noteIsError: false
    // How the last test of the saved service went: "", "ok", "failed".
    property string tested: ""
    // The same for the "Undo last change" button.
    property string activityNote: ""
    property bool activityNoteIsError: false
    // The newest entries of the service's activity log.
    property list<var> activity: []
    // The notes the assistant keeps about what worked on this PC, newest
    // first: { id, time, problem, text }.
    property list<var> learned: []
    // The outcome of the last "Remove" or "Remove all" there.
    property string learnedNote: ""
    property bool learnedNoteIsError: false
    // Coding agents of other makers (change plan 8j): what the service knows
    // about each ({ id, name, maker, installed, connected }), and the
    // outcome of the last step asked for.
    property list<var> agents: []
    property string agentsNote: ""
    property bool agentsNoteIsError: false

    // The fields that belong to the choice on screen.
    readonly property bool typed: kind === "online" || kind === "network"
    readonly property ServiceFields fields: kind === "online" ? onlineFields : networkFields
    // "This PC" is chosen and the model is not there: only the download helps.
    readonly property bool localMissing: kind === "local" && localModel?.installed !== true
    // Is what is on screen different from what is saved?
    readonly property bool changed: kind !== saved.kind || (typed && (fields.address.trim() !== saved.url || fields.modelName.trim() !== saved.model || fields.key !== ""))

    // One call to the AI service. "args" is a list of strings. The answer,
    // read from its JSON, goes to onReply. If the call itself fails, the
    // error (with a "name" and a "message") goes to onError, or the page
    // shows that the service is not there.
    function call(member, args, onReply, onError) {
        const message = {
            "service": "org.nozaos.AI",
            "path": "/org/nozaos/AI",
            "iface": "org.nozaos.AI1",
            "member": member,
            // Each argument says itself that it is a string, so the
            // signature can stay empty.
            "arguments": args.map(text => new DBus.string(text)),
            "signature": ""
        };
        DBus.SessionBus.asyncCall(message, reply => {
            let answer;
            try {
                answer = JSON.parse(String(reply.value));
            } catch (error) {
                answer = null;
            }
            if (answer === null)
                page.notThere();
            else
                onReply(answer);
        }, reply => {
            if (onError)
                onError(reply.error);
            else
                page.notThere();
        });
    }

    function notThere() {
        busy = "";
        service = "no";
    }

    function load() {
        call("GetSettings", [], settings => {
            page.saved = settings;
            page.services = settings.services ?? [];
            page.show();
            page.service = "yes";
            page.loadActivity();
            page.loadNotes();
            page.loadAgents();
            page.loadLocal();
            page.loadSpeech();
        });
    }

    // A service that was started before an update does not know about the
    // model on this PC yet; the choice stays away then.
    function gigabytes(bytes) {
        return (Number(bytes) / 1e9).toLocaleString(Qt.locale(), "f", 1);
    }

    // Talking to the assistant; "offered" is false on most PCs.
    property var speech: null
    property string speechNote: ""

    function loadSpeech() {
        call("Speech", [], state => {
            page.speech = state && state.offered ? state : null;
            page.showSwitches();
        }, () => page.speech = null);
    }

    function speechStep(step) {
        speechNote = "";
        call("SpeechStep", [step], answer => {
            if (!answer.ok || step !== "download")
                page.speechNote = answer.message;
            page.loadSpeech();
        });
    }

    Timer {
        interval: 1000
        repeat: true
        running: page.speech !== null && page.speech.downloading === true
        onTriggered: page.loadSpeech()
    }

    function loadLocal() {
        call("Local", [], state => page.takeLocal(state), () => page.localModel = null);
    }

    function takeLocal(state) {
        const before = page.localModel;
        page.localModel = state && state.model ? state : null;
        if (!before || !before.downloading || !page.localModel || page.localModel.downloading)
            return;
        // The download has just ended. When it went well the service has
        // switched the assistant to the model.
        call("GetSettings", [], settings => {
            page.saved = settings;
            page.tested = "";
            page.show();
            if (page.localModel.installed && settings.kind === "local") {
                page.noteIsError = false;
                page.note = i18n("The assistant now answers with the model on this PC.");
            }
        });
    }

    // "download", "cancel" or "remove".
    function localStep(step) {
        note = "";
        busy = "local";
        call("LocalStep", [step], answer => {
            page.busy = "";
            if (answer.local)
                page.localModel = answer.local;
            if (answer.settings && step !== "cancel") {
                page.saved = answer.settings;
                page.tested = "";
                if (step === "remove")
                    page.show();
            }
            // While it downloads, the bar says it.
            if (!answer.ok || step !== "download" || !page.localModel.downloading) {
                page.note = answer.message;
                page.noteIsError = !answer.ok;
            }
        });
    }

    Timer {
        interval: 1000
        repeat: true
        running: page.localModel !== null && page.localModel.downloading === true
        onTriggered: page.loadLocal()
    }

    // A service that was started before an update does not know about
    // notes yet; the rest of the page still works then.
    function loadNotes() {
        call("Notes", [], entries => page.learned = Array.isArray(entries) ? entries : [], () => page.learned = []);
    }

    function removeNote(id) {
        learnedNote = "";
        call("RemoveNote", [String(id)], answer => {
            page.learnedNote = answer.ok ? "" : answer.message;
            page.learnedNoteIsError = !answer.ok;
            page.loadNotes();
        });
    }

    function removeAllNotes() {
        learnedNote = "";
        call("RemoveNotes", [], answer => {
            page.learnedNote = answer.message;
            page.learnedNoteIsError = !answer.ok;
            page.loadNotes();
        });
    }

    function loadActivity() {
        call("Activity", ["10"], entries => page.activity = entries);
    }

    // A service started before an update does not know about coding agents
    // yet; the section stays away then.
    function loadAgents() {
        call("Agents", [], entries => page.agents = Array.isArray(entries) ? entries : [], () => page.agents = []);
    }

    function agentStep(id, step) {
        agentsNote = "";
        call("AgentStep", [JSON.stringify({"id": id, "step": step})], answer => {
            page.agentsNote = answer.message ?? "";
            page.agentsNoteIsError = !answer.ok;
            if (Array.isArray(answer.agents))
                page.agents = answer.agents;
        });
    }

    // Puts the saved settings on screen, over whatever was typed.
    function show() {
        kind = saved.kind;
        showKind();
        // With the model on this PC or with nothing chosen, the service from
        // before is still remembered, for whoever goes back to it.
        const online = kind === "online" || (!typed && saved.url.startsWith("https://"));
        if (online || kind === "network") {
            const target = online ? onlineFields : networkFields;
            target.setAddress(saved.url);
            target.setModel(saved.model);
        }
        if (!online)
            onlineFields.setAddress("");
        onlineFields.key = "";
        networkFields.key = "";
        showSwitches();
    }

    // Radio buttons and switches forget a binding once they are clicked, so
    // they are set by hand.
    function showKind() {
        offChoice.checked = kind === "off";
        onlineChoice.checked = kind === "online";
        localChoice.checked = kind === "local";
        networkChoice.checked = kind === "network";
    }

    function showSwitches() {
        checkupsSwitch.checked = saved.share_checkups;
        actionsSwitch.checked = saved.allow_actions;
        // Only a service from before levels leaves this out; it is at 2.
        levelChooser.show(saved.level === undefined ? 2 : saved.level);
        // Only a service from before notes leaves this out; it keeps none.
        notesSwitch.checked = saved.keep_notes === true;
        // Only a service from before notices leaves this out; it shows none.
        noticesSwitch.checked = saved.notices === true;
        speechSendSwitch.checked = saved.speech_send === true;
        speechAnswersSwitch.checked = saved.speech_answers === true;
    }

    function choose(newKind) {
        kind = newKind;
        note = "";
    }

    function failed(message) {
        busy = "";
        note = message;
        noteIsError = true;
    }

    // Saves what is on screen, then calls then(message).
    function save(then) {
        const changes = {
            "kind": kind
        };
        let key = "";
        if (typed) {
            changes.url = fields.address.trim();
            changes.model = fields.modelName.trim();
            key = fields.key;
        }
        call("SetSettings", [JSON.stringify(changes)], answer => {
            if (!answer.ok) {
                page.failed(answer.message);
                return;
            }
            page.saved = answer.settings;
            page.tested = "";
            if (key === "") {
                page.show();
                then(answer.message);
                return;
            }
            page.call("SetKey", [key], keyAnswer => {
                if (!keyAnswer.ok) {
                    page.failed(keyAnswer.message);
                    return;
                }
                // SetKey does not say whether a key is saved now; ask.
                page.call("GetSettings", [], settings => {
                    page.saved = settings;
                    page.show();
                    then(answer.message);
                });
            });
        });
    }

    function saveNow() {
        note = "";
        busy = "save";
        save(message => {
            page.busy = "";
            page.note = message || i18n("Saved.");
            page.noteIsError = false;
        });
    }

    // Tests what is on screen, so anything not saved yet is saved first.
    function test() {
        note = "";
        busy = "test";
        const go = () => page.call("Test", [], answer => {
            page.busy = "";
            page.tested = answer.ok ? "ok" : "failed";
            page.note = answer.message;
            page.noteIsError = !answer.ok;
        }, error => {
            // The bus gives up on a call after 25 seconds.
            if (/NoReply|Timeout|TimedOut/.test(error.name)) {
                page.tested = "failed";
                page.failed(i18n("No answer came in time. The model may still be starting: try again in a minute."));
            } else {
                page.notThere();
            }
        });
        if (changed)
            save(go);
        else
            go();
    }

    function findModels() {
        note = "";
        busy = "models";
        const target = fields;
        const go = () => page.call("Models", [], answer => {
            page.busy = "";
            if (!answer.ok) {
                page.failed(answer.message);
                return;
            }
            target.setModels(answer.models);
            page.noteIsError = false;
            page.note = answer.models.length === 0 ? i18n("The service did not list any models. Type the model's name instead.") : i18np("Found one model. Choose it in the Model list.", "Found %1 models. Choose one in the Model list, then press Save.", answer.models.length);
        });
        if (changed)
            save(go);
        else
            go();
    }

    function removeKey() {
        note = "";
        busy = "key";
        call("SetKey", [""], answer => {
            page.busy = "";
            page.note = answer.message;
            page.noteIsError = !answer.ok;
            // Only "has_key" is new; leave what is being typed alone.
            page.call("GetSettings", [], settings => page.saved = settings);
        });
    }

    // The switches act at once, without Save.
    function setOne(name, value) {
        const changes = {};
        changes[name] = value;
        call("SetSettings", [JSON.stringify(changes)], answer => {
            if (answer.settings)
                page.saved = answer.settings;
            page.showSwitches();
            if (!answer.ok)
                page.failed(answer.message);
        });
    }

    // The level of control is changed by the system, not saved like a
    // setting: going up to 3 or 4 it asks for the person's password.
    function setLevel(level) {
        if (level === saved.level)
            return;
        call("SetLevel", [String(level)], answer => {
            if (answer.settings)
                page.saved = answer.settings;
            page.showSwitches();
            if (!answer.ok)
                page.failed(answer.message);
        }, () => page.showSwitches());
    }

    function undo() {
        activityNote = "";
        call("Undo", [], answer => {
            page.activityNote = answer.message;
            page.activityNoteIsError = !answer.ok;
            page.loadActivity();
        });
    }

    // The log gives the time as seconds since 1970.
    function timeText(seconds) {
        const time = new Date(Number(seconds) * 1000);
        if (isNaN(time.getTime()))
            return "";
        if (time.toDateString() === new Date().toDateString())
            return time.toLocaleTimeString(Qt.locale(), Locale.ShortFormat);
        return time.toLocaleString(Qt.locale(), Locale.ShortFormat);
    }

    // "set_setting" with {"name": "theme", "value": "dark"} reads better as
    // "Change a setting: theme, dark".
    function actionText(entry) {
        const names = {
            "run_checkup": i18n("Run a PC check-up"),
            "find_files": i18n("Find files"),
            "get_setting": i18n("Read a setting"),
            "read_skill": i18n("Read a guide"),
            "open_app": i18n("Open an app"),
            "open_settings_page": i18n("Open a Settings page"),
            "set_setting": i18n("Change a setting"),
            "install_updates": i18n("Download updates"),
            "look_at_screen": i18n("Look at the screen"),
            "restart_service": i18n("Restart a system service"),
            "run_command": i18n("Run a command"),
            "read_file": i18n("Read a file"),
            "write_file": i18n("Write a file"),
            "move_file": i18n("Move a file"),
            "delete_file": i18n("Move to the Recycle Bin"),
            "install_app": i18n("Install an app"),
            "remove_app": i18n("Remove an app"),
            "power": i18n("Restart, shut down or lock"),
            "run_admin_command": i18n("Run a command as administrator"),
            "manage_service": i18n("Change a system service")
        };
        const what = names[entry.action] ?? entry.action;
        // A long argument (a file's text) is shown by its start.
        const details = Object.values(entry.arguments ?? {}).map(value => String(value).replace(/\s+/g, " "))
            .filter(text => text !== "").map(text => text.length > 120 ? text.slice(0, 120) + "…" : text).join(", ");
        return details === "" ? what : i18n("%1: %2", what, details);
    }

    function decisionText(decision) {
        const names = {
            "allowed": i18n("Allowed"),
            "yes": i18n("You said yes"),
            "no": i18n("You said no"),
            "refused": i18n("Refused"),
            "timeout": i18n("Nobody answered"),
            "undo": i18n("Put back")
        };
        return names[decision] ?? decision;
    }

    Component.onCompleted: load()

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        // Shown instead of everything else when the service does not answer.
        Kirigami.PlaceholderMessage {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.gridUnit * 4
            visible: page.service === "no"
            icon.name: "dialog-warning"
            text: i18n("The AI service is not running on this PC.")
            explanation: i18n("Nothing is sent anywhere. If it is still not running after another try, restart the PC.")
            helpfulAction: Kirigami.Action {
                icon.name: "view-refresh"
                text: i18n("Retry")
                onTriggered: {
                    page.service = "";
                    page.note = "";
                    page.activityNote = "";
                    page.learnedNote = "";
                    page.tested = "";
                    page.load();
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            visible: page.service === "yes"
            spacing: Kirigami.Units.largeSpacing

            // 1. How things stand.
            Kirigami.AbstractCard {
                Layout.fillWidth: true

                contentItem: RowLayout {
                    spacing: Kirigami.Units.largeSpacing

                    Kirigami.Icon {
                        Layout.preferredWidth: Kirigami.Units.iconSizes.large
                        Layout.preferredHeight: Kirigami.Units.iconSizes.large
                        source: page.saved.kind === "off" ? "preferences-desktop-feedback" : page.saved.configured && page.tested !== "failed" ? "data-success" : "data-warning"
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Kirigami.Units.smallSpacing

                        Kirigami.Heading {
                            Layout.fillWidth: true
                            level: 2
                            wrapMode: Text.WordWrap
                            text: page.saved.kind === "off" ? i18n("The assistant is off") : page.saved.kind === "local" ? (page.saved.configured ? i18n("Ready: the model on this PC") : i18n("Not finished: the model is not on this PC")) : page.saved.configured ? i18n("Ready: %1 at %2", page.saved.model, page.saved.url) : page.saved.url === "" ? i18n("Not finished: fill in the address") : i18n("Not finished: choose a model")
                        }

                        QQC2.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            opacity: 0.8
                            text: page.saved.kind === "off" ? i18n("Nothing is sent anywhere. The PC check-ups work without it.") : !page.saved.configured ? i18n("The assistant cannot answer until this is filled in and saved.") : page.tested === "ok" ? i18n("The test got an answer.") : page.tested === "failed" ? i18n("The last test did not get an answer.") : i18n("Press Test to see whether it answers.")
                        }
                    }
                }
            }

            // 2. Where the answers come from.
            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                level: 4
                wrapMode: Text.WordWrap
                text: i18n("Where the assistant's answers come from")
            }

            QQC2.ButtonGroup {
                id: kinds
            }

            QQC2.RadioButton {
                id: offChoice
                QQC2.ButtonGroup.group: kinds
                checked: true
                text: i18n("Off")
                onToggled: page.choose("off")
            }

            QQC2.Label {
                Layout.fillWidth: true
                Layout.leftMargin: offChoice.indicator.width + offChoice.spacing
                wrapMode: Text.WordWrap
                opacity: 0.8
                text: i18n("There is no assistant, and nothing is sent anywhere.")
            }

            QQC2.RadioButton {
                id: onlineChoice
                QQC2.ButtonGroup.group: kinds
                text: i18n("An online service")
                onToggled: page.choose("online")
            }

            QQC2.Label {
                Layout.fillWidth: true
                Layout.leftMargin: offChoice.indicator.width + offChoice.spacing
                wrapMode: Text.WordWrap
                opacity: 0.8
                text: page.services.length > 0 ? i18n("A service on the internet that you have an account with. Choose it from the list and fill in the key it gave you.") : i18n("A service on the internet that you have an account with. It gives you an address, a key and the names of its models.")
            }

            ServiceFields {
                id: onlineFields
                Layout.leftMargin: offChoice.indicator.width + offChoice.spacing
                visible: page.kind === "online"
                addressPlaceholder: "https://…/v1"
                services: page.services
            }

            QQC2.RadioButton {
                id: localChoice
                visible: page.localModel !== null
                QQC2.ButtonGroup.group: kinds
                text: i18n("This PC")
                onToggled: page.choose("local")
            }

            QQC2.Label {
                Layout.fillWidth: true
                Layout.leftMargin: offChoice.indicator.width + offChoice.spacing
                visible: page.localModel !== null
                wrapMode: Text.WordWrap
                opacity: 0.8
                text: i18n("The model runs on this PC's graphics card. What you ask stays on this PC, it works without the internet, and there is nothing to pay.")
            }

            LocalModel {
                Layout.leftMargin: offChoice.indicator.width + offChoice.spacing
                visible: page.kind === "local" && page.localModel !== null
                model: page.localModel ?? ({})
            }

            QQC2.RadioButton {
                id: networkChoice
                QQC2.ButtonGroup.group: kinds
                text: i18n("Another computer on my network")
                onToggled: page.choose("network")
            }

            QQC2.Label {
                Layout.fillWidth: true
                Layout.leftMargin: offChoice.indicator.width + offChoice.spacing
                wrapMode: Text.WordWrap
                opacity: 0.8
                text: i18n("A computer at home or at work that runs a model and shares it with this PC.")
            }

            ServiceFields {
                id: networkFields
                Layout.leftMargin: offChoice.indicator.width + offChoice.spacing
                visible: page.kind === "network"
                addressPlaceholder: "192.168.1.20:11434"
                keyOptional: true
            }

            // 3. Save and Test.
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.smallSpacing
                spacing: Kirigami.Units.smallSpacing

                QQC2.Button {
                    enabled: page.changed && page.busy === "" && !page.localMissing
                    icon.name: "document-save"
                    text: i18n("Save")
                    onClicked: page.saveNow()
                }

                QQC2.Button {
                    enabled: page.kind !== "off" && page.busy === "" && !page.localMissing
                    text: i18n("Test")
                    onClicked: page.test()
                }

                QQC2.BusyIndicator {
                    Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                    Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                    visible: page.busy !== ""
                    running: visible
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    visible: page.busy === "test" || page.busy === "models"
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: page.busy === "test" ? i18n("Asking for an answer. This can take a little while.") : i18n("Asking which models there are…")
                }
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: page.note !== ""
                type: page.noteIsError ? Kirigami.MessageType.Error : Kirigami.MessageType.Positive
                text: page.note
            }

            // 4. Privacy.
            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                level: 4
                text: i18n("Privacy")
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: page.saved.kind === "local" ? i18n("What you ask, and what the assistant looks up to answer, stays on this PC.") : i18n("What you ask, and what the assistant looks up to answer, is sent to the service you chose above. Nothing is sent while the assistant is off.")
            }

            SwitchRow {
                id: checkupsSwitch
                label: page.saved.kind === "local" ? i18n("Let the assistant explain PC check-ups") : i18n("Let the assistant explain PC check-ups (sends the check-up's findings to the service)")
                onChosen: page.setOne("share_checkups", checked)
            }

            SwitchRow {
                id: actionsSwitch
                label: i18n("Let the assistant open apps, change settings and find files")
                onChosen: page.setOne("allow_actions", checked)
            }

            SwitchRow {
                id: noticesSwitch
                label: i18n("Let the assistant offer help in a notification when the disk is almost full, an app keeps crashing or an update is waiting (it looks at this PC only; nothing is sent)")
                onChosen: page.setOne("notices", checked)
            }

            // Talking to it: only on a PC that can do it.
            ColumnLayout {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                visible: page.speech !== null
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    text: i18n("Talking to the assistant")
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: i18n("Hold the microphone button in the assistant, speak English or Vietnamese, and let go. This PC only listens while you hold it, turns what you said into words by itself, and keeps no recording.")
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    visible: page.speech?.installed === true && (page.speech?.key ?? "") !== ""
                    wrapMode: Text.WordWrap
                    text: i18n("You can also hold %1 anywhere. Another key can be chosen in Settings > Keyboard > Shortcuts.", page.speech?.key ?? "")
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    visible: page.speech?.installed !== true
                    wrapMode: Text.WordWrap
                    text: page.speech?.downloading === true
                        ? i18n("Downloading: %1 % of %2 GB. You can close this page and go on working.", page.speech.percent, page.gigabytes(page.speech.size))
                        : i18n("It needs a download of %1 GB, once.", page.gigabytes(page.speech?.size ?? 0))
                }

                QQC2.ProgressBar {
                    Layout.fillWidth: true
                    Layout.maximumWidth: Kirigami.Units.gridUnit * 34
                    visible: page.speech?.downloading === true
                    from: 0
                    to: 100
                    value: page.speech?.percent ?? 0
                    Accessible.name: i18n("Download")
                }

                Kirigami.InlineMessage {
                    Layout.fillWidth: true
                    visible: text !== ""
                    type: (page.speech?.problem ?? "") !== "" ? Kirigami.MessageType.Error : Kirigami.MessageType.Information
                    text: (page.speech?.problem ?? "") || page.speechNote
                }

                SwitchRow {
                    id: speechSendSwitch
                    visible: page.speech?.installed === true
                    label: i18n("Send what I said as soon as I let go (switched off, you see the words first and press Enter)")
                    onChosen: page.setOne("speech_send", checked)
                }

                SwitchRow {
                    id: speechAnswersSwitch
                    visible: page.speech?.installed === true
                    label: i18n("Read the answers to spoken questions aloud")
                    onChosen: page.setOne("speech_answers", checked)
                }

                QQC2.Button {
                    visible: page.speech?.installed !== true && page.speech?.downloading !== true
                    icon.name: "download"
                    text: i18n("Download")
                    Accessible.name: i18n("Download what talking needs")
                    onClicked: page.speechStep("download")
                }

                QQC2.Button {
                    visible: page.speech?.downloading === true
                    icon.name: "dialog-cancel"
                    text: i18n("Stop the download")
                    onClicked: page.speechStep("cancel")
                }

                QQC2.Button {
                    visible: page.speech?.installed === true
                    icon.name: "edit-delete"
                    text: i18n("Remove")
                    Accessible.name: i18n("Remove what talking needs from this PC")
                    onClicked: removeSpeechDialog.open()
                }
            }

            // How much the assistant does without asking.
            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                level: 4
                wrapMode: Text.WordWrap
                text: i18n("How much the assistant does on its own")
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: i18n("Choosing Free hand or Full control asks for your password. You can come back to a lower level at any time, without it.")
            }

            ColumnLayout {
                id: levelChooser

                // Radio buttons forget a binding once they are clicked, so
                // they are set by hand, to what the system says the level is.
                function show(level) {
                    askAlways.checked = level === 1;
                    balanced.checked = level === 2;
                    freeHand.checked = level === 3;
                    fullControl.checked = level === 4;
                }

                Layout.fillWidth: true
                enabled: actionsSwitch.checked
                spacing: Kirigami.Units.smallSpacing

                QQC2.ButtonGroup {
                    id: levelChoices
                }

                LevelRow {
                    id: askAlways
                    group: levelChoices
                    name: i18n("Ask every time")
                    about: i18n("The assistant asks before every change.")
                    onChosen: page.setLevel(1)
                }

                LevelRow {
                    id: balanced
                    group: levelChoices
                    name: i18n("Balanced")
                    about: i18n("The assistant changes the theme, Night Light and the volume without asking. It asks before it downloads updates or restarts a service.")
                    onChosen: page.setLevel(2)
                }

                LevelRow {
                    id: freeHand
                    group: levelChoices
                    name: i18n("Free hand")
                    about: i18n("The assistant does everything on its list without asking, and restarts the network, Bluetooth and printing services without your password.")
                    onChosen: page.setLevel(3)
                }

                LevelRow {
                    id: fullControl
                    group: levelChoices
                    name: i18n("Full control")
                    about: i18n("The assistant can do anything you could do on this PC, and administrator work, without asking.")
                    onChosen: page.setLevel(4)
                }
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: page.saved.level === 4
                type: Kirigami.MessageType.Warning
                text: i18n("Full control is on. A wrong answer can delete your files, and while it is on any program you run can do administrator work without your password.")
            }

            // 5. What the assistant has noted about this PC.
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    wrapMode: Text.WordWrap
                    text: i18n("What the assistant has learned")
                }

                QQC2.Button {
                    enabled: page.learned.length > 0
                    icon.name: "edit-delete"
                    text: i18n("Remove all")
                    onClicked: removeAllDialog.open()
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: i18n("When you say that an answer helped with a problem, the assistant keeps a short note: the problem and what worked on this PC. The notes stay on this PC. The ones that fit a later question are sent along with it to the service you chose above. A note is only something the assistant reads: it cannot let the assistant do more than the switches and the level above allow.")
            }

            SwitchRow {
                id: notesSwitch
                label: i18n("Keep notes about what worked, and use them in later answers")
                onChosen: page.setOne("keep_notes", checked)
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: page.learnedNote !== ""
                type: page.learnedNoteIsError ? Kirigami.MessageType.Error : Kirigami.MessageType.Positive
                text: page.learnedNote
            }

            Kirigami.AbstractCard {
                Layout.fillWidth: true

                contentItem: ColumnLayout {
                    spacing: Kirigami.Units.largeSpacing

                    QQC2.Label {
                        Layout.fillWidth: true
                        visible: page.learned.length === 0
                        wrapMode: Text.WordWrap
                        opacity: 0.8
                        text: i18n("No notes yet. A note is added when you press Helped under an answer that dealt with a problem.")
                    }

                    Repeater {
                        model: page.learned

                        RowLayout {
                            id: noteRow

                            required property var modelData

                            Layout.fillWidth: true
                            spacing: Kirigami.Units.largeSpacing

                            // A note can hold anything a model wrote or a
                            // person typed, so it is shown as plain text.
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: Kirigami.Units.smallSpacing

                                QQC2.Label {
                                    Layout.fillWidth: true
                                    wrapMode: Text.Wrap
                                    textFormat: Text.PlainText
                                    font.bold: true
                                    text: noteRow.modelData.problem ?? ""
                                }

                                QQC2.Label {
                                    Layout.fillWidth: true
                                    wrapMode: Text.Wrap
                                    textFormat: Text.PlainText
                                    opacity: 0.8
                                    text: noteRow.modelData.text ?? ""
                                }
                            }

                            QQC2.Button {
                                Layout.alignment: Qt.AlignTop
                                icon.name: "edit-delete"
                                text: i18n("Remove")
                                Accessible.name: i18n("Remove the note: %1", noteRow.modelData.problem ?? "")
                                onClicked: page.removeNote(noteRow.modelData.id)
                            }
                        }
                    }
                }
            }

            // Removing every note cannot be undone, so it is asked first. The
            // parent is named because a settings page has no application
            // window: without it a dialog is laid out in the middle of the
            // whole long page, out of sight, and the page only turns dark.
            Kirigami.PromptDialog {
                id: removeAllDialog
                parent: page.QQC2.Overlay.overlay
                title: i18n("Remove all notes?")
                subtitle: i18n("Everything the assistant has noted about this PC will be deleted. This cannot be undone.")
                standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
                onAccepted: page.removeAllNotes()
            }

            Kirigami.PromptDialog {
                id: removeSpeechDialog
                parent: page.QQC2.Overlay.overlay
                title: i18n("Remove talking from this PC?")
                subtitle: i18n("This frees %1 GB. To talk to the assistant again you would have to download it again.", page.gigabytes(page.speech?.size ?? 0))
                standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
                onAccepted: page.speechStep("remove")
            }

            Kirigami.PromptDialog {
                id: removeModelDialog
                parent: page.QQC2.Overlay.overlay
                title: i18n("Remove the model from this PC?")
                subtitle: i18n("This frees %1 GB. To use the model again you would have to download it again.", page.gigabytes(page.localModel?.size ?? 0))
                standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
                onAccepted: page.localStep("remove")
            }

            // 6. What the assistant did lately.
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    text: i18n("Recent activity")
                }

                QQC2.Button {
                    enabled: page.activity.some(entry => entry.can_undo)
                    icon.name: "edit-undo"
                    text: i18n("Undo last change")
                    onClicked: page.undo()
                }
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: page.activityNote !== ""
                type: page.activityNoteIsError ? Kirigami.MessageType.Error : Kirigami.MessageType.Positive
                text: page.activityNote
            }

            Kirigami.AbstractCard {
                Layout.fillWidth: true

                contentItem: ColumnLayout {
                    spacing: Kirigami.Units.smallSpacing

                    QQC2.Label {
                        Layout.fillWidth: true
                        visible: page.activity.length === 0
                        wrapMode: Text.WordWrap
                        opacity: 0.8
                        text: i18n("Nothing yet. What the assistant does on this PC, and what it was not allowed to do, is listed here.")
                    }

                    Repeater {
                        model: page.activity

                        RowLayout {
                            id: entryRow

                            required property var modelData

                            Layout.fillWidth: true
                            spacing: Kirigami.Units.largeSpacing

                            QQC2.Label {
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 7
                                Layout.alignment: Qt.AlignTop
                                opacity: 0.8
                                elide: Text.ElideRight
                                text: page.timeText(entryRow.modelData.time)
                            }

                            QQC2.Label {
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignTop
                                wrapMode: Text.WordWrap
                                text: page.actionText(entryRow.modelData)
                            }

                            QQC2.Label {
                                Layout.alignment: Qt.AlignTop
                                opacity: 0.8
                                text: page.decisionText(entryRow.modelData.decision)
                            }
                        }
                    }
                }
            }

            // 7. Coding agents of other makers.
            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                visible: page.agents.length > 0
                level: 4
                text: i18n("Coding agents")
            }

            QQC2.Label {
                Layout.fillWidth: true
                visible: page.agents.length > 0
                wrapMode: Text.WordWrap
                text: i18n("A coding agent is a program by another company that writes and changes code from a terminal. NozaOS does not include any. Install fetches the maker's own installer and runs it in a terminal, after showing you what will be run; you need an account with the maker. Connect gives an installed agent NozaOS's tools that only look things up (PC check-ups, the NozaOS guides, finding files) and nothing that changes this PC. What an agent does beyond that is between you and its maker: it does not go through the assistant's level or its activity list.")
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: page.agentsNote !== ""
                type: page.agentsNoteIsError ? Kirigami.MessageType.Error : Kirigami.MessageType.Positive
                text: page.agentsNote
            }

            Kirigami.AbstractCard {
                Layout.fillWidth: true
                visible: page.agents.length > 0

                contentItem: ColumnLayout {
                    spacing: Kirigami.Units.largeSpacing

                    Repeater {
                        model: page.agents

                        RowLayout {
                            id: agentRow

                            required property var modelData

                            Layout.fillWidth: true
                            spacing: Kirigami.Units.largeSpacing

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0

                                QQC2.Label {
                                    Layout.fillWidth: true
                                    elide: Text.ElideRight
                                    textFormat: Text.PlainText
                                    text: i18nc("a program and the company that makes it", "%1, by %2", agentRow.modelData.name, agentRow.modelData.maker)
                                }

                                QQC2.Label {
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                    opacity: 0.8
                                    text: !agentRow.modelData.installed ? i18n("Not installed") : agentRow.modelData.connected ? i18n("Installed. It has NozaOS's tools.") : i18n("Installed. It does not have NozaOS's tools.")
                                }
                            }

                            QQC2.Button {
                                visible: !agentRow.modelData.installed
                                icon.name: "download"
                                text: i18n("Install…")
                                onClicked: page.agentStep(agentRow.modelData.id, "install")
                            }

                            QQC2.Button {
                                visible: agentRow.modelData.installed
                                icon.name: "utilities-terminal"
                                text: i18n("Open")
                                onClicked: page.agentStep(agentRow.modelData.id, "open")
                            }

                            QQC2.Button {
                                visible: agentRow.modelData.installed
                                text: agentRow.modelData.connected ? i18n("Disconnect") : i18n("Connect")
                                onClicked: page.agentStep(agentRow.modelData.id, agentRow.modelData.connected ? "disconnect" : "connect")
                            }
                        }
                    }

                    QQC2.Button {
                        Layout.alignment: Qt.AlignRight
                        icon.name: "view-refresh"
                        text: i18n("Look again")
                        onClicked: {
                            page.agentsNote = "";
                            page.loadAgents();
                        }
                    }
                }
            }
        }
    }

    // The address, key and model of one kind of service.
    component ServiceFields: GridLayout {
        id: fields

        property string addressPlaceholder
        // Another computer on the network seldom wants a key.
        property bool keyOptional: false
        // The services to choose from by name. With none, only the address.
        property list<var> services: []
        // Whether the address is typed: no list, or its last entry chosen.
        readonly property bool typedAddress: services.length === 0 || serviceBox.currentIndex >= services.length
        readonly property alias address: addressField.text
        // Only what is typed now. The saved key never comes back from the service.
        property alias key: keyField.text
        readonly property alias modelName: modelBox.editText

        // The name is made one of the list's entries and chosen there. Only
        // writing it into the field is not enough: the box puts its chosen
        // entry back into the field whenever it draws itself anew, and with
        // nothing chosen that emptied the field (seen in Vietnamese on
        // 2026-12-23: "Ready: <model>" above an empty Model box).
        function setModel(name) {
            const names = Array.from(modelBox.model ?? []);
            if (name !== "" && !names.includes(name)) {
                names.unshift(name);
                modelBox.model = names;
            }
            modelBox.currentIndex = modelBox.find(name);
            modelBox.editText = name;
        }

        // Shows an address, and in the list the service it belongs to. With
        // no address yet, the first service of the list is chosen.
        function setAddress(url) {
            addressField.text = url;
            if (services.length === 0)
                return;
            const tidy = text => text.trim().toLowerCase().replace(/\/+$/, "");
            let at = Array.from(services).findIndex(service => tidy(service.url) === tidy(url));
            if (at < 0 && tidy(url) === "") {
                at = 0;
                addressField.text = services[0].url;
            }
            serviceBox.currentIndex = at < 0 ? services.length : at;
        }

        // What happens when a service is picked from the list.
        function pick(index) {
            const before = addressField.text;
            addressField.text = index < services.length ? services[index].url : "";
            if (addressField.text === before)
                return;
            // The other service's models are not this one's.
            modelBox.model = [];
            modelBox.editText = "";
            page.note = "";
            if (index >= services.length)
                addressField.forceActiveFocus();
        }

        // Fills the list, keeping the name that is in the field, and opens
        // it so that the names can be seen and one picked.
        function setModels(names) {
            const name = modelBox.editText;
            modelBox.model = names;
            setModel(name);
            if (names.length > 0)
                modelBox.popup.open();
        }

        Layout.fillWidth: true
        Layout.maximumWidth: Kirigami.Units.gridUnit * 34
        columns: 3
        columnSpacing: Kirigami.Units.smallSpacing
        rowSpacing: Kirigami.Units.smallSpacing

        QQC2.Label {
            visible: fields.services.length > 0
            text: i18n("Service:")
        }

        QQC2.ComboBox {
            id: serviceBox
            Layout.fillWidth: true
            Layout.columnSpan: 2
            visible: fields.services.length > 0
            model: Array.from(fields.services).map(service => service.name).concat([i18n("Another service")])
            Accessible.name: i18n("Service")
            onActivated: index => fields.pick(index)
        }

        QQC2.Label {
            visible: fields.typedAddress
            text: i18n("Address:")
        }

        QQC2.TextField {
            id: addressField
            Layout.fillWidth: true
            Layout.columnSpan: 2
            visible: fields.typedAddress
            placeholderText: fields.addressPlaceholder
            inputMethodHints: Qt.ImhUrlCharactersOnly | Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText
            Accessible.name: i18n("Address")
        }

        QQC2.Label {
            text: fields.keyOptional ? i18n("Key, if it asks for one:") : i18n("Key:")
        }

        Kirigami.PasswordField {
            id: keyField
            Layout.fillWidth: true
            Layout.columnSpan: page.saved.has_key ? 1 : 2
            placeholderText: page.saved.has_key ? i18n("A key is saved") : fields.keyOptional ? i18n("Leave empty if it has none") : i18n("The key the service gave you")
            Accessible.name: i18n("Key")
        }

        QQC2.Button {
            visible: page.saved.has_key
            enabled: page.busy === ""
            icon.name: "edit-delete"
            text: i18n("Remove key")
            onClicked: page.removeKey()
        }

        QQC2.Label {
            text: i18n("Model:")
        }

        QQC2.ComboBox {
            id: modelBox
            Layout.fillWidth: true
            editable: true
            model: []
            Accessible.name: i18n("Model")
        }

        QQC2.Button {
            enabled: addressField.text.trim() !== "" && page.busy === ""
            icon.name: "view-refresh"
            text: i18n("Find models")
            onClicked: page.findModels()
        }
    }

    // The model on this PC: get it, watch it arrive, remove it.
    component LocalModel: ColumnLayout {
        id: local

        // As the service describes it.
        property var model: ({})
        readonly property string gigabytes: page.gigabytes(model.size ?? 0)

        Layout.fillWidth: true
        Layout.maximumWidth: Kirigami.Units.gridUnit * 34
        spacing: Kirigami.Units.smallSpacing

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: local.model.installed ? i18n("%1 is on this PC (%2 GB).", local.model.title, local.gigabytes)
                : local.model.downloading ? (local.model.checking ? i18n("Checking the download…") : i18n("Downloading %1: %2 % of %3 GB. You can close this page and go on working.", local.model.title, local.model.percent, local.gigabytes))
                : local.model.possible ? i18n("%1 fits this PC's graphics card (%2). It is a download of %3 GB, once.", local.model.title, local.model.card, local.gigabytes)
                : String(local.model.obstacle ?? "")
        }

        QQC2.ProgressBar {
            Layout.fillWidth: true
            visible: local.model.downloading === true
            from: 0
            to: 100
            value: local.model.percent ?? 0
            indeterminate: local.model.checking === true
            Accessible.name: i18n("Download")
        }

        QQC2.Label {
            Layout.fillWidth: true
            visible: text !== ""
            wrapMode: Text.WordWrap
            color: Kirigami.Theme.negativeTextColor
            text: local.model.problem ?? ""
        }

        RowLayout {
            spacing: Kirigami.Units.smallSpacing

            QQC2.Button {
                visible: !local.model.installed && !local.model.downloading && local.model.possible === true
                enabled: page.busy === ""
                icon.name: "download"
                text: i18n("Download and use")
                onClicked: page.localStep("download")
            }

            QQC2.Button {
                visible: local.model.downloading === true
                enabled: page.busy === ""
                icon.name: "dialog-cancel"
                text: i18n("Stop the download")
                onClicked: page.localStep("cancel")
            }

            QQC2.Button {
                visible: local.model.installed === true
                enabled: page.busy === ""
                icon.name: "edit-delete"
                text: i18n("Remove from this PC")
                onClicked: removeModelDialog.open()
            }
        }
    }

    // One level of control: a radio button with a line under it.
    component LevelRow: ColumnLayout {
        id: levelRow

        property string name
        property string about
        property alias checked: choice.checked
        property QQC2.ButtonGroup group
        signal chosen

        Layout.fillWidth: true
        spacing: 0

        QQC2.RadioButton {
            id: choice
            QQC2.ButtonGroup.group: levelRow.group
            text: levelRow.name
            Accessible.description: levelRow.about
            onToggled: {
                if (checked)
                    levelRow.chosen();
            }
        }

        QQC2.Label {
            Layout.fillWidth: true
            Layout.leftMargin: choice.indicator.width + choice.spacing
            wrapMode: Text.WordWrap
            opacity: 0.8
            text: levelRow.about
        }
    }

    // A switch whose text may run over several lines.
    component SwitchRow: RowLayout {
        id: row

        property string label
        property alias checked: toggle.checked
        signal chosen

        Layout.fillWidth: true
        spacing: Kirigami.Units.smallSpacing

        QQC2.Switch {
            id: toggle
            Layout.alignment: Qt.AlignTop
            Accessible.name: row.label
            onToggled: row.chosen()
        }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: row.label

            TapHandler {
                onTapped: {
                    toggle.toggle();
                    row.chosen();
                }
            }
        }
    }
}
