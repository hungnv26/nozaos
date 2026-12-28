"""Settings, kept per user in ~/.config/nozaos-ai/settings.json.

The API key is not kept here: see keys.py.
"""

import json
import os
import pathlib

from . import local
from .i18n import _

KINDS = ("off", "online", "network", "local")

DEFAULTS = {
    # "off": no model. "online": a service on the internet, https only.
    # "network": another computer on the user's own network.
    # "local": a model on this PC (local.py). The address and the model below
    # are then not used, but kept for when the person goes back.
    "kind": "off",
    # Address of an OpenAI-compatible service, ending in /v1.
    "url": "",
    "model": "",
    # May the findings of a PC check-up be sent to the provider?
    "share_checkups": False,
    # May the assistant use actions (open apps, change settings, find files)?
    "allow_actions": True,
    # How much the assistant does without asking is not here: it is the
    # level of control, kept where only an administrator can write. See
    # levels.py.
    # May the assistant keep notes about what worked on this PC, and read
    # them again later? Off: no note is written and none is read. See notes.py.
    "keep_notes": True,
    # May the assistant look at the PC now and then and offer help in a
    # notification (a full disk, an app that keeps crashing, an update that
    # waits)? Nothing is sent anywhere for that. See notices.py.
    "notices": True,
    # Talking to the assistant (speech.py), on PCs that can do it: send what
    # was heard at once, instead of showing it first; and read the answers to
    # spoken questions aloud.
    "speech_send": False,
    "speech_answers": False,
}


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return pathlib.Path(base) / "nozaos-ai"


def data_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return pathlib.Path(base) / "nozaos-ai"


def load():
    settings = dict(DEFAULTS)
    try:
        stored = json.loads((config_dir() / "settings.json").read_text())
    except (OSError, ValueError):
        stored = {}
    if not isinstance(stored, dict):
        # A damaged file that still parses, such as "[]", counts as no file.
        stored = {}
    for name, default in DEFAULTS.items():
        if isinstance(stored.get(name), type(default)):
            settings[name] = stored[name]
    if settings["kind"] not in KINDS:
        settings["kind"] = "off"
    return settings


def save(settings):
    folder = config_dir()
    folder.mkdir(parents=True, exist_ok=True)
    clean = {name: settings.get(name, default) for name, default in DEFAULTS.items()}
    target = folder / "settings.json"
    # The switch of one day, "ask before changing a setting", is kept while
    # it says ask: levels.py reads it for someone who has chosen no level
    # yet, and dropping it here would quietly ask them less than they chose.
    try:
        before = json.loads(target.read_text())
    except (OSError, ValueError):
        before = {}
    if isinstance(before, dict) and before.get("ask_before_changes") is True:
        clean["ask_before_changes"] = True
    scratch = folder / "settings.json.new"
    scratch.write_text(json.dumps(clean, indent=2) + "\n")
    scratch.replace(target)
    return clean


def update(changes):
    """Applies the given settings and returns (settings, problem)."""
    settings = load()
    for name, value in changes.items():
        # A refused change returns what is really stored, not the half-made copy.
        if name not in DEFAULTS:
            return load(), _("There is no setting called {name}.").format(name=name)
        if not isinstance(value, type(DEFAULTS[name])):
            return load(), _("The value for {name} is of the wrong kind.").format(name=name)
        settings[name] = value
    if settings["kind"] not in KINDS:
        return load(), _("The kind has to be off, online or network.")
    if settings["kind"] == "local" and changes.get("kind") == "local" and not local.installed():
        return load(), _("The model is not on this PC yet. Download it first.")
    settings["url"] = settings["url"].strip()
    settings["model"] = settings["model"].strip()
    if settings["kind"] == "online" and settings["url"] and not settings["url"].lower().startswith("https://"):
        return load(), _("An online service has to have an address that starts with https://, so that what you send is encrypted.")
    return save(settings), ""


def configured(settings=None):
    settings = settings or load()
    if settings["kind"] == "local":
        return local.installed()
    return settings["kind"] != "off" and bool(settings["url"]) and bool(settings["model"])
