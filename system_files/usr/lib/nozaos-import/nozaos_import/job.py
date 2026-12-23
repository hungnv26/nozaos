"""The whole job: look at what a person has on the Windows drive, copy what
was chosen, and write the summary. The command and the screens both use
this and add nothing of their own to what is copied.

    offer = look(drive, "An")          # sizes and counts, nothing copied
    outcome = bring(offer, ["documents", "bookmarks"], progress, cancelled)
    print("\\n".join(report(outcome)))
"""

import collections
import os
import time

from . import bookmarks, copying, windows
from .i18n import _, files_text, ngettext, size_text

KINDS = tuple(windows.FOLDERS)  # documents, pictures, desktop, downloads, music, videos
BOOKMARKS = "bookmarks"
EVERYTHING = KINDS + (BOOKMARKS,)
LISTED = 200  # how many file names a list in the summary holds at most


def kind_name(kind):
    return {
        "documents": _("Documents"),
        "pictures": _("Pictures"),
        "desktop": _("Desktop"),
        "downloads": _("Downloads"),
        "music": _("Music"),
        "videos": _("Videos"),
        BOOKMARKS: _("Browser bookmarks"),
    }[kind]


def bookmarks_text(count):
    return ngettext("{n} bookmark", "{n} bookmarks", count).format(n=count)


class Offer:
    """What one person has on the Windows drive."""

    def __init__(self, drive, person, account):
        self.drive = drive
        self.person = person
        self.account = account  # the person's folder on the drive
        self.folders = {}  # kind -> the folders it is in
        self.found = {}  # kind -> windows.Found
        self.bookmarks = {}  # browser -> bookmark nodes; only browsers that have some

    def choices(self):
        """What there is to copy, in the order it is offered."""
        have = [kind for kind in KINDS if self.found[kind].files]
        return have + ([BOOKMARKS] if self.bookmarks else [])

    def files(self):
        return sum(len(found.files) for found in self.found.values())

    def as_dict(self):
        described = {
            kind: {"files": len(self.found[kind].files), "bytes": self.found[kind].bytes, "folders": self.folders[kind]}
            for kind in KINDS
        }
        described[BOOKMARKS] = {browser: bookmarks.count(nodes) for browser, nodes in self.bookmarks.items()}
        return {"name": self.person, "has": described}


def look(drive, person, cancelled=None):
    """An Offer for a person on a ready drive, or None when the drive has no
    such person. Reads sizes and the bookmark files; copies nothing."""
    account = windows.profile(drive.mount_point, person)
    if account is None:
        return None
    offer = Offer(drive, os.path.basename(account), account)
    for kind in KINDS:
        offer.folders[kind] = windows.source_folders(account, kind)
        offer.found[kind] = windows.scan(offer.folders[kind], cancelled)
    for browser, files in bookmarks.sources(account).items():
        nodes = bookmarks.read(browser, files)
        if bookmarks.count(nodes):
            offer.bookmarks[browser] = nodes
    return offer


class Outcome:
    """What a run did (or, for a trial run, would do)."""

    def __init__(self, offer, what, dry_run, when):
        self.offer = offer
        self.what = what
        self.dry_run = dry_run
        self.when = when
        self.tally = copying.Tally()
        self.folders = {}  # kind -> where it went
        self.notes_folder = ""  # where the bookmark files and the summary go
        self.skipped = collections.Counter()
        self.unreadable = []
        self.bookmark_files = {}  # browser -> (file, how many bookmarks)
        self.log = ""

    def finished(self):
        return not self.tally.cancelled and not self.tally.full


def write_once(folder, name, data):
    """Writes a file without ever replacing one: a file with this name and
    exactly this content is left as it is, another one makes this "name
    (2)". Returns the path."""
    os.makedirs(folder, exist_ok=True)
    number = 1
    while True:
        path = os.path.join(folder, name if number == 1 else copying.numbered(name, number))
        if not os.path.lexists(path):
            with open(path, "xb") as file:
                file.write(data)
            return path
        try:
            if os.path.isfile(path) and os.path.getsize(path) == len(data):
                with open(path, "rb") as file:
                    if file.read() == data:
                        return path
        except OSError:
            pass
        number += 1


