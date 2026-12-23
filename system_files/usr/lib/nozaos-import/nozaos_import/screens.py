"""The step-by-step windows, drawn by kdialog:

    1. which Windows drive (asked only when there are several)
    2. whose files (asked only when the drive has several people)
    3. what to copy, each with its size, all chosen to begin with
    4. the copy, with a bar and a Cancel button
    5. what was done, with an "Open folder" button

The copy runs in a thread of its own; this thread keeps the bar moving and
watches the Cancel button. kdialog's bar is steered over D-Bus, with qdbus
where there is one and with systemd's busctl otherwise.
"""

import os
import shutil
import subprocess
import sys
import textwrap
import threading

from . import bookmarks, copying, drives, job, windows
from .i18n import _, files_text, size_text

ICON = "folder-download"
BAR = "org.kde.kdialog.ProgressDialog"
QDBUS = ("qdbus-qt6", "qdbus6", "qdbus", "/usr/lib64/qt6/bin/qdbus", "/usr/lib/qt6/bin/qdbus")


def kdialog(*arguments):
    """Shows a window and returns (was it accepted?, what it printed)."""
    done = subprocess.run(["kdialog", "--title", _("Bring files from Windows"), "--icon", ICON, *arguments],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return done.returncode == 0, done.stdout.strip("\n")


def tell(text):
    kdialog("--msgbox", text)


def sorry(text):
    kdialog("--sorry", text)


def ask(text, yes, no):
    return kdialog("--yesno", text, "--yes-label", yes, "--no-label", no)[0]


def in_lines(text, width=76):
    """The text with its paragraphs broken into lines. kdialog's message
    windows do that themselves; its lists put a paragraph on one line,
    however long, and grow as wide as the screen."""
    return "\n".join(textwrap.fill(paragraph, width) if paragraph else "" for paragraph in text.split("\n"))


def choose(text, options):
    """One of several: options are (tag, what the person reads). Returns the
    tag, or None when the window was cancelled."""
    arguments = ["--radiolist", in_lines(text)]
    for index, (tag, label) in enumerate(options):
        arguments += [tag, label, "on" if index == 0 else "off"]
    accepted, tag = kdialog(*arguments)
    return tag.strip() if accepted and tag.strip() else None


def pick(text, options):
    """Any of several, all chosen to begin with. kdialog draws this as a
    list whose chosen lines are highlighted; a click on a line takes it out
    or puts it back. Returns the tags that are chosen, or None when the
    window was cancelled."""
    arguments = ["--separate-output", "--checklist", in_lines(text)]
    for tag, label in options:
        arguments += [tag, label, "on"]
    accepted, tags = kdialog(*arguments)
    return [tag.strip() for tag in tags.splitlines() if tag.strip()] if accepted else None


class Bar:
    """kdialog's progress window. total=0 gives a bar that only shows that
    something is going on."""

    def __init__(self, text, total):
        self.service = self.path = ""
        self.misses = 0
        self.started = None
        self.qdbus = next((tool for tool in QDBUS if shutil.which(tool)), None)
        try:
            # kdialog prints where its bar can be reached and carries on by
            # itself: "org.kde.kdialog-4711 /ProgressDialog".
            self.started = started = subprocess.Popen(
                ["kdialog", "--title", _("Bring files from Windows"), "--icon", ICON, "--progressbar", text, str(total)],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            words = started.stdout.readline().split()
            started.stdout.close()
            if len(words) >= 2:
                self.service, self.path = words[0], words[1]
        except OSError:
            pass
        # A bar that cannot be reached is done without; the work goes on.
        self.works = bool(self.service) and self.asked_to_stop() is not None
        if self.works:
            self.call("showCancelButton", ("b", True))

    def run(self, command):
        try:
            done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    def call(self, method, *arguments):
        """Calls a method of the bar; arguments are (D-Bus type letter,
        value). Returns what came back, or None when the bar is gone."""
        if not self.service:
            return None
        values = [("true" if value else "false") if kind == "b" else str(value) for kind, value in arguments]
        if self.qdbus:
            return self.run([self.qdbus, self.service, self.path, f"{BAR}.{method}", *values])
        command = ["busctl", "--user", "call", self.service, self.path, BAR, method]
        if arguments:
            command.append("".join(kind for kind, _value in arguments))
        return self.run(command + values)

    def set_value(self, value):
        if not self.service:
            return
        if self.qdbus:
            self.run([self.qdbus, self.service, self.path, "org.freedesktop.DBus.Properties.Set", BAR, "value",
                      str(int(value))])
        else:
            self.run(["busctl", "--user", "set-property", self.service, self.path, BAR, "value", "i", str(int(value))])

    def set_text(self, text):
        self.call("setLabelText", ("s", text))

    def asked_to_stop(self):
        """True or False; None when the bar could not be asked."""
        said = self.call("wasCancelled")
        return None if said is None else said.split()[-1:] == ["true"]

    def stop_wanted(self):
        """Cancel was pressed, or the bar's window was closed."""
        if not self.works:
            return False
        said = self.asked_to_stop()
        if said is None:
            self.misses += 1
            return self.misses >= 3
        self.misses = 0
        return said

    def close(self):
        self.call("close")
        self.service = ""
        if self.started is not None:
            self.started.poll()


def behind_a_bar(text, total, work, label=None):
    """Runs work(cancelled) in a thread while a bar shows. label() gives
    (value, text) for the bar now and then. Returns (what work returned,
    was it stopped?); an exception in work comes out here."""
    bar = Bar(text, total)
    stop = threading.Event()
    result = {}

    def run():
        try:
            result["value"] = work(stop.is_set)
        except BaseException as error:  # handed to the thread that waits
            result["error"] = error

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    try:
        while worker.is_alive():
            worker.join(0.3)
            if not stop.is_set() and bar.stop_wanted():
                stop.set()
                bar.set_text(_("Stopping…"))
            elif label is not None and not stop.is_set() and bar.works:
                value, words = label()
                bar.set_value(value)
                bar.set_text(words)
    finally:
        if worker.is_alive():  # this thread was interrupted: stop the work too
            stop.set()
            worker.join(30)
        bar.close()
    if "error" in result:
        raise result["error"]
    return result.get("value"), stop.is_set()


def shortened(name, room=70):
    return name if len(name) <= room else name[: room // 2 - 1] + "…" + name[-(room // 2):]


def no_drive_text(found):
    parts = [_("No Windows drive was found.")]
    for drive in found:
        parts.append(f"{drive.name()}\n{drive.problem()}")
    if not found:
        parts.append(_("If the drive with Windows is in another PC, or was taken out of one, put it in a USB case "
                       "or on a USB adapter and plug it in here. Wait a few seconds, then choose Look again."))
        parts.append(_("A Windows drive inside this PC shows up here by itself. If it does not, open Files, click "
                       "the drive there, and then choose Look again."))
    return "\n\n".join(parts)


def choice_label(offer, kind):
    if kind == job.BOOKMARKS:
        count = sum(bookmarks.count(nodes) for nodes in offer.bookmarks.values())
        return _("{what}: {bookmarks} ({browsers})").format(
            what=job.kind_name(kind), bookmarks=job.bookmarks_text(count),
            browsers=", ".join(bookmarks.BROWSERS[browser] for browser in offer.bookmarks))
    found = offer.found[kind]
    return _("{what}: {files}, {size}").format(
        what=job.kind_name(kind), files=files_text(len(found.files)), size=size_text(found.bytes))


def copy_with_bar(offer, picked):
    kinds = [kind for kind in picked if kind in job.KINDS]
    all_files = sum(len(offer.found[kind].files) for kind in kinds)
    all_bytes = sum(offer.found[kind].bytes for kind in kinds)
    now = {"files": 0, "bytes": 0, "name": ""}

    def progress(files, count, name):
        now.update(files=files, bytes=count, name=name)

    def label():
        share = now["bytes"] / all_bytes if all_bytes else (now["files"] / all_files if all_files else 1)
        words = _("{done} of {files} copied, {size} of {all}").format(
            done=now["files"], files=files_text(all_files), size=size_text(now["bytes"]), all=size_text(all_bytes))
        return min(1000, int(share * 1000)), words + "\n" + shortened(now["name"])

    outcome, _stopped = behind_a_bar(_("Copying…"), 1000, lambda cancelled: job.bring(offer, picked, progress, cancelled),
                                     label)
    return outcome


def flow(found, named=None):
    while True:
        if named:
            given = drives.folder_drive(named)
            if given is None:
                sorry(_("{drive} is not a Windows drive: it has no Users and Windows folders.").format(drive=named))
                return 1
            ready = [given]
            break
        looked, stopped = behind_a_bar(_("Looking for Windows drives…"), 0, lambda cancelled: drives.find_drives())
        found[:] = looked or []
        if stopped:
            return 0
        ready = [drive for drive in found if drive.state == drives.READY]
        if ready:
            break
        if not ask(no_drive_text(found), _("Look again"), _("Close")):
            return 0
        drives.release(found)

    drive = ready[0]
    if len(ready) > 1:
        tag = choose(_("Which drive are your Windows files on?"),
                     [(str(index), _("{drive}, opened at {folder}").format(drive=one.name(), folder=one.mount_point))
                      for index, one in enumerate(ready)])
        if tag is None or not tag.isdigit() or int(tag) >= len(ready):
            return 0
        drive = ready[int(tag)]

    people = windows.people(drive.mount_point)
    if not people:
        sorry(_("No people were found on this drive."))
        return 1
    person = people[0]
    if len(people) > 1:
        tag = choose(_("Whose files do you want?"), [(str(index), name) for index, name in enumerate(people)])
        if tag is None or not tag.isdigit() or int(tag) >= len(people):
            return 0
        person = people[int(tag)]

    offer, stopped = behind_a_bar(_("Looking at the files of {person}…").format(person=person), 0,
                                  lambda cancelled: job.look(drive, person, cancelled))
    if stopped or offer is None:
        return 0
    if not offer.choices():
        sorry(_("{person} has no documents, pictures, music, videos or bookmarks on this drive.").format(person=person))
        return 0

    text = "\n\n".join([
        _("This is what {person} has on the Windows drive {drive}. Every highlighted line will be copied. "
          "Click a line to leave it out, and click it again to put it back.").format(
            person=person, drive=drive.name()),
        _("Everything goes into folders named “{name}” inside your own Documents, Pictures and so on. Nothing "
          "you already have is replaced, and nothing on the Windows drive is changed.").format(name=_("From Windows")),
    ])
    while True:
        picked = pick(text, [(kind, choice_label(offer, kind)) for kind in offer.choices()])
        if picked is None:
            return 0
        if not picked:
            sorry(_("Nothing is chosen."))
            continue
        try:
            outcome = copy_with_bar(offer, picked)
        except copying.NoRoom as error:
            sorry(_("There is not enough room for all of that: it needs {needed} and {free} is free. Choose fewer "
                    "things, or make room first.").format(needed=size_text(error.needed), free=size_text(error.free)))
            continue
        break

    folder = outcome.notes_folder if os.path.isdir(outcome.notes_folder) else next(
        (path for path in outcome.folders.values() if os.path.isdir(path)), "")
    if not folder:
        tell(job.closing(outcome))
    elif ask(job.closing(outcome), _("Open folder"), _("Close")):
        subprocess.Popen(["xdg-open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 0 if outcome.finished() else 3


def main(named=None):
    """The windows from start to end. `named` is a folder to use as the
    Windows drive instead of looking for one."""
    if not shutil.which("kdialog"):
        print(_("The windows need kdialog, which was not found. See: nozaos-import-windows --help"), file=sys.stderr)
        return 1
    found = []
    try:
        return flow(found, named)
    finally:
        drives.release(found)
