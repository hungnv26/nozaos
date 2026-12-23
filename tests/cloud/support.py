"""What the tests of "Cloud drives" share.

Importing this module is the first thing every test file does. It points
the home folder at a throwaway place and keeps the program's texts in
English. CloudTestCase then gives each test a home folder of its own and
puts stand-ins for rclone, systemctl, journalctl, fusermount3, kdialog and
the programs that open windows first on PATH. The stand-ins (FAKE, below)
write down how they were called and act out just enough: rclone's
questions and its settings file, a unit that starts and stops, a table of
mounted folders. No test signs in anywhere, mounts anything or needs a
network.

Run the tests from the top of the repo:

    PYTHONPATH=system_files/usr/lib/nozaos-cloud python3 -m unittest discover -s tests/cloud -v
"""

import atexit
import json
import os
import pathlib
import shutil
import stat
import sys
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
COMMAND = REPO / "system_files" / "usr" / "bin" / "nozaos-cloud-drives"
LIBRARY = REPO / "system_files" / "usr" / "lib" / "nozaos-cloud"
UNIT = REPO / "system_files" / "usr" / "lib" / "systemd" / "user" / "nozaos-cloud@.service"
LAUNCHER = REPO / "system_files" / "usr" / "share" / "applications" / "nozaos-cloud-drives.desktop"

# What the made-up sign-in leaves in rclone's file. No output of the
# program may ever hold either.
TOKEN = "SECRET-TOKEN-4711"
ONE_TIME = "SECRET-STATE-0815"

# The sidebar file new accounts get, as in system_files/etc/skel.
NEW_PLACES = (REPO / "system_files" / "etc" / "skel" / ".local" / "share" / "user-places.xbel")

