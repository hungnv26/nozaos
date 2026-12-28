"""The `nozaos-ai` command: the AI core from a terminal.

By default it talks to the running service over D-Bus, like the desktop
does. With --direct it runs the core inside the command itself, which
needs no desktop session.
"""

import argparse
import getpass
import json
import sys
import time

from . import checkups as checkups_module
from . import levels as levels_module
from . import skills as skills_module
from .i18n import _

# The names of commands and settings stay as they are in a translation:
# they are what is typed. The words in capitals stand for something else
# and can be translated.
USAGE = _("""nozaos-ai [--direct] COMMAND

  status                 what is set up
  set NAME=VALUE ...     kind=off|online|network|local  url=ADDRESS  model=NAME
                         share_checkups=yes|no  allow_actions=yes|no
                         keep_notes=yes|no  notices=yes|no
                         speech_send=yes|no  speech_answers=yes|no
  level                  how much the assistant does without asking
  level 1|2|3|4          change it (3 and 4 ask for your password)
  do ACTION [NAME=VALUE ...]
                         one of the assistant's actions, done the way the
                         assistant would at your level (asked first, or not)
  set-key                save the key for the service (asked for, not shown)
  test                   check that the service answers
  models                 list the models the service offers
  local                  the model on this PC: is it there, can it be
  local download|cancel|remove
                         get it and use it (6.6 GB), stop that, or remove it
  speech                 talking to the assistant: can this PC do it, is it set up
  speech download|cancel|remove
                         get what it needs (1.7 GB), stop that, or remove it
  ask "QUESTION"         ask the assistant
  checkups               list the PC check-ups
  checkup NAME           run one (no model needed)
  explain NAME           run a check-up and have the assistant explain it
  activity               what the assistant did or was refused
  undo                   put back the last change it made
  helped [CHECK-UP]      say that the last answer helped (or a check-up did)
  not-helped [CHECK-UP]  say that it did not
  feedback               what was said about answers and check-ups
  notes                  what the assistant has noted about this PC
  note NAME              show one note
  forget NAME            remove one note; "forget all" removes every note
  skills                 list the guides the assistant can read
  panel                  open the assistant's panel on the taskbar
  panel ask "QUESTION"   open it and ask
  panel fill "WORDS"     open it with these words in the field
  panel file PATH        open it knowing which file you mean
  panel page NAME        open it knowing which Settings page you mean
  panel checkup NAME     open it and run a check-up
  notice                 look at the PC and offer help if something is wrong
                         (run by the desktop now and then)
  agents                 the coding agents NozaOS knows, and whether each is installed
  agents install|open|connect|disconnect NAME
                         install one with its maker's installer (in a terminal,
                         after showing what is run), open it, or give it
                         NozaOS's tools and take them away again
  tools-server           NozaOS's tools for a coding agent (started by the agent)
  serve                  run the service (started by the desktop itself)
""")


class Remote:
    """The service, reached over D-Bus, with the same methods as Core."""

    NAMES = {
        "get_settings": "GetSettings", "set_settings": "SetSettings", "set_key": "SetKey", "test": "Test",
        "models": "Models", "new_conversation": "NewConversation", "ask": "Ask", "poll": "Poll",
        "cancel": "Cancel", "answer": "Answer", "messages": "Messages", "clear_history": "ClearHistory",
        "checkups": "Checkups", "run_checkup": "RunCheckup", "explain_checkup": "ExplainCheckup",
        "activity": "Activity", "undo": "Undo", "set_level": "SetLevel", "local": "Local", "local_step": "LocalStep",
        "speech": "Speech", "speech_step": "SpeechStep",
        "feedback": "Feedback", "feedback_log": "FeedbackLog", "notes": "Notes",
        "remove_note": "RemoveNote", "remove_notes": "RemoveNotes",
    }

    def __init__(self):
        import dbus
        from .service import BUS_NAME, INTERFACE, OBJECT_PATH
        self.proxy = dbus.Interface(dbus.SessionBus().get_object(BUS_NAME, OBJECT_PATH), INTERFACE)

    def __getattr__(self, name):
        member = getattr(self.proxy, self.NAMES[name])

        def call(*arguments):
            arguments = [json.dumps(value) if isinstance(value, dict) else str(value) for value in arguments]
            answer = str(member(*arguments, timeout=30))
            return answer if name == "new_conversation" else json.loads(answer)

        return call


