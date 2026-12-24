"""The fixed list of things the assistant can do on the PC.

Each action says what kind it is:
  read    looks something up or opens a window; runs at once
  change  changes something of the user's own
  admin   needs administrator rights, through nozaos-ai-helper

Whether a change or an administrator action waits for the person's yes, and
for their password, depends on the level of control they chose: see
levels.py and broker.py.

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
from .i18n import _, language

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

# What each page is called in the sentence that says it was opened.
PAGE_WORDS = {
    "display": _("display"),
    "network": _("network"),
    "wifi": _("wifi"),
    "bluetooth": _("bluetooth"),
    "sound": _("sound"),
    "printers": _("printers"),
    "mouse": _("mouse"),
    "touchpad": _("touchpad"),
    "keyboard": _("keyboard"),
    "shortcuts": _("shortcuts"),
    "power": _("power"),
    "themes": _("themes"),
    "colors": _("colors"),
    "wallpaper": _("wallpaper"),
    "fonts": _("fonts"),
    "night_light": _("night light"),
    "notifications": _("notifications"),
    "date_and_time": _("date and time"),
    "language_and_region": _("language and region"),
    "default_apps": _("default apps"),
    "startup_apps": _("startup apps"),
    "users": _("users"),
    "screen_lock": _("screen lock"),
    "about": _("about"),
    "update": _("update"),
    "windows_apps": _("windows apps"),
    "accounts": _("accounts"),
    "gaming": _("gaming"),
    "ai": _("ai"),
}

# The services that can be restarted, and what is said about each: the
# question before, the result, and the result when it did not work.
SERVICES = {
    "NetworkManager": (
        _("Restart the network service?"),
        _("Restarted the network service"),
        _("The network service could not be restarted."),
    ),
    "bluetooth": (
        _("Restart the Bluetooth service?"),
        _("Restarted the Bluetooth service"),
        _("The Bluetooth service could not be restarted."),
    ),
    "cups": (
        _("Restart the printing service?"),
        _("Restarted the printing service"),
        _("The printing service could not be restarted."),
    ),
}


class ActionError(Exception):
    """The action could not be done. The message is for the user and the model."""


def _run(command, timeout=15):
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as error:
        raise ActionError(_("That took too long and was stopped.")) from error
    except OSError as error:
        raise ActionError(_("{command} is not available on this PC.").format(command=command[0])) from error
    return done


def _start(command):
    """Starts a program and leaves it running on its own."""
    try:
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as error:
        raise ActionError(_("{command} is not available on this PC.").format(command=command[0])) from error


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
            raise ActionError(_("No sound output was found."))
        if name == "mute":
            return "on" if "[MUTED]" in words else "off"
        return str(round(float(words[1]) * 100))
    raise ActionError(_("There is no setting called {name}.").format(name=name))


def _write_setting(name, value):
    if name == "theme":
        done = _run(["plasma-apply-lookandfeel", "--apply", THEMES[value]], timeout=40)
        if done.returncode != 0:
            raise ActionError(_("The theme could not be changed."))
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
    # The names and values here are the ones the model has to send, so a
    # translation keeps them as they are.
    allowed = {
        "theme": _("theme can be light or dark, not {value}."),
        "night_light": _("night_light can be on or off, not {value}."),
        "mute": _("mute can be on or off, not {value}."),
        "volume": _("volume can be a number from 0 to 100, not {value}."),
    }
    if name not in allowed:
        raise ActionError(_("There is no setting called {name}.").format(name=name))
    raise ActionError(allowed[name].format(value=value))


# What is said about each setting: when it is read, and after a change.
SETTING_WORDS = {
    "theme": (_("The theme is {value}"), _("The theme is now {value} (it was {before})")),
    "night_light": (_("Night Light is {value}"), _("Night Light is now {value} (it was {before})")),
    "volume": (_("The volume is {value}"), _("The volume is now {value} (it was {before})")),
    "mute": (_("Mute is {value}"), _("Mute is now {value} (it was {before})")),
}

# The values of settings as words in those sentences. A number, or a theme
# that is neither of NozaOS's two, is shown as it is.
VALUE_WORDS = {"light": _("light"), "dark": _("dark"), "on": _("on"), "off": _("off")}


def _words(value):
    return VALUE_WORDS.get(value, value)


def get_setting(arguments):
    name = arguments["name"]
    return SETTING_WORDS[name][0].format(value=_words(_read_setting(name))), None


def set_setting(arguments):
    name = arguments["name"]
    value = _check_setting_value(name, arguments["value"])
    before = _read_setting(name)
    _write_setting(name, value)
    undo = {"action": "set_setting", "arguments": {"name": name, "value": before}} if before != value else None
    return SETTING_WORDS[name][1].format(value=_words(value), before=_words(before)), undo


def ask_set_setting(arguments):
    name = arguments["name"]
    value = _check_setting_value(name, arguments["value"])
    if name == "theme":
        title = _("Switch to the dark theme?") if value == "dark" else _("Switch to the light theme?")
        return title, _("Changes the colours of windows, the taskbar and apps.")
    if name == "night_light":
        title = _("Turn Night Light on?") if value == "on" else _("Turn Night Light off?")
        return title, _("Night Light makes the screen warmer in the evening.")
    if name == "volume":
        return _("Set the volume to {value}%?").format(value=value), ""
    return (_("Turn mute on?") if value == "on" else _("Turn mute off?")), ""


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


def _entry(path):
    """The [Desktop Entry] part of a .desktop file, or None."""
    parser = configparser.RawConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    try:
        parser.read(path, encoding="utf-8")
        return parser["Desktop Entry"]
    except (configparser.Error, KeyError, OSError, UnicodeDecodeError):
        return None


def _local_name(entry):
    """An app's name in the desktop's language; empty on an English desktop
    and for an app with no name in that language."""
    if entry is None or language() == "en":
        return ""
    return entry.get(f"Name[{language()}]", "").strip()


def installed_apps():
    """{name: path of its .desktop file}. An app is listed under its English
    name and, on a desktop in another language, under its name in that
    language too, so that "Files" and "Tệp" both find it."""
    apps = {}
    for folder in _app_folders():
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.desktop")):
            entry = _entry(path)
            if entry is None:
                continue
            if entry.get("Type", "Application") != "Application" or entry.get("NoDisplay", "false").lower() == "true":
                continue
            name = entry.get("Name", "").strip()
            if name and name not in apps:
                apps[name] = str(path)
                local = _local_name(entry)
                if local:
                    apps.setdefault(local, str(path))
    return apps


def _find_app(wanted):
    apps = installed_apps()
    wanted = wanted.strip().lower()
    if not wanted:
        raise ActionError(_("No app name was given."))
    exact = [name for name in apps if name.lower() == wanted]
    partial = [name for name in apps if wanted in name.lower()]
    matches = exact or partial
    if not matches:
        raise ActionError(_("No installed app is called {name}. The Store can install apps.").format(name=wanted))
    # Two names of one app are one match.
    if len({apps[name] for name in matches}) > 1 and not exact:
        raise ActionError(_("More than one app matches: {names}.").format(names=", ".join(sorted(matches)[:8])))
    path = apps[matches[0]]
    # Named the way the start menu names it.
    return _local_name(_entry(path)) or matches[0], path


def open_app(arguments):
    name, path = _find_app(arguments["name"])
    # Started with no arguments at all, exactly as from the start menu.
    _start(["gio", "launch", path])
    return _("Opened {name}").format(name=name), None


def open_settings_page(arguments):
    page = arguments["page"]
    if page not in SETTINGS_PAGES:
        raise ActionError(_("Pages that can be opened: {pages}.").format(pages=", ".join(sorted(SETTINGS_PAGES))))
    _start(["systemsettings", SETTINGS_PAGES[page]])
    return _("Opened Settings at {page}").format(page=PAGE_WORDS.get(page, page.replace("_", " "))), None


# -- files -------------------------------------------------------------------
def find_files(arguments):
    query = arguments["query"].strip().lower()
    if len(query) < 2:
        raise ActionError(_("The name to look for has to be at least two letters."))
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
        return _("No file with {query} in its name was found in the home folder.").format(query=query), None
    return "\n".join(found[:20]), None


# -- check-ups and skills ---------------------------------------------------------
def run_checkup(arguments):
    try:
        result = checkups.run_checkup(arguments["name"])
    except KeyError as error:
        raise ActionError(_("Check-ups: {names}.").format(names=", ".join(checkups.CHECKUPS))) from error
    import json
    return json.dumps({"findings": result["findings"], "facts": result["facts"]}), None


def read_skill(arguments):
    found = skills.load()
    if arguments["name"] not in found:
        raise ActionError(_("Skills: {names}.").format(names=", ".join(sorted(found))))
    return found[arguments["name"]]["text"], None


# -- updates and services ------------------------------------------------------------
def install_updates(_arguments):
    if not shutil.which("rpm-ostree"):
        raise ActionError(_("This PC does not use NozaOS system updates."))
    # Runs on its own, since a download can take many minutes.
    done = _run(["systemd-run", "--user", "--collect", "--unit", "nozaos-ai-update", "rpm-ostree", "upgrade"])
    if done.returncode != 0:
        raise ActionError(_("An update is already being downloaded, or it could not be started."))
    return _("The update is downloading in the background. It starts the next time the PC restarts."), None


def _service_words(name):
    if name not in SERVICES:
        raise ActionError(_("Only these can be restarted: {names}.").format(names=", ".join(SERVICES)))
    return SERVICES[name]


def restart_service(arguments):
    name = arguments["name"]
    _question, restarted, not_restarted = _service_words(name)
    done = _run(["pkexec", HELPER, "restart-service", name], timeout=150)
    if done.returncode in (126, 127):
        raise ActionError(_("It was not allowed: the password was not given."))
    if done.returncode != 0:
        raise ActionError(not_restarted)
    return restarted, None


def ask_restart_service(arguments):
    return _service_words(arguments["name"])[0], _("Connections that use it drop for a few seconds.")


def ask_install_updates(_arguments):
    return (_("Download system updates now?"),
            _("They are installed next to the running system and start the next time the PC restarts."))


def _string(description, choices=None):
    schema = {"type": "string", "description": description}
    if choices:
        schema["enum"] = list(choices)
    return schema


def _action(kind, description, properties, run, ask=None, needs=None, small=False, level=1):
    return {
        # The lowest level of control (levels.py) at which the action exists.
        "level": level,
        "kind": kind,
        "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False},
        "run": run,
        "ask": ask,
        # A setting that has to be on for the action to be offered at all.
        "needs": needs,
        # A change small enough to be made without a question at level 2:
        # it touches only the person's own desktop and can be put back. See
        # broker.py.
        "small": small,
    }


ACTIONS = {
    "run_checkup": _action(
        "read", "Measure this PC and get the findings. disk: free space and what takes the most room. "
        "slow_pc: memory, the processor and the busiest programs. wifi: the network and the internet connection. "
        "crashes: apps that crashed in the last week. updates: the version in use and whether an update is waiting. "
        "Call it before answering a question about any of these, in whatever language it is asked.",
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
        "change", "Change one setting: theme (light, dark), night_light (on, off), volume (0 to 100), mute (on, off). The user may be asked first.",
        {"name": _string("Which setting.", SETTING_WORDS), "value": _string("The new value.")}, set_setting, ask=ask_set_setting,
        small=True),
    "install_updates": _action(
        "change", "Download waiting system updates. They start at the next restart. The user is asked first.",
        {}, install_updates, ask=ask_install_updates),
    "restart_service": _action(
        "admin", "Restart a system service that has stopped working. The user is asked first and has to give their password.",
        {"name": _string("Which service.", SERVICES)}, restart_service, ask=ask_restart_service),
}