def bring(offer, what, progress=None, cancelled=None, dry_run=False, free=None, now=None):
    """Copies what was chosen (kinds and "bookmarks") and returns an Outcome.
    Raises copying.NoRoom, before anything is written, when it does not fit.
    progress and cancelled are as in copying.copy()."""
    what = [item for item in EVERYTHING if item in what and item in offer.choices()]
    outcome = Outcome(offer, what, dry_run, now or time.localtime())
    outcome.notes_folder = copying.destination("documents")
    batches = []
    for kind in what:
        if kind == BOOKMARKS:
            continue
        outcome.folders[kind] = copying.destination(kind)
        batches.append((kind, outcome.folders[kind], offer.found[kind].files))
        outcome.skipped.update(offer.found[kind].skipped)
        outcome.unreadable += offer.found[kind].unreadable
    pages = {}
    if BOOKMARKS in what:
        for browser, nodes in offer.bookmarks.items():
            title = _("Bookmarks from {browser}").format(browser=bookmarks.BROWSERS[browser])
            pages[browser] = (title, bookmarks.as_html(nodes, title).encode("utf-8"), bookmarks.count(nodes))

    extra = sum(len(data) for _title, data, _count in pages.values())
    copying.check_room([(None, outcome.notes_folder, [])] + batches, extra, free)
    outcome.tally = copying.copy(batches, progress, cancelled, dry_run)

    if outcome.finished():
        for browser, (title, data, count) in pages.items():
            path = os.path.join(outcome.notes_folder, title + ".html")
            if not dry_run:
                try:
                    path = write_once(outcome.notes_folder, title + ".html", data)
                except OSError:
                    outcome.tally.failed.append((path, copying.WRITE))
                    continue
            outcome.bookmark_files[browser] = (path, count)
    if not dry_run:
        stamp = time.strftime("%Y-%m-%d %H.%M", outcome.when)
        name = _("Summary of the copy, {date}").format(date=stamp) + ".txt"
        try:
            text = "\n".join(report(outcome)) + "\n"
            outcome.log = write_once(outcome.notes_folder, name, text.encode("utf-8", errors="replace"))
        except OSError:
            outcome.log = ""
    return outcome


def from_home(folder):
    """A folder as a person says it: "Documents/From Windows" for a folder
    in their home folder, the whole path for any other."""
    home = os.path.expanduser("~").rstrip("/")
    return folder[len(home) + 1:] if home and folder.startswith(home + "/") else folder


def how_to_import(file):
    """The two steps that get a bookmarks file into Firefox."""
    return [
        _("To put the bookmarks into Firefox:"),
        _("1. Open Firefox and press Ctrl+Shift+O. The bookmarks window opens."),
        _("2. There choose Import and Backup, then Import Bookmarks from HTML, and pick the file "
          "“{file}” in {folder}.").format(file=os.path.basename(file), folder=from_home(os.path.dirname(file))),
    ]


def stopped_text(outcome):
    """Why a run did not finish, or an empty text."""
    if outcome.tally.cancelled:
        return _("The copy was stopped before it finished. Start it again to copy the rest: what is already "
                 "here is not copied twice.")
    if outcome.tally.full:
        return _("The disk filled up before the copy finished. Make room and start it again: what is already "
                 "here is not copied twice.")
    return ""


