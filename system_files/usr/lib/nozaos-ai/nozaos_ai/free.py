"""Full control: what the assistant does at level 4 (levels.py), where the
person has said, with their password, that it may do anything they could.

Commands and file work run as the person, in a job the system restricts.
The job cannot open the places where saved passwords, keys and sign-ins
are kept (/usr/share/nozaos/ai-hidden-paths), cannot see or touch other
running programs, cannot become administrator, cannot start jobs outside
itself, cannot change the assistant's own log and settings, and reaches
only a short list of desktop services. A whole home folder it can never delete
(homes.py). Everything else of the person's it can read, change and
delete: that is what full control means.

The restrictions are the system's (systemd and the kernel), not a search
for words in a command. They stop a direct attempt and a mistake. They do
not stop a determined work-around, such as a program left in the person's
files to be started later: the person was told so when they chose level 4.

Administrator commands go through /usr/libexec/nozaos-ai-helper, which
has restrictions of its own.
"""

import glob
import os
import pathlib
import re
import shutil
import stat
import subprocess
import threading
import time

from . import homes, parts
from .i18n import _

HELPER = "/usr/libexec/nozaos-ai-helper"
HIDDEN_LIST = "/usr/share/nozaos/ai-hidden-paths"
# Stand-ins for commands that cannot work in a job.
COMMANDS = "/usr/libexec/nozaos-ai-commands"
# What a command's shell reads first, to write down which parts failed.
WATCH = "/usr/lib/nozaos-ai/watch.bash"
# A shell that prints every step would print that writing down too.
TRACED = re.compile(r"\bset\s+-\w*x|xtrace|\bbash\s+-\w*x")
# The most files one command can have opened.
OPENINGS = 5

# Seconds a command may run, and characters of what it printed that the
# model is given.
TIME = 300
OUTPUT = 8000
# The longest text a file is written from or read to, in characters.
FILE = 20000

# In the person's runtime folder: the desktop's message bus (a narrowed
# copy is given instead), the job manager, and the sockets of the password
# stores and key agents.
HIDDEN_RUNTIME = ("bus", "systemd", "kwallet5.socket", "kwallet6.socket", "keyring", "gnupg",
                  "ssh-agent.socket", "gcr", "p11-kit", "at-spi")

# The desktop services a command may talk to: windows, the desktop itself,
# notifications, screens, power saving, the screen locker, media players.
# Not the password store, not the job manager, not the assistant.
TALK = ("org.kde.KWin", "org.kde.plasmashell", "org.freedesktop.Notifications", "org.kde.KScreen",
        "org.kde.Solid.PowerManagement", "org.kde.osdService", "org.freedesktop.ScreenSaver",
        "org.kde.screensaver", "org.freedesktop.FileManager1", "org.mpris.MediaPlayer2.*")

# A system service the assistant may be told to manage is named like this.
# The helper checks again.
SERVICE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9@._-]{0,79}$")
APP_ID = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}$")

_lock = threading.Lock()
_running = {}
_proxy = None
_count = 0


class Failed(Exception):
    """The work could not be started. The message is for the person and the model."""


def home():
    return pathlib.Path(os.path.realpath(os.path.expanduser("~")))


def runtime():
    return pathlib.Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")


def hidden_paths():
    """The places in the home folder a command cannot open, as they are
    on this PC right now."""
    try:
        lines = pathlib.Path(os.environ.get("NOZAOS_AI_HIDDEN_LIST", HIDDEN_LIST)).read_text().splitlines()
    except OSError as error:
        # Without the list nothing would be hidden: better not to run.
        raise Failed(_("The list of protected places is missing, so nothing was run.")) from error
    base = home()
    found = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("/") or ".." in line.split("/"):
            continue
        if "*" in line:
            found += sorted(glob.glob(str(base / line)))
        else:
            found.append(str(base / line))
    return found