FAKE = r'''#!/usr/bin/env python3
"""A stand-in for rclone, systemctl, journalctl, fusermount3, kdialog and
the programs that open windows; which one, it tells by its own name."""
import json, os, re, sys, time

tool, args = os.path.basename(sys.argv[0]), sys.argv[1:]
box = os.environ["NOZAOS_FAKE"]
with open(os.path.join(box, "log.jsonl"), "a") as log:
    log.write(json.dumps([tool] + args) + "\n")
try:
    with open(os.path.join(box, "behaviour.json")) as file:
        behaviour = json.load(file)
except OSError:
    behaviour = {}


def load(name, default):
    try:
        with open(os.path.join(box, name)) as file:
            return json.load(file)
    except OSError:
        return default


def keep(name, value):
    with open(os.path.join(box, name), "w") as file:
        json.dump(value, file)


def home_folder(name):
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.environ["HOME"], ".config")
    with open(os.path.join(config, "nozaos-cloud", name + ".env")) as file:
        return os.path.join(os.environ["HOME"], re.search(r'NOZAOS_CLOUD_FOLDER="(.*)"', file.read()).group(1))


def mounts(change=None, folder=None):
    path = os.path.join(box, "mountinfo")
    try:
        with open(path) as file:
            lines = file.read().splitlines()
    except OSError:
        lines = []
    if change:
        written = folder.replace(" ", "\\040")
        lines = [line for line in lines if line.split()[4] != written]
        if change == "add":
            lines.append("36 35 0:99 / %s rw,nosuid,nodev - fuse.rclone remote: rw,user_id=1000" % written)
        with open(path, "w") as file:
            file.write("".join(line + "\n" for line in lines))
    return lines


# ---- rclone ---------------------------------------------------------------

def sections(conf):
    found, name = {}, None
    try:
        with open(conf) as file:
            for line in file.read().splitlines():
                if line.startswith("["):
                    name = line.strip("[]")
                    found[name] = {}
                elif " = " in line and name:
                    key, value = line.split(" = ", 1)
                    found[name][key] = value
    except OSError:
        pass
    return found


def write(conf, found):
    # The way rclone does it: a new file put in place of the old one. Its
    # permissions are too wide here on purpose; the program has to set them.
    with open(conf + ".new", "w") as file:
        for name, values in found.items():
            file.write("[%s]\n" % name + "".join("%s = %s\n" % pair for pair in values.items()) + "\n")
    os.chmod(conf + ".new", 0o644)
    os.replace(conf + ".new", conf)


def ask(state, name, help="", examples=(), default="", error="", secret=False):
    print(json.dumps({"State": state, "Option": {
        "Name": name, "Help": help, "Default": default, "DefaultStr": str(default).lower() if isinstance(default, bool) else str(default),
        "Examples": [{"Value": value, "Help": text} for value, text in examples],
        "Required": False, "IsPassword": secret, "Sensitive": secret, "Exclusive": True, "Type": "string"},
        "Error": error, "Result": ""}, indent=1))
    sys.exit(0)


def done():
    print(json.dumps({"State": "", "Option": None, "Error": "", "Result": ""}))
    sys.exit(0)


def is_local(kind):
    ask("*oauth-islocal,%s,," % ("choose_type" if kind == "onedrive" else ""), "config_is_local",
        "Use web browser to automatically authenticate rclone with remote?", [("true", "Yes"), ("false", "No")], True)


def choose_type():
    ask("choose_type_done", "config_type", "Type of connection",
        [("onedrive", "OneDrive Personal or Business"), ("sharepoint", "Root Sharepoint site")], "onedrive")


def rclone():
    conf = args[args.index("--config") + 1]
    found = sections(conf)
    if args[0] == "listremotes":
        if behaviour.get("listremotes") == "fails":
            sys.exit(1)
        print("".join(name + ":\n" for name in found), end="")
        return 0
    if args[:2] == ["config", "delete"]:
        if behaviour.get("delete") == "fails":
            print("CRITICAL: could not write config", file=sys.stderr)
            return 1
        found.pop(args[2], None)
        write(conf, found)
        return 0
    if args[:2] == ["config", "create"]:
        name, kind = args[2], args[3]
        found[name] = {"type": kind}
        rest = [a for a in args[4:args.index("--non-interactive")]]
        found[name].update(dict(zip(rest[::2], rest[1::2])))
        write(conf, found)
        if kind == "alias":
            done()
        if behaviour.get("first_question") == "secret":
            ask("secret", "config_password", "Password", secret=True)
        is_local(kind)
    if args[:2] == ["config", "update"]:
        name = args[2]
        if name not in found:
            print("Error: couldn't find type field in config", file=sys.stderr)
            return 2
        kind = found[name]["type"]
        if "--continue" not in args:
            if "token" in found[name]:
                ask("*oauth-confirm,%s,," % ("choose_type" if kind == "onedrive" else ""), "config_refresh_token",
                    "Token already configured - replace it?", [("true", "Yes"), ("false", "No")], True)
            is_local(kind)
        state, result = args[args.index("--state") + 1], args[args.index("--result") + 1]
        if state.startswith("*oauth-confirm"):
            is_local(kind)
        if state.startswith("*oauth-islocal"):
            how = behaviour.get("sign_in", "ok")
            print("NOTICE: If your browser doesn't open automatically go to the following link: "
                  "http://127.0.0.1:53682/auth?state=SECRET-STATE-0815\nNOTICE: Waiting for code...", file=sys.stderr)
            if how == "hang":
                sys.stderr.close()
                sys.stdout.close()
                time.sleep(60)
                return 1
            if how != "ok":
                print({
                    "busy": "Error: config failed to refresh token: failed to start auth webserver: listen tcp "
                            "127.0.0.1:53682: bind: address already in use",
                    "no_network": "Error: config failed to refresh token: failed to get token: Post "
                                  "\"https://login.example/token\": dial tcp: lookup login.example: no such host",
                    "denied": "Error: config failed to refresh token: failed to get token: oauth2: "
                              "\"access_denied\" \"The user has denied access\"",
                }[how], file=sys.stderr)
                return 1
            found[name]["token"] = '{"access_token":"SECRET-TOKEN-4711","expiry":"2030-01-01T00:00:00Z"}'
            write(conf, found)
            if kind == "onedrive":
                choose_type()
            done()
        if state == "choose_type_done":
            drives = behaviour.get("drives", [["id-personal", "OneDrive (personal)"]])
            if not drives:
                ask("choose_type_done", "config_type", "Type of connection", [("onedrive", "x")], "onedrive",
                    error="No drives found")
            ask("driveid_final", "config_driveid", "Select drive you want to use", drives, drives[0][0])
        if state == "driveid_final":
            found[name].update(drive_id=result, drive_type="personal")
            write(conf, found)
            ask("driveid_final_end", "config_drive_ok", "Drive OK?\n\nFound drive \"root\" of type \"personal\"\n"
                "URL: https://example.invalid/personal/an", [("true", "Yes"), ("false", "No")], True)
        if state == "driveid_final_end":
            done()
    print("the stand-in rclone does not know: " + " ".join(args), file=sys.stderr)
    return 2


# ---- systemd ----------------------------------------------------------------

def systemctl():
    units = load("units.json", {})
    rest = [a for a in args if a != "--user"]
    verb = rest[0]
    unit = next((a for a in rest[1:] if a.endswith(".service")), "")
    name = unit[len("nozaos-cloud@"):-len(".service")]
    now = units.setdefault(unit, {"active": "inactive", "sub": "dead", "enabled": "disabled"})
    if verb == "show":
        print("ActiveState=%s\nSubState=%s\nUnitFileState=%s" % (now["active"], now["sub"], now["enabled"]))
        return 0
    if verb == "enable":
        now["enabled"] = "enabled"
        if behaviour.get("start", "ok") != "ok":
            now.update(active="activating", sub="auto-restart")
            keep("units.json", units)
            print("Job for %s failed because the control process exited with error code." % unit, file=sys.stderr)
            return 1
        folder = home_folder(name)
        os.makedirs(folder, exist_ok=True)
        os.chmod(folder, 0o700)
        mounts("add", folder)
        now.update(active="active", sub="running")
    elif verb in ("disable", "stop"):
        if verb == "disable":
            now["enabled"] = "disabled"
        now.update(active="inactive", sub="dead")
        try:
            folder = home_folder(name)
        except OSError:
            folder = ""
        if folder and behaviour.get("stop") != "busy":
            mounts("remove", folder)
            if os.path.isdir(folder):
                os.chmod(folder, 0o500)
    else:
        return 2
    keep("units.json", units)
    return 0


def main():
    if tool == "rclone":
        return rclone()
    if tool == "systemctl":
        return systemctl()
    if tool == "journalctl":
        print(behaviour.get("journal", ""))
        return 0
    if tool == "fusermount3":
        mounts("remove", args[-1])
        return 0
    if tool == "kdialog":
        if "--msgbox" in args and behaviour.get("window") != "closed":
            time.sleep(60)
        return 0
    return 0  # xdg-open, dolphin, kcmshell6: only written down


sys.exit(main())
'''

