"""open_file (actions.py): what it opens, what it refuses, with which app,
and that "Opened" is said only when a window was seen. Seen on a PC on
2026-12-25: a story was written, opened with a command that has no screen,
and the person was told that it was open."""

import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

import support  # noqa: F401  (puts the core on the path)

from nozaos_ai import actions, free, tools_server

WRITER = "[Desktop Entry]\nType=Application\nName=Writer\nExec=writer %U\nMimeType=application/vnd.oasis.opendocument.text;text/plain;\n"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class OpenFile(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # (On a Mac the temporary folder is itself behind a link.)
        self.home = pathlib.Path(os.path.realpath(folder.name)) / "home"
        self.apps = self.home.parent / "apps"
        for path in (self.home / "Documents", self.home / ".ssh", self.apps):
            path.mkdir(parents=True)
        (self.apps / "writer.desktop").write_text(WRITER)
        (self.home / "Documents/Story.odt").write_text("x")
        (self.home / ".ssh/key.txt").write_text("secret")
        self.kind = "application/vnd.oasis.opendocument.text"
        self.usual = "writer.desktop"
        # What the window manager answers: one list per question, by its words.
        self.windows = lambda words: []
        self.ran = []
        self.program = mock.Mock(**{"poll.return_value": 0})
        for target, name, value in (
                (actions, "_run", self.run_program), (actions, "_windows", lambda words: self.windows(words)),
                (actions, "SYSTEM_APPS", (str(self.apps),)), (actions, "OPEN_WAIT", 0.05),
                (actions.time, "sleep", lambda _seconds: None),
                (free, "home", lambda: self.home), (free, "hidden_paths", lambda: [str(self.home / ".ssh")])):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.dict(os.environ, {"HOME": str(self.home)})
        patch.start()
        self.addCleanup(patch.stop)
        patch = mock.patch.object(actions, "_start", return_value=self.program)
        self.start = patch.start()
        self.addCleanup(patch.stop)

    def run_program(self, command, timeout=15):
        self.ran.append(command)
        out = ""
        if command[:2] == ["gio", "info"]:
            out = f"uri: file:///x\nattributes:\n  standard::content-type: {self.kind}\n  standard::fast-content-type: text/plain\n"
        elif "mime" in command and self.usual:
            out = f"Default application for \u201c{command[-1]}\u201d: {self.usual}\nRegistered applications:\n"
        return subprocess.CompletedProcess(command, 0, out, "")

    def open(self, path="Documents/Story.odt"):
        return actions.open_file({"path": path})[0]

    def refused(self, path="Documents/Story.odt"):
        with self.assertRaises(actions.ActionError) as caught:
            self.open(path)
        self.start.assert_not_called()
        return str(caught.exception)

    def test_a_window_that_came_up_is_opened(self):
        self.windows = lambda words: [("1", "Story.odt \u2014 Writer")] if self.start.called else []
        result = self.open()
        self.assertEqual(result, "Opened Story.odt in Writer")
        command = self.start.call_args.args[0]
        self.assertEqual(command[-4:], ["gio", "launch", str(self.apps / "writer.desktop"), str(self.home / "Documents/Story.odt")])

    def test_without_a_window_nothing_is_said_to_be_open(self):
        result = self.open()
        self.assertEqual(result, "Asked Writer to open Story.odt")
        self.assertIn("do not say that it is open", result.detail)

    def test_a_window_of_the_app_from_before_does_not_count(self):
        self.windows = lambda words: [("7", "Other.odt \u2014 Writer")] if words == "Writer" else []
        self.assertEqual(self.open(), "Asked Writer to open Story.odt")

    def test_a_new_window_of_the_app_counts_whatever_its_title(self):
        self.windows = lambda words: [("8", "Writer")] if words == "Writer" and self.start.called else []
        self.assertEqual(self.open(), "Opened Story.odt in Writer")

    def test_a_file_that_was_open_already_comes_to_the_front(self):
        self.windows = lambda words: [("7", "Story.odt \u2014 Writer")]
        self.assertEqual(self.open(), "Opened Story.odt in Writer")
        self.assertIn([*actions.WINDOWS, "Run", "ss", "7", ""], self.ran)

    def test_an_app_that_fails_is_said(self):
        self.program.poll.return_value = 2
        with self.assertRaises(actions.ActionError) as caught:
            self.open()
        self.assertEqual(str(caught.exception), "Writer could not open Story.odt.")

    def test_only_documents_pictures_music_and_videos(self):
        for kind in ("application/pdf", DOCX, "application/msword", "text/plain", "text/html", "image/png", "image/svg+xml",
                     "audio/mpeg", "video/x-matroska", "application/epub+zip", "application/vnd.oasis.opendocument.spreadsheet"):
            self.assertTrue(actions.OPENABLE.fullmatch(kind), kind)
        for kind in ("application/x-desktop", "application/x-shellscript", "text/x-shellscript", "text/x-python", "application/x-executable",
                     "application/x-sharedlib", "application/x-pie-executable", "application/x-ms-dos-executable",
                     "application/vnd.microsoft.portable-executable", "application/x-msi", "application/x-java-archive",
                     "application/vnd.appimage", "application/vnd.flatpak.ref", "application/x-rpm", "application/javascript",
                     "application/vnd.ms-word.document.macroEnabled.12", "application/vnd.ms-excel.sheet.macroEnabled.12",
                     "application/zip", "inode/directory", "application/octet-stream", ""):
            self.assertFalse(actions.OPENABLE.fullmatch(kind), kind)
            if kind:
                self.kind = kind
                self.assertIn("is not a document", self.refused())

    def test_an_empty_file_goes_by_its_name(self):
        self.kind = "application/x-zerosize"
        self.open()
        self.start.assert_called_once()

    def test_passwords_and_keys_stay_closed_also_through_a_link(self):
        self.assertIn("passwords and keys", self.refused("~/.ssh/key.txt"))
        (self.home / "Documents/note.txt").symlink_to(self.home / ".ssh/key.txt")
        self.assertIn("passwords and keys", self.refused("Documents/note.txt"))

    def test_a_folder_and_a_missing_file(self):
        self.assertIn("is a folder", self.refused("~/Documents"))
        self.assertIn("There is no file", self.refused("~/Documents/none.odt"))
        self.assertIn("not the name of a file", self.refused(""))

    def test_an_app_from_the_persons_own_folder_is_not_used(self):
        """An entry there can run anything, and a command can write one."""
        own = self.home / ".local/share/applications"
        own.mkdir(parents=True)
        (own / "mine.desktop").write_text(WRITER)
        self.usual = "mine.desktop"
        self.assertIn("No app on this PC is set to open", self.refused())

    def test_an_app_has_to_say_itself_that_it_opens_such_files(self):
        (self.apps / "runner.desktop").write_text("[Desktop Entry]\nType=Application\nName=Runner\nExec=run %f\nMimeType=application/x-program;\n")
        self.usual = "runner.desktop"
        self.assertIn("No app on this PC is set to open", self.refused())
        self.usual = ""
        self.assertIn("No app on this PC is set to open", self.refused())


class WhoGetsIt(unittest.TestCase):
    def test_every_level_of_the_assistant_and_no_outside_agent(self):
        from nozaos_ai.broker import Broker
        for level in (1, 2, 3, 4):
            settings = {"allow_actions": True, "share_checkups": True, "level": level}
            broker = Broker(None, None)
            # At level 4 a command does it instead (WhatACommandShows).
            self.assertEqual("open_file" in broker.offered(settings), level < 4)
            self.assertNotIn("open_file", tools_server.offered(broker, settings))


class WhatACommandShows(unittest.TestCase):
    """Level 4: "xdg-open FILE" in a command. Stand-ins for xdg-open and "gio
    open" write the file down, and the core opens it after the command."""

    COMMANDS = pathlib.Path(__file__).resolve().parents[2] / "system_files/usr/libexec/nozaos-ai-commands"
    WATCH = COMMANDS.parents[1] / "lib/nozaos-ai/watch.bash"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = pathlib.Path(os.path.realpath(folder.name))
        (self.home / "The Lighthouse Cat.docx").write_text("x")

        def plain_job(_name, argv, _seconds=0, opening=None, watched=None):
            """The command without its restrictions, with the same surroundings."""
            return ["env", f"NOZAOS_AI_OPEN={opening}", *([f"BASH_ENV={self.WATCH}", f"NOZAOS_AI_PARTS={watched}"] if watched else []), f"PATH={self.COMMANDS}:{os.environ['PATH']}", f"HOME={self.home}", *argv]

        hidden = mock.patch.dict(os.environ, {"NOZAOS_AI_HIDDEN_LIST": str(self.COMMANDS.parents[1] / "share/nozaos/ai-hidden-paths")})
        hidden.start()
        self.addCleanup(hidden.stop)
        for target, name, value in ((free, "job", plain_job), (free, "runtime", lambda: self.home / "run")):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def run_it(self, command, opened=None):
        with mock.patch.object(actions, "open_file", opened or mock.Mock(return_value=(actions.Result("Opened it", "Its window is on the screen."), None))) as work:
            result = actions.run_command({"command": command})[0]
        return result, [call.args[0]["path"] for call in work.call_args_list]

    def test_the_command_from_the_pc_opens_the_file(self):
        result, files = self.run_it('nohup xdg-open "$HOME/The Lighthouse Cat.docx" >/dev/null 2>&1 & sleep 0.5; echo end')
        self.assertEqual(files, [str(self.home / "The Lighthouse Cat.docx")])
        self.assertIn("\nOpened it", result)
        self.assertIn("Its window is on the screen.", result.detail)
        self.assertEqual(list((self.home / "run/nozaos-ai").iterdir()), [])

    def test_gio_open_and_a_relative_name_do_the_same(self):
        _result, files = self.run_it('cd ~ && gio open "The Lighthouse Cat.docx"')
        self.assertEqual(files, [str(self.home / "The Lighthouse Cat.docx")])

    def test_after_a_text_the_model_is_told_how_to_make_a_word_file(self):
        for path, ending in (("/h/a.txt", ".docx"), ("/h/a.md", ".docx"), ("/h/a.HTML", ".docx"), ("/h/a.csv", ".xlsx")):
            self.assertIn(f"ends in {ending}", actions.how_to_show(path), path)
        self.assertNotIn("write_file again", actions.how_to_show("/h/a.docx"))

    def test_after_writing_a_document_the_model_is_told_how_to_show_it(self):
        self.assertIn("xdg-open '/home/a/My story.html'", actions.how_to_show("/home/a/My story.html"))
        for path in ("/home/a/run.sh", "/home/a/notes", "/home/a/tool.py", "/home/a/menu.desktop"):
            self.assertEqual(actions.how_to_show(path), "", path)

    def test_a_part_that_failed_is_told(self):
        result, _files = self.run_it("ls ~/nowhere 2>&1 | tail -5")
        self.assertTrue(result.startswith("Ran, but a part of it failed: ls"), result)
        self.assertIn("exit code 0", result.detail)
        self.assertIn("ls ~/nowhere 2>&1 (code", result.detail)
        for command in ("echo a; echo b", "echo a | grep b; true", "ls ~/nowhere || echo none", "ls ~/nowhere 2>/dev/null; true", "yes | head -n 1"):
            result, _files = self.run_it(command)
            self.assertTrue(result.startswith("Ran: "), (command, result, result.detail))
        # The whole failed: said once, as before.
        result, _files = self.run_it("ls ~/nowhere")
        self.assertTrue(result.startswith("Ran, and it failed"), result)
        self.assertNotIn("Part of this", result.detail)
        self.assertEqual(list((self.home / "run/nozaos-ai").iterdir()), [])

    def test_a_shell_that_prints_every_step_is_left_alone(self):
        result, _files = self.run_it("set -x; echo a")
        self.assertNotIn("nozaos", result.detail)

    def test_a_refusal_is_told(self):
        result, _files = self.run_it('xdg-open ~/"The Lighthouse Cat.docx"', mock.Mock(side_effect=actions.ActionError("not a document")))
        self.assertIn("It was not opened: not a document", result.detail)
        self.assertIn("not a document", result)

    def test_a_missing_file_and_an_address_open_nothing(self):
        for command in ("xdg-open ~/none.docx", "xdg-open https://example.org"):
            result, files = self.run_it(command)
            self.assertEqual(files, [])
            self.assertIn("failed", result)

    def test_the_list_cannot_be_swapped_for_a_link_or_a_pipe(self):
        (self.home / "secret").write_text(str(self.home / "The Lighthouse Cat.docx") + "\0")
        for command in ('rm "$NOZAOS_AI_OPEN"; ln -s ~/secret "$NOZAOS_AI_OPEN"', 'rm "$NOZAOS_AI_OPEN"; mkfifo "$NOZAOS_AI_OPEN"',
                        'rm "$NOZAOS_AI_OPEN"'):
            self.assertEqual(self.run_it(command)[1], [], command)

    def test_no_more_than_a_few_files_at_once(self):
        for number in range(9):
            (self.home / f"{number}.txt").write_text("x")
        self.assertEqual(len(self.run_it("xdg-open ~/*.txt")[1]), free.OPENINGS)

    def test_a_window_that_a_command_opens_itself_is_said_not_to_be_there(self):
        for command in ("flatpak run org.libreoffice.LibreOffice a.html", "libreoffice a.docx",
                        "/usr/bin/xdg-open a.docx", "firefox ~/story.html", "cd ~ && nohup kate a.txt &"):
            self.assertIn("a command has no screen", actions.no_screen(command), command)
        for command in ("ls ~/Documents", "gio trash a.txt", "flatpak list --app", "echo open", "rm ~/firefox.txt", "ls ~/.config/kate",
                        # These want no window (change plan 19e).
                        "flatpak run org.libreoffice.LibreOffice --headless --convert-to docx a.html", "soffice --headless --convert-to pdf a.docx", "firefox --version"):
            self.assertEqual(actions.no_screen(command), "", command)


if __name__ == "__main__":
    unittest.main()