def report(outcome):
    """The summary, as lines: what the log file holds and what the command
    prints."""
    tally, offer = outcome.tally, outcome.offer
    lines = [
        _("Bring files from Windows"),
        time.strftime("%Y-%m-%d %H:%M", outcome.when),
        "",
        _("From the drive {drive}, the files of {person}.").format(drive=offer.drive.name(), person=offer.person),
        _("Nothing on the Windows drive was changed."),
        "",
    ]
    if outcome.dry_run:
        lines += [_("This was a trial run. Nothing was copied; this is what a real run would do."), ""]
    if stopped_text(outcome):
        lines += [stopped_text(outcome), ""]

    lines.append(_("Copied: {files} ({size})").format(files=files_text(tally.files()), size=size_text(tally.bytes())))
    for kind, folder in outcome.folders.items():
        files, count = tally.copied.get(kind, (0, 0))
        lines.append("    " + _("{what}: {files} ({size}), into {folder}").format(
            what=kind_name(kind), files=files_text(files), size=size_text(count), folder=folder))
    if tally.already_there:
        lines.append(_("Already here from an earlier run and not copied again: {files}").format(
            files=files_text(tally.already_there)))

    if tally.renamed:
        lines += ["", _("Given a new name, because the name was taken or too long: {files}").format(
            files=files_text(len(tally.renamed)))]
        lines += listed(f"{source}  ->  {name}" for source, name in tally.renamed)

    skipped = outcome.skipped
    if skipped[windows.JUNK] or skipped[windows.SHORTCUT] or skipped[windows.LINK]:
        lines += ["", _("Left out on purpose:")]
        if skipped[windows.JUNK]:
            lines.append("    " + _("Windows's own files (desktop.ini, Thumbs.db, the recycle bin): {n}").format(
                n=skipped[windows.JUNK]))
        if skipped[windows.SHORTCUT]:
            lines.append("    " + _("Shortcuts to Windows programs (.lnk files): {n}").format(n=skipped[windows.SHORTCUT]))
        if skipped[windows.LINK]:
            lines.append("    " + _("Links to other folders: {n}").format(n=skipped[windows.LINK]))

    unread = outcome.unreadable + [path for path, why in tally.failed if why == copying.READ]
    if unread:
        lines += ["", _("Could not be read from the Windows drive: {n}").format(n=len(unread))]
        lines += listed(unread)
    unwritten = [path for path, why in tally.failed if why == copying.WRITE]
    if unwritten:
        lines += ["", _("Could not be written: {n}").format(n=len(unwritten))]
        lines += listed(unwritten)

    if outcome.bookmark_files:
        lines += ["", _("Bookmarks:")]
        for browser, (path, count) in outcome.bookmark_files.items():
            lines.append("    " + _("{browser}: {bookmarks}, in the file {file}").format(
                browser=bookmarks.BROWSERS[browser], bookmarks=bookmarks_text(count), file=path))
        lines += [""] + how_to_import(next(iter(outcome.bookmark_files.values()))[0])
    return lines


def listed(items):
    items = [str(item) for item in items]
    lines = ["    " + item for item in items[:LISTED]]
    if len(items) > LISTED:
        lines.append("    " + _("… and {n} more").format(n=len(items) - LISTED))
    return lines


def closing(outcome):
    """The last screen's text: the same facts as the report, in a few
    sentences."""
    tally = outcome.tally
    parts = []
    if stopped_text(outcome):
        parts.append(stopped_text(outcome))
    parts.append(_("Copied: {files} ({size})").format(files=files_text(tally.files()), size=size_text(tally.bytes())))
    if tally.already_there:
        parts.append(_("Already here from an earlier run and not copied again: {files}").format(
            files=files_text(tally.already_there)))
    problems = len(outcome.unreadable) + len(tally.failed)
    if problems:
        parts.append(ngettext("{n} file or folder could not be copied. The summary lists it.",
                              "{n} files or folders could not be copied. The summary lists them.",
                              problems).format(n=problems))
    # After a run that was stopped, only the folders something went into.
    reached = [kind for kind in outcome.folders if tally.copied.get(kind, (0, 0))[0] or outcome.finished()]
    if reached:
        parts.append(_("The files are in folders named “{name}” inside your {places}.").format(
            name=_("From Windows"), places=", ".join(kind_name(kind) for kind in reached)))
    if outcome.bookmark_files:
        parts.append("\n".join(how_to_import(next(iter(outcome.bookmark_files.values()))[0])))
    if outcome.log:
        parts.append(_("A summary is saved as “{file}” in {folder}.").format(
            file=os.path.basename(outcome.log), folder=from_home(os.path.dirname(outcome.log))))
    return "\n\n".join(parts)
