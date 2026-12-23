"""The people on a made-up Windows drive and what each has."""

import os
import unittest
from unittest import mock

import support
from nozaos_import import windows


class PeopleTest(support.ImportTestCase):
    def test_people_are_the_folders_that_are_not_windows_own(self):
        self.windows(people=("An", "binh", "Châu"))
        users = self.drive / "Users"
        (users / "defaultuser0").mkdir()
        (users / "Default User").symlink_to(users / "Default")  # a junction on a real drive
        (users / "All Users").symlink_to(self.drive / "Windows")
        support.write(users / "a-file.txt")
        self.assertEqual(windows.people(self.drive), ["An", "binh", "Châu"])

    def test_capitals_do_not_matter(self):
        (self.drive / "WINDOWS").mkdir(parents=True)
        for name in ("PUBLIC", "default", "Lan"):
            (self.drive / "users" / name).mkdir(parents=True)
        self.assertEqual(windows.people(self.drive), ["Lan"])
        self.assertEqual(windows.profile(self.drive, "lan"), str(self.drive / "users" / "Lan"))
        self.assertIsNone(windows.profile(self.drive, "Nobody"))

    def test_a_drive_without_users(self):
        self.assertEqual(windows.people(self.folder / "not-there"), [])


class FoldersTest(support.ImportTestCase):
    def test_the_usual_folders(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Music/b.mp3": b"b"})
        account = windows.profile(self.drive, "An")
        self.assertEqual(windows.source_folders(account, "documents"), [str(self.drive / "Users/An/Documents")])
        self.assertEqual(windows.source_folders(account, "pictures"), [])

    def test_folders_moved_into_onedrive(self):
        self.windows({
            "Users/An/Documents/old.txt": b"1",
            "Users/An/OneDrive/Documents/new.txt": b"2",
            "Users/An/OneDrive/Pictures/p.jpg": b"3",
            "Users/An/OneDrive - Contoso/Desktop/d.txt": b"4",
            "Users/An/OneDrive/Music/not-moved-by-onedrive.mp3": b"5",
        })
        account = windows.profile(self.drive, "An")
        base = self.drive / "Users" / "An"
        self.assertEqual(windows.source_folders(account, "documents"),
                         [str(base / "Documents"), str(base / "OneDrive" / "Documents")])
        self.assertEqual(windows.source_folders(account, "pictures"), [str(base / "OneDrive" / "Pictures")])
        self.assertEqual(windows.source_folders(account, "desktop"), [str(base / "OneDrive - Contoso" / "Desktop")])
        self.assertEqual(windows.source_folders(account, "music"), [])

    def test_mixed_capitals(self):
        self.windows({"Users/An/DOCUMENTS/a.txt": b"a", "Users/An/onedrive/pictures/p.jpg": b"p"})
        account = windows.profile(self.drive, "An")
        self.assertEqual(windows.source_folders(account, "documents"), [str(self.drive / "Users/An/DOCUMENTS")])
        self.assertEqual(windows.source_folders(account, "pictures"), [str(self.drive / "Users/An/onedrive/pictures")])

    def test_a_link_in_place_of_a_folder_is_not_followed(self):
        self.windows({"Users/Public/Documents/theirs.txt": b"x"})
        (self.drive / "Users/An/Documents").symlink_to(self.drive / "Users/Public/Documents")
        self.assertEqual(windows.source_folders(windows.profile(self.drive, "An"), "documents"), [])


class ScanTest(support.ImportTestCase):
    def scan(self, kind="documents"):
        return windows.scan(windows.source_folders(windows.profile(self.drive, "An"), kind))

    def test_files_sizes_and_times(self):
        self.windows({"Users/An/Documents/a.txt": b"12345", "Users/An/Documents/Work/Báo cáo.docx": b"1234567"})
        found = self.scan()
        self.assertEqual([(f.relative, f.size) for f in found.files], [("a.txt", 5), ("Work/Báo cáo.docx", 7)])
        self.assertEqual(found.bytes, 12)
        self.assertEqual({f.modified for f in found.files}, {support.THEN * 10**9})
        self.assertEqual(found.files[1].source, str(self.drive / "Users/An/Documents/Work/Báo cáo.docx"))
        self.assertFalse(found.skipped)

    def test_windows_junk_is_left_out_and_counted(self):
        self.windows({
            "Users/An/Documents/keep.txt": b"k",
            "Users/An/Documents/desktop.ini": b"j",
            "Users/An/Documents/Sub/Desktop.INI": b"j",
            "Users/An/Documents/Sub/Thumbs.db": b"j",
            "Users/An/Documents/Sub/NTUSER.DAT": b"j",
            "Users/An/Documents/ntuser.dat.LOG1": b"j",
            "Users/An/Documents/$RECYCLE.BIN/S-1-5/$R1.txt": b"j",
            "Users/An/Documents/Word.lnk": b"s",
            "Users/An/Documents/Sub/Game.LNK": b"s",
            "Users/An/Documents/Sub/site.url": b"kept: any browser opens it",
        })
        found = self.scan()
        self.assertEqual([f.relative for f in found.files], ["keep.txt", "Sub/site.url"])
        self.assertEqual(dict(found.skipped), {windows.JUNK: 6, windows.SHORTCUT: 2})

    def test_links_are_not_followed(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Music/song.mp3": b"m", "Users/An/secret.txt": b"s"})
        documents = self.drive / "Users/An/Documents"
        (documents / "My Music").symlink_to(self.drive / "Users/An/Music")  # as Windows has it
        (documents / "loop").symlink_to(documents)
        (documents / "secret-link.txt").symlink_to(self.drive / "Users/An/secret.txt")
        found = self.scan()
        self.assertEqual([f.relative for f in found.files], ["a.txt"])
        self.assertEqual(dict(found.skipped), {windows.LINK: 3})

    def test_a_folder_that_cannot_be_read_is_counted(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/Locked/b.txt": b"b"})
        locked = str(self.drive / "Users/An/Documents/Locked")
        real = os.scandir

        def scandir(path):
            if str(path) == locked:
                raise PermissionError(13, "Permission denied", locked)
            return real(path)

        with mock.patch("os.scandir", side_effect=scandir):
            found = self.scan()
        self.assertEqual([f.relative for f in found.files], ["a.txt"])
        self.assertEqual((found.skipped[windows.UNREADABLE], found.unreadable), (1, [locked]))

    def test_two_folders_in_one_walk(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/OneDrive/Documents/b.txt": b"bb"})
        found = self.scan()
        self.assertEqual([(f.relative, f.size) for f in found.files], [("a.txt", 1), ("b.txt", 2)])

    def test_scanning_changes_nothing(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/Sub/b.txt": b"b"})
        before = support.snapshot(self.drive)
        self.scan()
        self.assertEqual(support.snapshot(self.drive), before)


if __name__ == "__main__":
    unittest.main()
