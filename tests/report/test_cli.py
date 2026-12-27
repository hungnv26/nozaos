"""Tests for the nozaos-report-problem command and its screens.

The screens themselves are kdialog's; here a stand-in answers in their
place, and what matters is checked: Send is not offered without an address,
nothing is sent without Send, and what is sent is what was shown.
"""

import io
import os
import subprocess
import sys
import unittest
from unittest import mock

import support
from nozaos_report import cli, config, dialogs, health, report

TOOL = support.REPO / "system_files/usr/bin/nozaos-report-problem"


class Screens:
    """Answers in place of a person. `choices` are given one by one to the
    screen that shows the report."""

    def __init__(self, description="Màn hình đen sau khi ngủ", choices=(), save_to=None, can_copy=True, desktop=True):
        self.description, self.choices, self.save_to = description, list(choices), save_to
        self.can_copy, self.desktop = can_copy, desktop
        self.shown, self.told, self.problems, self.copied = [], [], [], []

    def available(self):
        return self.desktop

    def what_went_wrong(self):
        return self.description

    def busy(self):
        return dialogs.contextlib.nullcontext()

    def fits(self, text, address):
        return dialogs.fits(text, address)

    def show_report(self, text, address):
        self.shown.append((text, address))
        return self.choices.pop(0) if self.choices else dialogs.CANCEL

    def save_as(self):
        return self.save_to

    def copy(self, text):
        self.copied.append(text)
        return self.can_copy

    def tell(self, text):
        self.told.append(text)

    def problem(self, text):
        self.problems.append(text)


