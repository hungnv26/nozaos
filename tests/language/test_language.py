"""The program that changes an account's language, on a made-up account."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "system_files/usr/lib/nozaos-language"))
import nozaos_language as program  # noqa: E402


class LanguageTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        home = pathlib.Path(self.folder.name)
        self.config = home / "config"
        self.locale = home / "locale.conf"
        self.pc("en_US.UTF-8")
        self.settings, self.commands = {}, []
        here = home / "there"
        here.write_text("")
        for change in (
            mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.config), "NOZAOS_LOCALE_CONF": str(self.locale),
                                         "LANG": "en_US.UTF-8", "LANGUAGE": "en@nozaos:en_US"}, clear=True),
            mock.patch.object(program, "read", lambda *place: self.settings.get(place, "")),
            mock.patch.object(program, "write", self.write),
            mock.patch.object(program, "run", self.run_command),
            mock.patch.object(program, "FCITX", str(here)),
            mock.patch.object(program, "UNIKEY", str(here)),
        ):
            change.start()
            self.addCleanup(change.stop)
        self.fcitx = str(here)

    def pc(self, locale):
        self.locale.write_text(f'# a remark\nLANG="{locale}"\n')

    def write(self, file, group, key, value, notify=False):
        self.settings[(file, group, key)] = value

    def run_command(self, command, timeout=20):
        self.commands.append(command)
        return mock.Mock(returncode=0, stdout="", stderr="")

    def languages(self):
        return self.settings[("plasma-localerc", "Translations", "LANGUAGE")]

    def formats(self):
        return {self.settings.get(("plasma-localerc", "Formats", name), "") for name in program.FORMATS}

    def input_method(self):
        return self.settings.get(("kwinrc", "Wayland", "InputMethod"), "")

    def test_english_keeps_the_nozaos_names_and_nothing_follows_it(self):
        program.set_language("en")
        self.assertEqual(self.languages(), "en@nozaos:en_US")

    def test_the_language_changes_and_the_formats_stay(self):
        program.set_formats("vi_VN.UTF-8")
        program.set_language("en")
        self.assertEqual(self.formats(), {"vi_VN.UTF-8"})

    def test_an_account_without_formats_keeps_the_ones_of_the_pc(self):
        self.pc("en_AU.UTF-8")
        program.set_language("vi")
        self.assertEqual(self.formats(), {"en_AU.UTF-8"})

    def test_the_formats_change_too_when_asked(self):
        self.assertEqual(program.main(["set", "vi", "--formats"]), 0)
        self.assertEqual(self.formats(), {"vi_VN.UTF-8"})
        self.pc("en_GB.UTF-8")
        self.assertEqual(program.main(["set-formats", "en"]), 0)
        self.assertEqual(self.formats(), {"en_GB.UTF-8"})

    def test_the_login_record_has_the_language_first(self):
        program.set_language("vi")
        call = next(command for command in self.commands if "SetLanguages" in command)
        self.assertEqual(call[call.index("SetLanguages") + 1:], ["as", "2", "vi_VN.UTF-8", "en_US.UTF-8"])

    def test_typing_follows_the_language(self):
        program.set_language("vi")
        self.assertEqual(self.input_method(), self.fcitx)
        self.assertIn("unikey", (self.config / "fcitx5/profile").read_text())

    def test_typing_goes_off_with_english(self):
        with mock.patch.object(program, "FCITX", "/x/org.fcitx.Fcitx5.desktop"):
            self.settings[("kwinrc", "Wayland", "InputMethod")] = "/x/org.fcitx.Fcitx5.desktop"
            (self.config / "fcitx5").mkdir(parents=True)
            (self.config / "fcitx5/profile").write_text(program.PROFILE)
            program.set_language("en")
            self.assertEqual(self.input_method(), program.SCREEN_KEYBOARD)

    def test_someone_who_types_japanese_keeps_it(self):
        self.settings[("kwinrc", "Wayland", "InputMethod")] = "/x/org.fcitx.Fcitx5.desktop"
        (self.config / "fcitx5").mkdir(parents=True)
        (self.config / "fcitx5/profile").write_text(program.PROFILE + "[Groups/0/Items/2]\nName=mozc\n")
        program.set_language("en")
        self.assertIn("fcitx", self.input_method())

    def test_a_language_without_texts_is_refused_and_nothing_changes(self):
        self.assertEqual(program.main(["set", "xx"]), 1)
        self.assertEqual(self.settings, {})

    def test_get_says_when_a_sign_out_is_needed(self):
        program.set_formats("en_US.UTF-8")
        program.set_language("en")
        self.assertFalse(program.state()["sign_out_needed"])
        program.set_language("vi")
        state = json.loads(json.dumps(program.state()))
        self.assertTrue(state["sign_out_needed"])
        self.assertEqual((state["language"], state["formats"], state["formats_follow"]), ("vi", "en_US", False))


class ServicesFollowTheLanguageTest(unittest.TestCase):
    """A service that words texts reads the language when it starts, so none
    may live on into the next sign-in (change plan 17j)."""

    def test_every_service_ends_with_the_session(self):
        for unit in sorted((ROOT / "system_files/usr/lib/systemd/user").glob("nozaos-*.service")):
            text = unit.read_text(encoding="utf-8")
            if "ExecStart=/usr/bin/nozaos-" not in text:
                continue  # rclone, which shows nothing
            with self.subTest(unit.name):
                self.assertIn("\nPartOf=graphical-session.target\n", text)

    def sign_in(self, language):
        with tempfile.TemporaryDirectory() as folder:
            log = pathlib.Path(folder) / "log"
            for name, body in (("systemctl", f'echo "$@" >> {log}'), ("kreadconfig6", "true"),
                               ("timeout", 'shift; exec "$@"')):
                tool = pathlib.Path(folder) / name
                tool.write_text(f"#!/bin/sh\n{body}\n")
                tool.chmod(0o755)
            script = ROOT / "system_files/etc/xdg/plasma-workspace/env/nozaos-language.sh"
            subprocess.run(["sh", "-c", f". {script}"], check=True,
                           env={"PATH": f"{folder}:/usr/bin:/bin", "LANG": language})
            return log.read_text().splitlines()

    def test_signing_in_ends_what_was_left_running(self):
        for language in ("en_US.UTF-8", "vi_VN.UTF-8"):
            self.assertIn("--user stop nozaos-ai.service nozaos-ai-notice.service", self.sign_in(language))

    def test_the_last_session_leaves_no_language_behind(self):
        self.assertIn("--user unset-environment LANGUAGE", self.sign_in("vi_VN.UTF-8"))
        self.assertNotIn("--user unset-environment LANGUAGE", self.sign_in("en_US.UTF-8"))


if __name__ == "__main__":
    unittest.main()
