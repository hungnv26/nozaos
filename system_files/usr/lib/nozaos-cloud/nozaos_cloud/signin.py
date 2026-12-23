"""Signing in, through rclone.

rclone has a way for other programs to set a drive up: started with
--non-interactive it does one step, prints the next question as JSON and
ends; the answer goes back with --continue --state … --result … . The
questions that matter here:

    config_is_local        "use this PC's browser?"  Yes. rclone then opens
                           the provider's own sign-in page in the default
                           browser and waits for the browser to come back
                           to it on 127.0.0.1. The password is typed into
                           the provider's page; rclone gets a token, this
                           program gets neither.
    config_refresh_token   (connecting again) "replace the token?"  Yes.
    config_type            (OneDrive) which kind of place: "onedrive", a
                           person's own drive, personal or from work.
    config_driveid         (OneDrive) which drive. An account from work or
                           school can have several (its own drive and
                           document libraries); the person is asked.
    config_drive_ok        (OneDrive) "is this the drive?"  Yes.

Any other question gets the answer rclone itself would take, its default.
A question that wants a secret typed in is never answered: the set-up
stops instead.
"""

import contextlib
import json

from . import tools as running
from . import where, words

# How long the browser step may take. The person may have to find a phone
# for a code; after this long the sign-in is taken as given up.
SIGN_IN_LIMIT = 15 * 60
MOST_STEPS = 25


class Failed(Exception):
    """The set-up did not finish. problem is one of words.*."""

    def __init__(self, problem):
        super().__init__(problem)
        self.problem = problem


def preferred(choices):
    """Of several drives, the one to offer first: a person's own drive
    before a shared library. choices are (id, "Name (kind)")."""
    for kind in ("(personal)", "(business)"):
        for value, label in choices:
            if label.strip().endswith(kind):
                return value
    return choices[0][0]


def question(printed):
    """rclone's answer as (state, the question, error text)."""
    start = printed.find("{")
    if start < 0:
        raise Failed(words.OTHER)
    try:
        said = json.loads(printed[start:])
    except ValueError:
        raise Failed(words.OTHER) from None
    return said.get("State") or "", said.get("Option") or {}, said.get("Error") or ""


def answer_for(option, pick_drive):
    name = option.get("Name", "")
    if name in ("config_is_local", "config_refresh_token", "config_drive_ok"):
        return "true"
    if name == "config_type":
        return "onedrive"
    if name == "config_driveid":
        choices = [(str(example.get("Value", "")), str(example.get("Help", "")))
                   for example in option.get("Examples") or [] if example.get("Value")]
        if not choices:
            raise Failed(words.NO_DRIVE)
        if len(choices) == 1:
            return choices[0][0]
        picked = pick_drive(choices, preferred(choices)) if pick_drive else preferred(choices)
        if picked is None:
            raise running.Stopped()
        return picked
    if option.get("IsPassword") or option.get("Sensitive"):
        raise Failed(words.OTHER)
    default = option.get("DefaultStr")
    if default is None:
        default = option.get("Default")
        default = "" if default is None else ("true" if default is True else "false" if default is False else str(default))
    if not default and option.get("Required"):
        raise Failed(words.OTHER)
    return default


def set_up(tools, name, backend="", options=(), pick_drive=None, browser=None):
    """Sets a drive up in rclone's file, or signs an existing one in again
    when no backend is given.

    pick_drive(choices, preferred) is asked when the account has several
    drives and returns the id of one, or None to stop. browser() is a
    context manager held while rclone waits for the browser; what it gives
    is asked now and then whether the person wants to stop waiting.

    Raises Failed or tools.Stopped; the caller clears up after either.
    """
    conf = ["--non-interactive", "--config", str(where.rclone_conf())]
    first = ["rclone", "config", "create", name, backend, *options] if backend else ["rclone", "config", "update", name]
    if not tools.dry_run:
        where.keep_private()
    try:
        code, printed, errors = tools.run(first + conf)
        if tools.dry_run:
            tools.say("# then, for each question rclone asks:")
            tools.say(f"#   rclone config update {name} --continue --state STATE --result ANSWER "
                      f"--non-interactive --config {where.rclone_conf()}")
            return
        seen = set()
        for _step in range(MOST_STEPS):
            if code != 0:
                raise Failed(words.MISSING if code == running.MISSING else words.classify(errors) or words.OTHER)
            state, option, error = question(printed)
            if error:
                # rclone asks again after a fault of its own ("Failed to
                # query available drives: …"); asking in a circle helps nobody.
                raise Failed(words.classify(error) or words.OTHER)
            if not state:
                return
            asked = (state, option.get("Name", ""))
            if asked in seen:
                raise Failed(words.OTHER)
            seen.add(asked)
            answer = answer_for(option, pick_drive)
            command = ["rclone", "config", "update", name, *options, "--continue", "--state", state,
                       "--result", answer] + conf
            if option.get("Name") == "config_is_local":
                with (browser() if browser else contextlib.nullcontext()) as stop:
                    code, printed, errors = tools.run(command, stop=stop, limit=SIGN_IN_LIMIT)
                if code == running.TOO_LONG:
                    raise running.Stopped()
            else:
                code, printed, errors = tools.run(command)
        raise Failed(words.OTHER)
    finally:
        if not tools.dry_run:
            where.keep_private()


def forget(tools, name):
    """Takes a drive, and with it its token, out of rclone's file."""
    code, _printed, _errors = tools.run(["rclone", "config", "delete", name, "--config", str(where.rclone_conf())])
    if not tools.dry_run:
        where.keep_private()
    return code == 0


def known(tools):
    """The drives in rclone's file, or None when rclone could not say."""
    if not where.rclone_conf().exists():
        return []
    code, printed, _errors = tools.run(["rclone", "listremotes", "--config", str(where.rclone_conf())], changes=False)
    if code != 0:
        return None
    return [line.strip().rstrip(":") for line in printed.splitlines() if line.strip()]
