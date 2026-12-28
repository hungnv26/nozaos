"""The AI core as a per-user D-Bus service: org.nozaos.AI.

Every method takes and returns strings; structured values are JSON text.
Each call runs on its own thread, so one slow call (a model that takes a
while) never holds up another. The service starts on first use and stops
by itself after a quarter of an hour with nothing to do.
"""

import json
import threading
import time

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import Gio, GLib

from . import actions, agents, local, panel, talk_key
from .core import Core
from .i18n import _

BUS_NAME = "org.nozaos.AI"
OBJECT_PATH = "/org/nozaos/AI"
INTERFACE = "org.nozaos.AI1"
IDLE_SECONDS = 900


def method(arguments=""):
    return dbus.service.method(INTERFACE, in_signature=arguments, out_signature="s", async_callbacks=("reply", "error"))


def _json(text, fallback):
    try:
        return json.loads(text)
    except ValueError:
        return fallback


class Service(dbus.service.Object):
    def __init__(self, bus, loop):
        super().__init__(bus, OBJECT_PATH)
        self.core = Core()
        self.loop = loop
        self.last_used = time.monotonic()
        actions.screen_hook = self.step_aside
        self.awake = []
        self.awake_bus = None
        self.awake_lock = threading.Lock()
        local.awake_hook = self.keep_awake
        GLib.timeout_add_seconds(60, self._stop_when_idle)

    def _stop_when_idle(self):
        if not self.core.busy() and time.monotonic() - self.last_used > IDLE_SECONDS:
            self.core.talk.close()
            self.loop.quit()
            return False
        return True

    def _later(self, work, reply, plain=False):
        """Runs work() off the main loop and sends its result back."""
        self.last_used = time.monotonic()

        def run():
            try:
                result = work()
            except Exception as error:  # the caller must always get an answer
                result = {"ok": False, "error": f"{type(error).__name__}: {error}",
                          "message": _("Something went wrong inside the assistant.")}
            text = result if plain and isinstance(result, str) else json.dumps(result)
            GLib.idle_add(lambda: reply(text) and False)

        threading.Thread(target=run, daemon=True).start()

    def keep_awake(self, on):
        """The PC does not go to sleep by itself while the model on it is
        working. Closing the lid or choosing Sleep still does what it does."""
        def ask(member, arguments):
            # Gio, not dbus: this is called from the threads that work. The
            # connection is kept, because the desktop forgets the request as
            # soon as whoever made it is gone.
            self.awake_bus = self.awake_bus or Gio.bus_get_sync(Gio.BusType.SESSION)
            name = "org.freedesktop.PowerManagement.Inhibit"
            return self.awake_bus.call_sync(
                name, "/org/freedesktop/PowerManagement/Inhibit", name, member, arguments, None,
                Gio.DBusCallFlags.NONE, 5000).unpack()

        with self.awake_lock:
            if on:
                self.awake += ask("Inhibit", GLib.Variant("(ss)", ("NozaOS", _("The model on this PC is working"))))
            elif self.awake:
                ask("UnInhibit", GLib.Variant("(u)", (self.awake.pop(),)))

    # -- the panel --------------------------------------------------------
    @dbus.service.signal(INTERFACE, signature="s")
    def Opened(self, request):
        """Tells the assistant's panel to open. The request is JSON; see panel.py."""

    @dbus.service.signal(INTERFACE, signature="s")
    def Aside(self, what):
        """"hide": the panel closes for a moment, so that a picture of the
        screen is taken without it; "show": it comes back."""

    def step_aside(self, what):
        # Called from the thread an action runs in; signals go out from the
        # main loop.
        GLib.idle_add(lambda: self.Aside("hide" if what == "hide" else "show") and False)

    @method("s")
    def Open(self, request, reply, error):
        self.last_used = time.monotonic()
        self.Opened(json.dumps(panel.clean(_json(request, {}))))
        reply(json.dumps({"ok": True}))

    # -- settings ---------------------------------------------------------
    @method()
    def GetSettings(self, reply, error):
        self._later(self.core.get_settings, reply)

    @method("s")
    def SetSettings(self, changes, reply, error):
        self._later(lambda: self.core.set_settings(_json(str(changes), None)), reply)

    @method("s")
    def SetLevel(self, level, reply, error):
        self._later(lambda: self.core.set_level(int(str(level)) if str(level).isdigit() else 0), reply)

    @method("s")
    def SetKey(self, key, reply, error):
        self._later(lambda: self.core.set_key(str(key)), reply)

    @method()
    def Test(self, reply, error):
        self._later(self.core.test, reply)

    @method()
    def Models(self, reply, error):
        self._later(self.core.models, reply)

    # -- the model on this PC -----------------------------------------------
    @method()
    def Local(self, reply, error):
        self._later(self.core.local, reply)

    @method("s")
    def LocalStep(self, step, reply, error):
        self._later(lambda: self.core.local_step(str(step)), reply)

    # -- talking to it ------------------------------------------------------
    @dbus.service.signal(INTERFACE, signature="s")
    def Speaking(self, what):
        """"yes" when an answer begins to be read aloud, "no" at its end."""

    def _speaking(self, on):
        GLib.idle_add(lambda: self.Speaking("yes" if on else "no") and False)

    @method()
    def Speech(self, reply, error):
        def work():
            state = self.core.speech()
            talk_key.keep(state["installed"])
            return {**state, "key": talk_key.words() if state["installed"] else ""}
        self._later(work, reply)

    @method("s")
    def SpeechStep(self, step, reply, error):
        self._later(lambda: self.core.speech_step(str(step)), reply)

    @method("s")
    def Listen(self, step, reply, error):
        self._later(lambda: self.core.listen(str(step)), reply)

    @method("s")
    def Say(self, text, reply, error):
        self._later(lambda: self.core.say(str(text), self._speaking), reply)

    # -- conversations ------------------------------------------------------
    @method()
    def NewConversation(self, reply, error):
        self._later(self.core.new_conversation, reply, plain=True)

    @method("ss")
    def Ask(self, conversation, text, reply, error):
        self._later(lambda: self.core.ask(str(conversation), str(text)), reply)

    @method("sss")
    def Correct(self, request, conversation, text, reply, error):
        self._later(lambda: self.core.correct(str(request), str(conversation), str(text)), reply)

    @method("s")
    def Poll(self, request, reply, error):
        self._later(lambda: self.core.poll(str(request)), reply)

    @method("s")
    def Cancel(self, request, reply, error):
        self._later(lambda: self.core.cancel(str(request)), reply)

    @method("ss")
    def Answer(self, request, choice, reply, error):
        self._later(lambda: self.core.answer(str(request), str(choice)), reply)

    @method("s")
    def Messages(self, conversation, reply, error):
        self._later(lambda: self.core.messages(str(conversation)), reply)

    @method()
    def ClearHistory(self, reply, error):
        self._later(self.core.clear_history, reply)

    # -- check-ups ----------------------------------------------------------
    @method()
    def Checkups(self, reply, error):
        self._later(self.core.checkups, reply)

    @method("s")
    def RunCheckup(self, name, reply, error):
        self._later(lambda: self.core.run_checkup(str(name)), reply)

    @method("ss")
    def ExplainCheckup(self, conversation, name, reply, error):
        self._later(lambda: self.core.explain_checkup(str(conversation), str(name)), reply)

    # -- actions ------------------------------------------------------------
    @method("s")
    def Activity(self, limit, reply, error):
        self._later(lambda: self.core.activity(int(str(limit)) if str(limit).isdigit() else 50), reply)

    @method()
    def Undo(self, reply, error):
        self._later(self.core.undo, reply)

    # -- helped or not, and the notes kept from it ---------------------------
    @method("s")
    def Feedback(self, entry, reply, error):
        self._later(lambda: self.core.feedback(_json(str(entry), None)), reply)

    @method("s")
    def FeedbackLog(self, limit, reply, error):
        self._later(lambda: self.core.feedback_log(int(str(limit)) if str(limit).isdigit() else 50), reply)

    @method()
    def Notes(self, reply, error):
        self._later(self.core.notes, reply)

    @method("s")
    def RemoveNote(self, note, reply, error):
        self._later(lambda: self.core.remove_note(str(note)), reply)

    @method()
    def RemoveNotes(self, reply, error):
        self._later(self.core.remove_notes, reply)

    # -- coding agents ----------------------------------------------------
    @method()
    def Agents(self, reply, error):
        self._later(agents.listing, reply)

    @method("s")
    def AgentStep(self, request, reply, error):
        request = _json(request, {})
        request = request if isinstance(request, dict) else {}
        self._later(lambda: agents.step(str(request.get("id", "")), str(request.get("step", ""))), reply)


def serve():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    reply = bus.request_name(BUS_NAME, dbus.bus.NAME_FLAG_DO_NOT_QUEUE)
    if reply != dbus.bus.REQUEST_NAME_REPLY_PRIMARY_OWNER:
        print(_("The AI service is already running."))
        return 0
    loop = GLib.MainLoop()
    Service(bus, loop)
    loop.run()
    return 0
