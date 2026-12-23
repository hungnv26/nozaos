"""The command nozaos-import-windows.

    nozaos-import-windows                 the step-by-step windows
    nozaos-import-windows --drive FOLDER  the windows, for this drive
    nozaos-import-windows --list          drives, people and sizes, as JSON
    nozaos-import-windows --list --drive FOLDER     the same for one drive
    nozaos-import-windows --copy --drive /dev/sdb2 --person An --what documents,pictures
    nozaos-import-windows --copy … --dry-run     says what would be copied

--drive takes a device (/dev/sdb2), the place a drive is mounted, a drive's
label, or any folder with Users and Windows in it (a copy of a drive).
"""

import argparse
import json
import os
import signal
import sys

from . import copying, drives, job, windows
from .i18n import _, files_text, size_text

DONE, PROBLEM, USAGE, STOPPED = 0, 1, 2, 3


def say(text):
    print(text, file=sys.stderr)


def parser():
    made = argparse.ArgumentParser(
        prog="nozaos-import-windows",
        description=_("Copies a person's files and browser bookmarks from a Windows drive into this NozaOS "
                      "account. The Windows drive is only read, never changed. Without options, the "
                      "step-by-step windows open."),
    )
    made.add_argument("--list", action="store_true",
                      help=_("print the Windows drives, the people on them and what each has, as JSON"))
    made.add_argument("--copy", action="store_true", help=_("copy; needs --person when the drive has several people"))
    made.add_argument("--drive", metavar="DRIVE",
                      help=_("the Windows drive: a device, the folder it is mounted at, its label, or a folder "
                             "that holds Users and Windows"))
    made.add_argument("--person", metavar="NAME", help=_("whose files to copy: a folder name under Users"))
    made.add_argument("--what", metavar="LIST",
                      help=_("what to copy, with commas between: {names}. Everything when left out").format(
                          names=",".join(job.EVERYTHING)))
    made.add_argument("--dry-run", action="store_true", help=_("with --copy: copy nothing, say what would be copied"))
    made.add_argument("--no-mount", action="store_true",
                      help=_("with --list: do not open drives that are not open yet"))
    return made


def pick_drive(found, wanted):
    """The ready drive that --drive names, or (None, why not)."""
    ready = [drive for drive in found if drive.state == drives.READY]
    if not wanted:
        if len(ready) == 1:
            return ready[0], ""
        if not ready:
            problems = [f"{drive.name()}: {drive.problem()}" for drive in found]
            return None, "\n".join([_("No Windows drive was found.")] + problems)
        return None, _("There are several Windows drives. Say which with --drive: {names}").format(
            names=", ".join(drive.device or drive.mount_point for drive in ready))
    real = os.path.realpath(wanted)
    for drive in found:
        names = [os.path.realpath(path) for path in (drive.device, drive.mount_point) if path]
        if real in names or (drive.label and drive.label.casefold() == wanted.casefold()):
            if drive.state == drives.READY:
                return drive, ""
            return None, f"{drive.name()}: {drive.problem()}"
    folder = drives.folder_drive(wanted)
    if folder is not None:
        return folder, ""
    return None, _("{drive} is not a Windows drive: it has no Users and Windows folders.").format(drive=wanted)


def named_folder(options):
    """--drive as a drive when it names a folder. A folder given by name
    needs no look at the other drives, and none of them is mounted for it."""
    return drives.folder_drive(options.drive) if options.drive and os.path.isdir(options.drive) else None


def list_all(options):
    folder = named_folder(options)
    found = [folder] if folder is not None else drives.find_drives(mount=not options.no_mount)
    try:
        out = []
        for drive in found:
            described = drive.as_dict()
            described["people"] = []
            if drive.state == drives.READY:
                for person in windows.people(drive.mount_point):
                    offer = job.look(drive, person)
                    if offer is not None:
                        described["people"].append(offer.as_dict())
            out.append(described)
    finally:
        drives.release(found)
    print(json.dumps({"drives": out}, indent=2, ensure_ascii=False))
    return DONE


def copy(options):
    what = list(job.EVERYTHING)
    if options.what:
        what = [name.strip().lower() for name in options.what.split(",") if name.strip()]
        unknown = [name for name in what if name not in job.EVERYTHING]
        if unknown:
            say(_("--what does not know {names}. It knows: {known}").format(
                names=", ".join(unknown), known=", ".join(job.EVERYTHING)))
            return USAGE
    drive = named_folder(options)
    found = [] if drive is not None else drives.find_drives()
    try:
        if drive is None:
            drive, why = pick_drive(found, options.drive)
            if drive is None:
                say(why)
                return PROBLEM
        people = windows.people(drive.mount_point)
        person = options.person or (people[0] if len(people) == 1 else None)
        if person is None:
            say(_("This drive has several people. Say whose files with --person: {names}").format(
                names=", ".join(people)) if people else _("No people were found on this drive."))
            return PROBLEM
        offer = job.look(drive, person)
        if offer is None:
            say(_("There is no {person} on this drive. It has: {names}").format(person=person, names=", ".join(people)))
            return PROBLEM

        stop = {"asked": False}
        earlier = signal.signal(signal.SIGINT, lambda *_ignored: stop.update(asked=True))
        chosen = [kind for kind in what if kind in job.KINDS]
        total = sum(len(offer.found[kind].files) for kind in chosen)
        shown = {"files": -1}

        def progress(files, count, _name):
            # A line now and then, and only for a person at a terminal.
            if sys.stderr.isatty() and files != shown["files"] and (files % 50 == 0 or files == total):
                shown["files"] = files
                sys.stderr.write("\r" + _("{done} of {files}, {size}").format(
                    done=files, files=files_text(total), size=size_text(count)) + "   ")
                if files == total:
                    sys.stderr.write("\n")
                sys.stderr.flush()

        try:
            outcome = job.bring(offer, what, progress, lambda: stop["asked"], dry_run=options.dry_run)
        except copying.NoRoom as error:
            say(_("Not enough room: the files need {needed} and {free} is free.").format(
                needed=size_text(error.needed), free=size_text(error.free)))
            return PROBLEM
        finally:
            signal.signal(signal.SIGINT, earlier)
        print("\n".join(job.report(outcome)))
        if outcome.log:
            print("\n" + _("This summary is saved as {file}").format(file=outcome.log))
        return DONE if outcome.finished() else STOPPED
    finally:
        drives.release(found)


def main(argv=None):
    options = parser().parse_args(argv)
    if options.list:
        return list_all(options)
    if options.copy:
        return copy(options)
    if options.person or options.what or options.dry_run or options.no_mount:
        say(_("Add --copy or --list. Without any option the step-by-step windows open."))
        return USAGE
    from . import screens

    # --drive alone: the windows, for a drive they would not find themselves.
    return screens.main(options.drive)