def _bus():
    """The address of the narrowed message bus, or "" when there is none:
    the command then has no desktop services at all."""
    global _proxy
    address = os.environ.get("DBUS_SESSION_BUS_ADDRESS", "")
    if not address or not shutil.which("xdg-dbus-proxy"):
        return ""
    socket = runtime() / "nozaos-ai" / "bus"
    with _lock:
        if _proxy is not None and _proxy.poll() is None and socket.exists():
            return f"unix:path={socket}"
        try:
            socket.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            socket.unlink(missing_ok=True)
            _proxy = subprocess.Popen(
                ["xdg-dbus-proxy", address, str(socket), "--filter", *[f"--talk={name}" for name in TALK]],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return ""
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and not socket.exists():
            time.sleep(0.05)
        return f"unix:path={socket}" if socket.exists() else ""


def job(name, argv, seconds=TIME, opening=None, watched=None):
    """The command line that runs `argv` as the person, restricted.
    `opening` is the file in which the stand-ins for xdg-open and "gio open"
    write down what the command wanted to show, `watched` the one in which the
    shell writes down how each part ended (watch.bash)."""
    command = ["systemd-run", "--user", "--wait", "--pipe", "--collect", "--quiet", "--unit", name,
               # The command is the shell's to read: without this the job
               # manager fills in every $NAME itself and halves every $$.
               "--expand-environment=no",
               "-p", f"WorkingDirectory={home()}",
               "-p", f"RuntimeMaxSec={seconds}",
               # Stop means stop: with the usual polite signal a script
               # would carry on with its next line.
               "-p", "KillSignal=SIGKILL",
               # No way up to administrator, and no sight of other programs.
               "-p", "NoNewPrivileges=yes",
               "-p", "PrivatePIDs=yes",
               "-p", "UnsetEnvironment=SSH_AUTH_SOCK"]
    if opening:
        command += ["-E", f"NOZAOS_AI_OPEN={opening}", "-E", f"PATH={COMMANDS}:{os.environ.get('PATH') or '/usr/local/bin:/usr/bin'}"]
    if watched:
        command += ["-E", f"BASH_ENV={WATCH}", "-E", f"NOZAOS_AI_PARTS={watched}"]
    for path in hidden_paths():
        command += ["-p", f"InaccessiblePaths=-{path}"]
    for entry in HIDDEN_RUNTIME:
        command += ["-p", f"InaccessiblePaths=-{runtime() / entry}"]
    # The assistant's own settings, log and notes can be read, not changed.
    from . import config
    for path in (config.config_dir(), config.data_dir()):
        command += ["-p", f"ReadOnlyPaths=-{os.path.realpath(path)}"]
    # A command line that deletes: see homes.py.
    if argv[:2] == ["/bin/bash", "-c"] and len(argv) == 3:
        for path in homes.shielded(argv[2], home()):
            command += ["-p", f"ReadOnlyPaths=-{path}"]
    bus = _bus()
    if bus:
        command += ["-E", f"DBUS_SESSION_BUS_ADDRESS={bus}"]
    else:
        command += ["-p", "UnsetEnvironment=DBUS_SESSION_BUS_ADDRESS"]
    return command + ["--", *argv]


def _follow(name, command, stop, text=None, seconds=TIME):
    """Runs a command line to its end. Returns (exit code, what it printed).
    While it runs, stop_all() can end it with `stop`."""
    try:
        process = subprocess.Popen(command, stdin=subprocess.PIPE if text is not None else subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    except OSError as error:
        raise Failed(_("{command} is not available on this PC.").format(command=command[0])) from error
    with _lock:
        _running[name] = (process, stop)
    try:
        try:
            output, _nothing = process.communicate(text, timeout=seconds + 15)
        except subprocess.TimeoutExpired:
            _end(process, stop)
            output, _nothing = process.communicate()
            output = (output or "") + "\n" + _("That took too long and was stopped.")
    finally:
        with _lock:
            _running.pop(name, None)
    output = output or ""
    if len(output) > OUTPUT:
        lines = output.count("\n") + (not output.endswith("\n"))
        output = output[:OUTPUT // 2] + f"\n[... left out here; {lines} lines in all ...]\n" + output[-OUTPUT // 2:]
    return process.returncode, output.strip()


def _end(process, stop):
    if stop:
        subprocess.run(stop, capture_output=True, timeout=20, check=False)
    if process.poll() is None:
        process.terminate()


def stop_all():
    """Ends every command the assistant is running. Returns how many."""
    with _lock:
        running = list(_running.values())
    for process, stop in running:
        try:
            _end(process, stop)
        except (OSError, subprocess.SubprocessError):
            pass
    return len(running)


def _name(kind):
    global _count
    with _lock:
        _count += 1
        return f"nozaos-ai-{kind}-{os.getpid()}-{_count}"


def as_person(argv, text=None, seconds=TIME):
    """Runs a command as the person, restricted. (exit code, output)."""
    name = _name("run")
    return _follow(name, job(name, argv, seconds), ["systemctl", "--user", "stop", name + ".service"], text, seconds)


def from_the_store(step, app, seconds=TIME):
    """Installs or removes one app. (exit code, output).

    The one thing of the person's that runs without the restrictions of
    job(): flatpak unpacks an app with a helper that becomes administrator
    for a moment, and a restricted job may not. So nothing here is a model's
    to choose but the app's id, which is checked: two fixed command lines,
    no shell. The system asks for what it always asks when the person
    installs an app in the Store."""
    if step not in ("install", "uninstall") or not APP_ID.fullmatch(app):
        raise Failed(_("An app is named by its id in the Store, like org.videolan.VLC."))
    name = _name("store")
    command = ["systemd-run", "--user", "--wait", "--pipe", "--collect", "--quiet", "--unit", name, "--expand-environment=no",
               "-p", f"WorkingDirectory={home()}", "-p", f"RuntimeMaxSec={seconds}",
               "--", "/usr/bin/flatpak", step, "-y", "--noninteractive", *(["flathub"] if step == "install" else []), app]
    return _follow(name, command, ["systemctl", "--user", "stop", name + ".service"], None, seconds)


def _written_down(wishes, longest=20000):
    """What is in a file the command wrote, such as the names in the file of
    wishes. The command could write to it, so it may have put something else in its place: a link to a file that is hidden
    from it, or a pipe on which the core would wait for ever."""
    try:
        handle = os.open(wishes, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return []
    with open(handle, "rb") as file:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            return []
        return file.read(longest).split(b"\0")


def as_person_opening(argv, seconds=TIME):
    """The same, for a command that may want to show the person files.
    (exit code, output, the files it named, the parts that failed on the
    way). Opening them is for actions.py; what is written down here is only
    a wish."""
    name = _name("run")
    wishes = runtime() / "nozaos-ai" / f"{name}.open"
    watched = runtime() / "nozaos-ai" / f"{name}.parts" if not TRACED.search(argv[-1]) else None
    try:
        wishes.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        wishes.touch(mode=0o600)
        if watched:
            watched.touch(mode=0o600)
    except OSError as error:
        raise Failed(_("The command could not be started.")) from error
    try:
        code, output = _follow(name, job(name, argv, seconds, opening=wishes, watched=watched), ["systemctl", "--user", "stop", name + ".service"], None, seconds)
        named = _written_down(wishes)
        ended = [record.decode("utf-8", "replace") for record in _written_down(watched, 1000000)] if watched else []
    finally:
        wishes.unlink(missing_ok=True)
        if watched:
            watched.unlink(missing_ok=True)
    files = []
    for path in named:
        path = os.fsdecode(path)
        if path.startswith("/") and "\n" not in path and path not in files:
            files.append(path)
    return code, output, files[:OPENINGS], parts.failed(ended, argv[-1], code)


MARK = re.compile(r"(?:^|\n)nozaos-ai-helper: exit (\d+)\s*$")


def as_administrator(arguments, seconds=TIME):
    """Runs one of the helper's commands with administrator rights. At
    level 4 the system asks for no password. (exit code, output).

    The helper ends what it printed with a line that gives the command's
    own result; without that line it was the system that said no."""
    code, output = _follow(_name("admin"), ["pkexec", HELPER, *arguments], ["pkexec", HELPER, "stop-commands"], None, seconds)
    mark = MARK.search(output)
    if mark:
        return int(mark.group(1)), output[:mark.start()].strip()
    if code in (126, 127):
        raise Failed(_("It was not allowed: the password was not given."))
    return code or 1, output


def spare_home(path=None, command=None):
    """Raises Failed when this would delete or move away a home folder."""
    if (path is not None and homes.is_whole_home(path)) or (command is not None and homes.wipes_home(command)):
        raise Failed(_("Nothing was done. The assistant never deletes or moves a whole home folder, at any level of control. "
                       "To erase a PC, start it from the NozaOS installer and choose the disk there."))


def path_of(text):
    """A path as the model gave it, made whole: ~ is the home folder, and
    a path that does not start at the top is taken from the home folder."""
    text = text.strip()
    if not text or "\0" in text or "\n" in text:
        raise Failed(_("That is not the name of a file."))
    path = pathlib.Path(os.path.expanduser(text)) if text.startswith("~") else pathlib.Path(text)
    if not path.is_absolute():
        path = home() / path
    return str(path)
