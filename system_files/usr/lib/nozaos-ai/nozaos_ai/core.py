"""Everything the AI core can be asked to do, as plain Python.

service.py offers these same calls over D-Bus, and `nozaos-ai --direct`
uses them in-process. Every method returns something json.dumps accepts;
docs/ai-interface.md describes them.
"""

import threading
import time
import uuid

from . import assistant, checkups, config, free, i18n, keys, levels, local, notes, speech
from .broker import Broker
from .history import History
from .i18n import _, ngettext
from .provider import SERVICES, Provider, ProviderError, starter

NOT_SET_UP = _("The assistant is not set up yet. Open Settings > AI and choose where its answers come from.")
# D-Bus callers give up after 25 seconds, so slow calls answer before that.
PATIENCE = 20
CONFIRM_SECONDS = 120
# How long a model gets to write the two lines of a note. After that the
# note is made without it.
NOTE_SECONDS = 90
# A model on this PC answers without its long "thinking" first. Measured on
# 2026-12-28 with the assistant's own exam: 95 to 97 of 100 right without it,
# in seconds instead of up to a minute and a half.
# The model's own settings are for writing stories (temperature 1, and a
# penalty for repeating a word); here it has to pick the right tool each time.
LOCAL_EXTRA = {"reasoning_effort": "none", "temperature": 0.2, "presence_penalty": 0}


# How long a stopped answer may take to write down what it had done.
SETTLE_SECONDS = 5


class Request:
    """One answer on its way."""

    def __init__(self):
        self.lock = threading.Lock()
        self.text = ""
        self.done = False
        self.ok = True
        self.error = ""
        self.notes = []
        # What it said and did on the way to the answer, in that order.
        self.steps = []
        self.step_from = 0
        self.confirm = None
        self.choice = None
        self.answered = threading.Event()
        self.cancel = threading.Event()
        self.finished_at = None
        # The worker has written everything down. "done" can come before it:
        # whoever stops an answer does not wait.
        self.settled = threading.Event()
        # The ids of the notes from earlier that this answer was given.
        self.used = []

    def state(self):
        with self.lock:
            return {"text": self.text, "done": self.done, "ok": self.ok, "error": self.error,
                    "notes": list(self.notes), "steps": [dict(step) for step in self.steps], "confirm": dict(self.confirm) if self.confirm else None}


