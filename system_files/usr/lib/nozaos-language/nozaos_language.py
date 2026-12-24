"""The language of an account, and of the whole PC, in one place.

A language on the desktop is not one switch. It is
  - the account's list of languages, and its formats for the clock, dates
    and numbers (~/.config/plasma-localerc);
  - the record the login screen reads (AccountsService);
  - Vietnamese typing;
and a sign-out before any of it shows. The assistant, Settings and the
first start all go through this program, so that no part is forgotten.

  nozaos-language list                 the languages NozaOS has texts for
  nozaos-language get                  what is set, as JSON
  nozaos-language set LANGUAGE         the language; the formats stay
  nozaos-language set-formats LANGUAGE the formats alone
  nozaos-language set-pc LANGUAGE      the whole PC: the login screen and new
                                       accounts. The system asks for an
                                       administrator's password
  nozaos-language typing               switches Vietnamese typing on, unless
                                       another way of typing was chosen
"""

import argparse
import json
import os
import pathlib
import subprocess
import sys

# Each language NozaOS has texts for: its own name for itself, the list of
# languages that shows it, and its formats. English goes through en@nozaos,
# the variant that carries NozaOS's names for KDE's apps (see
# /etc/xdg/plasma-workspace/env/nozaos-language.sh), and nothing follows it: a
# program without English texts of its own would otherwise come out in the
# next language of the list.
LANGUAGES = {
    "en": {"name": "English", "list": "en@nozaos:en_US", "locale": "en_US.UTF-8"},
    "vi": {"name": "Tiếng Việt", "list": "vi:en@nozaos:en_US", "locale": "vi_VN.UTF-8"},
}

FORMATS = ("LANG", "LC_ADDRESS", "LC_MEASUREMENT", "LC_MONETARY", "LC_NAME", "LC_NUMERIC", "LC_PAPER",
           "LC_TELEPHONE", "LC_TIME")

FCITX = "/usr/share/applications/org.fcitx.Fcitx5.desktop"
UNIKEY = "/usr/share/fcitx5/addon/unikey.conf"
# What an account types with when it types no Vietnamese.
SCREEN_KEYBOARD = "/usr/share/applications/org.kde.plasma.keyboard.desktop"

PROFILE = """[Groups/0]
Name=Default
Default Layout=us
DefaultIM=unikey

[Groups/0/Items/0]
Name=keyboard-us
Layout=

[Groups/0/Items/1]
Name=unikey
Layout=

[GroupOrder]
0=Default
"""


class Problem(Exception):
    """It could not be done; the message says what."""


def run(command, timeout=20):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Problem(f"{command[0]}: {error}") from error