class ReportAProblem(support.ReportTestCase):
    def run_screens(self, ui, address=None):
        with support.network() as seen:
            code = cli.screens(ui, support.FakeSystem(), address)
        return code, seen

    def test_as_nozaos_ships_send_is_not_there_and_nothing_connects(self):
        self.assertEqual(config.address(), "")
        ui = Screens(choices=[dialogs.SEND])  # a Send that the screen cannot give: taken as closing it
        code, seen = self.run_screens(ui)
        self.assertEqual((code, ui.told, ui.problems), (0, [], []))
        self.assertNoConnection(seen)
        target = self.home / "report.txt"
        ui = Screens(choices=[dialogs.SAVE], save_to=str(target))
        code, seen = self.run_screens(ui)
        self.assertEqual(code, 0)
        self.assertNoConnection(seen)
        self.assertEqual([address for _text, address in ui.shown], [""])
        self.assertEqual(target.read_text(encoding="utf-8"), ui.shown[0][0])
        self.assertEqual(ui.told, ["The report was saved. Nothing was sent."])

    def test_the_real_second_screen_offers_send_only_with_an_address(self):
        calls = []

        def kdialog(*arguments):
            calls.append(arguments)
            return 0, ""

        with mock.patch.object(dialogs, "kdialog", kdialog):
            self.assertEqual(dialogs.show_report("the report", ""), dialogs.SAVE)
            self.assertEqual(dialogs.show_report("the report", "https://nozaos.example/api"), dialogs.SEND)
        without, with_address = calls
        self.assertNotIn("Send", without)
        self.assertIn("Save to a file", without)
        self.assertIn("Copy to clipboard", without)
        self.assertEqual(without[-1].split("\n")[0], "This is the whole report")
        self.assertIn("Send", with_address)
        self.assertEqual(with_address[-1].split("\n")[0], "This is everything that will be sent")
        self.assertIn("https://nozaos.example/api", with_address[-1])
        for arguments in calls:
            self.assertTrue(arguments[-1].endswith("\n\nthe report"))

    def test_the_second_screens_buttons(self):
        for code, without, with_address in ((0, dialogs.SAVE, dialogs.SEND), (1, dialogs.COPY, dialogs.SAVE),
                                            (2, dialogs.CANCEL, dialogs.CANCEL), (254, dialogs.CANCEL, dialogs.CANCEL)):
            with mock.patch.object(dialogs, "kdialog", lambda *arguments: (code, "")):
                self.assertEqual(dialogs.show_report("r", ""), without)
                self.assertEqual(dialogs.show_report("r", "https://x.example"), with_address)

    def test_copy(self):
        ui = Screens(choices=[dialogs.COPY])
        code, seen = self.run_screens(ui)
        self.assertNoConnection(seen)
        self.assertEqual(ui.copied, [ui.shown[0][0]])
        self.assertEqual(ui.told, ["The report was copied. Paste it where you ask for help. Nothing was sent."])
        ui = Screens(choices=[dialogs.COPY, dialogs.CANCEL], can_copy=False)
        self.run_screens(ui)
        self.assertEqual(len(ui.problems), 1)
        self.assertEqual(len(ui.shown), 2)  # back to the report, to save it instead

    def test_cancel_at_either_screen_does_nothing(self):
        for ui in (Screens(description=None), Screens(choices=[dialogs.CANCEL]), Screens(choices=[])):
            code, seen = self.run_screens(ui, "http://127.0.0.1:9")
            self.assertEqual(code, 0)
            self.assertNoConnection(seen)
            self.assertEqual(ui.told, [])

    def test_save_with_an_address_sends_nothing(self):
        target = self.home / "r.txt"
        ui = Screens(choices=[dialogs.SAVE], save_to=str(target))
        code, seen = self.run_screens(ui, "http://127.0.0.1:9")
        self.assertNoConnection(seen)
        self.assertTrue(target.exists())

    def test_send_sends_what_was_on_the_screen(self):
        with support.running_receiver(self.home / "received") as (address, folder, _server):
            ui = Screens(choices=[dialogs.SEND])
            code = cli.screens(ui, support.FakeSystem(), address)
            self.assertEqual(code, 0)
            (kept,) = (folder / "reports").glob("*.txt")
            shown, shown_address = ui.shown[0]
            self.assertEqual(shown_address, address)
            self.assertEqual(kept.read_bytes(), shown.encode("utf-8"))
            self.assertIn(kept.stem, ui.told[0])
            for personal in support.PERSONAL:
                self.assertNotIn(personal, shown)

    def test_send_that_fails_comes_back_to_the_report(self):
        target = self.home / "r.txt"
        ui = Screens(choices=[dialogs.SEND, dialogs.SAVE], save_to=str(target))
        code, _seen = self.run_screens(ui, "http://127.0.0.1:9")
        self.assertEqual(code, 0)
        self.assertEqual(len(ui.problems), 1)
        self.assertIn("could not be reached", ui.problems[0])
        self.assertTrue(target.exists())

    def test_save_cancelled_or_impossible(self):
        ui = Screens(choices=[dialogs.SAVE, dialogs.CANCEL], save_to=None)
        self.run_screens(ui)
        self.assertEqual((len(ui.shown), ui.told), (2, []))
        ui = Screens(choices=[dialogs.SAVE, dialogs.CANCEL], save_to=str(self.home / "no" / "such" / "folder" / "r.txt"))
        self.run_screens(ui)
        self.assertEqual(len(ui.problems), 1)

    def test_without_a_desktop(self):
        with mock.patch.object(sys, "stderr", io.StringIO()) as printed:
            code, seen = self.run_screens(Screens(desktop=False))
        self.assertEqual(code, 1)
        self.assertIn("--print", printed.getvalue())
        self.assertNoConnection(seen)

    def test_a_report_too_long_to_show_is_made_shorter_not_cut_on_screen(self):
        system = support.FakeSystem()
        system.commands["journalctl", "--user"] = "\n".join(f"line {n} " + "\\" * 700 for n in range(200))
        text = cli.make_report("d", system, fits=lambda candidate: dialogs.fits(candidate, ""))
        self.assertTrue(dialogs.fits(text, ""))
        self.assertIn("line 199 ", text)

    def test_what_kdialog_is_given_arrives_as_it_is(self):
        self.assertEqual(dialogs.literal("a\\nb \\t c\\"), "a\\\\nb \\\\t c\\\\")
        # First line ours and plain: the rest is shown as text, not as HTML.
        message = dialogs.report_message("<b>x</b>", "")
        self.assertNotIn("<", message.split("\n")[0])