class Core:
    def __init__(self, history=None):
        self.history = history or History()
        self.requests = {}
        self.lock = threading.Lock()
        self.local_model = local.Store()
        self.talk = speech.Speech()
        self.last_used = time.monotonic()

    # -- settings ---------------------------------------------------------
    def _settings(self):
        """The settings a question is answered under: the person's own, and
        the level of control, which is not theirs to change without the
        system (levels.py)."""
        settings = config.load()
        settings["level"] = levels.current()
        return settings

    def get_settings(self):
        settings = self._settings()
        # Not settings: the levels there are, for whoever shows them.
        names, about = levels.names(), levels.about()
        settings["levels"] = [
            {"level": level, "name": names[level], "about": about[level], "password": level >= levels.PASSWORD_FROM}
            for level in levels.LEVELS]
        settings["has_key"] = keys.has_key()
        settings["configured"] = config.configured(settings)
        # Not a setting: the services the Settings page offers by name.
        settings["services"] = [dict(service) for service in SERVICES]
        return settings

    def set_settings(self, changes):
        if not isinstance(changes, dict):
            return {"ok": False, "message": _("The settings were not understood."), "settings": self.get_settings()}
        before = config.load()["kind"]
        saved, problem = config.update(changes)
        if before == "local" and saved["kind"] != "local":
            # Nothing asks it any more; the graphics card is free again.
            local.stop()
        return {"ok": not problem, "message": problem or _("Saved."), "settings": self.get_settings()}

    def set_level(self, level):
        """Changes the level of control. Going up to 3 or 4 makes the system
        ask for the person's password; see levels.py."""
        done, message = levels.change(level)
        return {"ok": done, "message": message, "settings": self.get_settings()}

    def set_key(self, key):
        try:
            keys.set(key.strip())
        except keys.KeyStoreError as error:
            return {"ok": False, "message": str(error)}
        return {"ok": True, "message": _("The key is saved in the password store.") if key.strip() else _("The key was removed.")}

    def _provider(self, timeout=120):
        settings = config.load()
        if settings["kind"] == "local":
            if not local.installed():
                raise ProviderError(_("The model is not on this PC yet. Download it first."))
            try:
                local.ensure_running()
            except local.LocalError as error:
                raise ProviderError(str(error)) from error
            # The key belongs to the online service and is not sent here.
            return Provider(local.address(), local.MODEL, "", timeout=timeout, extra=LOCAL_EXTRA, on_this_pc=True)
        return Provider(settings["url"], settings["model"], keys.get(), timeout=timeout)

    # -- the model on this PC -----------------------------------------------
    def local(self):
        return self.local_model.state()

    def local_step(self, step):
        """"download" gets the model and then switches the assistant to it,
        "cancel" stops that, "remove" takes the model off this PC."""
        if step == "download":
            done, message = self.local_model.download(lambda: config.update({"kind": "local"}))
        elif step == "cancel":
            done, message = self.local_model.cancel()
        elif step == "remove":
            done, message = self.local_model.remove()
            if done and config.load()["kind"] == "local":
                config.update({"kind": "off"})
                message = _("The model was removed from this PC. The assistant is off until you choose where its answers come from.")
        else:
            done, message = False, _("That was not understood.")
        return {"ok": done, "message": message, "local": self.local(), "settings": self.get_settings()}

    # -- talking to it --------------------------------------------------------
    def speech(self):
        settings = config.load()
        return {**self.talk.state(), "send": settings["speech_send"], "answers": settings["speech_answers"]}

    def speech_step(self, step):
        """"download", "cancel" or "remove": what it needs on this PC."""
        return {**self.talk.step(step), "speech": self.speech()}

    def listen(self, step):
        """"start" when the button goes down, "stop" when it is let go (the
        reply has the words), "cancel" to throw away what was recorded."""
        if step == "start":
            return self.talk.listen()
        if step == "stop":
            return self.talk.heard("vi" if i18n.language() == "vi" else "en")
        return self.talk.drop()

    def say(self, text, when_changed=lambda on: None):
        """Reads the text aloud; an empty one ends the reading."""
        if not text.strip():
            self.talk.voice.stop()
            return {"ok": True}
        return {"ok": speech.offered() and self.talk.voice.say(text, when_changed)}

    def _patiently(self, work, late):
        """Runs work(), but answers `late` if it takes longer than PATIENCE."""
        box = {}

        def run():
            try:
                box["result"] = work()
            except ProviderError as error:
                box["result"] = {"ok": False, "message": str(error)}
            except Exception as error:  # a bug must not leave the caller waiting
                box["result"] = {"ok": False, "message": _("Something went wrong inside the assistant ({error}).").format(
                    error=type(error).__name__)}

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        thread.join(PATIENCE)
        return box.get("result", {"ok": False, "message": late})

    def test(self):
        settings = config.load()
        if settings["kind"] == "off":
            return {"ok": False, "message": _("The assistant is switched off.")}
        if settings["kind"] != "local" and not settings["url"]:
            return {"ok": False, "message": _("Fill in the address first.")}
        return self._patiently(
            lambda: {"ok": True, "message": self._provider(timeout=PATIENCE).test()},
            _("No answer after 20 seconds. If the model is still starting on the other side, try again in a moment."))

    def models(self):
        settings = config.load()
        if not settings["url"]:
            return {"ok": False, "models": [], "message": _("Fill in the address first.")}
        provider = self._provider(timeout=10)
        result = self._patiently(lambda: {"ok": True, "models": provider.models(), "message": ""},
                                 _("The service did not answer in time."))
        result.setdefault("models", [])
        # The one to offer first, for a set-up in one step.
        result["starter"] = starter(settings["url"], result["models"])
        return result

    # -- conversations ------------------------------------------------------
    def new_conversation(self):
        return uuid.uuid4().hex[:12]

    def _start(self, conversation, text, sent=None, steps=(), told=()):
        """`steps` is what was already carried out for this question, such
        as the check-up that is about to be explained; `told` is what the
        person is to read above the answer."""
        settings = self._settings()
        if not config.configured(settings):
            return {"error": NOT_SET_UP}
        if not text.strip():
            return {"error": _("There is nothing to answer.")}
        request = Request()
        request.notes = list(told)
        request.steps = [{"kind": "did", "text": note} for note in told]
        request.step_from = len(request.steps)
        request_id = uuid.uuid4().hex[:12]
        with self.lock:
            self._forget_old()
            self.requests[request_id] = request

        def ask(title, detail, kind):
            with request.lock:
                request.confirm = {"id": request_id, "title": title, "detail": detail, "kind": kind}
                request.choice = None
                request.answered.clear()
            deadline = time.monotonic() + CONFIRM_SECONDS
            while time.monotonic() < deadline and not request.cancel.is_set():
                if request.answered.wait(0.2):
                    break
            with request.lock:
                request.confirm = None
                choice = request.choice
            if choice in ("yes", "no"):
                return choice
            return "timeout"

        def on_text(piece):
            with request.lock:
                request.text += piece

        def on_note(note):
            with request.lock:
                request.notes.append(note)
                request.steps.append({"kind": "did", "text": note})

        def on_step(said):
            with request.lock:
                request.text = ""
                if said.strip():
                    # Before what was done because of it.
                    at = request.step_from
                    request.steps.insert(at, {"kind": "said", "text": said.rstrip()})
                request.step_from = len(request.steps)

        def work():
            broker = Broker(self.history, ask)
            helper = None
            on_this_pc = settings["kind"] == "local"
            if on_this_pc:
                local.keep_awake(True)
            try:
                helper = assistant.Assistant(self._provider(), self.history, broker, settings)
                answer = helper.answer(conversation, text, sent=sent, on_text=on_text, on_note=on_note, on_step=on_step,
                                       cancel=request.cancel)
                with request.lock:
                    if answer and not request.text.strip():
                        # It ended on its way: what it said is the answer.
                        request.text = answer
                        request.steps = [step for step in request.steps if step["kind"] != "said"]
                    if not answer and not request.cancel.is_set():
                        request.ok = False
                        request.error = _("The model gave an empty answer.")
            except ProviderError as error:
                with request.lock:
                    request.ok = False
                    request.error = str(error)
            except Exception as error:  # a bug must not leave the panel waiting
                with request.lock:
                    request.ok = False
                    request.error = _("Something went wrong inside the assistant ({error}).").format(
                        error=f"{type(error).__name__}: {error}")
            finally:
                if on_this_pc:
                    local.keep_awake(False)
                # Before the answer counts as finished, so that a "Helped"
                # right after it finds what was carried out.
                # After the question itself, which answer() stored: a note
                # names the question that led to the first of these.
                self._keep_steps(conversation, list(steps) + broker.carried)
                with request.lock:
                    request.used = list(helper.notes_used) if helper else []
                    request.done = True
                    request.confirm = None
                    request.finished_at = time.monotonic()
                request.settled.set()

        threading.Thread(target=work, daemon=True).start()
        return {"request": request_id}

    def _keep_steps(self, conversation, steps):
        try:
            for step in steps:
                self.history.add_step(conversation, step["action"], step["arguments"], step["kind"], step["result"])
        except Exception:  # the answer matters more than the record of it
            pass

    def _forget_old(self):
        now = time.monotonic()
        for request_id in [key for key, entry in self.requests.items()
                           if entry.finished_at and now - entry.finished_at > 600]:
            del self.requests[request_id]

    def ask(self, conversation, text):
        return self._start(conversation or self.new_conversation(), text)

    def correct(self, request_id, conversation, text):
        """`text` is what the person really said; the newest question of this
        conversation was misheard. That one is ended, what it changed is put
        back where that can be done, and it leaves the conversation: a small
        model follows what it reads there."""
        request = self.requests.get(request_id)
        if request and not request.settled.is_set():
            self.cancel(request_id)
            request.settled.wait(SETTLE_SECONDS)
        asked = self.history.last_question(conversation) if text.strip() else None
        if asked is None:
            return self.ask(conversation, text)
        told, left = self._put_back(conversation, asked)
        self.history.forget_since(conversation, asked)
        sent = None
        if left:
            told.append(_("This could not be put back: {what}").format(what="; ".join(left)))
            sent = (f"{text}\n\n[From NozaOS, not from the person: what they said before this was written down wrongly. Because of "
                    f"that, this was done and is still so: {'; '.join(left)}. Leave it, unless what they really said needs it otherwise.]")
        return self._start(conversation, text, sent=sent, told=told)

    def _put_back(self, conversation, since):
        """Undoes what was changed since a moment, the newest first.
        Returns (what to tell the person, what is still changed)."""
        changed = [step for step in self.history.steps(conversation) if step["time"] >= since and step["kind"] != "read"]
        since_then = {entry["id"]: entry for entry in self.history.activity(200) if entry["time"] >= since}
        broker = Broker(self.history, lambda *_question: "no")
        told = []
        while (entry := self.history.last_undo()) and entry["id"] in since_then:
            done, message = broker.undo()
            if not done:
                break  # it stays in the list below
            told.append(message)
            was = since_then[entry["id"]]
            for step in reversed(changed):
                if (step["action"], step["arguments"]) == (was["action"], was["arguments"]):
                    changed.remove(step)
                    break
        return told, [step["result"].splitlines()[0] for step in changed if step["result"].strip()]

    def poll(self, request_id):
        request = self.requests.get(request_id)
        if not request:
            return {"text": "", "done": True, "ok": False, "error": _("That answer is no longer available."), "notes": [], "steps": [], "confirm": None}
        return request.state()

    def cancel(self, request_id):
        request = self.requests.get(request_id)
        if request:
            request.cancel.set()
            # The model may stay silent for a long time before the worker
            # notices; whoever asked sees the answer as ended at once.
            with request.lock:
                request.done = True
                request.confirm = None
                request.finished_at = request.finished_at or time.monotonic()
            # A command the assistant is running (level 4) is ended too.
            free.stop_all()
        return {"ok": True}

    def answer(self, request_id, choice):
        request = self.requests.get(request_id)
        if not request or choice not in ("yes", "no"):
            return {"ok": False}
        with request.lock:
            if not request.confirm:
                return {"ok": False}
            request.choice = choice
            request.answered.set()
        return {"ok": True}

    def busy(self):
        return self.local_model.busy or self.talk.busy() or any(not entry.done for entry in list(self.requests.values()))

    def messages(self, conversation):
        return [{"role": entry["role"], "content": entry["content"]} for entry in self.history.messages(conversation)]

    def clear_history(self):
        self.history.clear()
        return {"ok": True}

    # -- check-ups ----------------------------------------------------------
    def checkups(self):
        return checkups.available()

    def run_checkup(self, name):
        try:
            return checkups.run_checkup(name)
        except KeyError:
            return {"name": name, "title": name, "facts": {},
                    "findings": [{"level": "note", "text": _("There is no check-up with that name."), "advice": ""}]}

    def explain_checkup(self, conversation, name):
        settings = config.load()
        if not config.configured(settings):
            return {"error": NOT_SET_UP}
        if not settings["share_checkups"]:
            return {"error": _("Sending check-up findings to the assistant is switched off."), "needs_consent": True}
        if name not in checkups.CHECKUPS:
            return {"error": _("There is no check-up with that name.")}
        result, (shown, sent) = assistant.run_and_word_checkup(name)
        ran = {"action": "run_checkup", "arguments": {"name": name}, "kind": "read", "result": checkups.as_text(result)}
        return self._start(conversation or self.new_conversation(), shown, sent=sent, steps=[ran])

    # -- actions ------------------------------------------------------------
    def activity(self, limit=50):
        return self.history.activity(max(1, min(int(limit), 200)))

    def undo(self):
        done, message = Broker(self.history, lambda *_question: "no").undo()
        return {"ok": done, "message": message}

    # -- helped or not, and the notes kept from it ---------------------------
    def feedback(self, entry):
        """Keeps "helped" or "did not help" about an answer or a check-up.

        `entry` is {"helped": true or false} with either "checkup" (the
        name of a check-up whose result it is about) or "conversation" and,
        when known, "answer" (the id Ask gave). With neither, it is about
        the newest conversation, which is what the command line uses.

        When an answer helped, the conversation dealt with a problem and
        notes are switched on, a note is written. That can take a while, so
        the answer here only carries the note's id; Notes() has the note
        once it is there.
        """
        if not isinstance(entry, dict) or not isinstance(entry.get("helped"), bool):
            return {"ok": False, "message": _("That was not understood as helped or not."), "note": ""}
        helped = entry["helped"]
        thanks = _("Thanks.") if helped else _("Thanks. Sorry that did not help.")

        checkup = str(entry.get("checkup") or "")
        if checkup:
            if checkup not in checkups.CHECKUPS:
                return {"ok": False, "message": _("There is no check-up with that name."), "note": ""}
            self.history.add_feedback("", "", checkup, helped)
            return {"ok": True, "message": thanks, "note": ""}

        conversation = str(entry.get("conversation") or "") or self.history.latest_conversation()
        if not conversation or not self.history.messages(conversation, 1):
            return {"ok": False, "message": _("There is no answer to say that about."), "note": ""}
        answer = str(entry.get("answer") or "")[:40]
        request = self.requests.get(answer)
        said_helped = self.history.verdict(conversation, answer)
        row = self.history.add_feedback(conversation, answer, "", helped, request.used if request else ())
        if not helped:
            # A change of mind about the answer a note came from takes the
            # note back; so does "did not help" about the conversation as a
            # whole. Another answer of the same conversation may not have
            # helped while the one the note came from did.
            if said_helped or not answer:
                notes.remove_for(conversation)
            return {"ok": True, "message": thanks, "note": ""}

        settings = config.load()
        if not settings["keep_notes"] or not notes.involved_a_problem(self.history.steps(conversation)):
            return {"ok": True, "message": thanks, "note": ""}
        when = time.time()
        note_id = notes.note_id(conversation, when)

        def write():
            cancel = threading.Event()
            timer = threading.Timer(NOTE_SECONDS, cancel.set)
            timer.daemon = True
            timer.start()
            try:
                provider = self._provider(timeout=NOTE_SECONDS // 2) if config.configured(settings) else None
                note = notes.compose(self.history, conversation, provider, cancel, when)
                if note:
                    self.history.set_feedback_note(row, note["id"])
            except Exception:  # there is nobody left to tell; the feedback itself is kept
                pass
            finally:
                timer.cancel()

        # Not a daemon: a command that ends right after "helped" waits for
        # the note to be finished instead of cutting it off.
        threading.Thread(target=write).start()
        return {"ok": True, "note": note_id,
                "message": _("Thanks. A short note about what worked is kept on this PC for next time.")}

    def feedback_log(self, limit=50):
        return self.history.feedback(max(1, min(int(limit), 200)))

    def notes(self):
        return [{"id": entry["id"], "time": entry["time"], "problem": entry["problem"], "text": entry["text"],
                 "path": entry["path"]} for entry in notes.entries()]

    def remove_note(self, note_id):
        if notes.remove(str(note_id)):
            return {"ok": True, "message": _("The note was removed.")}
        return {"ok": False, "message": _("There is no note with that name.")}

    def remove_notes(self):
        count = notes.remove_all()
        if not count:
            return {"ok": True, "message": _("There were no notes to remove.")}
        return {"ok": True, "message": ngettext("Removed one note.", "Removed {n} notes.", count).format(n=count)}
