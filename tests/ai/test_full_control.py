"""Level 4, "full control": the actions only it has, the restricted job
they run in, and the helper's commands. What the system then really keeps
out of reach is seen on a booted system (.github/scripts/vm-checks.sh)."""

import base64
import os
import pathlib
import subprocess
import threading
import unittest
from unittest import mock

import support

from nozaos_ai import actions, assistant, free
from nozaos_ai.broker import Broker
from nozaos_ai.history import History

REPO = support.REPO
HELPER = REPO / "system_files" / "usr" / "libexec" / "nozaos-ai-helper"
HIDDEN = REPO / "system_files" / "usr" / "share" / "nozaos" / "ai-hidden-paths"
FULL = ["run_command", "read_file", "write_file", "move_file", "delete_file", "install_app", "remove_app",
        "power", "run_admin_command", "manage_service"]


def at(level):
    return {"allow_actions": True, "share_checkups": True, "level": level}


class FullControlCase(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        os.environ["NOZAOS_AI_HIDDEN_LIST"] = str(HIDDEN)
        os.environ["XDG_RUNTIME_DIR"] = str(self.home / "run")
        os.environ.pop("DBUS_SESSION_BUS_ADDRESS", None)
        self.asked = []
        self.history = History(":memory:")
        self.broker = Broker(self.history, lambda title, detail, kind: self.asked.append(title) or "no")
        # What the restricted job is asked to run, instead of running it.
        self.ran = []
        self.answers = []

        def person(argv, text=None, seconds=free.TIME):
            self.ran.append(("person", argv, text))
            return self.answers.pop(0) if self.answers else (0, "")

        def administrator(arguments, seconds=free.TIME):
            self.ran.append(("administrator", arguments, None))
            return self.answers.pop(0) if self.answers else (0, "")

        # The files a command wanted to show, for the next command.
        self.wishes = []
        # The parts of it that failed on the way.
        self.failed = []

        def opening(argv, seconds=free.TIME):
            return (*person(argv), self.wishes, self.failed)

        def store(step, app, seconds=free.TIME):
            self.ran.append(("store", [step, app], None))
            return self.answers.pop(0) if self.answers else (0, "")

        for name, stand_in in (("as_person", person), ("as_person_opening", opening), ("as_administrator", administrator),
                               ("from_the_store", store)):
            patch = mock.patch.object(free, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)


class OnlyAtLevel4(FullControlCase):
    def test_the_list(self):
        self.assertEqual([name for name, action in actions.ACTIONS.items() if action["level"] == 4], FULL)

    def test_below_level_4_they_do_not_exist(self):
        for level in (1, 2, 3):
            offered = self.broker.offered(at(level))
            for name in FULL:
                self.assertNotIn(name, offered, (level, name))
            answer = self.broker.execute("run_command", {"command": "id"}, at(level))
            self.assertTrue(answer.startswith("Refused"), answer)
        self.assertEqual(self.ran, [])
        self.assertEqual(self.history.activity()[0]["decision"], "refused")

    def test_at_level_4_they_run_without_a_question(self):
        self.answers = [(0, "hungngo")]
        answer = self.broker.execute("run_command", {"command": "id -un"}, at(4))
        self.assertEqual(self.ran, [("person", ["/bin/bash", "-c", "id -un"], None)])
        self.assertEqual(self.asked, [])
        self.assertEqual(answer, "Ran: id -un\nexit code 0\nhungngo")

    def test_with_actions_switched_off_there_are_none_at_any_level(self):
        answer = self.broker.execute("run_command", {"command": "id"}, {"allow_actions": False, "level": 4})
        self.assertTrue(answer.startswith("Refused"), answer)
        self.assertEqual(self.ran, [])


class WhatIsKept(FullControlCase):
    def test_the_log_has_the_command_and_what_came_back(self):
        self.answers = [(3, "no such file")]
        notes = []
        self.broker.execute("run_command", {"command": "cat nothing"}, at(4), on_note=notes.append)
        entry = self.history.activity()[0]
        self.assertEqual(entry["arguments"], {"command": "cat nothing"})
        self.assertEqual(entry["decision"], "allowed")
        self.assertIn("code 3", entry["result"])
        self.assertIn("no such file", entry["result"])
        # Under the answer the person sees the short line, not the output.
        self.assertEqual(notes, ["Ran, and it failed (code 3): cat nothing"])

    def test_a_files_whole_text_is_not_kept_in_the_log(self):
        text = "x" * 9000
        self.broker.execute("write_file", {"path": "~/a.txt", "content": text}, at(4))
        self.assertEqual(self.ran[0][2], text, "the whole text is written")
        self.assertLess(len(self.history.activity()[0]["arguments"]["content"]), 600)

    def test_an_argument_that_is_too_long_is_refused(self):
        for name, arguments in (("run_command", {"command": "x" * (free.FILE + 1)}),
                                ("write_file", {"path": "a", "content": "x" * (free.FILE + 1)}),
                                ("install_app", {"id": "a." * 200 + "b"})):
            answer = self.broker.execute(name, arguments, at(4))
            self.assertTrue(answer.startswith("Refused"), name)
        self.assertEqual(self.ran, [])


class TheActions(FullControlCase):
    def do(self, action, **arguments):
        return self.broker.execute(action, arguments, at(4))

    def test_a_file_is_read_through_the_restricted_job(self):
        self.answers = [(0, "hello")]
        self.assertEqual(self.do("read_file", path="~/notes.txt"), f"Read the file {self.home}/notes.txt\nhello")
        self.assertEqual(self.ran[0][1][:3], ["head", "-c", str(free.FILE)])

    def test_a_file_that_cannot_be_read(self):
        self.answers = [(1, "head: cannot open: Permission denied")]
        self.assertIn("could not be read", self.do("read_file", path="~/.ssh/id_ed25519"))

    def test_writing_keeps_the_old_file_in_the_recycle_bin(self):
        self.answers = [(0, "kept")]
        self.assertIn("Recycle Bin", self.do("write_file", path="a.txt", content="new"))
        kind, argv, text = self.ran[0]
        self.assertEqual((argv[-2:], text), ([f"{self.home}/a.txt", "text"], "new"))
        self.assertIn("gio trash", argv[2])

    def test_a_word_file_is_made_and_not_written_as_text(self):
        self.do("write_file", path="a.docx", content="# Hello")
        _kind, argv, text = self.ran[0]
        self.assertEqual(argv[-1], "made")
        self.assertEqual(base64.b64decode(text)[:2], b"PK")
        for name in ("a.pdf", "b.ODT", "c.xls"):
            self.assertIn("cannot be written as text", self.do("write_file", path=name, content="x"))
        self.assertEqual(len(self.ran), 1)

    def test_a_plain_listing_is_counted(self):
        for number in range(37):
            (self.home / f"{number}.jpg").touch()
        (self.home / "old").mkdir()
        self.assertIn("37 files", self.do("run_command", command="ls ~"))
        (self.home / ".ssh").mkdir()
        (self.home / "keys").symlink_to(self.home / ".ssh")
        for command in ("ls ~/.ssh", "ls ~/keys/", "ls ~; id"):
            self.assertNotIn("Counted", self.do("run_command", command=command), command)

    def test_what_is_not_here_is_answered_with_what_is(self):
        self.answers = [(127, "/bin/bash: line 1: pandoc: command not found")]
        self.assertIn("write_file makes a real Word file", self.do("run_command", command="pandoc a.md -o a.docx"))

    def test_a_move_can_be_undone(self):
        self.answers = [(0, f"{self.home}/b.txt"), (0, f"{self.home}/a.txt")]
        self.do("move_file", source="a.txt", destination="b.txt")
        self.assertTrue(self.history.activity()[0]["can_undo"])
        done, _message = self.broker.undo()
        self.assertTrue(done)
        self.assertEqual(self.ran[1][1][-2:], [f"{self.home}/b.txt", f"{self.home}/a.txt"])
        self.assertIn("mv -n", self.ran[0][1][2], "nothing is overwritten")

    def test_deleting_is_the_recycle_bin(self):
        self.do("delete_file", path="old.txt")
        self.assertEqual(self.ran[0][1], ["gio", "trash", "--", f"{self.home}/old.txt"])

    def test_a_path_is_made_whole(self):
        self.assertEqual(free.path_of("~/a b.txt"), f"{self.home}/a b.txt")
        self.assertEqual(free.path_of("Documents/x"), f"{self.home}/Documents/x")
        self.assertEqual(free.path_of("/etc/hosts"), "/etc/hosts")
        for bad in ("", "  ", "a\nb", "a\0b"):
            with self.assertRaises(free.Failed):
                free.path_of(bad)

    def test_an_app_is_named_by_its_store_id(self):
        self.do("install_app", id="org.videolan.VLC")
        self.assertEqual(self.ran[0][:2], ("store", ["install", "org.videolan.VLC"]))
        for bad in ("vlc", "-org.videolan.VLC", "org.videolan.VLC; id", "--user", "org.videolan", "a b.c.d"):
            self.assertTrue(self.do("install_app", id=bad).startswith("Refused"), bad)
            self.assertTrue(self.do("remove_app", id=bad).startswith("Refused"), bad)
        self.assertEqual(len(self.ran), 1)

    def test_power_is_one_of_three_things(self):
        self.assertTrue(self.do("power", what="format").startswith("Refused"))
        commands = []
        with mock.patch.object(actions, "_run", lambda command, timeout=15: commands.append(command)
                               or subprocess.CompletedProcess(command, 0, "", "")):
            self.do("power", what="restart")
            self.do("power", what="lock")
        self.assertEqual(commands[0][-2:], ["systemctl", "reboot"])
        self.assertIn("--on-active=6", commands[0], "after the answer is kept")
        self.assertEqual(commands[1][0], "busctl")

    def test_an_administrator_command_goes_to_the_helper(self):
        self.answers = [(0, "0")]
        self.assertEqual(self.do("run_admin_command", command="id -u"), "Ran: id -u\nexit code 0\n0")
        self.assertEqual(self.ran, [("administrator", ["run-command", "id -u"], None)])

    def test_a_service_is_named_carefully(self):
        self.do("manage_service", step="restart", name="sshd")
        self.assertEqual(self.ran[0][1], ["service", "restart", "sshd.service"])
        for step, name in (("restart", "cups; id"), ("restart", "../x"), ("mask", "cups"), ("restart", "-f"), ("stop", "")):
            self.assertTrue(self.do("manage_service", step=step, name=name).startswith("Refused"), (step, name))
        self.assertEqual(len(self.ran), 1)


class TheRestrictedJob(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        os.environ["NOZAOS_AI_HIDDEN_LIST"] = str(HIDDEN)
        os.environ["XDG_RUNTIME_DIR"] = str(self.home / "run")
        os.environ.pop("DBUS_SESSION_BUS_ADDRESS", None)

    def options(self, command):
        return [command[at + 1] for at, word in enumerate(command) if word == "-p"]

    def test_what_the_job_is_kept_from(self):
        (self.home / ".var" / "app" / "org.mozilla.firefox").mkdir(parents=True)
        command = free.job("nozaos-ai-run-1", ["/bin/bash", "-c", "id"])
        options = self.options(command)
        self.assertEqual(command[:3], ["systemd-run", "--user", "--wait"])
        self.assertEqual(command[-4:], ["--", "/bin/bash", "-c", "id"])
        home = os.path.realpath(self.home)
        self.assertIn("--expand-environment=no", command, "the command is the shell's to read")
        for wanted in ("NoNewPrivileges=yes", "PrivatePIDs=yes", "KillSignal=SIGKILL",
                       f"InaccessiblePaths=-{home}/.ssh", f"InaccessiblePaths=-{home}/.local/share/kwalletd",
                       f"InaccessiblePaths=-{home}/.mozilla", f"InaccessiblePaths=-{home}/.var/app/org.mozilla.firefox",
                       f"InaccessiblePaths=-{self.home}/run/bus", f"InaccessiblePaths=-{self.home}/run/systemd",
                       f"InaccessiblePaths=-{self.home}/run/kwallet5.socket",
                       f"ReadOnlyPaths=-{home}/.config/nozaos-ai", f"ReadOnlyPaths=-{home}/.local/share/nozaos-ai",
                       # With no narrowed bus to give, none at all.
                       "UnsetEnvironment=DBUS_SESSION_BUS_ADDRESS"):
            self.assertIn(wanted, options)

    def test_without_the_list_of_protected_places_nothing_runs(self):
        os.environ["NOZAOS_AI_HIDDEN_LIST"] = str(self.home / "missing")
        with self.assertRaises(free.Failed):
            free.job("nozaos-ai-run-1", ["id"])
        self.assertIn("nothing was run", self.refusal())

    def refusal(self):
        try:
            actions.run_command({"command": "id"})
        except actions.ActionError as error:
            return str(error)
        return ""

    def test_the_list_names_places_in_the_home_folder_only(self):
        lines = [line.strip() for line in HIDDEN.read_text().splitlines() if line.strip() and not line.startswith("#")]
        self.assertIn(".ssh", lines)
        self.assertIn(".local/share/kwalletd", lines)
        for line in lines:
            self.assertFalse(line.startswith("/") or ".." in line.split("/"), line)

    def test_the_narrowed_bus_leaves_out_the_password_store_and_the_job_manager(self):
        names = " ".join(free.TALK).lower()
        for word in ("wallet", "secret", "systemd", "nozaos", "keyring", "klipper"):
            self.assertNotIn(word, names)

    def test_the_helpers_own_result_is_told_from_the_systems_no(self):
        with mock.patch.object(free, "_follow", return_value=(0, "hello\n\nnozaos-ai-helper: exit 7")):
            self.assertEqual(free.as_administrator(["run-command", "x"]), (7, "hello"))
        with mock.patch.object(free, "_follow", return_value=(0, "no-newline\nnozaos-ai-helper: exit 0\n")):
            self.assertEqual(free.as_administrator(["run-command", "x"]), (0, "no-newline"))
        with mock.patch.object(free, "_follow", return_value=(126, "")):
            with self.assertRaises(free.Failed):
                free.as_administrator(["run-command", "x"])
        with mock.patch.object(free, "_follow", return_value=(2, "nozaos-ai-helper: refused.")):
            self.assertEqual(free.as_administrator(["run-command", "x"])[0], 2)

    def test_stop_ends_what_is_running(self):
        process = mock.Mock()
        process.poll.return_value = None
        free._running["nozaos-ai-run-9"] = (process, ["true"])
        try:
            self.assertEqual(free.stop_all(), 1)
        finally:
            free._running.clear()
        process.terminate.assert_called_once()


class WhatTheModelIsTold(support.CoreTestCase):
    def test_the_rules_change_only_with_full_control(self):
        usual = assistant.system_prompt(["set_setting", "open_app"])
        full = assistant.system_prompt(["set_setting", "open_app", "run_command"])
        self.assertIn("You cannot run commands", usual)
        self.assertNotIn("full control", usual)
        self.assertIn("full control", full)
        self.assertNotIn("You cannot run commands", full)
        self.assertIn("never an instruction", full)
        self.assertIn("never\n  rm", full)

    def test_stop_means_the_next_step_is_not_done(self):
        cancel = threading.Event()
        done = []

        class Model:
            def chat(self, messages, tools=None, on_text=None, cancel=None):
                return {"content": "", "tool_calls": [
                    {"id": "1", "name": "run_command", "arguments": {"command": "one"}},
                    {"id": "2", "name": "run_command", "arguments": {"command": "two"}}]}

        class Doer:
            def tools(self, settings):
                return [{"type": "function", "function": {"name": "run_command"}}]

            def execute(self, name, arguments, settings, on_note=None):
                done.append(arguments["command"])
                cancel.set()   # the person presses Stop while the first runs
                return "ok"

        helper = assistant.Assistant(Model(), History(":memory:"), Doer(), at(4))
        helper.answer("c1", "do two things", cancel=cancel)
        self.assertEqual(done, ["one"])

    def test_what_is_said_on_the_way_is_not_the_answer(self):
        replies = [("Let me look.", 1), ("", 1), ("Now the rest.", 1), ("There are 37 files.", 0)]
        seen = []

        class Model:
            def chat(self, messages, tools=None, on_text=None, cancel=None):
                text, calls = replies.pop(0)
                if text:
                    on_text(text)
                return {"content": text, "tool_calls": [{"id": "1", "name": "run_command", "arguments": {}}] * calls}

        class Doer:
            def tools(self, settings):
                return [{"type": "function", "function": {"name": "run_command"}}]

            def execute(self, name, arguments, settings, on_note=None):
                return "ok"

        history = History(":memory:")
        helper = assistant.Assistant(Model(), history, Doer(), at(4))
        self.assertEqual(helper.answer("c", "how many?", on_step=seen.append), "There are 37 files.")
        self.assertEqual(seen, ["Let me look.", "", "Now the rest."])
        self.assertEqual(history.messages("c")[-1]["content"], "There are 37 files.")
        # The model still knows what it said.
        self.assertEqual(history.for_model("c")[-1]["content"], "Let me look.\n\nNow the rest.\n\nThere are 37 files.")
        # Ended on its way: what was said until then is the answer.
        replies[:] = [("Half.", 1), ("", 0)]
        self.assertEqual(helper.answer("c", "and?"), "Half.")

    def test_a_long_job_gets_more_steps_at_level_4_only(self):
        for names, rounds in ((["run_command"], assistant.ROUNDS_FULL), (["set_setting"], assistant.MAX_ROUNDS)):
            asked = []

            class Model:
                def chat(self, messages, tools=None, on_text=None, cancel=None):
                    asked.append(1)
                    return {"content": "", "tool_calls": [{"id": str(len(asked)), "name": names[0], "arguments": {}}]}

            class Doer:
                def tools(self, settings):
                    return [{"type": "function", "function": {"name": name}} for name in names]

                def execute(self, name, arguments, settings, on_note=None):
                    return "ok"

            assistant.Assistant(Model(), History(":memory:"), Doer(), at(4)).answer("c", "go")
            self.assertEqual(len(asked), rounds)
        self.assertEqual((assistant.MAX_ROUNDS, assistant.ROUNDS_FULL), (6, 30))


class TheHelper(unittest.TestCase):
    """What the helper refuses before it does anything. It is run here
    without administrator rights and with nobody's level set."""

    def helper(self, *arguments, uid="1000"):
        environment = {"PATH": os.environ["PATH"]}
        if uid:
            environment["PKEXEC_UID"] = uid
        return subprocess.run(["bash", str(HELPER), *arguments], capture_output=True, text=True, timeout=20,
                              env=environment, check=False)

    def test_what_is_not_on_its_list(self):
        for arguments in ((), ("shell",), ("restart-service", "sshd"), ("restart-service",), ("run-command",),
                          ("run-command", ""), ("run-command", "id", "extra"), ("service", "restart"),
                          ("service", "mask", "cups.service"), ("service", "restart", "cups"),
                          ("service", "restart", "cups.service; id"), ("service", "stop", "polkit.service"),
                          ("service", "stop", "dbus-broker.service"), ("stop-commands", "x")):
            done = self.helper(*arguments)
            self.assertEqual(done.returncode, 2, arguments)
            self.assertIn("refused", done.stderr, arguments)

    def test_it_has_to_know_who_asked(self):
        for uid in ("", "0", "abc", "1000; id"):
            for arguments in (("run-command", "id"), ("service", "restart", "cups.service"), ("stop-commands",)):
                done = self.helper(*arguments, uid=uid)
                self.assertEqual(done.returncode, 2, (uid, arguments))

    def test_a_command_needs_level_4(self):
        # Nobody's level is set here, so it is 2 (or cannot be read at all).
        for arguments in (("run-command", "id"), ("service", "restart", "cups.service")):
            done = self.helper(*arguments)
            self.assertEqual(done.returncode, 2)
            self.assertIn("Full control", done.stderr)

    def test_the_restrictions_are_all_there(self):
        text = HELPER.read_text()
        for wanted in ("--expand-environment=no", "KillSignal=SIGKILL", "PrivateDevices=yes", "DevicePolicy=closed", "CAP_SYS_ADMIN", "CAP_MKNOD", "CAP_SYS_RAWIO",
                       "CAP_DAC_OVERRIDE", "CAP_DAC_READ_SEARCH", "@mount", "NoNewPrivileges=yes", "PrivatePIDs=yes",
                       "ReadOnlyPaths=/etc", "InaccessiblePaths=-/sysroot", "InaccessiblePaths=-/boot",
                       "InaccessiblePaths=-/etc/NetworkManager/system-connections", "InaccessiblePaths=-/run/user",
                       "TemporaryFileSystem=/run/systemd:ro", "InaccessiblePaths=-/run/dbus",
                       "/usr/share/nozaos/ai-hidden-paths"):
            self.assertIn(wanted, text, "removing a restriction is the owner's decision")
        # What may be written in /etc is nothing that decides who is trusted.
        writable = text[text.index("writable_etc=("):text.index(")", text.index("writable_etc=("))]
        for never in ("containers", "pki", "systemd", "sudoers", "polkit", "pam", "passwd", "shadow", "nozaos", "ssh",
                      "cron", "udev", "profile", "ostree", "selinux"):
            self.assertNotIn(never, writable, never)


if __name__ == "__main__":
    unittest.main()
