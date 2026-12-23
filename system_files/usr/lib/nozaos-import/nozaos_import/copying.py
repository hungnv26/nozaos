"""The copy itself.

Rules it keeps:

- A file that is already in the NozaOS account is never overwritten. If the
  name is taken by a different file, the new one is written as "name (2)".
- A file that is there already with the same size and the same modification
  time is the same file from an earlier run, and is not copied again. So
  after an interruption the program can simply be run once more.
- A file is written under a temporary name and gets its real name only when
  it is complete, with the modification time it had on Windows. A half-copied
  file therefore never looks like a finished one.
- Files on the Windows drive are opened for reading only, and a link there is
  never followed.
"""

import errno
import os
import shutil
import stat
import subprocess

from .i18n import _

CHUNK = 1024 * 1024
PART = ".nozaos-import.part"  # the file being written, in the folder it will end up in
LONGEST_NAME = 255  # bytes; what Linux file systems allow for one name
SPARE = 64 * 1024 * 1024  # room that must stay free after the copy
CLOSE_ENOUGH = 2_000_000_000  # two seconds in nanoseconds: file systems round times differently

# The name of each folder for `xdg-user-dir`, and what it is called when
# that command cannot say (a Vietnamese desktop has "Tài liệu" for Documents).
ACCOUNT_FOLDERS = {
    "documents": ("DOCUMENTS", "Documents"),
    "pictures": ("PICTURES", "Pictures"),
    "desktop": ("DESKTOP", "Desktop"),
    "downloads": ("DOWNLOAD", "Downloads"),
    "music": ("MUSIC", "Music"),
    "videos": ("VIDEOS", "Videos"),
}

READ = "read"  # why a file failed: it could not be read from the Windows drive
WRITE = "write"  # … or could not be written into the account


class Cancelled(Exception):
    pass


class Full(Exception):
    """The disk filled up while copying."""


class NoRoom(Exception):
    """Found before copying: the files do not fit."""

    def __init__(self, needed, free):
        super().__init__(f"needs {needed} bytes, {free} free")
        self.needed = needed
        self.free = free


class _Unreadable(Exception):
    pass


class _Unwritable(Exception):
    pass


