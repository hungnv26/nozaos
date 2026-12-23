"""Everything the AI core can be asked to do, as plain Python.

service.py offers these same calls over D-Bus, and `nozaos-ai --direct`
uses them in-process. Every method returns something json.dumps accepts;
docs/ai-interface.md describes them.
"""

import threading
import time
import uuid

from . import assistant, checkups, config, keys
from .broker import Broker
from .history import History
from .i18n import _
from .provider import Provider, ProviderError

NOT_SET_UP = _("The assistant is not set up yet. Open Settings > AI and choose where its answers come from.")
# D-Bus callers give up after 25 seconds, so slow calls answer before that.
PATIENCE = 20
CONFIRM_SECONDS = 120


class Request:
    """One answer on its way."""

    def __init__(self):
        self.lock = threading.Lock()
        self.text = ""
        self.done = False
        self.ok = True
        self.error = ""
        self.notes = []
        self.confirm = None
        self.choice = None
        self.answered = threading.Event()
        self.cancel = threading.Event()
        self.finished_at = None

    def state(self):
        with self.lock:
            return {"text": self.text, "done": self.done, "ok": self.ok, "error": self.error,
                    "notes": list(self.notes), "confirm": dict(self.confirm) if self.confirm else None}


class Core:
    def __init__(self, history=None):
        self.history = history or History()
        self.requests = {}
        self.lock = threading.Lock()
        self.last_used = time.monotonic()

    # -- settings ---------------------------------------------------------
    def get_settings(self):
        settings = config.load()
        settings["has_key"] = keys.has_key()
        settings["configured"] = config.configured(settings)
        return settings

    def set_settings(self, changes):
        if not isinstance(changes, dict):
            return {"ok": False, "message": _("The settings were not understood."), "settings": self.get_settings()}
        _saved, problem = config.update(changes)
        return {"ok": not problem, "message": problem or _("Saved."), "settings": self.get_settings()}

    def set_key(self, key):
        try:
            keys.set(key.strip())
        except keys.KeyStoreError as error:
            return {"ok": False, "message": str(error)}
        return {"ok": True, "message": _("The key is saved in the password store.") if key.strip() else _("The key was removed.")}

    def _provider(self, timeout=120):
        settings = config.load()
        return Provider(settings["url"], settings["model"], keys.get(), timeout=timeout)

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
        if not settings["url"]:
            return {"ok": False, "message": _("Fill in the address first.")}
        provider = self._provider(timeout=PATIENCE)
        return self._patiently(
            lambda: {"ok": True, "message": provider.test()},
            _("No answer after 20 seconds. If the model is still starting on the other side, try again in a moment."))

    def models(self):
        settings = config.load()
        if not settings["url"]:
            return {"ok": False, "models": [], "message": _("Fill in the address first.")}
        provider = self._provider(timeout=10)
        result = self._patiently(lambda: {"ok": True, "models": provider.models(), "message": ""},
                                 _("The service did not answer in time."))
        result.setdefault("models", [])
        return result

    # -- conversations ------------------------------------------------------
    def new_conversation(self):
        return uuid.uuid4().hex[:12]

    def _start(self, conversation, text, sent=None):
        settings = config.load()
        if not config.configured(settings):
            return {"error": NOT_SET_UP}
        if not text.strip():
            return {"error": _("There is nothing to answer.")}
        request = Request()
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

        def work():
            broker = Broker(self.history, ask)
            helper = assistant.Assistant(self._provider(), self.history, broker, settings)
            try:
                answer = helper.answer(conversation, text, sent=sent, on_text=on_text, on_note=on_note, cancel=request.cancel)
                with request.lock:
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
                with request.lock:
                    request.done = True
                    request.confirm = None
                    request.finished_at = time.monotonic()

        threading.Thread(target=work, daemon=True).start()
        return {"request": request_id}

    def _forget_old(self):
        now = time.monotonic()
        for request_id in [key for key, entry in self.requests.items()
                           if entry.finished_at and now - entry.finished_at > 600]:
            del self.requests[request_id]

    def ask(self, conversation, text):
        return self._start(conversation or self.new_conversation(), text)

    def poll(self, request_id):
        request = self.requests.get(request_id)
        if not request:
            return {"text": "", "done": True, "ok": False, "error": _("That answer is no longer available."), "notes": [], "confirm": None}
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
        return any(not entry.done for entry in list(self.requests.values()))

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
        _result, (shown, sent) = assistant.run_and_word_checkup(name)
        return self._start(conversation or self.new_conversation(), shown, sent=sent)

    # -- actions ------------------------------------------------------------
    def activity(self, limit=50):
        return self.history.activity(max(1, min(int(limit), 200)))

    def undo(self):
        done, message = Broker(self.history, lambda *_question: "no").undo()
        return {"ok": done, "message": message}
