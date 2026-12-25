"""Everyday names of apps, exact counts, and what is said about the parts of a
command (change plan 19d, 19e, 19g)."""

import os
import pathlib
import re
import subprocess
import tempfile
import unittest
from unittest import mock

import support

from nozaos_ai import actions, counting, everyday, parts

COMMANDS = support.REPO / "system_files/usr/libexec/nozaos-ai-commands"

APPS = {
    "org.mozilla.firefox": "Name=Firefox\nGenericName=Web Browser\nGenericName[vi]=Trình duyệt Web",
    "org.mozilla.thunderbird": "Name=Thunderbird\nGenericName=Mail Client",
    "org.libreoffice.LibreOffice.writer": "Name=LibreOffice Writer\nGenericName=Word Processor",
    "org.libreoffice.LibreOffice.calc": "Name=LibreOffice Calc\nGenericName=Spreadsheet",
    "org.gimp.GIMP": "Name=GNU Image Manipulation Program\nGenericName=Image Editor",
    "org.kde.kwrite": "Name=Text Editor",
    "org.kde.dolphin": "Name=Files\nGenericName=File Manager",
    "wine-wordpad": "Name=Wine Wordpad\nCategories=X-Wine;",
    "wine-notepad": "Name=Notepad\nCategories=X-Wine;",
    "org.example.Wordy": "Name=Crosswords",
}