def account_folder(kind):
    """The person's Documents (Pictures, …) folder on NozaOS."""
    home = os.path.expanduser("~")
    code, usual = ACCOUNT_FOLDERS[kind]
    try:
        told = subprocess.run(["xdg-user-dir", code], capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        told = ""
    # xdg-user-dir answers with the home folder itself for a folder it does
    # not know; files do not belong loose in there.
    if not told or not os.path.isabs(told) or os.path.realpath(told) == os.path.realpath(home):
        return os.path.join(home, usual)
    return told


def destination(kind):
    """Where the copied documents (pictures, …) go."""
    return os.path.join(account_folder(kind), _("From Windows"))


def fitted(name, room=LONGEST_NAME - 16):
    """The name, shortened if Linux could not store it. Windows allows 255
    characters and Linux 255 bytes, and a Vietnamese letter takes two or
    three bytes, so a long name that was fine on Windows can be too long
    here. The ending (".docx") is kept. The 16 spare bytes are for " (2)"."""
    if len(os.fsencode(name)) <= room:
        return name
    stem, ending = os.path.splitext(name)
    if len(os.fsencode(ending)) > 20:
        stem, ending = name, ""
    while stem and len(os.fsencode(stem + ending)) > room:
        stem = stem[:-1]
    return (stem.rstrip() or "_") + ending


def numbered(name, number):
    stem, ending = os.path.splitext(name)
    return f"{stem} ({number}){ending}"


def same(path, size, modified):
    """Is the file at `path` the one with this size and modification time?"""
    try:
        status = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISREG(status.st_mode) and status.st_size == size and abs(status.st_mtime_ns - modified) < CLOSE_ENOUGH


def spot(folder, relative, size, modified):
    """Where a file goes: (path, already there?). The path is free, or holds
    this very file from an earlier run."""
    steps = [fitted(step) for step in relative.split("/")]
    into, name = os.path.join(folder, *steps[:-1]), steps[-1]
    number = 1
    while True:
        path = os.path.join(into, name if number == 1 else numbered(name, number))
        if not os.path.lexists(path):
            return path, False
        if same(path, size, modified):
            return path, True
        number += 1


def nearest(folder):
    """The folder itself or the closest folder above it that exists."""
    folder = os.path.abspath(folder)
    while not os.path.isdir(folder) and os.path.dirname(folder) != folder:
        folder = os.path.dirname(folder)
    return folder


def disk_free(folder):
    return shutil.disk_usage(folder).free


def check_room(batches, extra=0, free=None):
    """Raises NoRoom when the files that are not there yet do not fit, with
    SPARE left over. batches: [(key, destination folder, files)]. `extra` is
    for what else will be written to the first folder's disk. `free` is for
    the tests."""
    free = free or disk_free
    needed = {}  # disk -> [bytes, a folder on it]
    for index, (_key, folder, files) in enumerate(batches):
        base = nearest(folder)
        entry = needed.setdefault(os.stat(base).st_dev, [0, base])
        if index == 0:
            entry[0] += extra
        for file in files:
            if not spot(folder, file.relative, file.size, file.modified)[1]:
                entry[0] += file.size
    for count, base in needed.values():
        room = free(base)
        if count and count + SPARE > room:
            raise NoRoom(count, room)


class Tally:
    """What a copy did."""

    def __init__(self):
        self.copied = {}  # key -> [files, bytes]
        self.already_there = 0
        self.renamed = []  # (path on Windows, the name it got)
        self.failed = []  # (path on Windows, READ or WRITE)
        self.cancelled = False
        self.full = False

    def files(self):
        return sum(files for files, _bytes in self.copied.values())

    def bytes(self):
        return sum(count for _files, count in self.copied.values())


def copy_one(source, target, modified, step, cancelled):
    """Copies one file to a path that is free. `step` is told the number of
    bytes after each piece."""
    folder = os.path.dirname(target)
    part = os.path.join(folder, PART)
    try:
        descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0))
    except OSError as error:
        raise _Unreadable(str(error)) from error
    try:
        with os.fdopen(descriptor, "rb") as reading:
            try:
                os.makedirs(folder, exist_ok=True)
                writing = open(part, "wb")
            except OSError as error:
                raise (Full() if error.errno in (errno.ENOSPC, errno.EDQUOT) else _Unwritable(str(error))) from error
            with writing:
                while True:
                    if cancelled is not None and cancelled():
                        raise Cancelled()
                    try:
                        piece = reading.read(CHUNK)
                    except OSError as error:
                        raise _Unreadable(str(error)) from error
                    if not piece:
                        break
                    try:
                        writing.write(piece)
                    except OSError as error:
                        raise (Full() if error.errno in (errno.ENOSPC, errno.EDQUOT) else _Unwritable(str(error))) from error
                    step(len(piece))
                try:
                    writing.flush()
                except OSError as error:
                    raise (Full() if error.errno in (errno.ENOSPC, errno.EDQUOT) else _Unwritable(str(error))) from error
        try:
            os.utime(part, ns=(modified, modified))
            if os.path.lexists(target):  # cannot be, spot() found it free; never overwrite all the same
                raise _Unwritable("the name was taken meanwhile")
            os.rename(part, target)
        except OSError as error:
            raise _Unwritable(str(error)) from error
    except BaseException:
        try:
            os.unlink(part)
        except OSError:
            pass
        raise


def copy(batches, progress=None, cancelled=None, dry_run=False):
    """Copies the files of every batch into its folder and returns a Tally.

    batches: [(key, destination folder, [windows.File])].
    progress(files done, bytes done, name of the file being copied) is
    called before every file and after every piece of a large one; a file
    that is already there counts as done. cancelled() is asked just as
    often; when it says yes the copy stops and the half-written file is
    removed. With dry_run nothing is written.
    """
    tally = Tally()
    done_files = done_bytes = 0
    tidied = set()
    for key, folder, files in batches:
        count = tally.copied.setdefault(key, [0, 0])
        for file in files:
            if cancelled is not None and cancelled():
                tally.cancelled = True
                return tally
            if progress is not None:
                progress(done_files, done_bytes, file.relative)
            target, there = spot(folder, file.relative, file.size, file.modified)
            before = done_bytes
            into = os.path.dirname(target)
            if not dry_run and into not in tidied:
                # What a run that was cut off (power, a pulled cable) left
                # half-written in this folder. It is this program's own file.
                tidied.add(into)
                try:
                    os.unlink(os.path.join(into, PART))
                except OSError:
                    pass
            if there:
                tally.already_there += 1
            else:
                try:
                    if not dry_run:
                        def step(length, before=before, name=file.relative):
                            nonlocal done_bytes
                            done_bytes = min(done_bytes + length, before + file.size)
                            if progress is not None:
                                progress(done_files, done_bytes, name)

                        copy_one(file.source, target, file.modified, step, cancelled)
                    count[0] += 1
                    count[1] += file.size
                    if os.path.basename(target) != file.relative.rsplit("/", 1)[-1]:
                        tally.renamed.append((file.source, os.path.basename(target)))
                except Cancelled:
                    tally.cancelled = True
                    return tally
                except Full:
                    tally.full = True
                    return tally
                except _Unreadable:
                    tally.failed.append((file.source, READ))
                except _Unwritable:
                    tally.failed.append((file.source, WRITE))
            done_files += 1
            done_bytes = before + file.size
    if progress is not None:
        progress(done_files, done_bytes, "")
    return tally
