"""Tests for nozaos_report.report and .config: what a report looks like,
that nothing personal is in it, and that it only ever goes where the
system's settings say, which as NozaOS ships is nowhere.
"""

import http.server
import json
import threading
import unittest
from unittest import mock

import support
from nozaos_report import collect, config, report


def made_up_report(description="Màn hình đen sau khi ngủ. Tệp ở /var/home/an/Tài liệu/ghi chú.txt, tôi là Ngô Văn An."):
    facts, who = collect.collect(description, support.FakeSystem())
    return report.build(facts, who)


class TheText(support.ReportTestCase):
    def test_nothing_personal_is_left(self):
        text = made_up_report()
        for personal in support.PERSONAL:
            with self.subTest(personal=personal):
                self.assertNotIn(personal, text)
        # The account name, "an", only where it is the everyday word.
        for line in text.splitlines():
            for word in line.replace("(", " ").replace(":", " ").split():
                if word == "an":
                    self.assertIn("an error occurred", line)

    def test_what_is_useful_stays(self):
        text = made_up_report()
        self.assertEqual(text.splitlines()[0], report.MARKER)
        for kept in (
            "Màn hình đen sau khi ngủ. Tệp ở ~/[removed].txt, tôi là [name].",
            "System: NozaOS 0.1", "Version: 0.1 (built on Fedora 45)", "Built on: 2026-12-23", "Image: nozaos:latest",
            "Standard or Nvidia: standard", "Maker and model: LENOVO 20KFS0PL00 (ThinkPad X280)",
            "Processor: Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz", "Memory: 8 GB", "Graphics driver: i915",
            "Language: vi_VN.UTF-8",
            "  OK: Connected to [network] and the internet is reachable.",
            "  Note: The largest folder in your home is [folder] (12.0 GB).",
            "run-media-[removed].mount", "app-firefox@3f2a.service",
            "Dec 23 09:18:00 kwin_wayland[1412]: an error occurred in the window manager while scanning outputs",
            "Dec 23 09:14:02 kwin_wayland[1412]: kwin_core: Failed to open ~/[removed].pdf: Permission denied",
            "Dec 23 09:10:20 systemd-logind[880]: New session 3 of user [user].",
        ):
            with self.subTest(kept=kept):
                self.assertIn(kept, text)

    def test_the_same_every_time(self):
        self.assertEqual(made_up_report(), made_up_report())

    def test_an_empty_pc(self):
        system = support.FakeSystem(files={}, commands={}, environment={}, drivers=[], findings=None,
                                    who=("", "", []), host="")
        facts, who = collect.collect("", system)
        text = report.build(facts, who)
        self.assertIn("(nothing was written)", text)
        self.assertIn("System: (not known)", text)
        self.assertIn("(the check-ups are not on this PC)", text)
        self.assertIn("(nothing, or this account may not read them)", text)
        self.assertTrue(text.endswith("\n"))

    def test_a_cloud_drive_sign_in_never_gets_in(self):
        """Another NozaOS program keeps sign-in tokens in
        ~/.config/nozaos-cloud/rclone.conf. No file in the home folder is
        read, and the lines that program writes to the log are left out
        whole: they name the person's files, and a line cleaned of every
        name says nothing that helps."""
        system = support.FakeSystem()
        system.commands["journalctl", "--user"] = (
            'Dec 23 10:00:00 rclone[3000]: Failed to load config file "/var/home/an/.config/nozaos-cloud/rclone.conf"\n'
            "Dec 23 10:00:01 rclone[3000]: token = {\"access_token\":\"ya29.a0AfH6SMBx7Q-very-secret\",\"refresh_token\":\"1//0gLongRefreshValue99\"}\n"
            "Dec 23 10:00:02 rclone[3000]: client_secret = GOCSPX-abcdefghijklmnop123456\n"
            "Dec 23 10:00:03 rclone[3000]: mounting drive of an.ngo@gmail.com at ~/Google Drive/Sổ sách.xlsx")
        facts, who = collect.collect("cloud drive does not open", system)
        text = report.build(facts, who)
        for never in ("nozaos-cloud", "rclone.conf", "ya29", "very-secret", "0gLongRefreshValue99", "GOCSPX", "an.ngo",
                      "Google Drive", "Sổ sách"):
            with self.subTest(never=never):
                self.assertNotIn(never, text)
        self.assertNotIn("rclone", text)
        self.assertNotIn("Failed to load config file", text)
        self.assertFalse(any("home" in path or "nozaos-cloud" in path for path in system.read_paths))

    def test_a_long_log_is_cut_from_its_oldest_end(self):
        system = support.FakeSystem()
        system.commands["journalctl", "--user"] = "\n".join(
            f"Dec 23 10:00:00 app[1]: line {n:03} " + "x " * 600 for n in range(200))
        facts, who = collect.collect("d", system)
        text = report.build(facts, who)
        self.assertLessEqual(len(text.encode("utf-8")), report.LIMIT)
        self.assertNotIn("line 000 ", text)
        self.assertIn("line 199 ", text)
        self.assertIn("New session 3 of user [user].", text)  # the shorter log is whole
        small = report.build(facts, who, limit=3000)
        self.assertLessEqual(len(small.encode("utf-8")), 3000)
        self.assertEqual(small.splitlines()[0], report.MARKER)

    def test_a_description_longer_than_the_limit(self):
        facts, who = collect.collect("ư" * 300_000, support.FakeSystem())
        text = report.build(facts, who)
        self.assertLessEqual(len(text.encode("utf-8")), report.LIMIT)
        text.encode("utf-8").decode("utf-8")  # no letter cut in half


