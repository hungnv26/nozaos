"""The whole job on a made-up Windows drive: what is offered, what arrives
in the account, the bookmark files and the summary."""

import time
import unittest

import support
from nozaos_import import copying, drives, job
from test_bookmarks import CHROME, FIREFOX, chrome_json, firefox_database

WHEN = time.struct_time((2026, 12, 23, 15, 4, 0, 2, 357, 0))
LOG = "Summary of the copy, 2026-12-23 15.04.txt"

FILES = {
    "Users/An/Documents/letter.docx": b"dear",
    "Users/An/Documents/Tax/2020.pdf": b"tax 2020",
    "Users/An/Documents/desktop.ini": b"junk",
    "Users/An/Documents/Word.lnk": b"shortcut",
    "Users/An/OneDrive/Pictures/Hà Nội/phố.jpg": b"jpeg",
    "Users/An/Desktop/todo.txt": b"todo",
    "Users/An/Downloads/setup.exe": b"MZ",
    "Users/An/Videos/clip.mp4": b"video",
    "Users/An/AppData/Local/Temp/not-copied.tmp": b"never",
    "Users/An/NTUSER.DAT": b"never",
    "Users/Binh/Documents/binh.txt": b"someone else's",
}


class JobTestCase(support.ImportTestCase):
    def setUp(self):
        super().setUp()
        self.windows(dict(FILES), people=("An", "Binh"))
        support.write(self.drive / CHROME / "Default" / "Bookmarks",
                      chrome_json(bar=[("Báo", "https://vnexpress.net/")], other=[("Later", "https://example.org/later")]))
        firefox_database(self.drive / FIREFOX / "ab12.default-release" / "places.sqlite",
                         menu=[("Phở", "https://example.org/pho")])
        self.disk = drives.folder_drive(str(self.drive))
        self.before = support.snapshot(self.drive)

    def bring(self, what=job.EVERYTHING, **more):
        return job.bring(job.look(self.disk, "An"), what, now=WHEN, **more)

    def assertDriveUntouched(self):
        self.assertEqual(support.snapshot(self.drive), self.before, "the Windows drive was touched")


class LookTest(JobTestCase):
    def test_what_a_person_has(self):
        offer = job.look(self.disk, "An")
        self.assertEqual(offer.choices(), ["documents", "pictures", "desktop", "downloads", "videos", "bookmarks"])
        described = offer.as_dict()
        self.assertEqual(described["name"], "An")
        self.assertEqual(described["has"]["documents"],
                         {"files": 2, "bytes": 12, "folders": [str(self.drive / "Users/An/Documents")]})
        self.assertEqual(described["has"]["pictures"]["folders"], [str(self.drive / "Users/An/OneDrive/Pictures")])
        self.assertEqual(described["has"]["music"], {"files": 0, "bytes": 0, "folders": []})
        self.assertEqual(described["has"]["bookmarks"], {"chrome": 2, "firefox": 1})
        self.assertEqual(offer.files(), 6)
        self.assertDriveUntouched()

    def test_nobody_by_that_name(self):
        self.assertIsNone(job.look(self.disk, "Nobody"))
        self.assertIsNone(job.look(self.disk, "Public/../An"))