class Names(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        folder = self.home / "apps"
        folder.mkdir()
        for app, entry in APPS.items():
            (folder / f"{app}.desktop").write_text(f"[Desktop Entry]\nType=Application\nExec=x\n{entry}\n")
        usual = {"x-scheme-handler/https": "org.mozilla.firefox", "x-scheme-handler/mailto": "org.mozilla.thunderbird"}

        def opens(kind, asked=True):
            return ("", str(folder / f"{usual[kind]}.desktop")) if kind in usual else None

        for name, value in (("_app_folders", lambda: [folder]), ("_opens_with", opens)):
            patch = mock.patch.object(actions, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def finds(self, words):
        return pathlib.Path(actions._find_app(words)[1]).stem

    def test_what_people_say(self):
        for words, app in (("Word", "org.libreoffice.LibreOffice.writer"), ("Microsoft Excel", "org.libreoffice.LibreOffice.calc"),
                           ("bảng tính", "org.libreoffice.LibreOffice.calc"), ("the browser", "org.mozilla.firefox"),
                           ("trình duyệt", "org.mozilla.firefox"), ("Email", "org.mozilla.thunderbird"), ("e-mail app", "org.mozilla.thunderbird"),
                           ("GIMP", "org.gimp.GIMP"), ("image editor", "org.gimp.GIMP"), ("file explorer", "org.kde.dolphin"),
                           ("Windows Explorer", "org.kde.dolphin")):
            self.assertEqual(self.finds(words), app, words)

    def test_its_own_name_comes_first(self):
        self.assertEqual(self.finds("Notepad"), "wine-notepad")
        self.assertEqual(self.finds("firefox"), "org.mozilla.firefox")
        self.assertEqual(self.finds("wine wordpad"), "wine-wordpad")

    def test_a_program_that_is_not_here_is_not_swapped_for_another(self):
        for words in ("Chrome", "Photoshop", "Edge", "PowerPoint", "music"):
            with self.assertRaises(actions.ActionError, msg=words):
                actions._find_app(words)

    def test_no_word_means_two_apps(self):
        said = [name for names in (*everyday.BY_KIND.values(), *everyday.BY_APP.values()) for name in names]
        self.assertEqual(sorted({name for name in said if said.count(name) > 1}), [])
        # Words are looked up the way plain() leaves them.
        self.assertEqual([name for name in said if everyday.plain(name) != name], [])


class Counts(unittest.TestCase):
    def test_which_commands_only_list(self):
        for command, folder, hidden in (
                ("ls", "/h", False), ("ls ~/Downloads", "/h/Downloads", False), ("ls -la ~/Downloads | head -50", "/h/Downloads", True),
                ("cd ~/Pictures && ls -1", "/h/Pictures", False), ("ls -A '/a b/c' 2>/dev/null", "/a b/c", True), ("ls Music/", "/h/Music", False)):
            self.assertEqual(counting.folder_of(command, "/h"), (folder, hidden), command)
        for command in ("ls a b", "ls -R ~", "ls -d ~", "ls *.jpg", "ls; rm x", "ls $(id)", "ls | wc -l", "lsblk", "ls ~ > a", "ls | grep a", "echo ls"):
            self.assertIsNone(counting.folder_of(command, "/h"), command)

    def test_the_first_of_two_guesses_that_is_there(self):
        # Seen on 2026-12-25: asked in Vietnamese, the model tried both names, got no count and said 16 for 15.
        with tempfile.TemporaryDirectory() as home:
            home = os.path.realpath(home)
            os.mkdir(home + "/Downloads")
            there = home + "/Downloads"
            for command, hidden in (('ls -la ~/Downloads/ 2>/dev/null || ls -la ~/"Tải về" 2>/dev/null', True),
                                    ("ls -la ~/Tải\\ về 2>/dev/null || ls -la ~/Downloads 2>/dev/null || xdg-user-dir DOWNLOAD", True),
                                    ("ls ~/Downloads || echo none", False), ('ls "$HOME/Downloads"', False), ("ls $HOME/Downloads", False),
                                    ("ls ${HOME}/Downloads", False)):
                self.assertEqual(counting.listed(command, home), (there, hidden), command)
            for command in ("ls ~/none || ls ~/none2", "ls ~/none | head || ls ~/Downloads", "ls ~/Downloads || rm x; ls /", "ls ~/Downloads || ls / && ls /",
                            "echo a || ls ~/Downloads", "ls '$HOME/Downloads' || cat a > b", "ls ~/Downloads || ls $(id)", "ls $HOMES"):
                self.assertIsNone(counting.listed(command, home), command)

    def test_a_folder_by_its_vietnamese_name(self):
        with tempfile.TemporaryDirectory() as home:
            os.mkdir(home + "/Downloads")
            for command in ("cd ~/Tải\\ về && ls", 'ls ~/"Tải về"', "ls '/x' ~/'Tải về/a.jpg'", "ls ~/tải\\ xuống/"):
                self.assertIn("The person means ~/Downloads", counting.real_names(command, home), command)
            for command in ("ls ~/Downloads", "ls ~/Tài\\ liệu", "echo Tải về", "mkdir ~/Downloads/'Tài liệu'", "ls ~/'"):
                self.assertEqual(counting.real_names(command, home), "", command)
            os.mkdir(home + "/Tải về")
            self.assertEqual(counting.real_names('ls ~/"Tải về"', home), "")

    def test_the_number(self):
        with tempfile.TemporaryDirectory() as folder:
            base = pathlib.Path(folder)
            for name in ("a.jpg", "b.JPG", "c.pdf", ".hidden"):
                (base / name).touch()
            (base / "sub").mkdir()
            self.assertEqual(counting.count(folder, False), "\nCounted by the system: 3 files (2 .jpg, 1 .pdf) and 1 folder.")
            self.assertIn("4 files", counting.count(folder, True))
            self.assertEqual(counting.count(folder + "/none", False), "")


class Parts(unittest.TestCase):
    WATCH = support.REPO / "system_files/usr/lib/nozaos-ai/watch.bash"

    def run_it(self, command):
        """(which parts failed, whether it did the same as without the watcher)."""
        with tempfile.NamedTemporaryFile() as log:
            surroundings = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
            watched = subprocess.run(["bash", "-c", command], capture_output=True, check=False,
                                     env={**surroundings, "BASH_ENV": str(self.WATCH), "NOZAOS_AI_PARTS": log.name})
            plain = subprocess.run(["bash", "-c", command], capture_output=True, check=False, env=surroundings)
            records = [record.decode() for record in log.read().split(b"\0")]
        self.assertEqual((watched.returncode, watched.stdout, watched.stderr), (plain.returncode, plain.stdout, plain.stderr), command)
        return [part for part, _code in parts.failed(records, command, watched.returncode)]

    def test_a_log_that_cannot_be_written_is_not_the_persons_problem(self):
        done = subprocess.run(["bash", "-c", "ls /none; echo a"], capture_output=True, text=True, check=False,
                              env={"PATH": "/usr/bin:/bin", "BASH_ENV": str(self.WATCH), "NOZAOS_AI_PARTS": "/none/log"})
        self.assertEqual((done.stdout, done.stderr.count("\n")), ("a\n", 1))

    def test_what_failed(self):
        for command, failed in (
                ("ls /none | tail -5", ["ls /none"]), ("ls /none; echo a", ["ls /none"]), ("cd / && ls /none | cat && echo a", ["ls /none"]),
                ("for i in 1 2 3; do ls /none$i | cat; done", ["ls /none$i"]), ("set -o pipefail; ls /none | cat; echo a", ["ls /none"]),
                ("f() { ls /none; }; f; echo a", ["ls /none"]), ("cat /none > /dev/full; echo a", ["cat /none > /dev/full"]),
                ("ls /none | cat; echo a | cat | cat; echo b", ["ls /none"]), ("trap 'echo bye' EXIT; ls /none; echo a", ["ls /none"])):
            self.assertEqual(self.run_it(command), failed, command)

    def test_what_did_not(self):
        for command in ("ls /none", "echo a; ls /none", "ls /none || echo a", "if ls /none; then :; fi", "! ls /none; echo a", "echo a | grep b; echo c",
                        "yes | head -n 1", "ls /none 2>/dev/null | wc -l", "false && echo a; echo b", "[[ -e /none ]]; ((0)); echo a",
                        "mkdir -p /tmp/noza-parts && cd $_ && pwd", "for ((i = 0; i < 3000; i++)); do :; done; echo $i", "set -e; ls /none; echo a"):
            self.assertEqual(self.run_it(command), [], command)


class StandIns(unittest.TestCase):
    """The commands that take the place of others inside a command."""

    def run_it(self, name, *arguments, installed=True):
        with tempfile.TemporaryDirectory() as folder:
            base = pathlib.Path(folder)
            real = base / "real"
            real.write_text(f'#!/bin/bash\n[[ "$1" == info ]] && exit {0 if installed else 1}\nprintf "%s\\n" "$@"\n')
            real.chmod(0o755)
            for path in COMMANDS.iterdir():
                (base / path.name).write_text(path.read_text().replace("/usr/bin/flatpak", str(real)))
                (base / path.name).chmod(0o755)
            return subprocess.run([str(base / name), *arguments], capture_output=True, text=True, check=False)

    def test_an_app_gets_the_commands_own_bus(self):
        words = self.run_it("flatpak", "run", "org.example.App", "a b").stdout.splitlines()
        self.assertEqual(words, ["run", "--socket=session-bus", "--no-a11y-bus", "--unset-env=LIBO_FLATPAK", "org.example.App", "a b"])
        self.assertEqual(self.run_it("flatpak", "list", "--app").stdout.split(), ["list", "--app"])

    def test_installing_is_pointed_to_its_action(self):
        for step in ("install", "uninstall", "update"):
            done = self.run_it("flatpak", step, "-y", "org.example.App")
            self.assertEqual(done.returncode, 3)
            self.assertIn("install_app", done.stderr)

    def test_a_page_becomes_a_word_file(self):
        for command, writer in ((("--headless", "--convert-to", "docx", "a.html"), True), (("--headless", "--convert-to", "docx:X", "a b.HTM"), True),
                                (("--headless", "--convert-to", "pdf", "a.html"), False), (("--headless", "--convert-to", "pdf", "a.docx"), False)):
            words = self.run_it("libreoffice", *command).stdout.splitlines()
            self.assertEqual("--writer" in words, writer, command)
            self.assertEqual(words[-len(command):], list(command))
        done = self.run_it("soffice", "--version", installed=False)
        self.assertEqual(done.returncode, 127)
        self.assertRegex(done.stderr, re.escape("org.libreoffice.LibreOffice"))


if __name__ == "__main__":
    unittest.main()
