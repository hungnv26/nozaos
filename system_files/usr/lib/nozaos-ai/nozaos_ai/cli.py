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
from . import skills as skills_module
from .i18n import _

# The names of commands and settings stay as they are in a translation:
# they are what is typed. The words in capitals stand for something else
# and can be translated.
USAGE = _("""nozaos-ai [--direct] COMMAND

  status                 what is set up
  set NAME=VALUE ...     kind=off|online|network  url=ADDRESS  model=NAME
                         share_checkups=yes|no  allow_actions=yes|no
  set-key                save the key for the service (asked for, not shown)
  test                   check that the service answers
  models                 list the models the service offers
  ask "QUESTION"         ask the assistant
  checkups               list the PC check-ups
  checkup NAME           run one (no model needed)
  explain NAME           run a check-up and have the assistant explain it
  activity               what the assistant did or was refused
  undo                   put back the last change it made
  skills                 list the guides the assistant can read
  serve                  run the service (started by the desktop itself)
""")


class Remote:
    """The service, reached over D-Bus, with the same methods as Core."""

    NAMES = {
        "get_settings": "GetSettings", "set_settings": "SetSettings", "set_key": "SetKey", "test": "Test",
        "models": "Models", "new_conversation": "NewConversation", "ask": "Ask", "poll": "Poll",
        "cancel": "Cancel", "answer": "Answer", "messages": "Messages", "clear_history": "ClearHistory",
        "checkups": "Checkups", "run_checkup": "RunCheckup", "explain_checkup": "ExplainCheckup",
        "activity": "Activity", "undo": "Undo",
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
        if len(state["text"]) > shown:
            sys.stdout.write(state["text"][shown:])
            sys.stdout.flush()
            shown = len(state["text"])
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

        def yes_or_no(value):
            return _("yes") if value else _("no")

        if settings["kind"] == "off":
            print(_("The assistant is off. Nothing is sent anywhere."))
        else:
            address = settings["url"] or _("(no address yet)")
            if settings["kind"] == "online":
                print(_("Answers come from an online service: {address}").format(address=address))
            else:
                print(_("Answers come from another computer on the network: {address}").format(address=address))
            print(_("Model: {model}").format(model=settings["model"] or _("(none chosen)")))
            print(_("Key saved: {answer}").format(answer=yes_or_no(settings["has_key"])))
            print(_("Ready: {answer}").format(answer=yes_or_no(settings["configured"])))
        print(_("Check-up findings may be sent: {answer}").format(answer=yes_or_no(settings["share_checkups"])))
        print(_("Actions allowed: {answer}").format(answer=yes_or_no(settings["allow_actions"])))
        return 0
    if command == "set":
        changes = {}
        for item in rest:
            name, equals, value = item.partition("=")
            if not equals:
                print(_("Write {item} as NAME=VALUE.").format(item=item), file=sys.stderr)
                return 2
            changes[name] = boolean(value) if name in ("share_checkups", "allow_actions") else value
        result = core.set_settings(changes)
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

    print(USAGE, file=sys.stderr)
    return 2