class WhereItGoes(support.ReportTestCase):
    def test_nozaos_ships_with_no_address(self):
        self.assertEqual(config.address([str(support.SHIPPED_CONF)]), "")
        self.assertEqual(config.read_conf(support.SHIPPED_CONF), {"address": ""})
        self.assertEqual(config.SYSTEM_FILES, ("/usr/share/nozaos/report.conf", "/etc/nozaos/report.conf"))

    def test_the_second_file_wins(self):
        first, second = self.home / "one.conf", self.home / "two.conf"
        first.write_text("# comment\naddress = https://one.example/api/\n", encoding="utf-8")
        self.assertEqual(config.address([str(first), str(second)]), "https://one.example/api")
        second.write_text("address = https://two.example\n", encoding="utf-8")
        self.assertEqual(config.address([str(first), str(second)]), "https://two.example")
        second.write_text("address =\n", encoding="utf-8")  # an administrator switching it off
        self.assertEqual(config.address([str(first), str(second)]), "")

    def test_only_https(self):
        for bad in ("http://example.org/api", "ftp://example.org", "example.org", "https://", "file:///etc/passwd",
                    "https://user:pw@example.org", "https://example.org/api?x=1", "javascript:alert(1)", "https://[bad"):
            with self.subTest(bad=bad):
                self.set_address(bad)
                self.assertEqual(config.address(), "")
        for good in ("https://nozaos.example/api", "http://127.0.0.1:8377", "http://localhost:1"):
            with self.subTest(good=good):
                self.set_address(good)
                self.assertEqual(config.address(), good)

    def test_no_address_no_connection(self):
        text = made_up_report()
        with support.network() as seen:
            with self.assertRaises(report.NoAddress):
                report.send(text, "")
            with self.assertRaises(report.NoAddress):
                report.send(text, config.address())  # nothing set, as shipped
            with self.assertRaises(report.NoAddress):
                report.send(text, config.address([str(support.SHIPPED_CONF)]))
        self.assertNoConnection(seen)
        self.assertEqual(seen.commands(), [])

    def test_making_a_report_opens_no_connection(self):
        with support.network() as seen:
            made_up_report()
        self.assertNoConnection(seen)

    def test_the_watcher_does_see_a_connection(self):
        """The proof above is worth something: sending is seen."""
        with support.network() as seen:
            with self.assertRaises(report.NotSent):
                report.send("x", "http://127.0.0.1:9")  # nothing listens there
        self.assertTrue(seen.connections())