class CommandLine(support.ReportTestCase):
    def run_main(self, *arguments):
        out = io.StringIO()
        with support.network() as seen:
            code = cli.main(list(arguments), out=out)
        return code, out.getvalue(), seen

    def test_status_as_shipped(self):
        code, printed, seen = self.run_main("--status")
        self.assertEqual(code, 0)
        self.assertEqual(printed, "There is no address to send reports to. Nothing can be sent from this PC.\n"
                                  "The health note is switched off.\n")
        self.assertNoConnection(seen)

    def test_the_switch(self):
        self.assertEqual(self.run_main("--health-switch", "on")[1], "The health note is switched on.\n")
        self.assertTrue(config.health_note_on())
        self.set_address("https://nozaos.example/api")
        self.assertEqual(self.run_main("--status")[1],
                         "Reports go to: https://nozaos.example/api\nThe health note is switched on.\n")
        self.assertEqual(self.run_main("--health-switch", "off")[1], "The health note is switched off.\n")
        self.assertFalse(config.health_note_on())

    def test_health_note_dry_run(self):
        self.set_address("https://nozaos.example/api")
        config.set_health_note(True)
        health.save_state({"seen": {"version": "0.0", "built": "", "variant": "standard"}})
        before = health.state_file().read_bytes()
        out = io.StringIO()
        with support.network() as seen:
            code = cli.health_note(True, system=support.FakeSystem(), out=out)
        self.assertEqual(code, 0)
        self.assertNoConnection(seen)
        self.assertEqual(health.state_file().read_bytes(), before)
        self.assertEqual(out.getvalue(), "\n".join((
            "The health note is switched on.",
            "Notes go to: https://nozaos.example/api",
            "NozaOS was updated since the last look.",
            "",
            "A note is these lines and nothing else:",
            "",
            "NozaOS health note, format 1",
            "Version: 0.1 (2026-12-23)",
            "Variant: standard",
            "Result: updated",
            "",
            "A note would be sent now, after asking you.",
            "",
        )))

    def test_health_note_dry_run_as_shipped(self):
        code, printed, seen = self.run_main("--health-note", "--dry-run")
        self.assertEqual(code, 0)
        self.assertNoConnection(seen)
        self.assertIn("The health note is switched off.", printed)
        self.assertIn("There is no address to send notes to.", printed)
        self.assertTrue(printed.endswith("Nothing would be sent now.\n"))
        self.assertFalse(health.state_file().exists())

    def test_health_note_without_a_desktop_never_sends(self):
        self.set_address("http://127.0.0.1:9")
        config.set_health_note(True)
        health.save_state({"seen": {"version": "0.0", "built": "", "variant": "standard"}})
        with mock.patch.object(dialogs, "available", lambda: False), support.network() as seen:
            code = cli.health_note(False, system=support.FakeSystem())
        self.assertEqual(code, 0)
        self.assertNoConnection(seen)

    def test_health_note_asks_with_the_note_and_the_address(self):
        calls = []
        with mock.patch.object(dialogs, "kdialog", lambda *arguments: calls.append(arguments) or (1, "")):
            self.assertFalse(dialogs.ask_health_note("THE NOTE\n", "https://nozaos.example/api"))
        message = calls[0][-1]
        self.assertIn("\n\nTHE NOTE\n\n", message)
        self.assertIn("https://nozaos.example/api", message)
        self.assertIn("Don't send", calls[0])

    def test_print_and_save_with_a_made_up_pc(self):
        with mock.patch.object(cli.collect, "System", support.FakeSystem):
            code, printed, seen = self.run_main("--print", "--description", "Tôi là Ngô Văn An")
            self.assertEqual(code, 0)
            self.assertNoConnection(seen)
            self.assertEqual(printed.splitlines()[0], report.MARKER)
            self.assertIn("Tôi là [name]", printed)
            for personal in support.PERSONAL:
                self.assertNotIn(personal, printed)
            target = self.home / "saved.txt"
            code, said, seen = self.run_main("--save", str(target), "--description", "Tôi là Ngô Văn An")
            self.assertEqual((code, said), (0, "The report was saved. Nothing was sent.\n"))
            self.assertEqual(target.read_text(encoding="utf-8"), printed)
            self.assertNoConnection(seen)
            with mock.patch.object(sys, "stderr", io.StringIO()):
                self.assertEqual(self.run_main("--save", str(self.home / "no" / "folder" / "x.txt"))[0], 1)


