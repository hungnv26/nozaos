"""Connecting a drive, turning it on and off, disconnecting it, and the
list of drives with how each is doing.

A drive opened with rclone is three things on this PC, all named after it
(NAME is "onedrive", "dropbox", "onedrive-2" …):

    a section [NAME] in rclone's file        the sign-in (a token)
    the unit nozaos-cloud@NAME.service       shows it as a folder; switched
                                             on with "enable", so it comes
                                             back at every sign-in
    an entry in the sidebar of Files         points at the folder

and a line in drives.json that says which folder. Disconnecting takes all
of them away, and the files rclone had fetched. It deletes nothing in the
cloud: the only rclone commands used here are "config create", "config
update", "config delete", "listremotes" and, in the unit, "mount".

Turned off, a drive's folder is empty and cannot be written to (mode
0500, set by the unit). Without that, a file saved there while the drive
was off would stay on this PC only, and the drive could not be turned on
again over it.
"""

import json
import os
import re
import shutil

from . import google, places, providers, signin, where, words
from . import tools as running
from .i18n import _

NAME = re.compile(r"^[a-z][a-z0-9-]{0,40}$")
# A folder's name goes into a file systemd reads; it is one of the products'
# names, with a number after it for a second account.
FOLDER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,60}$")

ON, STARTING, OFF, PROBLEM, SIGNED_OUT, UNKNOWN = "on", "starting", "off", "problem", "signed-out", "unknown"


class Trouble(Exception):
    """Something a person can be told. problem is one of words.*, or ""."""

    def __init__(self, text, problem=""):
        super().__init__(text)
        self.text, self.problem = text, problem


class NotUploaded(Exception):
    """Disconnecting would lose files that have not reached the cloud."""

    def __init__(self, files):
        super().__init__(", ".join(files))
        self.files = files


def unit(name):
    return f"nozaos-cloud@{name}.service"


class Drive:
    def __init__(self, name, provider, folder="", title=""):
        self.name, self.provider, self.folder, self.title = name, provider, folder, title

    def kind(self):
        return providers.get(self.provider)

    def path(self):
        """The folder it is shown in; "" for a drive that is not a folder."""
        return str(where.home() / self.folder) if self.folder else ""

    def as_dict(self):
        return {"name": self.name, "provider": self.provider, "folder": self.folder, "title": self.title}


def load():
    """The connected drives. A file that cannot be read counts as none."""
    try:
        listed = json.loads(where.state_file().read_text(encoding="utf-8")).get("drives", [])
    except (OSError, ValueError, AttributeError):
        return []
    found = []
    for entry in listed if isinstance(listed, list) else []:
        if not isinstance(entry, dict) or not NAME.match(str(entry.get("name", ""))):
            continue
        folder = str(entry.get("folder", ""))
        if not folder or (FOLDER.match(folder) and folder not in (".", "..")):
            found.append(Drive(entry["name"], str(entry.get("provider", "")), str(entry.get("folder", "")),
                               str(entry.get("title", "")) or entry["name"]))
    return found