TOOLS = ("rclone", "systemctl", "journalctl", "fusermount3", "kdialog", "xdg-open", "dolphin", "kcmshell6")


def safe_environment(home):
    home = pathlib.Path(home)
    return {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        # Instead of /usr/share/locale: with no translations to find, the
        # texts are English whatever the desktop of whoever runs the tests
        # is set to. test_i18n.py tries Vietnamese.
        "NOZAOS_LOCALE_DIR": str(home / "no-translations"),
        "NOZAOS_CLOUD_SKEL": str(home / "no-skel" / "user-places.xbel"),
        "NOZAOS_CLOUD_MOUNTS": str(home / "no-mounts"),
    }


_first_home = tempfile.mkdtemp(prefix="nozaos-cloud-tests-")
atexit.register(shutil.rmtree, _first_home, ignore_errors=True)
os.environ.update(safe_environment(_first_home))
os.environ.pop("NOZAOS_CLOUD_STAND_IN", None)


def mode(path):
    return stat.S_IMODE(os.stat(path).st_mode)


class CloudTestCase(unittest.TestCase):
    """A test with a home folder of its own and the stand-in programs on
    PATH. Everything is removed afterwards."""

    def setUp(self):
        self.folder = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-cloud-test-"))
        self.addCleanup(self.clear)
        self.home = self.folder / "home"
        self.home.mkdir()
        self.box = self.folder / "fake"
        self.bin = self.box / "bin"
        self.bin.mkdir(parents=True)
        for tool in TOOLS:
            program = self.bin / tool
            program.write_text(FAKE, encoding="utf-8")
            program.chmod(0o755)
        environment = safe_environment(self.home)
        environment.update({
            "NOZAOS_FAKE": str(self.box),
            "NOZAOS_CLOUD_MOUNTS": str(self.box / "mountinfo"),
            # The stand-ins first; the rest of PATH stays for python3 itself.
            "PATH": str(self.bin) + os.pathsep + os.environ.get("PATH", ""),
        })
        patch = mock.patch.dict(os.environ, environment)
        patch.start()
        self.addCleanup(patch.stop)
        self.environment = dict(os.environ)

    def clear(self):
        # A folder of a drive that is off cannot be written to; rmtree
        # needs to get into it all the same.
        for here, folders, _files in os.walk(self.folder):
            for name in folders:
                path = os.path.join(here, name)
                if not os.path.islink(path):
                    os.chmod(path, 0o700)
        shutil.rmtree(self.folder, ignore_errors=True)

    # ---- the stand-ins ---------------------------------------------------

    def behave(self, **how):
        """Tells the stand-ins how to act from now on: sign_in="hang",
        start="fails", journal="…", drives=[[id, name], …]."""
        path = self.box / "behaviour.json"
        now = json.loads(path.read_text()) if path.exists() else {}
        now.update(how)
        path.write_text(json.dumps(now))

    def calls(self, tool=None):
        """How the stand-ins were called so far: lists of words, the
        program's name first."""
        path = self.box / "log.jsonl"
        lines = path.read_text().splitlines() if path.exists() else []
        calls = [json.loads(line) for line in lines]
        return [call for call in calls if tool is None or call[0] == tool]

    def forget_calls(self):
        (self.box / "log.jsonl").unlink(missing_ok=True)

    # ---- where things are ------------------------------------------------

    @property
    def conf(self):
        return self.home / ".config" / "nozaos-cloud" / "rclone.conf"

    @property
    def state(self):
        return self.home / ".config" / "nozaos-cloud" / "drives.json"

    @property
    def places(self):
        return self.home / ".local" / "share" / "user-places.xbel"

    def with_places(self, text=None):
        """A sidebar file: the one new accounts get, unless text is given."""
        self.places.parent.mkdir(parents=True, exist_ok=True)
        self.places.write_text(NEW_PLACES.read_text(encoding="utf-8") if text is None else text, encoding="utf-8")
        return self.places

    def run_command(self, *arguments, **more):
        """Runs the real nozaos-cloud-drives; returns (exit code, what it
        printed, what it said on the error stream)."""
        import subprocess

        environment = dict(self.environment, PYTHONPATH=str(LIBRARY), **more)
        done = subprocess.run([sys.executable, str(COMMAND), *arguments], env=environment, text=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        return done.returncode, done.stdout, done.stderr

    def wait_for_call(self, tool, seconds=10):
        """A program that was started and not waited for (a window) writes
        itself down a moment later."""
        import time

        end = time.monotonic() + seconds
        while time.monotonic() < end:
            found = self.calls(tool)
            if found:
                return found
            time.sleep(0.05)
        return []