def config():
    return pathlib.Path(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"))


def read(file, group, key):
    return run(["kreadconfig6", "--file", file, "--group", group, "--key", key]).stdout.strip()


def write(file, group, key, value, notify=False):
    done = run(["kwriteconfig6", *(["--notify"] if notify else []), "--file", file, "--group", group, "--key", key, value])
    if done.returncode != 0:
        raise Problem(done.stderr.strip() or f"{file} could not be written")


def code(text):
    """The language a list or a locale stands for: "vi" for "vi_VN.UTF-8",
    "en" for "en@nozaos:en_US" and for the bare "C"."""
    first = text.split(":")[0].split(".")[0].split("@")[0].split("_")[0]
    return "en" if first in ("", "C", "POSIX") else first


def pc_locale():
    try:
        lines = pathlib.Path(os.environ.get("NOZAOS_LOCALE_CONF") or "/etc/locale.conf").read_text(encoding="utf-8")
    except OSError:
        return "en_US.UTF-8"
    for line in lines.splitlines():
        if line.startswith("LANG="):
            return line[5:].strip().strip('"') or "en_US.UTF-8"
    return "en_US.UTF-8"


def formats_of(language):
    """The formats that go with a language. An English PC may be set to
    another English than the American one, which then knows better."""
    pc = pc_locale()
    if language == "en" and pc.startswith("en_"):
        return pc
    return LANGUAGES[language]["locale"]


def state():
    """What is set, and what this session is running with: the two differ
    from a change until the next sign-in."""
    now = os.environ
    formats = read("plasma-localerc", "Formats", "LC_TIME") or read("plasma-localerc", "Formats", "LANG") or pc_locale()
    language = code(read("plasma-localerc", "Translations", "LANGUAGE") or read("plasma-localerc", "Formats", "LANG") or pc_locale())
    language_now = code(now.get("LANGUAGE") or now.get("LC_ALL") or now.get("LC_MESSAGES") or now.get("LANG") or "")
    formats_now = now.get("LC_ALL") or now.get("LC_TIME") or now.get("LANG") or "C"
    return {
        "language": language,
        "formats": formats.split(".")[0],
        "formats_follow": formats == formats_of(language) if language in LANGUAGES else True,
        "pc": code(pc_locale()),
        "typing": "fcitx" in read("kwinrc", "Wayland", "InputMethod"),
        "sign_out_needed": language != language_now or formats.split(".")[0] != formats_now.split(".")[0],
    }


def known(language):
    if language not in LANGUAGES:
        raise Problem(f"NozaOS has no texts for \"{language}\"; it has: {', '.join(LANGUAGES)}")
    return language


def set_formats(locale):
    # Every one of them: a single LANG would leave the rest to whatever the
    # PC's own settings say.
    for name in FORMATS:
        write("plasma-localerc", "Formats", name, locale)


def set_login_record(language):
    """The list the login screen reads. Not worth stopping for: the desktop
    itself does not need it."""
    path = f"/org/freedesktop/Accounts/User{os.getuid()}"
    wanted = [LANGUAGES[language]["locale"]] + [entry["locale"] for key, entry in LANGUAGES.items() if key != language]
    try:
        done = run(["busctl", "--timeout=10", "call", "org.freedesktop.Accounts", path, "org.freedesktop.Accounts.User",
                    "SetLanguages", "as", str(len(wanted)), *wanted])
    except Problem as error:
        print(f"login record: {error}", file=sys.stderr)
        return
    if done.returncode != 0:
        print(f"login record: {done.stderr.strip()}", file=sys.stderr)


def typing_on():
    """Vietnamese typing for this account. True if it is on afterwards or
    the person types another way, which is left alone."""
    if not (os.path.isfile(FCITX) and os.path.isfile(UNIKEY)):
        return False
    current = read("kwinrc", "Wayland", "InputMethod")
    if current and not current.endswith("/org.kde.plasma.keyboard.desktop"):
        return True
    folder = config() / "fcitx5"
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "profile").exists():
        (folder / "profile").write_text(PROFILE, encoding="utf-8")
    if not (folder / "config").exists():
        (folder / "config").write_text("[Behavior]\nActiveByDefault=True\n", encoding="utf-8")
    # "notify" tells the window manager, which starts the typing method at
    # once; without it the change waits for the next sign-in.
    write("kwinrc", "Wayland", "InputMethod", FCITX, notify=True)
    return True


def typing_off():
    """Back to the plain keyboard, so that English words do not come out with
    Vietnamese marks. Only when Vietnamese is all there is to it: a person
    who also types Japanese keeps their own set-up."""
    if "fcitx" not in read("kwinrc", "Wayland", "InputMethod"):
        return
    try:
        lines = (config() / "fcitx5" / "profile").read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    group, methods = "", []
    for line in lines:
        if line.startswith("["):
            group = line
        elif "/Items/" in group and line.startswith("Name="):
            methods.append(line[5:].strip())
    if all(name == "unikey" or name.startswith("keyboard-") for name in methods):
        write("kwinrc", "Wayland", "InputMethod", SCREEN_KEYBOARD, notify=True)


def set_language(language):
    known(language)
    if not read("plasma-localerc", "Formats", "LANG"):
        # Nothing of its own yet: the account has the PC's formats, and
        # keeps them, now that the language alone changes.
        set_formats(pc_locale())
    write("plasma-localerc", "Translations", "LANGUAGE", LANGUAGES[language]["list"])
    set_login_record(language)
    if language == "vi":
        typing_on()
    else:
        typing_off()


def set_pc(language):
    # The system's own service asks for the password, in its own window.
    done = run(["localectl", "set-locale", f"LANG={LANGUAGES[known(language)]['locale']}"], timeout=150)
    if done.returncode != 0:
        raise Problem(done.stderr.strip() or "the PC's language was not changed")


def main(arguments=None):
    parser = argparse.ArgumentParser(prog="nozaos-language", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("list", "get", "set", "set-formats", "set-pc", "typing"))
    parser.add_argument("language", nargs="?")
    parser.add_argument("--formats", action="store_true", help="with set: the formats of that language too")
    given = parser.parse_args(arguments)
    if given.what.startswith("set") and not given.language:
        parser.error("which language?")
    try:
        if given.what == "list":
            for key, entry in LANGUAGES.items():
                print(f"{key}\t{entry['name']}")
        elif given.what == "get":
            print(json.dumps(state()))
        elif given.what == "set":
            set_language(given.language)
            if given.formats:
                set_formats(formats_of(given.language))
        elif given.what == "set-formats":
            set_formats(formats_of(known(given.language)))
        elif given.what == "set-pc":
            set_pc(given.language)
        elif not typing_on():
            return 1
    except Problem as problem:
        print(f"nozaos-language: {problem}", file=sys.stderr)
        return 1
    return 0