def yes_no(value):
    return _("yes") if value else _("no")


def boolean(value):
    return value.strip().lower() in ("yes", "true", "on", "1")


def follow(core, started):
    """Prints an answer as it arrives; returns 0 when it ended well."""
    if "error" in started:
        print(started["error"], file=sys.stderr)
        return 1
    shown, notes = 0, 0
    while True:
        state = core.poll(started["request"])
        # Everything it says, in one piece: a terminal cannot fold anything away.
        said = "".join(step["text"] + "\n\n" for step in state["steps"] if step["kind"] == "said") + state["text"]
        if len(said) > shown:
            sys.stdout.write(said[shown:])
            sys.stdout.flush()
            shown = len(said)
        for note in state["notes"][notes:]:
            print(f"\n[{note}]")
        notes = len(state["notes"])
        if state["confirm"]:
            question = state["confirm"]
            print(f"\n{question['title']}\n{question['detail']}".rstrip())
            try:
                # The answer is typed as y in every language.
                choice = input(_("Allow? [y/N] ")).strip().lower()
            except EOFError:
                choice = ""
            core.answer(question["id"], "yes" if choice in ("y", "yes") else "no")
        if state["done"]:
            print()
            if not state["ok"]:
                print(state["error"], file=sys.stderr)
                return 1
            return 0
        time.sleep(0.15)