class BringTest(JobTestCase):
    def test_everything_arrives_in_the_matching_folders(self):
        outcome = self.bring()
        self.assertTrue(outcome.finished())
        self.assertEqual(support.files_under(self.home / "Pictures"), {"From Windows/Hà Nội/phố.jpg": b"jpeg"})
        self.assertEqual(support.files_under(self.home / "Desktop"), {"From Windows/todo.txt": b"todo"})
        self.assertEqual(support.files_under(self.home / "Downloads"), {"From Windows/setup.exe": b"MZ"})
        self.assertEqual(support.files_under(self.home / "Videos"), {"From Windows/clip.mp4": b"video"})
        documents = support.files_under(self.account())
        self.assertEqual(sorted(documents), ["Bookmarks from Chrome.html", "Bookmarks from Firefox.html", LOG,
                                             "Tax/2020.pdf", "letter.docx"])
        self.assertEqual(documents["Tax/2020.pdf"], b"tax 2020")
        self.assertFalse((self.home / "Music").exists())
        # Nothing went anywhere else in the account.
        self.assertEqual(sorted(path.name for path in self.home.iterdir()),
                         ["Desktop", "Documents", "Downloads", "Pictures", "Videos"])
        self.assertEqual((outcome.tally.files(), outcome.tally.bytes()), (6, 27))
        self.assertEqual(dict(outcome.skipped), {"junk": 1, "shortcut": 1})
        self.assertDriveUntouched()

    def test_only_what_was_chosen(self):
        outcome = self.bring(["pictures", "music", "nonsense"])
        self.assertEqual(outcome.what, ["pictures"])
        self.assertEqual(sorted(path.name for path in self.home.iterdir()), ["Documents", "Pictures"])
        self.assertEqual(sorted(support.files_under(self.account())), [LOG], "only the summary goes into Documents")

    def test_the_bookmark_files(self):
        outcome = self.bring(["bookmarks"])
        chrome = (self.account() / "Bookmarks from Chrome.html").read_text(encoding="utf-8")
        self.assertTrue(chrome.startswith("<!DOCTYPE NETSCAPE-Bookmark-file-1>"))
        self.assertIn('<DT><A HREF="https://vnexpress.net/" ADD_DATE="%d">Báo</A>' % support.THEN, chrome)
        self.assertIn("https://example.org/later", chrome)
        firefox = (self.account() / "Bookmarks from Firefox.html").read_text(encoding="utf-8")
        self.assertIn('<DT><A HREF="https://example.org/pho"', firefox)
        self.assertEqual({browser: count for browser, (_path, count) in outcome.bookmark_files.items()},
                         {"chrome": 2, "firefox": 1})
        self.assertEqual(outcome.tally.files(), 0)
        self.assertDriveUntouched()

    def test_a_second_run_adds_nothing_but_its_own_summary(self):
        self.bring()
        first = support.snapshot(self.home)
        outcome = job.bring(job.look(self.disk, "An"), job.EVERYTHING, now=WHEN)
        added = sorted(set(support.snapshot(self.home)) - set(first))
        self.assertEqual(added, [str(self.account() / "Summary of the copy, 2026-12-23 15.04 (2).txt")])
        self.assertEqual({path: what for path, what in support.snapshot(self.home).items() if path in first and what[0] == "file"},
                         {path: what for path, what in first.items() if what[0] == "file"})
        self.assertEqual((outcome.tally.files(), outcome.tally.already_there), (0, 6))

    def test_changed_bookmarks_get_a_second_file(self):
        self.bring(["bookmarks"])
        support.write(self.drive / CHROME / "Default" / "Bookmarks", chrome_json(bar=[("New", "https://new.example/")]))
        self.bring(["bookmarks"])
        names = sorted(name for name in support.files_under(self.account()) if name.startswith("Bookmarks"))
        self.assertEqual(names, ["Bookmarks from Chrome (2).html", "Bookmarks from Chrome.html", "Bookmarks from Firefox.html"])

    def test_a_trial_run_writes_nothing_at_all(self):
        outcome = self.bring(dry_run=True)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertEqual((outcome.tally.files(), outcome.tally.bytes(), outcome.log), (6, 27, ""))
        self.assertEqual(set(outcome.bookmark_files), {"chrome", "firefox"})
        self.assertIn("This was a trial run. Nothing was copied; this is what a real run would do.", job.report(outcome))
        self.assertDriveUntouched()

    def test_a_full_disk_stops_it_before_anything_is_written(self):
        with self.assertRaises(copying.NoRoom) as raised:
            self.bring(free=lambda folder: copying.SPARE)
        self.assertGreater(raised.exception.needed, 27)  # the files and the bookmark pages
        self.assertEqual(list(self.home.iterdir()), [])

    def test_cancelling_keeps_what_was_copied_and_says_so(self):
        seen = []
        outcome = self.bring(progress=lambda files, count, name: seen.append(files), cancelled=lambda: 3 in seen)
        self.assertTrue(outcome.tally.cancelled)
        self.assertFalse(outcome.finished())
        self.assertEqual(outcome.tally.files(), 3)
        self.assertEqual(outcome.bookmark_files, {}, "bookmarks are written at the end of a run that finished")
        log = (self.account() / LOG).read_text(encoding="utf-8")
        self.assertIn("The copy was stopped before it finished.", log)
        self.assertIn("The copy was stopped before it finished.", job.closing(outcome))
        self.assertIn("inside your Documents, Pictures.", job.closing(outcome))
        # The next run copies the other three and nothing twice.
        outcome = job.bring(job.look(self.disk, "An"), job.EVERYTHING, now=WHEN)
        self.assertEqual((outcome.tally.files(), outcome.tally.already_there), (3, 3))


