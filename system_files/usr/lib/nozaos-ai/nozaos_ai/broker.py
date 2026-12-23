"""The permission broker: every action the model asks for goes through here.

The rules it keeps:
  - Only actions in actions.ACTIONS exist. Any other name is refused.
  - Arguments are checked against the action's schema before anything runs.
  - A change or an administrator action runs only after the user said yes
    to a question worded by NozaOS's own code, never by the model.
  - The one exception is the user's own choice (2026-12-24): an action marked
    "small" in actions.py, which today is set_setting alone (theme, Night
    Light, volume, mute), runs without the question unless the setting
    "ask_before_changes" is on. It is still checked, logged, shown to the
    user as a note, and can be put back. Nothing a model or a note says
    changes which actions are small: that is in actions.py.
  - Everything asked for, allowed or not, is written to the activity log.

A model never gets a shell, a file to write, or administrator rights.

What the person can read (the activity log, the answer to an undo) is in
the desktop's language. The few sentences only the model reads are English.
"""

from . import actions
from .actions import ActionError
from .i18n import _


def check_arguments(schema, arguments):
    """Returns a problem in words, or "" when the arguments fit the schema."""
    if not isinstance(arguments, dict):
        return _("The arguments have to be a set of named values.")
    properties = schema.get("properties", {})
    for name in arguments:
        if name not in properties:
            return _("There is no argument called {name}.").format(name=name)
    for name in schema.get("required", []):
        if name not in arguments:
            return _("The argument {name} is missing.").format(name=name)
    for name, value in arguments.items():
        if not isinstance(value, str):
            # Models often send numbers as numbers; accept those as text.
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                arguments[name] = str(value)
                value = arguments[name]
            else:
                return _("The argument {name} has to be text.").format(name=name)
        if len(value) > 300:
            return _("The argument {name} is too long.").format(name=name)
        choices = properties[name].get("enum")
        if choices and value not in choices:
            return _("{name} has to be one of: {choices}.").format(name=name, choices=", ".join(choices))
    return ""


def needs_a_yes(action, settings):
    """Whether the user has to say yes before this action runs."""
    if action["kind"] not in ("change", "admin"):
        return False
    if action["kind"] == "change" and action.get("small") and not settings.get("ask_before_changes", False):
        return False
    return True


class Broker:
    def __init__(self, history, ask):
        """ask(title, detail, kind) puts a question to the user and returns
        "yes", "no" or "timeout"."""
        self.history = history
        self.ask = ask
        # What was carried out through this broker, oldest first, for
        # whoever wants to know afterwards: {"action", "arguments", "kind",
        # "result"}. Refused, unanswered and failed requests are not in it.
        self.carried = []

    def offered(self, settings):
        """Names of the actions a model may ask for under these settings."""
        if not settings.get("allow_actions", True):
            return []
        return [name for name, action in actions.ACTIONS.items()
                if not action["needs"] or settings.get(action["needs"])]

    def tools(self, settings):
        """The offered actions, in the form the chat interface wants."""
        return [
            {"type": "function", "function": {
                "name": name,
                "description": actions.ACTIONS[name]["description"],
                "parameters": actions.ACTIONS[name]["parameters"],
            }}
            for name in self.offered(settings)
        ]

    def execute(self, name, arguments, settings, on_note=None):
        """Runs one action if it is allowed. Returns text for the model."""
        if name not in actions.ACTIONS or name not in self.offered(settings):
            self.history.log(str(name)[:80], _loggable(arguments), "unknown", "refused", _("not on the list of actions"))
            return "Refused: that is not something the assistant can do."
        action = actions.ACTIONS[name]
        problem = check_arguments(action["parameters"], arguments)
        if problem:
            self.history.log(name, _loggable(arguments), action["kind"], "refused", problem)
            return "Refused: " + problem

        decision = "allowed"
        if action["kind"] in ("change", "admin"):
            # Wording the question also checks the values (a theme that does
            # not exist, a volume of 400), so it is done even when the
            # question is not put: a bad value is refused before anything runs.
            try:
                title, detail = action["ask"](arguments)
            except ActionError as error:
                self.history.log(name, arguments, action["kind"], "refused", str(error))
                return "Refused: " + str(error)
        if needs_a_yes(action, settings):
            decision = self.ask(title, detail, action["kind"])
            if decision != "yes":
                self.history.log(name, arguments, action["kind"], decision, _("not done"))
                return "The user did not allow this. Do not ask again; tell them how to do it themselves if that helps."

        try:
            result, undo = action["run"](arguments)
        except ActionError as error:
            self.history.log(name, arguments, action["kind"], decision, _("failed: {problem}").format(problem=error))
            return "It did not work: " + str(error)
        self.history.log(name, arguments, action["kind"], decision, result, undo)
        self.carried.append({"action": name, "arguments": dict(arguments), "kind": action["kind"], "result": result})
        if on_note and action["kind"] != "read":
            on_note(result)
        elif on_note and name in ("open_app", "open_settings_page"):
            on_note(result)
        return result

    def undo(self):
        """Puts back the last change that can be put back."""
        entry = self.history.last_undo()
        if not entry:
            return False, _("There is nothing to undo.")
        step = entry["undo"]
        action = actions.ACTIONS.get(step.get("action"))
        if not action or check_arguments(action["parameters"], step.get("arguments")):
            self.history.clear_undo(entry["id"])
            return False, _("That change can no longer be undone.")
        try:
            result, _undo = action["run"](step["arguments"])
        except ActionError as error:
            return False, _("It could not be undone: {problem}").format(problem=error)
        self.history.clear_undo(entry["id"])
        self.history.log(step["action"], step["arguments"], action["kind"], "undo", result)
        return True, _("Undone: {result}").format(result=result)


def _loggable(arguments):
    """Arguments of a refused request, cut down so the log stays small."""
    if not isinstance(arguments, dict):
        return {"value": str(arguments)[:200]}
    return {str(name)[:40]: str(value)[:200] for name, value in list(arguments.items())[:8]}