def save(drives):
    where.keep_private()
    path = where.state_file()
    temporary = path.with_name(path.name + ".new")
    temporary.write_text(json.dumps({"drives": [drive.as_dict() for drive in drives]}, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def mounts():
    """The folders that have a drive showing in them, by the kernel's list."""
    found = set()
    try:
        with open(where.mount_table(), encoding="utf-8", errors="replace") as table:
            for line in table:
                fields = line.split()
                if len(fields) > 4:
                    # Spaces in a folder's name are written \040.
                    found.add(re.sub(r"\\([0-7]{3})", lambda code: chr(int(code.group(1), 8)), fields[4]))
    except OSError:
        pass
    return found


def as_kernel_names(folder):
    """The folder under the name the kernel's list has it by.

    On NozaOS /home is a link to /var/home, and the kernel lists a drive in
    "/var/home/an/OneDrive" where everything else says "/home/an/OneDrive".
    Only the folders above are followed: the folder itself may be a drive
    that stopped answering, which must not be asked anything.
    """
    above, name = os.path.split(folder.rstrip("/"))
    return os.path.join(os.path.realpath(above), name)


def in_list(folder, listed=None):
    """Whether the kernel's list has a drive showing in this folder."""
    listed = mounts() if listed is None else listed
    return folder in listed or as_kernel_names(folder) in listed


def showing(folder, listed=None):
    """Whether the drive is there and answers. A drive whose rclone was
    killed is still in the kernel's list, but nothing in it can be read."""
    if not in_list(folder, listed):
        return False
    try:
        os.stat(folder)
    except OSError:
        return False
    return True


def empty(folder):
    """True for a folder with nothing in it, None when it cannot be told."""
    try:
        with os.scandir(folder) as entries:
            return next(entries, None) is None
    except OSError:
        return None


def not_uploaded(name):
    """Files of a drive that are still on their way up, by rclone's own
    notes about what it has fetched: each note says "Dirty" for a file
    that was changed here and has not reached the cloud."""
    notes = where.cache_folder(name) / "vfsMeta"
    found = []
    for here, _folders, files in os.walk(notes):
        for file in files:
            path = os.path.join(here, file)
            try:
                with open(path, encoding="utf-8") as note:
                    dirty = json.load(note).get("Dirty") is True
            except (OSError, ValueError, AttributeError):
                continue
            if dirty:
                # Below vfsMeta comes rclone's name for the drive, then the
                # file's own path in it.
                found.append(os.path.relpath(path, notes).split(os.sep, 1)[-1])
    return sorted(found)


class Cloud:
    def __init__(self, tools=None):
        self.tools = tools or running.Tools()

    # ---- the list ------------------------------------------------------

    def find(self, name):
        for drive in load():
            if drive.name == name:
                return drive
        raise Trouble(_("There is no connected drive named {name}. See: nozaos-cloud-drives --list").format(name=name))

    def unit_state(self, name):
        code, printed, _errors = self.tools.run(
            ["systemctl", "--user", "show", unit(name), "--property=ActiveState,SubState,UnitFileState"],
            changes=False, limit=20)
        said = dict(line.split("=", 1) for line in printed.splitlines() if "=" in line) if code == 0 else {}
        return said.get("ActiveState", ""), said.get("SubState", ""), said.get("UnitFileState", "")

    def log_problem(self, name):
        code, printed, _errors = self.tools.run(
            ["journalctl", "--user", "--unit", unit(name), "--boot", "--lines", "40", "--output", "cat", "--no-pager"],
            changes=False, limit=20)
        return words.latest(printed.splitlines()) if code == 0 else ""

    def status(self, drive, known=None, listed=None):
        kind = drive.kind()
        maker = kind.maker if kind else ""
        told = {"name": drive.name, "provider": drive.provider, "maker": maker, "title": drive.title,
                "via": kind.via if kind else "rclone", "place": drive.path(), "mounted": False,
                "starts_at_login": False, "state": OFF, "problem": "", "message": ""}
        if kind is not None and kind.via == "kde":
            count = google.accounts()
            told["place"] = kind.address
            told["state"] = UNKNOWN if count is None else ON if count else SIGNED_OUT
            told["message"] = {
                ON: _("In Files, under {title}.").format(title=drive.title),
                SIGNED_OUT: _("No Google account has been added yet. Add it in Settings, under Online Accounts."),
                UNKNOWN: _("Add your Google account in Settings, under Online Accounts."),
            }[told["state"]]
            return told
        active, sub, enabled = self.unit_state(drive.name)
        told["starts_at_login"] = enabled == "enabled"
        told["mounted"] = showing(drive.path(), listed)
        problem = ""
        if known is not None and drive.name not in known:
            problem = words.GONE
        elif told["mounted"]:
            told["state"], told["message"] = ON, _("On. Its files are in {folder}.").format(folder=drive.path())
        elif active in ("activating", "failed", "active"):
            problem = self.log_problem(drive.name)
            if not problem and active == "failed":
                problem = words.OTHER
            if not problem:
                told["state"], told["message"] = STARTING, _("Starting…")
        else:
            told["message"] = _("Turned off.")
        if problem:
            told["state"], told["problem"] = PROBLEM, problem
            told["message"] = words.text(problem, drive.title, drive.path(), maker)
        return told

    def list(self):
        drives = load()
        known = signin.known(self.tools) if any(d.kind() is None or d.kind().via == "rclone" for d in drives) else None
        listed = mounts()
        return [self.status(drive, known, listed) for drive in drives]

    # ---- names -----------------------------------------------------------

    def free_name(self, base, drives):
        taken = {drive.name for drive in drives} | set(signin.known(self.tools) or [])
        number = 1
        while True:
            name = base if number == 1 else f"{base}-{number}"
            if name not in taken:
                return name
            number += 1

    @staticmethod
    def free_folder(base, drives):
        """"OneDrive", or "OneDrive 2" when there is a OneDrive already: a
        second account, or a folder of the person's own with things in it."""
        taken = {drive.folder for drive in drives}
        listed = mounts()
        number = 1
        while True:
            folder = base if number == 1 else f"{base} {number}"
            path = str(where.home() / folder)
            unused = not os.path.lexists(path) or (
                os.path.isdir(path) and not os.path.islink(path) and not in_list(path, listed) and empty(path))
            if folder not in taken and unused:
                return folder
            number += 1

    # ---- connect ---------------------------------------------------------

    def connect(self, key, pick_drive=None, browser=None):
        """Connects a new drive and returns how it is doing. Raises Trouble
        with what to tell the person, or tools.Stopped."""
        kind = providers.get(key)
        if kind is None:
            raise Trouble(_("{name} is not a provider this knows. It knows: {known}").format(
                name=key, known=", ".join(provider.key for provider in providers.OFFERED)))
        drives = load()
        if kind.via == "kde":
            return self.connect_google(kind, drives)
        name = self.free_name(kind.remote, drives)
        drive = Drive(name, kind.key, self.free_folder(kind.product, drives), "")
        drive.title = drive.folder
        try:
            signin.set_up(self.tools, name, kind.backend, providers.options(kind), pick_drive, browser)
        except (signin.Failed, running.Stopped, KeyboardInterrupt) as error:
            signin.forget(self.tools, name)  # the half-made entry, and any token in it
            if isinstance(error, signin.Failed):
                raise Trouble(words.text(error.problem, drive.title, drive.path(), kind.maker), error.problem) from None
            raise
        if self.tools.dry_run:
            self.tools.note(f"would write {where.env_file(name)} and add {drive.title} to {where.state_file()}")
        else:
            save(drives + [drive])
        self.turn_on(drive)
        return self.status(drive)

    def connect_google(self, kind, drives):
        drive = next((one for one in drives if one.provider == kind.key), None)
        if drive is None:
            drive = Drive(kind.key, kind.key, "", kind.product)
            if self.tools.dry_run:
                self.tools.note(f"would add {drive.title} to {where.state_file()}")
            else:
                save(drives + [drive])
        self.show_in_files(drive)
        if not google.open_settings(self.tools):
            raise Trouble(_("The Online Accounts page of Settings could not be opened."))
        return self.status(drive)

    def reconnect(self, name, pick_drive=None, browser=None):
        """Signs a connected drive in again, in the browser."""
        drive = self.find(name)
        kind = drive.kind()
        if kind is not None and kind.via == "kde":
            google.open_settings(self.tools)
            return self.status(drive)
        try:
            signin.set_up(self.tools, name, "", providers.options(kind) if kind else (), pick_drive, browser)
        except signin.Failed as error:
            raise Trouble(words.text(error.problem, drive.title, drive.path(), kind.maker if kind else ""),
                          error.problem) from None
        # The unit may be waiting to try again with the old token.
        self.tools.run(["systemctl", "--user", "stop", unit(name)], limit=60)
        self.turn_on(drive)
        return self.status(drive)

    # ---- on and off --------------------------------------------------------

    def show_in_files(self, drive):
        kind = drive.kind()
        address = kind.address if kind is not None and kind.address else where.home().joinpath(drive.folder).as_uri()
        if self.tools.dry_run:
            self.tools.note(f"would add {drive.title} ({address}) to {where.places_file()}")
            return True
        return places.add(drive.name, drive.title, address)

    def turn_on(self, drive):
        folder = drive.path()
        if not self.tools.dry_run:
            if not showing(folder):
                if os.path.isdir(folder) and not in_list(folder) and empty(folder) is False:
                    raise Trouble(words.text(words.NOT_EMPTY, drive.title, folder), words.NOT_EMPTY)
                # A folder that cannot be made here (a drive that stopped
                # answering sits on it) is cleared and made by the unit.
                places.with_no_error(os.makedirs, folder, 0o700, True)
            where.keep_private()
            # Read by the unit: EnvironmentFile=%E/nozaos-cloud/%i.env
            where.env_file(drive.name).write_text(f'NOZAOS_CLOUD_FOLDER="{drive.folder}"\n', encoding="utf-8")
        self.show_in_files(drive)
        code, _printed, errors = self.tools.run(["systemctl", "--user", "enable", "--now", unit(drive.name)], limit=180)
        if code != 0:
            kind = drive.kind()
            problem = (words.MISSING if code == running.MISSING else self.log_problem(drive.name)) or words.classify(
                errors) or words.OTHER
            raise Trouble(words.text(problem, drive.title, folder, kind.maker if kind else ""), problem)

    def mount(self, name):
        drive = self.find(name)
        self.only_folders(drive)
        self.turn_on(drive)
        return self.status(drive)

    def unmount(self, name):
        drive = self.find(name)
        self.only_folders(drive)
        self.turn_off(drive)
        return self.status(drive)

    @staticmethod
    def only_folders(drive):
        kind = drive.kind()
        if kind is not None and kind.via == "kde":
            raise Trouble(_("{title} is shown by Files itself; there is nothing to turn on or off.").format(
                title=drive.title))

    def turn_off(self, drive):
        self.tools.run(["systemctl", "--user", "disable", "--now", unit(drive.name)], limit=90)
        folder = drive.path()
        if not self.tools.dry_run and in_list(folder):
            # The unit's own clean-up should have done this already.
            self.tools.run(["fusermount3", "-u", "-z", folder], limit=30)

    # ---- disconnect ------------------------------------------------------

    def disconnect(self, name, force=False):
        """Takes a drive off this PC: its unit, its sidebar entry, its
        sign-in and the files fetched from it. Nothing in the cloud is
        touched. Raises NotUploaded, unless forced, when files changed
        here have not reached the cloud yet."""
        drive = self.find(name)
        kind = drive.kind()
        folders = kind is None or kind.via == "rclone"
        if folders and not force:
            waiting = not_uploaded(name)
            if waiting:
                raise NotUploaded(waiting)
        if self.tools.dry_run:
            if folders:
                self.turn_off(drive)
                signin.forget(self.tools, name)
            self.tools.note(f"would take {drive.title} out of {where.places_file()} and {where.state_file()}")
            if folders:
                self.tools.note(f"would remove {where.env_file(name)}, {where.cache_folder(name)} and the empty "
                                f"folder {drive.path()}")
            return
        if folders:
            self.turn_off(drive)
            if in_list(drive.path()):
                raise Trouble(_("{folder} is still in use. Close the files and windows that are open from it, "
                                "then try again.").format(folder=drive.path()))
            signin.forget(self.tools, name)
            left = signin.known(self.tools)
            if left is None or name in left:
                # The token is still on this PC: do not say otherwise.
                raise Trouble(_("The sign-in for {title} could not be removed from this PC, so it is still "
                                "connected, and turned off.").format(title=drive.title))
        places.remove(name)
        if folders:
            places.with_no_error(os.unlink, where.env_file(name))
            # rmdir only ever removes an empty folder.
            places.with_no_error(os.rmdir, drive.path())
            shutil.rmtree(where.cache_folder(name), ignore_errors=True)
        save([one for one in load() if one.name != name])

    # ---- open ------------------------------------------------------------

    def open(self, name):
        drive = self.find(name)
        kind = drive.kind()
        if kind is not None and kind.via == "kde":
            return self.tools.start(["dolphin", kind.address])
        return self.tools.start(["xdg-open", drive.path()])
