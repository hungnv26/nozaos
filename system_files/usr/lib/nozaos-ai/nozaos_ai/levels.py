"""How much the assistant may do on its own: the level of control.

  1  Ask every time   every change waits for the person's yes
  2  Balanced         a small change to the person's own settings is made
                      without the question; updates and services ask
  3  Free hand        nothing asks, and the three services restart without
                      a password
  4  Full control     as 3, and the actions that exist only at this level

The level is not one of the assistant's own settings. It is kept in a file
only an administrator can write, one per person, so that nothing the
assistant can do with its ordinary actions raises it: going up to 3 or 4
takes the person's password, through /usr/libexec/nozaos-ai-level. Going
down, or between 1 and 2, takes none (/usr/libexec/nozaos-ai-level-lower).
"""

import json
import os
import pathlib
import subprocess

from . import config
from .i18n import _

LEVELS = (1, 2, 3, 4)
DEFAULT = 2
# From this level on a new one needs the person's password.
PASSWORD_FROM = 3

RAISE = "/usr/libexec/nozaos-ai-level"
LOWER = "/usr/libexec/nozaos-ai-level-lower"


def names():
    return {
        1: _("Ask every time"),
        2: _("Balanced"),
        3: _("Free hand"),
        4: _("Full control"),
    }


def about():
    return {
        1: _("The assistant asks before every change."),
        2: _("The assistant changes the theme, Night Light and the volume without asking. "
             "It asks before it downloads updates or restarts a service."),
        3: _("The assistant does everything on its list without asking, and restarts the network, "
             "Bluetooth and printing services without your password."),
        4: _("The assistant can do anything you could do on this PC, and administrator work, without asking."),
    }


def folder():
    return pathlib.Path(os.environ.get("NOZAOS_AI_LEVEL_DIR", "/etc/nozaos-ai/level"))


def _from_before():
    """The level for someone who has none yet. For one day (2026-12-24) the
    choice was a switch among the settings: "ask before changing a setting".
    Switched on, it is level 1."""
    try:
        stored = json.loads((config.config_dir() / "settings.json").read_text())
    except (OSError, ValueError):
        return DEFAULT
    if isinstance(stored, dict) and stored.get("ask_before_changes") is True:
        return 1
    return DEFAULT


def current():
    try:
        text = (folder() / str(os.getuid())).read_text().strip()
    except OSError:
        return _from_before()
    if text.isdigit() and int(text) in LEVELS:
        return int(text)
    # A file that makes no sense counts as the default, never as more.
    return DEFAULT


def clamp(value):
    """A level out of whatever a caller passed; anything odd is the default."""
    try:
        level = int(value)
    except (TypeError, ValueError):
        return DEFAULT
    return level if level in LEVELS else DEFAULT


def change(wanted):
    """Sets the level. Returns (done, what to tell the person)."""
    if type(wanted) is not int or wanted not in LEVELS:
        return False, _("The level has to be 1, 2, 3 or 4.")
    now = current()
    if wanted == now and (folder() / str(os.getuid())).exists():
        return True, _("The level is {level}: {name}.").format(level=wanted, name=names()[wanted])
    if wanted < PASSWORD_FROM or wanted < now:
        command = ["pkexec", LOWER, str(wanted)]
    else:
        command = ["pkexec", RAISE, "raise", str(wanted)]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=150, check=False)
    except subprocess.TimeoutExpired:
        return False, _("That took too long and was stopped.")
    except OSError:
        return False, _("{command} is not available on this PC.").format(command=command[0])
    if done.returncode in (126, 127):
        return False, _("It was not allowed: the password was not given.")
    if done.returncode != 0 or current() != wanted:
        return False, _("The level could not be changed.")
    return True, _("The level is {level}: {name}.").format(level=wanted, name=names()[wanted])
