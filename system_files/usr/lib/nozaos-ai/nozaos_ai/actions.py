"""The fixed list of things the assistant can do on the PC.

Each action says what kind it is:
  read    looks something up or opens a window; runs at once
  change  changes something of the user's own; needs their yes first
  admin   needs administrator rights; needs their yes, and then the
          system's own password dialog, through nozaos-ai-helper

An action has a schema for its arguments (checked before anything runs),
a function that words the question put to the user, and a function that
does the work and returns (result, undo). Nothing outside this list can
be run: broker.py refuses any other name.
"""

import configparser
import os
import pathlib
import shutil
import subprocess
import time

from . import checkups, skills

HELPER = "/usr/libexec/nozaos-ai-helper"

THEMES = {"light": "org.nozaos.light.desktop", "dark": "org.nozaos.dark.desktop"}

# Friendly names for pages of the Settings app. Only these can be opened.
SETTINGS_PAGES = {
    "display": "kcm_kscreen",
    "network": "kcm_networkmanagement",
    "wifi": "kcm_networkmanagement",
    "bluetooth": "kcm_bluetooth",
    "sound": "kcm_pulseaudio",
    "printers": "kcm_printer_manager",
    "mouse": "kcm_mouse",
    "touchpad": "kcm_touchpad",
    "keyboard": "kcm_keyboard",
    "shortcuts": "kcm_keys",
    "power": "kcm_powerdevilprofilesconfig",
    "themes": "kcm_lookandfeel",
    "colors": "kcm_colors",
    "wallpaper": "kcm_wallpaper",
    "fonts": "kcm_fonts",
    "night_light": "kcm_nightlight",
    "notifications": "kcm_notifications",
    "date_and_time": "kcm_clock",
    "language_and_region": "kcm_regionandlang",
    "default_apps": "kcm_componentchooser",
    "startup_apps": "kcm_autostart",
    "users": "kcm_users",
    "screen_lock": "kcm_screenlocker",
    "about": "kcm_about-distro",
    "update": "kcm_nozaos_update",
    "windows_apps": "kcm_nozaos_windowsapps",
    "accounts": "kcm_nozaos_accounts",
    "gaming": "kcm_nozaos_gaming",
    "ai": "kcm_nozaos_ai",
}

SERVICES = {
    "NetworkManager": "the network service",
    "bluetooth": "the Bluetooth service",
    "cups": "the printing service",
}


class ActionError(Exception):
    """The action could not be done. The message is for the user and the model."""


def _run(command, timeout=15):
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as error:
        raise ActionError("That took too long and was stopped.") from error
    except OSError as error:
        raise ActionError(f"{command[0]} is not available on this PC.") from error
    return done


def _start(command):
    """Starts a program and leaves it running on its own."""
    try:
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as error:
        raise ActionError(f"{command[0]} is not available on this PC.") from error


# -- settings ---------------------------------------------------------------
def _read_setting(name):
    if name == "theme":
        package = _run(["kreadconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", "LookAndFeelPackage"]).stdout.strip()
        for label, theme in THEMES.items():
            if package == theme:
                return label
        return package or "light"
    if name == "night_light":
        active = _run(["kreadconfig6", "--file", "kwinrc", "--group", "NightColor", "--key", "Active"]).stdout.strip()
        return "on" if active == "true" else "off"
    if name in ("volume", "mute"):
        words = _run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]).stdout.split()
        if len(words) < 2:
            raise ActionError("No sound output was found.")
        if name == "mute":
            return "on" if "[MUTED]" in words else "off"
        return str(round(float(words[1]) * 100))
    raise ActionError(f"There is no setting called {name}.")


def _write_setting(name, value):
    if name == "theme":
        done = _run(["plasma-apply-lookandfeel", "--apply", THEMES[value]], timeout=40)
        if done.returncode != 0:
            raise ActionError("The theme could not be changed.")
    elif name == "night_light":
        _run(["kwriteconfig6", "--file", "kwinrc", "--group", "NightColor", "--key", "Active", "true" if value == "on" else "false"])
        # Tells the window manager to read its settings again; it keeps running.
        _run(["busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure"])
    elif name == "volume":
        _run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{int(value)}%"])
    elif name == "mute":
        _run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if value == "on" else "0"])