class TheProgramItself(support.ReportTestCase):
    """nozaos-report-problem as it is installed, run as a program of its
    own, on whatever computer runs the tests."""

    # Stops the program the moment it reaches for the network.
    GUARD = (
        "import runpy, sys\n"
        "def guard(event, arguments):\n"
        "    if event in ('socket.connect', 'socket.getaddrinfo', 'socket.gethostbyname', 'socket.sendto', 'urllib.Request'):\n"
        "        sys.stderr.write('NETWORK: ' + event + '\\n')\n"
        "        raise SystemExit(97)\n"
        "sys.addaudithook(guard)\n"
        "sys.argv = sys.argv[1:]\n"
        "runpy.run_path(sys.argv[0], run_name='__main__')\n"
    )

    def run_tool(self, *arguments, guarded=True, **environment):
        command = [sys.executable, "-c", self.GUARD, str(TOOL)] if guarded else [sys.executable, str(TOOL)]
        env = dict(os.environ, **environment)
        env.pop("DISPLAY", None)
        env.pop("WAYLAND_DISPLAY", None)
        return subprocess.run(command + list(arguments), capture_output=True, text=True, timeout=120, env=env)

    def test_print_with_the_shipped_settings_never_reaches_for_the_network(self):
        done = self.run_tool("--print", "--description", "a test", NOZAOS_REPORT_CONF_FILES=str(support.SHIPPED_CONF))
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        lines = done.stdout.splitlines()
        self.assertEqual(lines[0], report.MARKER)
        self.assertIn("a test", lines)
        self.assertIn("PC check-ups", lines)

    def test_health_note_with_the_shipped_settings(self):
        for arguments in (("--health-note", "--dry-run"), ("--health-note",), ("--status",)):
            with self.subTest(arguments=arguments):
                done = self.run_tool(*arguments, NOZAOS_REPORT_CONF_FILES=str(support.SHIPPED_CONF))
                self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_the_guard_does_stop_a_connection(self):
        """So that the two tests above mean something."""
        self.set_address("http://127.0.0.1:9")
        probe = ("import sys; sys.path.insert(0, sys.argv[1])\n"
                 "from nozaos_report import report\n"
                 "report.send('x', 'http://127.0.0.1:9')\n")
        script = self.home / "probe.py"
        script.write_text(probe, encoding="utf-8")
        done = subprocess.run([sys.executable, "-c", self.GUARD, str(script), str(TOOL.parent.parent / "lib" / "nozaos-report")],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 97)
        self.assertIn("NETWORK:", done.stderr)

    def test_without_a_desktop_it_says_what_to_do(self):
        done = self.run_tool(guarded=False)
        self.assertEqual(done.returncode, 1)
        self.assertIn("nozaos-report-problem --print", done.stderr)

    def test_help(self):
        done = self.run_tool("--help", guarded=False)
        self.assertEqual(done.returncode, 0)
        for option in ("--print", "--save", "--health-note", "--dry-run", "--health-switch", "--status"):
            self.assertIn(option, done.stdout)

    def test_the_menu_entry(self):
        entry = (support.REPO / "system_files/usr/share/applications/nozaos-report-problem.desktop").read_text(encoding="utf-8")
        for line in ("Name=Report a problem", "Name[vi]=Báo cáo sự cố", "Exec=nozaos-report-problem",
                     "Icon=nozaos-report-problem", "Categories=Utility;System;"):
            self.assertIn(line + "\n", entry)
        self.assertIn("Comment[vi]=", entry)
        self.assertIn("Keywords[vi]=", entry)
        self.assertTrue(os.access(TOOL, os.X_OK))


if __name__ == "__main__":
    unittest.main()