class Sending(support.ReportTestCase):
    def test_what_was_shown_is_what_arrives(self):
        text = made_up_report()
        with support.running_receiver(self.home / "received") as (address, folder, _server):
            reference = report.send(text, address)
            self.assertRegex(reference, r"^[A-Z2-9]{4}-[A-Z2-9]{4}$")
            stored = (folder / "reports" / f"{reference}.txt").read_bytes()
        self.assertEqual(stored, text.encode("utf-8"))

    def test_only_the_report_is_sent(self):
        """The request, whole: no cookie, no id, nothing about the PC."""
        seen = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen["path"] = self.path
                seen["headers"] = {name.lower(): value for name, value in self.headers.items()}
                seen["body"] = self.rfile.read(int(self.headers["Content-Length"]))
                body = json.dumps({"id": "ABCD-2345"}).encode()
                self.send_response(201)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *arguments):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.handle_request, daemon=True).start()
        text = made_up_report()
        try:
            reference = report.send(text, f"http://127.0.0.1:{server.server_address[1]}/api")
        finally:
            server.server_close()
        self.assertEqual(reference, "ABCD-2345")
        self.assertEqual(seen["path"], "/api/report")
        self.assertEqual(seen["body"], text.encode("utf-8"))
        self.assertEqual(set(seen["headers"]), {"accept-encoding", "content-type", "content-length", "host", "user-agent", "connection"})
        self.assertEqual(seen["headers"]["user-agent"], "nozaos-report/1")
        self.assertEqual(seen["headers"]["content-type"], "text/plain; charset=utf-8")

    def answer(self, status, body=b"", headers=()):
        """Sends a report to a receiver that gives this answer."""

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(status)
                for name, value in headers:
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST

            def log_message(self, *arguments):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return report.send("NozaOS problem report, format 1\n", f"http://127.0.0.1:{server.server_address[1]}")

    def test_answers_that_are_not_a_reference(self):
        self.assertEqual(self.answer(201, b"not json"), "")
        self.assertEqual(self.answer(201, b'{"id": "<b>click here</b>"}'), "")
        self.assertEqual(self.answer(201, b'["id"]'), "")
        self.assertEqual(self.answer(201, json.dumps({"id": "A" * 80}).encode()), "")

    def test_refusals_are_said_plainly(self):
        for status, words in ((413, "too large"), (429, "Too many"), (500, "answer 500"), (404, "answer 404")):
            with self.subTest(status=status):
                with self.assertRaises(report.NotSent) as caught:
                    self.answer(status)
                self.assertIn(words, str(caught.exception))

    def test_a_report_is_not_passed_on_elsewhere(self):
        with mock.patch("urllib.request.HTTPRedirectHandler.http_error_302", side_effect=AssertionError("followed")):
            with self.assertRaises(report.NotSent):
                self.answer(307, headers=[("Location", "http://127.0.0.1:9/elsewhere")])
        with self.assertRaises(report.NotSent):
            self.answer(302, headers=[("Location", "http://127.0.0.1:9/elsewhere")])

    def test_nobody_listening(self):
        with self.assertRaises(report.NotSent) as caught:
            report.send("x", "http://127.0.0.1:9")
        self.assertIn("could not be reached", str(caught.exception))

    def test_too_large_is_not_tried(self):
        with support.network() as seen:
            with self.assertRaises(report.NotSent):
                report.send("x" * (report.LIMIT + 1), "http://127.0.0.1:9")
        self.assertNoConnection(seen)


if __name__ == "__main__":
    unittest.main()