def _check_setting_value(name, value):
    value = str(value).strip().lower().rstrip("%")
    if name == "theme" and value in THEMES:
        return value
    if name in ("night_light", "mute") and value in ("on", "off"):
        return value
    if name == "volume" and value.isdigit() and 0 <= int(value) <= 100:
        return value
    allowed = {"theme": "light or dark", "night_light": "on or off", "mute": "on or off", "volume": "a number from 0 to 100"}
    raise ActionError(f"{name} can be {allowed.get(name, 'nothing')}, not {value}.")


SETTING_WORDS = {"theme": "the theme", "night_light": "Night Light", "volume": "the volume", "mute": "mute"}


def get_setting(arguments):
    words = SETTING_WORDS[arguments["name"]]
    return f"{words[0].upper()}{words[1:]} is {_read_setting(arguments['name'])}", None


def set_setting(arguments):
    name = arguments["name"]
    value = _check_setting_value(name, arguments["value"])
    before = _read_setting(name)
    _write_setting(name, value)
    undo = {"action": "set_setting", "arguments": {"name": name, "value": before}} if before != value else None
    words = SETTING_WORDS[name]
    return f"{words[0].upper()}{words[1:]} is now {value} (it was {before})", undo


def ask_set_setting(arguments):
    name = arguments["name"]
    value = _check_setting_value(name, arguments["value"])
    if name == "theme":
        return f"Switch to the {value} theme?", "Changes the colours of windows, the taskbar and apps."
    if name == "night_light":
        return f"Turn Night Light {value}?", "Night Light makes the screen warmer in the evening."
    if name == "volume":
        return f"Set the volume to {value}%?", ""
    return f"Turn mute {value}?", ""


# -- apps and Settings pages ---------------------------------------------------
def _app_folders():
    data = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return [
        pathlib.Path(data) / "applications",
        pathlib.Path(data) / "flatpak/exports/share/applications",
        pathlib.Path("/var/lib/flatpak/exports/share/applications"),
        pathlib.Path("/usr/local/share/applications"),
        pathlib.Path("/usr/share/applications"),
    ]


def installed_apps():
    """{name shown in the start menu: path of its .desktop file}"""
    apps = {}
    for folder in _app_folders():
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.desktop")):
            parser = configparser.RawConfigParser(strict=False, interpolation=None)
            parser.optionxform = str
            try:
                parser.read(path, encoding="utf-8")
                entry = parser["Desktop Entry"]
            except (configparser.Error, KeyError, OSError, UnicodeDecodeError):
                continue
            if entry.get("Type", "Application") != "Application" or entry.get("NoDisplay", "false").lower() == "true":
                continue
            name = entry.get("Name", "").strip()
            if name and name not in apps:
                apps[name] = str(path)
    return apps


def _find_app(wanted):
    apps = installed_apps()
    wanted = wanted.strip().lower()
    if not wanted:
        raise ActionError("No app name was given.")
    exact = [name for name in apps if name.lower() == wanted]
    partial = [name for name in apps if wanted in name.lower()]
    matches = exact or partial
    if not matches:
        raise ActionError(f"No installed app is called {wanted}. The Store can install apps.")
    if len(matches) > 1 and not exact:
        raise ActionError("More than one app matches: " + ", ".join(sorted(matches)[:8]) + ".")
    return matches[0], apps[matches[0]]


def open_app(arguments):
    name, path = _find_app(arguments["name"])
    # Started with no arguments at all, exactly as from the start menu.
    _start(["gio", "launch", path])
    return f"Opened {name}", None


def open_settings_page(arguments):
    page = arguments["page"]
    if page not in SETTINGS_PAGES:
        raise ActionError("Pages that can be opened: " + ", ".join(sorted(SETTINGS_PAGES)) + ".")
    _start(["systemsettings", SETTINGS_PAGES[page]])
    return f"Opened Settings at {page.replace('_', ' ')}", None


# -- files -------------------------------------------------------------------
def find_files(arguments):
    query = arguments["query"].strip().lower()
    if len(query) < 2:
        raise ActionError("The name to look for has to be at least two letters.")
    home = os.path.expanduser("~")
    found, deadline = [], time.monotonic() + 6
    for folder, subfolders, files in os.walk(home):
        # Hidden folders hold programs' own data, not the user's documents.
        subfolders[:] = [name for name in subfolders if not name.startswith(".")]
        for name in files:
            if query in name.lower():
                found.append(os.path.join(folder, name).replace(home, "~", 1))
        if len(found) >= 20 or time.monotonic() > deadline:
            break
    if not found:
        return f"No file with {query} in its name was found in the home folder.", None
    return "\n".join(found[:20]), None


