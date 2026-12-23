"""Tests for server/report-receiver/receiver.py, which is not deployed.

The receiver runs on this computer for the length of a test.
"""

import json
import os
import pathlib
import time
import unittest
import urllib.error
import urllib.request

import support

receiver = support.load_receiver()
REPORT = "NozaOS problem report, format 1\n\nWhat went wrong\n---------------\nMàn hình đen\n"
NOTE = "NozaOS health note, format 1\nVersion: 0.1 (2026-12-23)\nVariant: standard\nResult: updated\n"


def post(address, path, body, headers=None, method="POST"):
    """(status, the answer as JSON or None)."""
    data = body.encode("utf-8") if isinstance(body, str) else body
    request = urllib.request.Request(address + path, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            return answer.status, json.loads(answer.read() or b"null")
    except urllib.error.HTTPError as error:
        with error:
            return error.code, json.loads(error.read() or b"null")


class Receiving(support.ReportTestCase):
    def setUp(self):
        super().setUp()
        running = support.running_receiver(self.home / "kept")
        self.address, self.folder, self.server = running.__enter__()
        self.addCleanup(running.__exit__, None, None, None)

    def reports(self):
        return sorted((self.folder / "reports").glob("*.txt"))

    def test_a_report_is_kept_as_it_came(self):
        status, answer = post(self.address, "/report", REPORT)
        self.assertEqual(status, 201)
        self.assertRegex(answer["id"], r"^[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}$")
        kept = self.reports()
        self.assertEqual([path.name for path in kept], [answer["id"] + ".txt"])
        self.assertEqual(kept[0].read_bytes(), REPORT.encode("utf-8"))
        self.assertEqual(kept[0].stat().st_mode & 0o777, 0o600)

    def test_references_are_chance(self):
        many = {receiver.new_reference() for _count in range(500)}
        self.assertEqual(len(many), 500)
        first = post(self.address, "/report", REPORT)[1]["id"]
        second = post(self.address, "/report", REPORT)[1]["id"]  # the same report again
        self.assertNotEqual(first, second)

    def test_what_is_not_a_report_is_refused(self):
        for body, status in (("hello", 400), ("NozaOS problem report, format 2\n", 400), (b"\xff\xfe\x00", 400),
                             ("NozaOS problem report, format 1\n\x00", 400)):
            with self.subTest(body=body):
                self.assertEqual(post(self.address, "/report", body)[0], status)
        self.assertEqual(self.reports(), [])

    def test_too_large_is_refused(self):
        large = REPORT + "x" * receiver.REPORT_LIMIT
        self.assertEqual(post(self.address, "/report", large)[0], 413)
        self.assertEqual(self.reports(), [])
        just = REPORT + "x" * (receiver.REPORT_LIMIT - len(REPORT.encode("utf-8")))
        self.assertEqual(post(self.address, "/report", just)[0], 201)

    def test_a_flood_from_one_address_is_slowed(self):
        codes = [post(self.address, "/report", REPORT)[0] for _count in range(receiver.REPORTS_PER_HOUR + 2)]
        self.assertEqual(codes, [201] * receiver.REPORTS_PER_HOUR + [429, 429])
        self.assertEqual(len(self.reports()), receiver.REPORTS_PER_HOUR)
        # Another sender is not held up by it. The web server in front
        # writes the real sender last; what a sender claims comes before.
        other = {"X-Forwarded-For": "203.0.113.9"}
        self.assertEqual(post(self.address, "/report", REPORT, other)[0], 201)
        faked = {"X-Forwarded-For": "198.51.100.1, 203.0.113.9"}
        for _count in range(receiver.REPORTS_PER_HOUR - 1):
            self.assertEqual(post(self.address, "/report", REPORT, faked)[0], 201)
        self.assertEqual(post(self.address, "/report", REPORT, {"X-Forwarded-For": "192.0.2.77, 203.0.113.9"})[0], 429)

    def test_the_senders_address_is_nowhere_on_disk_or_in_the_log(self):
        sender = "203.0.113.77"
        post(self.address, "/report", REPORT, {"X-Forwarded-For": sender})
        post(self.address, "/health", NOTE, {"X-Forwarded-For": sender})
        post(self.address, "/report", "junk", {"X-Forwarded-For": sender})
        files = [path for path in self.folder.rglob("*") if path.is_file()]
        self.assertEqual(len(files), 2)
        for path in files:
            content = path.read_bytes()
            self.assertNotIn(sender.encode(), content)
            self.assertNotIn(b"127.0.0.1", content)
            self.assertNotIn(sender, path.name)
        self.assertEqual(len(self.server.log), 3)
        for line in self.server.log:
            self.assertNotIn(sender, line)
            self.assertNotIn("127.0.0.1", line)
        # The limiter remembers senders scrambled, never as they are.
        limiter = receiver.Limiter()
        limiter.allow(sender, "report", 5, 3600)
        self.assertNotIn(sender, repr(limiter._seen))

    def test_the_log_line_of_the_program_itself(self):
        """The line the real program prints (the tests above replace it)."""
        handler = receiver.make_handler(self.server.store, receiver.Limiter())
        self.assertEqual(handler.log_message.__doc__.split(":")[0], "Nothing")
        import io
        from unittest import mock
        fake = mock.Mock(command="POST", path="/report?x=1", client_address=("203.0.113.77", 5))
        with mock.patch.object(receiver.sys, "stderr", io.StringIO()) as printed:
            handler.note(fake, 201, 123)
            handler.log_message(fake, "%s", "203.0.113.77 did something")
            self.assertEqual(printed.getvalue(), "POST /report 201 123\n")

    def test_health_notes_become_counts(self):
        back = NOTE.replace("updated", "went back")
        nvidia = NOTE.replace("standard", "nvidia")
        for note in (NOTE, NOTE, back, nvidia):
            self.assertEqual(post(self.address, "/health", note), (200, {"ok": True}))
        counts = json.loads((self.folder / "health.json").read_text())
        self.assertEqual(counts, {"0.1 (2026-12-23)": {"standard": {"updated": 2, "went back": 1}, "nvidia": {"updated": 1}}})
        self.assertEqual(self.reports(), [])

    def test_only_a_health_note_is_counted(self):
        for bad in (
            "hello",
            NOTE + "Machine: 1234\n",                       # a fifth line
            NOTE.replace("updated", "exploded"),
            NOTE.replace("standard", "my-own-build"),
            NOTE.replace("0.1 (2026-12-23)", "x" * 60),
            NOTE.replace("0.1 (2026-12-23)", "<script>"),
            NOTE.replace("Version", "Id"),
            NOTE.replace("format 1", "format 9"),
        ):
            with self.subTest(bad=bad):
                self.assertEqual(post(self.address, "/health", bad)[0], 400)
        self.assertEqual(post(self.address, "/health", NOTE + "x" * 500)[0], 413)
        self.assertFalse((self.folder / "health.json").exists())

    def test_health_notes_are_limited_too(self):
        codes = [post(self.address, "/health", NOTE)[0] for _count in range(receiver.NOTES_PER_DAY + 1)]
        self.assertEqual(codes, [200] * receiver.NOTES_PER_DAY + [429])

    def test_nothing_can_be_read_back(self):
        reference = post(self.address, "/report", REPORT)[1]["id"]
        for path in ("/", "/report", "/health", "/reports/", f"/reports/{reference}.txt", "/health.json", "/../health.json"):
            for method in ("GET", "PUT", "DELETE"):
                with self.subTest(path=path, method=method):
                    self.assertEqual(post(self.address, path, b"" if method == "GET" else b"x", method=method)[0], 404)
        self.assertEqual(post(self.address, "/elsewhere", REPORT)[0], 404)
        self.assertEqual(len(self.reports()), 1)

    def test_a_missing_or_empty_body(self):
        self.assertEqual(post(self.address, "/report", b"")[0], 400)


class Keeping(support.ReportTestCase):
    def test_old_reports_are_deleted(self):
        now = [time.time()]
        store = receiver.Store(self.home / "kept", keep_days=90, clock=lambda: now[0])
        old = store.add_report(b"old")
        os.utime(store.reports / f"{old}.txt", (now[0] - 91 * 86400, now[0] - 91 * 86400))
        young = store.add_report(b"young")
        store.tidy(force=True)
        self.assertEqual([path.stem for path in store.reports.glob("*.txt")], [young])
        # By itself too, as time passes, when the next report comes in.
        now[0] += 91 * 86400
        newest = store.add_report(b"newest")
        self.assertEqual([path.stem for path in store.reports.glob("*.txt")], [newest])

    def test_a_full_folder_takes_no_more(self):
        store = receiver.Store(self.home / "kept")
        original = receiver.MOST_REPORTS_KEPT
        receiver.MOST_REPORTS_KEPT = 3
        self.addCleanup(setattr, receiver, "MOST_REPORTS_KEPT", original)
        kept = [store.add_report(b"x") for _count in range(5)]
        self.assertEqual([reference is not None for reference in kept], [True, True, True, False, False])

    def test_made_up_versions_cannot_fill_the_counters(self):
        store = receiver.Store(self.home / "kept")
        original = receiver.MOST_COUNTERS
        receiver.MOST_COUNTERS = 2
        self.addCleanup(setattr, receiver, "MOST_COUNTERS", original)
        self.assertTrue(store.count("0.1", "standard", "updated"))
        self.assertTrue(store.count("0.2", "standard", "updated"))
        self.assertFalse(store.count("0.3", "standard", "updated"))
        self.assertTrue(store.count("0.1", "nvidia", "went back"))
        store.health.write_text("damaged", encoding="utf-8")
        self.assertTrue(store.count("0.1", "standard", "updated"))
        self.assertEqual(json.loads(store.health.read_text()), {"0.1": {"standard": {"updated": 1}}})

    def test_the_limiter_forgets(self):
        now = [0.0]
        limiter = receiver.Limiter(clock=lambda: now[0])
        self.assertEqual([limiter.allow("a", "report", 2, 3600) for _count in range(3)], [True, True, False])
        self.assertTrue(limiter.allow("a", "health", 2, 3600))  # counted apart
        self.assertTrue(limiter.allow("b", "report", 2, 3600))
        now[0] = 3601
        self.assertTrue(limiter.allow("a", "report", 2, 3600))

    def test_reading_a_health_note(self):
        self.assertEqual(receiver.parse_health(NOTE), ("0.1 (2026-12-23)", "standard", "updated"))
        self.assertEqual(receiver.parse_health(NOTE.replace("\n", "\r\n")), ("0.1 (2026-12-23)", "standard", "updated"))
        self.assertIsNone(receiver.parse_health(""))

    def test_the_tool_and_the_receiver_agree(self):
        from nozaos_report import health, report
        self.assertEqual(report.MARKER, receiver.REPORT_MARKER)
        self.assertEqual(report.HEALTH_MARKER, receiver.HEALTH_MARKER)
        self.assertLessEqual(report.LIMIT, receiver.REPORT_LIMIT)
        self.assertEqual((health.UPDATED, health.WENT_BACK), receiver.OUTCOMES)
        for variant in receiver.VARIANTS:
            note = health.note({"version": "0.1", "built": "2026-12-23T04:26:40Z", "variant": variant}, health.WENT_BACK)
            self.assertEqual(receiver.parse_health(note), ("0.1 (2026-12-23)", variant, "went back"))

    def test_the_files_beside_it(self):
        folder = pathlib.Path(support.REPO / "server/report-receiver")
        unit = (folder / "nozaos-report-receiver.service").read_text(encoding="utf-8")
        self.assertIn("DynamicUser=yes", unit)
        self.assertIn("StateDirectory=nozaos-reports", unit)
        caddy = (folder / "nozaos-reports.caddy").read_text(encoding="utf-8")
        self.assertIn("reverse_proxy 127.0.0.1:8377", caddy)
        # No access log: it would write down every sender's address.
        self.assertFalse([line for line in caddy.splitlines() if line.strip().startswith("log")])
        readme = (folder / "README.md").read_text(encoding="utf-8")
        self.assertIn("**Not deployed.**", readme)


if __name__ == "__main__":
    unittest.main()
