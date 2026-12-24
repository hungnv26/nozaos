"""The assistant speaks first (change plan 15e).

Now and then (a timer of the person's session) three of the PC check-ups
run by themselves: disk space, crashed apps, updates. When one of them
finds something worth a word, a notification offers help: "Take a look"
opens the assistant with that check-up, "Not now" does nothing, "Stop
these notices" switches the whole thing off (Settings > AI switches it on
again).

The rules:
- at most one notice a day, and not the same subject twice in a week;
- the check-ups run on this PC and nothing is sent anywhere: a model is
  only asked when the person asks it in the panel;
- off when the switch "notices" is off.

What was told, and when, is kept in notices.json beside the history.
"""

import json
import shutil
import subprocess
import time

from . import checkups, config
from .i18n import _

DAY = 24 * 3600
BETWEEN_NOTICES = DAY
SAME_SUBJECT = 7 * DAY
# An update that is downloaded and waits for a restart is told after this.
UPDATE_WAITS = 3 * DAY
# How long the notification is waited on for a click.
PATIENCE = 15 * 60
SUBJECTS = ("disk", "crashes", "updates")
# Seconds a notice stays on the screen; after that it waits in the list of
# notifications, where its buttons still work.
ON_SCREEN = 20
# Who the notice is from: the assistant's entry among the apps
# (nozaos-assistant.desktop). Without it the desktop shows the notice once
# and does not keep it in the list.
def sender():
    return ("--app-name", _("NozaOS Assistant"), "--icon", "dialog-messages",
            "--hint", "string:desktop-entry:nozaos-assistant")


def _path():
    return config.data_dir() / "notices.json"


def load():
    try:
        state = json.loads(_path().read_text())
    except (OSError, ValueError):
        state = {}
    if not isinstance(state, dict):
        state = {}
    told = state.get("told") if isinstance(state.get("told"), dict) else {}
    return {
        "last": state.get("last") if isinstance(state.get("last"), (int, float)) else 0,
        "told": {name: when for name, when in told.items() if name in SUBJECTS and isinstance(when, (int, float))},
        "update_seen": state.get("update_seen") if isinstance(state.get("update_seen"), (int, float)) else 0,
    }


def save(state):
    folder = config.data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    _path().write_text(json.dumps(state))


def pretended(subject):
    """A made-up finding, to try a notice without filling a disk."""
    if subject == "disk":
        return {"subject": "disk", "title": _("The disk is almost full"),
                "text": _("The disk is almost full: {free} free of {total}.").format(free="3.1 GB", total="233.2 GB")}
    if subject == "crashes":
        return {"subject": "crashes", "title": _("An app keeps crashing"), "text": checkups.crashed("example-app", 4)}
    if subject == "updates":
        return {"subject": "updates", "title": _("An update is waiting"),
                "text": _("An update has been waiting for a restart for {days} days.").format(days=5)}
    return None


def look(state, now, run=checkups.run_checkup):
    """Runs the check-ups and returns what is worth a notice, most pressing
    first. Changes `state` where something has to be remembered."""
    found = []
    for item in run("disk")["findings"]:
        if item["level"] == checkups.PROBLEM:
            found.append({"subject": "disk", "title": _("The disk is almost full"), "text": item["text"]})
            break
    for item in run("crashes")["findings"]:
        if item["level"] == checkups.PROBLEM:
            found.append({"subject": "crashes", "title": _("An app keeps crashing"), "text": item["text"]})
            break
    waiting = run("updates")["facts"].get("version_waiting_for_restart")
    if not waiting:
        state["update_seen"] = 0
    elif not state["update_seen"]:
        state["update_seen"] = now
    elif now - state["update_seen"] >= UPDATE_WAITS:
        days = int((now - state["update_seen"]) // DAY)
        found.append({"subject": "updates", "title": _("An update is waiting"),
                      "text": _("An update has been waiting for a restart for {days} days.").format(days=days)})
    return found


def choose(found, state, now):
    """The one finding to tell now, or None: one notice a day, and a
    subject not twice in a week."""
    if now - state["last"] < BETWEEN_NOTICES:
        return None
    for item in found:
        if now - state["told"].get(item["subject"], 0) >= SAME_SUBJECT:
            return item
    return None


def command_for(item):
    """The notification, as the command that shows it and waits for a click."""
    return ["notify-send", *sender(), "--expire-time", str(ON_SCREEN * 1000),
            "--action", "look=" + _("Take a look"), "--action", "later=" + _("Not now"),
            "--action", "stop=" + _("Stop these notices"),
            item["title"], item["text"] + "\n" + _("The assistant can help with this.")]


def show(item):
    """Shows the notice. Returns "look", "later", "stop" or "" (no click)."""
    if not shutil.which("notify-send"):
        return ""
    try:
        done = subprocess.run(command_for(item), capture_output=True, text=True, timeout=PATIENCE)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip()


def after(choice, item, open_panel):
    """Does what the click asked for."""
    if choice == "look":
        open_panel({"checkup": item["subject"]})
    elif choice == "stop":
        config.update({"notices": False})
        if shutil.which("notify-send"):
            subprocess.run(["notify-send", *sender(), _("These notices are switched off"),
                            _("Settings > AI switches them on again.")], capture_output=True, timeout=30, check=False)


def run(pretend="", dry_run=False, now=None, open_panel=None):
    """One round: look, and tell if there is something to tell. Returns a
    line that says what happened."""
    now = time.time() if now is None else now
    if not config.load()["notices"]:
        return _("Notices are switched off.")
    state = load()
    if pretend:
        item = pretended(pretend)
        if item is None:
            return _("Subjects: {names}").format(names=", ".join(SUBJECTS))
    else:
        found = look(state, now)
        item = choose(found, state, now)
        if item is None:
            save(state)
            return _("Nothing to tell.")
    shown = "  |  ".join([item["title"], item["text"], _("Take a look"), _("Not now"), _("Stop these notices")])
    if dry_run:
        return shown
    if not pretend:
        state["last"] = now
        state["told"][item["subject"]] = now
        save(state)
    if open_panel is None:
        from . import panel
        open_panel = panel.send
    after(show(item), item, open_panel)
    return shown