# -- check-ups and skills ---------------------------------------------------------
def run_checkup(arguments):
    try:
        result = checkups.run_checkup(arguments["name"])
    except KeyError as error:
        raise ActionError("Check-ups: " + ", ".join(checkups.CHECKUPS) + ".") from error
    import json
    return json.dumps({"findings": result["findings"], "facts": result["facts"]}), None


def read_skill(arguments):
    found = skills.load()
    if arguments["name"] not in found:
        raise ActionError("Skills: " + ", ".join(sorted(found)) + ".")
    return found[arguments["name"]]["text"], None


# -- updates and services ------------------------------------------------------------
def install_updates(_arguments):
    if not shutil.which("rpm-ostree"):
        raise ActionError("This PC does not use NozaOS system updates.")
    # Runs on its own, since a download can take many minutes.
    done = _run(["systemd-run", "--user", "--collect", "--unit", "nozaos-ai-update", "rpm-ostree", "upgrade"])
    if done.returncode != 0:
        raise ActionError("An update is already being downloaded, or it could not be started.")
    return "The update is downloading in the background. It starts the next time the PC restarts.", None


def restart_service(arguments):
    name = arguments["name"]
    if name not in SERVICES:
        raise ActionError("Only these can be restarted: " + ", ".join(SERVICES) + ".")
    done = _run(["pkexec", HELPER, "restart-service", name], timeout=150)
    if done.returncode in (126, 127):
        raise ActionError("It was not allowed: the password was not given.")
    if done.returncode != 0:
        raise ActionError(f"{SERVICES[name].capitalize()} could not be restarted.")
    return f"Restarted {SERVICES[name]}", None


def _string(description, choices=None):
    schema = {"type": "string", "description": description}
    if choices:
        schema["enum"] = list(choices)
    return schema


def _action(kind, description, properties, run, ask=None, needs=None):
    return {
        "kind": kind,
        "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False},
        "run": run,
        "ask": ask,
        # A setting that has to be on for the action to be offered at all.
        "needs": needs,
    }


ACTIONS = {
    "run_checkup": _action(
        "read", "Run one of the PC check-ups and get its findings.",
        {"name": _string("Which check-up.", checkups.CHECKUPS)}, run_checkup, needs="share_checkups"),
    "read_skill": _action(
        "read", "Read a guide about how NozaOS works before answering a question it covers.",
        {"name": _string("The guide's name.")}, read_skill),
    "find_files": _action(
        "read", "Look for files in the user's home folder by part of their name.",
        {"query": _string("Part of the file name.")}, find_files),
    "get_setting": _action(
        "read", "Read one setting.",
        {"name": _string("Which setting.", SETTING_WORDS)}, get_setting),
    "open_app": _action(
        "read", "Open an installed app, as from the start menu.",
        {"name": _string("The app's name as the start menu shows it, for example Files or Firefox.")}, open_app),
    "open_settings_page": _action(
        "read", "Open the Settings app at a page.",
        {"page": _string("Which page.", sorted(SETTINGS_PAGES))}, open_settings_page),
    "set_setting": _action(
        "change", "Change one setting: theme (light, dark), night_light (on, off), volume (0 to 100), mute (on, off). The user is asked first.",
        {"name": _string("Which setting.", SETTING_WORDS), "value": _string("The new value.")}, set_setting, ask=ask_set_setting),
    "install_updates": _action(
        "change", "Download waiting system updates. They start at the next restart. The user is asked first.",
        {}, install_updates,
        ask=lambda _arguments: ("Download system updates now?", "They are installed next to the running system and start the next time the PC restarts.")),
    "restart_service": _action(
        "admin", "Restart a system service that has stopped working. The user is asked first and has to give their password.",
        {"name": _string("Which service.", SERVICES)}, restart_service,
        ask=lambda arguments: (f"Restart {SERVICES.get(arguments['name'], arguments['name'])}?",
                               "Connections that use it drop for a few seconds.")),
}