class ReportTest(JobTestCase):
    def test_the_summary_file(self):
        support.write(self.account() / "letter.docx", b"another letter", modified=1)
        outcome = self.bring()
        log = (self.account() / LOG).read_text(encoding="utf-8")
        self.assertEqual(log, "\n".join(job.report(outcome)) + "\n")
        self.assertEqual(outcome.log, str(self.account() / LOG))
        for line in [
            "Bring files from Windows",
            "2026-12-23 15:04",
            "From the drive windows, the files of An.",
            "Nothing on the Windows drive was changed.",
            "Copied: 6 files (27 bytes)",
            f"    Documents: 2 files (12 bytes), into {self.account()}",
            f"    Pictures: 1 file (4 bytes), into {self.account('Pictures')}",
            "Given a new name, because the name was taken or too long: 1 file",
            f"    {self.drive}/Users/An/Documents/letter.docx  ->  letter (2).docx",
            "Left out on purpose:",
            "    Windows's own files (desktop.ini, Thumbs.db, the recycle bin): 1",
            "    Shortcuts to Windows programs (.lnk files): 1",
            "Bookmarks:",
            f"    Chrome: 2 bookmarks, in the file {self.account()}/Bookmarks from Chrome.html",
            f"    Firefox: 1 bookmark, in the file {self.account()}/Bookmarks from Firefox.html",
            "To put the bookmarks into Firefox:",
            "1. Open Firefox and press Ctrl+Shift+O. The bookmarks window opens.",
        ]:
            self.assertIn(line + "\n", log)
        self.assertNotIn("Could not be", log)
        self.assertNotIn("binh", log.lower())

    def test_files_that_could_not_be_copied_are_listed(self):
        offer = job.look(self.disk, "An")
        offer.found["documents"].cannot_read(str(self.drive / "Users/An/Documents/Locked"))
        outcome = job.bring(offer, ["documents"], now=WHEN)
        outcome.tally.failed.append(("/somewhere/else.txt", copying.WRITE))
        lines = job.report(outcome)
        self.assertIn("Could not be read from the Windows drive: 1", lines)
        self.assertIn(f"    {self.drive}/Users/An/Documents/Locked", lines)
        self.assertIn("Could not be written: 1", lines)
        self.assertIn("2 files or folders could not be copied. The summary lists them.", job.closing(outcome))

    def test_folders_are_named_from_the_home_folder(self):
        self.assertEqual(job.from_home(str(self.account())), "Documents/From Windows")
        self.assertEqual(job.from_home("/run/media/an/Disk/From Windows"), "/run/media/an/Disk/From Windows")
        self.assertEqual(job.from_home(str(self.home) + "-other/x"), str(self.home) + "-other/x")

    def test_long_lists_are_cut(self):
        self.assertEqual(job.listed(range(job.LISTED + 5))[-2:], [f"    {job.LISTED - 1}", "    … and 5 more"])

    def test_the_last_screen(self):
        text = job.closing(self.bring())
        self.assertIn("Copied: 6 files (27 bytes)", text)
        self.assertIn("The files are in folders named “From Windows” inside your Documents, Pictures, Desktop, "
                      "Downloads, Videos.", text)
        self.assertIn("pick the file “Bookmarks from Chrome.html” in Documents/From Windows.", text)
        self.assertIn(f"A summary is saved as “{LOG}” in Documents/From Windows.", text)
        self.assertNotIn("could not be copied", text)


if __name__ == "__main__":
    unittest.main()
