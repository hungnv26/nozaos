"""What the tests of "Bring files from Windows" share.

Importing this module is the first thing every test file does. It points the
home folder at a throwaway place, so that no test can write into the
Documents of whoever runs it, and keeps the program's texts in English,
which is what the tests compare with. ImportTestCase then gives each test a
fresh home folder and a place to build a made-up Windows drive.

Run the tests from the top of the repo:

    PYTHONPATH=system_files/usr/lib/nozaos-import python3 -m unittest discover -s tests/import -v
"""

import atexit
import hashlib
import os
import pathlib
import shutil
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
COMMAND = REPO / "system_files" / "usr" / "bin" / "nozaos-import-windows"

# 2021-03-04 05:06:07 UTC: the modification time the made-up files get, well
# away from the time the tests run at.
THEN = 1614834367


def safe_environment(home):
    home = pathlib.Path(home)
    return {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        # Instead of /usr/share/locale: with no translations to find, the
        # texts are English whatever the desktop of whoever runs the tests
        # is set to. test_i18n.py tries Vietnamese.
        "NOZAOS_LOCALE_DIR": str(home / "no-translations"),
    }


_first_home = tempfile.mkdtemp(prefix="nozaos-import-tests-")
atexit.register(shutil.rmtree, _first_home, ignore_errors=True)
os.environ.update(safe_environment(_first_home))


def write(path, data=b"x", modified=THEN):
    """A file with this content and modification time; folders as needed."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    os.utime(path, (modified, modified))
    return path


def snapshot(folder):
    """Everything in a folder: {path: (kind, size, modification time, hash
    of the content)}. Two snapshots are equal when nothing in the folder was
    added, removed, renamed, rewritten or touched."""
    seen = {}
    for here, folders, files in os.walk(folder):
        for name in folders + files:
            path = os.path.join(here, name)
            status = os.lstat(path)
            if os.path.islink(path):
                seen[path] = ("link", os.readlink(path))
            elif os.path.isdir(path):
                seen[path] = ("folder", status.st_mtime_ns)
            else:
                with open(path, "rb") as file:
                    seen[path] = ("file", status.st_size, status.st_mtime_ns, hashlib.sha256(file.read()).hexdigest())
    return seen


def files_under(folder):
    """{path below the folder: content} of every file in it."""
    folder = pathlib.Path(folder)
    return {str(path.relative_to(folder)): path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file()}


class ImportTestCase(unittest.TestCase):
    """A test with a home folder of its own and a folder `self.drive` to
    build a Windows drive in. Both are removed afterwards."""

    def setUp(self):
        self.folder = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-import-test-"))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.home = self.folder / "home"
        self.home.mkdir()
        self.drive = self.folder / "windows"
        patch = mock.patch.dict(os.environ, safe_environment(self.home))
        patch.start()
        self.addCleanup(patch.stop)

    def windows(self, files=None, people=("An",)):
        """A made-up Windows drive in self.drive. Windows writes its own
        folders with capitals; the tests that are about capitals make
        theirs by hand."""
        (self.drive / "Windows" / "System32").mkdir(parents=True, exist_ok=True)
        for name in ("Public", "Default") + tuple(people):
            (self.drive / "Users" / name).mkdir(parents=True, exist_ok=True)
        (self.drive / "Users" / "desktop.ini").write_bytes(b"[.ShellClassInfo]")
        for path, data in (files or {}).items():
            write(self.drive / path, data)
        return self.drive

    def account(self, kind="Documents"):
        """Where copied documents end up: ~/Documents/From Windows."""
        return self.home / kind / "From Windows"
