"""The command, run the way a person would run it."""

import json
import os
import subprocess
import sys
import unittest

import support
from test_bookmarks import CHROME, chrome_json


class CommandTestCase(support.ImportTestCase):
    def setUp(self):
        super().setUp()
        self.windows({"Users/An/Documents/a.txt": b"aaaa", "Users/An/Pictures/p.jpg": b"pp",
                      "Users/Binh/Documents/b.txt": b"b",
                      f"{CHROME}/Default/Bookmarks": chrome_json(bar=[("A", "https://a.example/")])},
                     people=("An", "Binh"))
        self.before = support.snapshot(self.drive)

    def run_command(self, *arguments):
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        environment.pop("PYTHONPATH", None)  # the command finds its own code
        return subprocess.run([sys.executable, str(support.COMMAND), *arguments], capture_output=True, text=True,
                              env=environment, timeout=120)


class ListTest(CommandTestCase):
    def test_a_drive_given_as_a_folder(self):
        done = self.run_command("--list", "--drive", str(self.drive))
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        listed = json.loads(done.stdout)["drives"]
        self.assertEqual(len(listed), 1)
        self.assertEqual((listed[0]["state"], listed[0]["mount_point"], listed[0]["problem"]), ("ready", str(self.drive), ""))
        people = {person["name"]: person["has"] for person in listed[0]["people"]}
        self.assertEqual(sorted(people), ["An", "Binh"])
        self.assertEqual(people["An"]["documents"], {"files": 1, "bytes": 4, "folders": [str(self.drive / "Users/An/Documents")]})
        self.assertEqual(people["An"]["bookmarks"], {"chrome": 1})
        self.assertEqual(people["Binh"]["bookmarks"], {})
        self.assertEqual(support.snapshot(self.drive), self.before)
        self.assertEqual(list(self.home.iterdir()), [])


class CopyTest(CommandTestCase):
    def test_copy(self):
        done = self.run_command("--copy", "--drive", str(self.drive), "--person", "An", "--what", "documents,bookmarks")
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("Copied: 1 file (4 bytes)", done.stdout)
        self.assertIn("This summary is saved as ", done.stdout)
        arrived = support.files_under(self.account())
        self.assertEqual(arrived["a.txt"], b"aaaa")
        self.assertIn("Bookmarks from Chrome.html", arrived)
        self.assertEqual(len(arrived), 3)  # with the summary
        self.assertFalse((self.home / "Pictures").exists())
        self.assertEqual(support.snapshot(self.drive), self.before)

    def test_a_trial_run(self):
        done = self.run_command("--copy", "--drive", str(self.drive), "--person", "an", "--dry-run")
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("This was a trial run.", done.stdout)
        self.assertIn("Copied: 2 files (6 bytes)", done.stdout)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_several_people_and_none_named(self):
        done = self.run_command("--copy", "--drive", str(self.drive))
        self.assertEqual(done.returncode, 1)
        self.assertIn("--person: An, Binh", done.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_someone_who_is_not_there(self):
        for name in ("Chi", "Public", "../../home"):
            done = self.run_command("--copy", "--drive", str(self.drive), "--person", name)
            self.assertEqual(done.returncode, 1, name)
            self.assertIn("It has: An, Binh", done.stderr)

    def test_a_folder_that_is_not_a_windows_drive(self):
        done = self.run_command("--copy", "--drive", str(self.home), "--person", "An")
        self.assertEqual(done.returncode, 1)
        self.assertIn("is not a Windows drive", done.stderr)

    def test_an_unknown_kind(self):
        done = self.run_command("--copy", "--drive", str(self.drive), "--person", "An", "--what", "documents,games")
        self.assertEqual(done.returncode, 2)
        self.assertIn("games", done.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_options_without_copy_or_list(self):
        done = self.run_command("--person", "An", "--what", "documents")
        self.assertEqual(done.returncode, 2)
        self.assertIn("--copy or --list", done.stderr)

    def test_help(self):
        done = self.run_command("--help")
        self.assertEqual(done.returncode, 0)
        for option in ("--list", "--copy", "--drive", "--person", "--what", "--dry-run"):
            self.assertIn(option, done.stdout)


if __name__ == "__main__":
    unittest.main()
