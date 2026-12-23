"""The people on a Windows drive and what each of them has to copy.

Everything here only lists folders and reads sizes. Links (Windows calls its
own kind "junctions": Documents/My Music is one) are never followed, so the
walk cannot leave the folder it started in or go round in circles.
"""

import collections
import os

from .drives import child, real_folder

# Folders under Users that are not a person. defaultuser0 is an account
# Windows makes while it is being set up and often leaves behind.
NOT_PEOPLE = {"public", "default", "default user", "all users", "desktop.ini", "defaultuser0"}

# What can be copied, in the order it is offered, and the folder's name in a
# Windows account. The names are the same in every language of Windows: a
# Vietnamese Windows shows "Tài liệu" but the folder on the drive is Documents.
FOLDERS = {
    "documents": "Documents",
    "pictures": "Pictures",
    "desktop": "Desktop",
    "downloads": "Downloads",
    "music": "Music",
    "videos": "Videos",
}
# OneDrive's backup moves these three into the OneDrive folder.
IN_ONEDRIVE = ("documents", "pictures", "desktop")

# Why something was left out.
JUNK = "junk"  # Windows's own files: desktop.ini, Thumbs.db, the recycle bin
SHORTCUT = "shortcut"  # *.lnk, which only Windows can open
LINK = "link"  # a link or junction to another place
UNREADABLE = "unreadable"

JUNK_NAMES = {"desktop.ini", "thumbs.db", "$recycle.bin"}


def people(root):
    """The names of the people with an account on the drive."""
    users = child(root, "Users")
    found = []
    if not users:
        return found
    try:
        with os.scandir(users) as entries:
            for entry in entries:
                if entry.name.casefold() in NOT_PEOPLE:
                    continue
                try:
                    if entry.is_dir(follow_symlinks=False) and not entry.is_symlink():
                        found.append(entry.name)
                except OSError:
                    continue
    except OSError:
        return []
    return sorted(found, key=str.casefold)


def profile(root, person):
    """The folder of a person's account, or None. Only the names people()
    gives are accepted, so that a made-up name ("../..") leads nowhere."""
    names = people(root)
    for name in names:
        if name == person:
            return os.path.join(child(root, "Users"), name)
    for name in names:
        if name.casefold() == person.casefold():
            return os.path.join(child(root, "Users"), name)
    return None


def find(folder, *names):
    """folder/name/name/…, each step found without regard to capitals; None
    when a step is missing or is a link."""
    for name in names:
        folder = child(folder, name) if folder else None
        if not real_folder(folder):
            return None
    return folder


def one_drives(account):
    """The OneDrive folders in an account: "OneDrive", and "OneDrive - Name"
    for a work or school account."""
    found = []
    try:
        with os.scandir(account) as entries:
            for entry in entries:
                name = entry.name.casefold()
                if (name == "onedrive" or name.startswith("onedrive - ")) and real_folder(entry.path):
                    found.append(entry.path)
    except OSError:
        pass
    return sorted(found)


def source_folders(account, kind):
    """The folders that hold a person's documents (pictures, …): the usual
    one and the one inside OneDrive, whichever exist."""
    found = []
    usual = find(account, FOLDERS[kind])
    if usual:
        found.append(usual)
    if kind in IN_ONEDRIVE:
        for one_drive in one_drives(account):
            moved = find(one_drive, FOLDERS[kind])
            if moved:
                found.append(moved)
    return found


def left_out(name, is_folder):
    """Why a file or folder is not worth copying (JUNK, SHORTCUT), or None."""
    lowered = name.casefold()
    if lowered in JUNK_NAMES or lowered.startswith("ntuser."):
        return JUNK
    if not is_folder and lowered.endswith(".lnk"):
        return SHORTCUT
    return None


class File:
    __slots__ = ("source", "relative", "size", "modified")

    def __init__(self, source, relative, size, modified):
        self.source = source  # the full path on the Windows drive
        self.relative = relative  # the path below Documents (Pictures, …), with "/"
        self.size = size
        self.modified = modified  # nanoseconds


class Found:
    """What a walk through some folders found."""

    def __init__(self):
        self.files = []
        self.bytes = 0
        self.skipped = collections.Counter()  # reason -> how many
        self.unreadable = []  # the paths behind skipped[UNREADABLE]

    def cannot_read(self, path):
        self.skipped[UNREADABLE] += 1
        self.unreadable.append(path)


def scan(folders, cancelled=None):
    """Every file under the folders, with sizes, and a count of what is left
    out and why. Opens no file."""
    found = Found()
    for top in folders:
        waiting = [(top, "")]
        while waiting:
            if cancelled is not None and cancelled():
                return found
            folder, relative = waiting.pop()
            try:
                with os.scandir(folder) as listing:
                    entries = sorted(listing, key=lambda entry: entry.name)
            except OSError:
                found.cannot_read(folder)
                continue
            below = []
            for entry in entries:
                inside = f"{relative}/{entry.name}" if relative else entry.name
                try:
                    if entry.is_symlink():
                        found.skipped[LINK] += 1
                        continue
                    is_folder = entry.is_dir(follow_symlinks=False)
                    reason = left_out(entry.name, is_folder)
                    if reason:
                        found.skipped[reason] += 1
                    elif is_folder:
                        below.append((entry.path, inside))
                    elif entry.is_file(follow_symlinks=False):
                        status = entry.stat(follow_symlinks=False)
                        found.files.append(File(entry.path, inside, status.st_size, status.st_mtime_ns))
                        found.bytes += status.st_size
                    else:
                        found.cannot_read(entry.path)
                except OSError:
                    found.cannot_read(entry.path)
            waiting.extend(reversed(below))
    return found
