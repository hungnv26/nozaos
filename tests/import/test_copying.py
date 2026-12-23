"""The copy: never overwrites, can be run again, keeps times, stops cleanly."""

import errno
import os
import subprocess
import unittest
from unittest import mock

import support
from nozaos_import import copying, windows


class CopyTestCase(support.ImportTestCase):
    def batch(self, kind="documents"):
        """The one batch that copies An's documents into the account."""
        found = windows.scan(windows.source_folders(windows.profile(self.drive, "An"), kind))
        return [(kind, str(self.account()), found.files)]


class CopyTest(CopyTestCase):
    def test_files_arrive_with_their_content_and_time(self):
        self.windows({"Users/An/Documents/a.txt": b"hello", "Users/An/Documents/Work/2021/Báo cáo.docx": b"report",
                      "Users/An/Documents/empty.txt": b""})
        before = support.snapshot(self.drive)
        tally = copying.copy(self.batch())
        self.assertEqual(support.files_under(self.account()),
                         {"a.txt": b"hello", "Work/2021/Báo cáo.docx": b"report", "empty.txt": b""})
        for path in self.account().rglob("*.*"):
            self.assertEqual(int(path.stat().st_mtime), support.THEN, path)
        self.assertEqual((tally.files(), tally.bytes(), tally.already_there), (3, 11, 0))
        self.assertEqual((tally.renamed, tally.failed, tally.cancelled, tally.full), ([], [], False, False))
        self.assertEqual(support.snapshot(self.drive), before, "the Windows drive was touched")

    def test_a_file_that_is_already_there_is_never_overwritten(self):
        self.windows({"Users/An/Documents/notes.txt": b"from windows", "Users/An/Documents/archive.tar.gz": b"newer"})
        support.write(self.account() / "notes.txt", b"written on NozaOS", modified=support.THEN + 500)
        support.write(self.account() / "archive.tar.gz", b"old", modified=support.THEN)  # same time, other size
        tally = copying.copy(self.batch())
        self.assertEqual(support.files_under(self.account()), {
            "notes.txt": b"written on NozaOS", "notes (2).txt": b"from windows",
            "archive.tar.gz": b"old", "archive.tar (2).gz": b"newer"})
        self.assertEqual(sorted(name for _source, name in tally.renamed), ["archive.tar (2).gz", "notes (2).txt"])
        self.assertEqual(tally.files(), 2)

    def test_a_second_run_copies_nothing(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/Sub/b.txt": b"bb"})
        support.write(self.account() / "a.txt", b"another a.txt", modified=5)  # makes a.txt arrive as "a (2).txt"
        copying.copy(self.batch())
        after_first = support.snapshot(self.account())
        tally = copying.copy(self.batch())
        self.assertEqual(support.snapshot(self.account()), after_first)
        self.assertEqual((tally.files(), tally.already_there, tally.renamed), (0, 2, []))

    def test_a_run_that_was_cut_off_is_finished_by_the_next(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/b.txt": b"b" * 100,
                      "Users/An/Documents/c.txt": b"c"})
        # As a cut-off run leaves it: a.txt done, b.txt half-written under the
        # temporary name.
        support.write(self.account() / "a.txt", b"a")
        support.write(self.account() / copying.PART, b"b" * 40)
        tally = copying.copy(self.batch())
        self.assertEqual(support.files_under(self.account()), {"a.txt": b"a", "b.txt": b"b" * 100, "c.txt": b"c"})
        self.assertEqual((tally.files(), tally.already_there), (2, 1))

    def test_a_file_changed_on_windows_since_arrives_beside_the_old_copy(self):
        self.windows({"Users/An/Documents/a.txt": b"first"})
        copying.copy(self.batch())
        support.write(self.drive / "Users/An/Documents/a.txt", b"second", modified=support.THEN + 3600)
        copying.copy(self.batch())
        self.assertEqual(support.files_under(self.account()), {"a.txt": b"first", "a (2).txt": b"second"})

    def test_the_same_name_from_two_windows_folders(self):
        self.windows({"Users/An/Documents/a.txt": b"usual", "Users/An/OneDrive/Documents/a.txt": b"in onedrive"})
        copying.copy(self.batch())
        self.assertEqual(support.files_under(self.account()), {"a.txt": b"usual", "a (2).txt": b"in onedrive"})

    def test_a_folder_where_a_file_should_go(self):
        self.windows({"Users/An/Documents/thing": b"a file"})
        (self.account() / "thing").mkdir(parents=True)
        copying.copy(self.batch())
        self.assertEqual(support.files_under(self.account()), {"thing (2)": b"a file"})

    def test_progress_counts_every_file_and_byte(self):
        self.windows({"Users/An/Documents/a.txt": b"a" * 10, "Users/An/Documents/b.txt": b"b" * 20})
        support.write(self.account() / "a.txt", b"a" * 10)  # already there: still counts as done
        calls = []
        copying.copy(self.batch(), progress=lambda files, count, name: calls.append((files, count, name)))
        self.assertEqual(calls[0], (0, 0, "a.txt"))
        self.assertEqual(calls[-1], (2, 30, ""))
        self.assertEqual(calls, sorted(calls, key=lambda call: (call[0], call[1])), "progress went backwards")

    def test_large_files_report_progress_piece_by_piece(self):
        self.windows({"Users/An/Documents/big.bin": b"z" * 2500})
        calls = []
        with mock.patch.object(copying, "CHUNK", 1000):
            copying.copy(self.batch(), progress=lambda files, count, name: calls.append(count))
        self.assertEqual(calls, [0, 1000, 2000, 2500, 2500])
        self.assertEqual((self.account() / "big.bin").read_bytes(), b"z" * 2500)

    def test_cancel_stops_and_leaves_no_half_file(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/big.bin": b"z" * 5000,
                      "Users/An/Documents/c.txt": b"c"})
        seen = []

        def progress(files, count, name):
            seen.append(count)

        with mock.patch.object(copying, "CHUNK", 1000):
            tally = copying.copy(self.batch(), progress, cancelled=lambda: bool(seen) and seen[-1] >= 2001)
        self.assertTrue(tally.cancelled)
        self.assertEqual(support.files_under(self.account()), {"a.txt": b"a"})
        self.assertEqual(tally.files(), 1)
        # … and the next run finishes the job.
        tally = copying.copy(self.batch())
        self.assertEqual(sorted(support.files_under(self.account())), ["a.txt", "big.bin", "c.txt"])
        self.assertEqual((tally.files(), tally.already_there, tally.cancelled), (2, 1, False))

    def test_a_trial_run_writes_nothing(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/b.txt": b"bb"})
        tally = copying.copy(self.batch(), dry_run=True)
        self.assertFalse(self.account().exists())
        self.assertEqual((tally.files(), tally.bytes()), (2, 3))

    def test_a_file_that_cannot_be_read_is_counted_and_the_rest_copied(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/bad.txt": b"b", "Users/An/Documents/c.txt": b"c"})
        bad = str(self.drive / "Users/An/Documents/bad.txt")
        real = os.open

        def opening(path, flags, *more, **named):
            if path == bad:
                raise OSError(errno.EIO, "Input/output error", bad)
            return real(path, flags, *more, **named)

        with mock.patch("os.open", side_effect=opening):
            tally = copying.copy(self.batch())
        self.assertEqual(sorted(support.files_under(self.account())), ["a.txt", "c.txt"])
        self.assertEqual(tally.failed, [(bad, copying.READ)])

    def test_a_link_that_appears_after_the_scan_is_not_followed(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/secret.txt": b"secret"})
        batch = self.batch()
        source = self.drive / "Users/An/Documents/a.txt"
        source.unlink()
        source.symlink_to(self.drive / "Users/An/secret.txt")
        tally = copying.copy(batch)
        self.assertEqual(support.files_under(self.account()), {})
        self.assertEqual(tally.failed, [(str(source), copying.READ)])

    def test_windows_files_are_only_ever_opened_for_reading(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/Sub/b.txt": b"b"})
        opened = []
        real_open, real_os_open = open, os.open

        def builtin_open(path, mode="r", *more, **named):
            opened.append((str(path), mode))
            return real_open(path, mode, *more, **named)

        def os_open(path, flags, *more, **named):
            opened.append((str(path), "w" if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC) else "r"))
            return real_os_open(path, flags, *more, **named)

        with mock.patch("builtins.open", side_effect=builtin_open), mock.patch("os.open", side_effect=os_open):
            copying.copy(self.batch())
        on_drive = [(path, mode) for path, mode in opened if path.startswith(str(self.drive))]
        self.assertEqual(len(on_drive), 2)
        self.assertEqual({mode for _path, mode in on_drive}, {"r"})


class NamesTest(unittest.TestCase):
    def test_a_name_too_long_for_linux_is_shortened_and_keeps_its_ending(self):
        long_name = "Báo cáo tổng kết hoạt động " * 8 + ".docx"  # fine on Windows: under 255 characters
        self.assertLess(len(long_name), 255)
        self.assertGreater(len(os.fsencode(long_name)), 255)
        short = copying.fitted(long_name)
        self.assertLessEqual(len(os.fsencode(copying.numbered(short, 99))), 255)
        self.assertTrue(short.endswith(".docx"))
        self.assertTrue(long_name.startswith(short[:-5].rstrip()))
        self.assertEqual(copying.fitted("short.txt"), "short.txt")

    def test_numbered_names(self):
        self.assertEqual(copying.numbered("a.txt", 2), "a (2).txt")
        self.assertEqual(copying.numbered("no ending", 3), "no ending (3)")
        self.assertEqual(copying.numbered(".hidden", 2), ".hidden (2)")


class LongNameTest(CopyTestCase):
    def test_a_long_vietnamese_name_is_copied_under_a_shorter_one(self):
        name = "Báo cáo tổng kết hoạt động " * 7 + ".docx"
        if len(os.fsencode(name)) <= 255:
            self.skipTest("the name is not long enough")
        # The made-up drive cannot hold the name either, so the file there has
        # a short one and only the scan's record carries the long name.
        self.windows({"Users/An/Documents/short.docx": b"report"})
        batch = self.batch()
        batch[0][2][0].relative = "Năm 2021/" + name
        tally = copying.copy(batch)
        arrived = support.files_under(self.account())
        self.assertEqual(list(arrived.values()), [b"report"])
        self.assertTrue(list(arrived)[0].startswith("Năm 2021/Báo cáo tổng kết"))
        self.assertEqual(len(tally.renamed), 1)
        self.assertEqual(copying.copy(batch).already_there, 1)


class RoomTest(CopyTestCase):
    def test_enough_room(self):
        self.windows({"Users/An/Documents/a.txt": b"a" * 1000})
        copying.check_room(self.batch(), free=lambda folder: copying.SPARE + 1000)

    def test_a_full_disk_is_found_before_anything_is_written(self):
        self.windows({"Users/An/Documents/a.txt": b"a" * 1000, "Users/An/Documents/b.txt": b"b" * 500})
        with self.assertRaises(copying.NoRoom) as raised:
            copying.check_room(self.batch(), free=lambda folder: copying.SPARE + 1499)
        self.assertEqual((raised.exception.needed, raised.exception.free), (1500, copying.SPARE + 1499))
        self.assertFalse(self.account().exists())

    def test_what_is_already_there_needs_no_room(self):
        self.windows({"Users/An/Documents/a.txt": b"a" * 1000, "Users/An/Documents/b.txt": b"b" * 500})
        support.write(self.account() / "a.txt", b"a" * 1000)
        copying.check_room(self.batch(), free=lambda folder: copying.SPARE + 500)
        copying.check_room([("documents", str(self.account()), [])], free=lambda folder: 0)  # nothing to copy at all

    def test_the_real_disk_is_asked_when_no_other_is_given(self):
        self.windows({"Users/An/Documents/a.txt": b"a"})
        with mock.patch("shutil.disk_usage") as usage:
            usage.return_value.free = 10
            with self.assertRaises(copying.NoRoom):
                copying.check_room(self.batch())
        self.assertTrue(os.path.isdir(usage.call_args.args[0]))

    def test_a_disk_that_fills_up_during_the_copy(self):
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Documents/b.bin": b"b" * 3000,
                      "Users/An/Documents/c.txt": b"c"})
        real = open

        class FullAfterAWhile:
            def __init__(self, file):
                self.file, self.written = file, 0

            def __enter__(self):
                return self

            def __exit__(self, *problem):
                self.file.close()

            def write(self, piece):
                if self.written + len(piece) > 2000:
                    raise OSError(errno.ENOSPC, "No space left on device")
                self.written += len(piece)
                return self.file.write(piece)

            def flush(self):
                self.file.flush()

        def opening(path, mode="r", *more, **named):
            file = real(path, mode, *more, **named)
            return FullAfterAWhile(file) if mode == "wb" and str(path).endswith(copying.PART) else file

        with mock.patch.object(copying, "CHUNK", 1000), mock.patch("builtins.open", side_effect=opening):
            tally = copying.copy(self.batch())
        self.assertTrue(tally.full)
        self.assertFalse(tally.cancelled)
        self.assertEqual(support.files_under(self.account()), {"a.txt": b"a"}, "a half-written file was left")
        self.assertEqual(tally.files(), 1)


class AccountFoldersTest(support.ImportTestCase):
    def told(self, answer):
        return mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, stdout=answer, stderr=""))

    def test_the_desktop_says_where_documents_are(self):
        with self.told(f"{self.home}/Tài liệu\n") as run:
            self.assertEqual(copying.account_folder("documents"), f"{self.home}/Tài liệu")
            self.assertEqual(copying.destination("documents"), f"{self.home}/Tài liệu/From Windows")
        self.assertEqual(run.call_args.args[0], ["xdg-user-dir", "DOCUMENTS"])
        with self.told(f"{self.home}/Tải về\n") as run:
            copying.account_folder("downloads")
        self.assertEqual(run.call_args.args[0], ["xdg-user-dir", "DOWNLOAD"])

    def test_an_unknown_folder_is_not_the_home_folder_itself(self):
        with self.told(f"{self.home}\n"):
            self.assertEqual(copying.account_folder("music"), f"{self.home}/Music")
        with self.told(""):
            self.assertEqual(copying.account_folder("videos"), f"{self.home}/Videos")

    def test_without_xdg_user_dir(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError("xdg-user-dir")):
            self.assertEqual(copying.account_folder("pictures"), f"{self.home}/Pictures")


if __name__ == "__main__":
    unittest.main()