def do_action(rest):
    """One action through the permission broker, as the assistant would
    do it for this person: the same list, the same level, the same log.
    The question, where the level asks one, is put here in the terminal."""
    from . import config, levels
    from .broker import Broker
    from .history import History
    if not rest:
        print(_("Say which action: nozaos-ai do ACTION [NAME=VALUE ...]"), file=sys.stderr)
        return 2
    arguments = {}
    for item in rest[1:]:
        name, sign, value = item.partition("=")
        if not sign:
            print(_("Settings are written NAME=VALUE."), file=sys.stderr)
            return 2
        arguments[name] = value

    def ask(title, detail, _kind):
        print(f"\n{title}\n{detail}".rstrip())
        try:
            choice = input(_("Allow? [y/N] ")).strip().lower()
        except EOFError:
            choice = ""
        return "yes" if choice in ("y", "yes") else "no"

    settings = config.load()
    settings["level"] = levels.current()
    result = Broker(History(), ask).execute(rest[0], arguments, settings)
    print(result)
    return 1 if result.startswith(("Refused", "It did not work", "The user did not allow")) else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nozaos-ai", usage=USAGE, add_help=True)
    parser.add_argument("--direct", action="store_true")
    parser.add_argument("command", nargs="?", default="status")
    parser.add_argument("rest", nargs="*")
    options = parser.parse_args(argv)
    command, rest = options.command, options.rest

    if command == "serve":
        from .service import serve
        return serve()
    if command == "skills":
        for entry in skills_module.load().values():
            print(f"{entry['name']}: {entry['description']}")
        return 0
    if command == "checkups":
        for entry in checkups_module.available():
            print(f"{entry['name']}: {entry['about']}")
        return 0
    if command == "checkup":
        # Needs no model and no service.
        if not rest or rest[0] not in checkups_module.CHECKUPS:
            print(_("Check-ups: {names}").format(names=", ".join(checkups_module.CHECKUPS)), file=sys.stderr)
            return 2
        print(checkups_module.as_text(checkups_module.run_checkup(rest[0])))
        return 0

    if command == "tools-server":
        from . import tools_server
        return tools_server.serve()
    if command == "agents":
        from . import agents
        if not rest:
            for entry in agents.listing():
                print("{id:8} {name} ({maker}): {installed}, {connected}".format(
                    id=entry["id"], name=entry["name"], maker=entry["maker"],
                    installed=_("installed") if entry["installed"] else _("not installed"),
                    connected=_("has NozaOS's tools") if entry["connected"] else _("does not have NozaOS's tools")))
            return 0
        if len(rest) != 2:
            print(_("Say which step and which agent: nozaos-ai agents install|open|connect|disconnect NAME"), file=sys.stderr)
            return 2
        result = agents.step(rest[1], rest[0])
        print(result["message"])
        return 0 if result["ok"] else 1
    if command == "panel":
        from . import panel
        request = panel.from_words(rest)
        if request is None:
            print(USAGE, file=sys.stderr)
            return 2
        if not panel.send(request):
            print(_("The assistant's panel could not be reached."), file=sys.stderr)
            return 1
        return 0
    if command == "notice":
        # Needs no model and no service. "--pretend SUBJECT" and "--dry-run"
        # are written without the dashes here: pretend SUBJECT, dry-run.
        from . import notices
        pretend = rest[rest.index("pretend") + 1] if "pretend" in rest[:-1] else ""
        print(notices.run(pretend=pretend, dry_run="dry-run" in rest))
        return 0

    if command == "local" and rest == ["serve"]:
        # What nozaos-local-ai.service runs.
        from . import local
        return local.serve()
    if command == "speech" and rest == ["serve"]:
        # What nozaos-speech.service runs.
        from . import speech
        return speech.serve()

    if options.direct:
        from .core import Core
        core = Core()
    else:
        try:
            core = Remote()
        except Exception:
            print(_("The AI service could not be reached. Try: nozaos-ai --direct {command}").format(command=command), file=sys.stderr)
            return 1

    if command == "status":
        settings = core.get_settings()

        if settings["kind"] == "off":
            print(_("The assistant is off. Nothing is sent anywhere."))
        elif settings["kind"] == "local":
            print(_("Answers come from a model on this PC. Nothing is sent anywhere."))
            print(_("Ready: {answer}").format(answer=yes_no(settings["configured"])))
        else:
            address = settings["url"] or _("(no address yet)")
            if settings["kind"] == "online":
                print(_("Answers come from an online service: {address}").format(address=address))
            else:
                print(_("Answers come from another computer on the network: {address}").format(address=address))
            print(_("Model: {model}").format(model=settings["model"] or _("(none chosen)")))
            print(_("Key saved: {answer}").format(answer=yes_no(settings["has_key"])))
            print(_("Ready: {answer}").format(answer=yes_no(settings["configured"])))
        print(_("Check-up findings may be sent: {answer}").format(answer=yes_no(settings["share_checkups"])))
        print(_("Actions allowed: {answer}").format(answer=yes_no(settings["allow_actions"])))
        # A service that was started before an update may not know this one yet.
        if "level" in settings:
            print(_("Level of control: {level}, {name}").format(
                level=settings["level"], name=levels_module.names()[levels_module.clamp(settings["level"])]))
        # A service that was started before an update may not know this one yet.
        if "keep_notes" in settings:
            print(_("Notes about what worked are kept: {answer}").format(answer=yes_no(settings["keep_notes"])))
        if "notices" in settings:
            print(_("Notices that offer help: {answer}").format(answer=yes_no(settings["notices"])))
        return 0
    if command == "set":
        changes = {}
        for item in rest:
            name, equals, value = item.partition("=")
            if not equals:
                print(_("Write {item} as NAME=VALUE.").format(item=item), file=sys.stderr)
                return 2
            changes[name] = boolean(value) if name in ("share_checkups", "allow_actions", "keep_notes", "notices", "speech_send", "speech_answers") else value
        result = core.set_settings(changes)
        print(result["message"])
        return 0 if result["ok"] else 1
    if command == "local":
        if not rest:
            state = core.local()
        elif len(rest) == 1 and rest[0] in ("download", "cancel", "remove"):
            result = core.local_step(rest[0])
            print(result["message"])
            if not result["ok"]:
                return 1
            state = result["local"]
            while rest[0] == "download" and state["downloading"]:
                time.sleep(1)
                state = core.local()
                print("\r{percent} %".format(percent=state["percent"]), end="", flush=True)
            if rest[0] != "download":
                return 0
            print()
        else:
            print(USAGE, file=sys.stderr)
            return 2
        print(_("Model: {model}").format(model=state["title"]))
        print(_("On this PC: {answer}").format(answer=yes_no(state["installed"])))
        for text in (state["obstacle"], state["problem"]):
            if text:
                print(text)
        return 1 if state["problem"] else 0
    if command == "speech":
        if rest and (len(rest) > 1 or rest[0] not in ("download", "cancel", "remove")):
            print(USAGE, file=sys.stderr)
            return 2
        if rest:
            result = core.speech_step(rest[0])
            print(result["message"])
            if not result["ok"]:
                return 1
        state = core.speech()
        while rest == ["download"] and state["downloading"]:
            time.sleep(1)
            state = core.speech()
            print("\r{percent} %".format(percent=state["percent"]), end="" if state["downloading"] else "\n", flush=True)
        print(_("This PC can do it: {answer}").format(answer=yes_no(state["offered"])))
        print(_("On this PC: {answer}").format(answer=yes_no(state["installed"])))
        if state["problem"]:
            print(state["problem"])
        return 1 if state["problem"] else 0
    if command == "do":
        return do_action(rest)
    if command == "level":
        if not rest:
            settings = core.get_settings()
            for entry in settings.get("levels", []):
                mark = "*" if entry["level"] == settings.get("level") else " "
                print(f"{mark} {entry['level']}  {entry['name']}: {entry['about']}")
            return 0
        if len(rest) != 1 or rest[0] not in ("1", "2", "3", "4"):
            print(_("The level has to be 1, 2, 3 or 4."), file=sys.stderr)
            return 2
        result = core.set_level(int(rest[0]))
        print(result["message"])
        return 0 if result["ok"] else 1
    if command == "set-key":
        # Read here rather than taken as an argument, so that the key never
        # shows up in the list of running programs or in the shell's history.
        key = getpass.getpass(_("Key (empty removes it): ")) if sys.stdin.isatty() else sys.stdin.readline().strip()
        result = core.set_key(key)
        print(result["message"])
        return 0 if result["ok"] else 1
    if command == "test":
        result = core.test()
        print(result["message"])
        return 0 if result["ok"] else 1
    if command == "models":
        result = core.models()
        print("\n".join(result["models"]) if result["ok"] else result["message"])
        return 0 if result["ok"] else 1
    if command == "ask":
        if not rest:
            print(_("Write the question in quotes: nozaos-ai ask \"...\""), file=sys.stderr)
            return 2
        return follow(core, core.ask(core.new_conversation(), " ".join(rest)))
    if command == "explain":
        if not rest:
            print(_("Which check-up?"), file=sys.stderr)
            return 2
        return follow(core, core.explain_checkup(core.new_conversation(), rest[0]))
    if command == "activity":
        for entry in core.activity(30):
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(entry["time"]))
            arguments = " ".join(f"{name}={value}" for name, value in entry["arguments"].items())
            print(f"{when}  {entry['decision']:8} {entry['action']} {arguments}  ->  {entry['result']}")
        return 0
    if command == "undo":
        result = core.undo()
        print(result["message"])
        return 0 if result["ok"] else 1
    if command in ("helped", "not-helped"):
        entry = {"helped": command == "helped"}
        if rest:
            entry["checkup"] = rest[0]
        result = core.feedback(entry)
        print(result["message"])
        if result["ok"] and result["note"]:
            # The note is written after the answer to "helped" has come back.
            deadline = time.monotonic() + 100
            while time.monotonic() < deadline:
                written = [note for note in core.notes() if note["id"] == result["note"]]
                if written:
                    print(written[0]["path"])
                    break
                time.sleep(0.3)
            else:
                print(_("The note has not been written yet."), file=sys.stderr)
                return 1
        return 0 if result["ok"] else 1
    if command == "feedback":
        for entry in core.feedback_log(30):
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(entry["time"]))
            verdict = _("helped") if entry["helped"] else _("did not help")
            about = entry["checkup"] or entry["conversation"]
            print(f"{when}  {verdict}  {about}  {entry['note']}".rstrip())
        return 0
    if command == "notes":
        for note in core.notes():
            when = time.strftime("%Y-%m-%d", time.localtime(note["time"]))
            print(f"{note['id']}  {when}  {note['problem']}")
        return 0
    if command == "note":
        found = [note for note in core.notes() if rest and note["id"] == rest[0]]
        if not found:
            print(_("There is no note with that name. See: nozaos-ai notes"), file=sys.stderr)
            return 1
        print(found[0]["problem"])
        print()
        print(found[0]["text"])
        return 0
    if command == "forget":
        if not rest:
            print(_("Which note? Give its name from \"nozaos-ai notes\", or \"all\"."), file=sys.stderr)
            return 2
        result = core.remove_notes() if rest[0] == "all" else core.remove_note(rest[0])
        print(result["message"])
        return 0 if result["ok"] else 1

    print(USAGE, file=sys.stderr)
    return 2
