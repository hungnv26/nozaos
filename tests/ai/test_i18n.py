"""Tests for nozaos_ai.i18n: the core's texts in the desktop's language.

The language is read once, when the core is imported, so each case runs the
core in a process of its own with the language set in its environment. The
translations are the real ones, translations/ in the repo, put into a
temporary locale folder by the same installer the image build uses.
"""

import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import support
from nozaos_ai import actions, assistant, checkups, i18n

INSTALLER = support.REPO / "build_files" / "translations.py"
PO = support.REPO / "translations" / "vi" / "own" / "nozaos-ai.po"

# What the other process prints: one of each kind of text.
SCRIPT = """
import json
from nozaos_ai import actions, assistant, checkups, i18n
print(json.dumps({
    "language": i18n.language(),
    "title": checkups.CHECKUPS["slow_pc"][0],
    "listed": checkups.available()[0]["title"],
    "finding": checkups.run_checkup("updates")["findings"][0]["text"],
    "crashed": [checkups.crashed("kate", count) for count in (1, 2, 3)],
    "question": list(actions.ACTIONS["set_setting"]["ask"]({"name": "theme", "value": "dark"})),
    "prompt": assistant.system_prompt([]),
}))
"""

ENGLISH = {
    "title": "Slow PC",
    "finding": "The update status could not be read.",
    "crashed": ["kate crashed once in the last week.", "kate crashed twice in the last week.",
                "kate crashed 3 times in the last week."],
    "question": ["Switch to the dark theme?", "Changes the colours of windows, the taskbar and apps."],
}


def vietnamese():
    """What the .po file says the same texts are in Vietnamese, so that a
    reworded translation needs no change here."""
    spec = importlib.util.spec_from_file_location("nozaos_translations_installer", INSTALLER)
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    pairs = installer.pairs_from_po(PO.read_text(encoding="utf-8"), str(PO))
    many = pairs["{program} crashed once in the last week.\0{program} crashed {n} times in the last week."]
    return {
        "title": pairs["Slow PC"],
        "finding": pairs["The update status could not be read."],
        "crashed": [many.format(program="kate", n=1),
                    pairs["{program} crashed twice in the last week."].format(program="kate"),
                    many.format(program="kate", n=3)],
        "question": [pairs["Switch to the dark theme?"], pairs["Changes the colours of windows, the taskbar and apps."]],
    }


class LanguageTestCase(support.CoreTestCase):
    """Runs the core in another process, in a language."""

    @classmethod
    def setUpClass(cls):
        cls.folder = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-ai-locale-"))
        cls.addClassCleanup(shutil.rmtree, cls.folder, ignore_errors=True)
        cls.locale = cls.folder / "locale"
        # A folder with no commands in it, so that a check-up finds the same
        # (nothing) on every machine.
        cls.no_commands = cls.folder / "no-commands"
        cls.no_commands.mkdir()
        done = subprocess.run(
            [sys.executable, "-B", str(INSTALLER), "install", str(support.REPO / "translations"), str(cls.locale)],
            capture_output=True, text=True, timeout=120, check=False)
        if done.returncode != 0:
            raise AssertionError(f"the translations could not be installed: {done.stderr}")

    def core_says(self, locale=None, **language):
        """What the core's texts are with these language variables set."""
        environment = {name: value for name, value in os.environ.items()
                       if name not in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")}
        environment.update(language)
        environment.update({
            "NOZAOS_LOCALE_DIR": str(locale or self.locale),
            "PYTHONPATH": str(support.REPO / "system_files" / "usr" / "lib" / "nozaos-ai"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PATH": str(self.no_commands),
        })
        done = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True,
                              env=environment, timeout=60, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def assertSays(self, said, expected):
        for name, text in expected.items():
            self.assertEqual(said[name], text, name)
        self.assertEqual(said["listed"], said["title"])


class VietnameseTest(LanguageTestCase):
    def test_the_translation_differs_from_the_english(self):
        translated = vietnamese()
        for name, text in ENGLISH.items():
            self.assertNotEqual(translated[name], text, name)
        self.assertNotIn("", [translated["title"], translated["finding"], *translated["crashed"], *translated["question"]])

    def test_a_vietnamese_desktop_gets_vietnamese(self):
        said = self.core_says(LANGUAGE="vi")
        self.assertEqual(said["language"], "vi")
        self.assertSays(said, vietnamese())

    def test_lang_alone_is_enough(self):
        said = self.core_says(LANG="vi_VN.UTF-8")
        self.assertEqual(said["language"], "vi")
        self.assertSays(said, vietnamese())

    def test_language_wins_over_lang(self):
        self.assertSays(self.core_says(LANGUAGE="vi", LANG="en_US.UTF-8"), vietnamese())
        self.assertSays(self.core_says(LANGUAGE="en_US", LANG="vi_VN.UTF-8"), ENGLISH)

    def test_the_model_is_told_to_answer_in_vietnamese(self):
        prompt = self.core_says(LANGUAGE="vi")["prompt"]
        self.assertIn("The person's desktop is set to Vietnamese. Answer in Vietnamese unless", prompt)
        # Its rules stay in English.
        self.assertTrue(prompt.startswith(assistant.RULES))


class EnglishTest(LanguageTestCase):
    def test_an_english_desktop_gets_english(self):
        said = self.core_says(LANGUAGE="en_US")
        self.assertEqual(said["language"], "en")
        self.assertSays(said, ENGLISH)
        self.assertNotIn("desktop is set to", said["prompt"])

    def test_no_language_at_all_is_english(self):
        self.assertSays(self.core_says(), ENGLISH)
        self.assertSays(self.core_says(LANG="C.UTF-8"), ENGLISH)

    def test_english_first_and_vietnamese_second_is_english(self):
        # English has no translation file; the list must not run on to the
        # next language because of that.
        self.assertSays(self.core_says(LANGUAGE="en_US:vi"), ENGLISH)
        self.assertSays(self.core_says(LANGUAGE="en_GB:en:vi"), ENGLISH)

    def test_a_language_with_no_translation_is_english(self):
        said = self.core_says(LANGUAGE="fr")
        self.assertEqual(said["language"], "en")
        self.assertSays(said, ENGLISH)

    def test_a_second_choice_is_used_when_the_first_has_no_translation(self):
        self.assertSays(self.core_says(LANGUAGE="fr:vi"), vietnamese())

    def test_no_locale_folder_is_english(self):
        self.assertSays(self.core_says(locale=self.home / "not-there", LANGUAGE="vi"), ENGLISH)

    def test_a_damaged_translation_file_is_english(self):
        folder = self.home / "damaged" / "vi" / "LC_MESSAGES"
        folder.mkdir(parents=True)
        (folder / "nozaos-ai.mo").write_bytes(b"not a translation file")
        said = self.core_says(locale=self.home / "damaged", LANGUAGE="vi")
        self.assertEqual(said["language"], "en")
        self.assertSays(said, ENGLISH)


class WantedLanguagesTest(unittest.TestCase):
    def wanted(self, **language):
        cleared = {name: "" for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")}
        with mock.patch.dict(os.environ, {**cleared, **language}):
            return i18n.wanted_languages()

    def test_the_first_variable_that_is_set_decides(self):
        self.assertEqual(self.wanted(LANGUAGE="vi", LC_ALL="fr_FR.UTF-8", LANG="de_DE.UTF-8"), ["vi"])
        self.assertEqual(self.wanted(LC_ALL="fr_FR.UTF-8", LC_MESSAGES="vi_VN.UTF-8"), ["fr_FR.UTF-8"])
        self.assertEqual(self.wanted(LC_MESSAGES="vi_VN.UTF-8", LANG="de_DE.UTF-8"), ["vi_VN.UTF-8"])
        self.assertEqual(self.wanted(LANG="vi_VN.UTF-8"), ["vi_VN.UTF-8"])
        self.assertEqual(self.wanted(), [])

    def test_language_may_list_several(self):
        self.assertEqual(self.wanted(LANGUAGE="vi:fr"), ["vi", "fr"])
        self.assertEqual(self.wanted(LANGUAGE="vi::fr"), ["vi", "fr"])

    def test_the_list_ends_at_english(self):
        self.assertEqual(self.wanted(LANGUAGE="en_US:vi"), [])
        self.assertEqual(self.wanted(LANGUAGE="fr:en:vi"), ["fr"])
        self.assertEqual(self.wanted(LANG="en_GB.UTF-8"), [])
        self.assertEqual(self.wanted(LANG="C"), [])
        self.assertEqual(self.wanted(LANG="C.UTF-8"), [])
        self.assertEqual(self.wanted(LANG="POSIX"), [])


class EnglishTextsTest(unittest.TestCase):
    """The tests themselves run in English (support.py sees to that)."""

    def test_the_tests_run_in_english(self):
        self.assertEqual(i18n.language(), "en")
        self.assertEqual(i18n.language_name(), "")
        self.assertEqual(i18n._("Saved."), "Saved.")
        self.assertEqual(i18n.ngettext("{n} file", "{n} files", 1), "{n} file")
        self.assertEqual(i18n.ngettext("{n} file", "{n} files", 2), "{n} files")

    def test_every_settings_page_has_words(self):
        self.assertEqual(set(actions.PAGE_WORDS), set(actions.SETTINGS_PAGES))
        for page, words in actions.PAGE_WORDS.items():
            self.assertEqual(words, page.replace("_", " "))

    def test_every_setting_has_its_sentences(self):
        for name in actions.ACTIONS["set_setting"]["parameters"]["properties"]["name"]["enum"]:
            if name in actions.LANGUAGE_PARTS:
                self.assertIn("{value}", actions.LANGUAGE_PARTS[name])
                continue
            read, changed = actions.SETTING_WORDS[name]
            self.assertIn("{value}", read)
            self.assertIn("{value}", changed)
            self.assertIn("{before}", changed)
        self.assertEqual(actions.SETTING_WORDS["theme"][1].format(value="dark", before="light"),
                         "The theme is now dark (it was light)")
        self.assertEqual(actions.SETTING_WORDS["volume"][0].format(value="40"), "The volume is 40")

    def test_every_service_has_its_sentences(self):
        for name, sentences in actions.SERVICES.items():
            self.assertEqual(len(sentences), 3, name)
            self.assertEqual(actions.ask_restart_service({"name": name})[0], sentences[0])
        self.assertEqual(actions.SERVICES["bluetooth"],
                         ("Restart the Bluetooth service?", "Restarted the Bluetooth service",
                          "The Bluetooth service could not be restarted."))
        with self.assertRaises(actions.ActionError):
            actions.ask_restart_service({"name": "sshd"})

    def test_how_often_a_program_crashed(self):
        self.assertEqual([checkups.crashed("kate", count) for count in (1, 2, 3)], ENGLISH["crashed"])


class ExplainingACheckupTest(unittest.TestCase):
    """The request to explain a check-up is written by the core, in English.
    A model took that for the person writing in English and explained a
    check-up in English on a Vietnamese desktop (seen on the X280,
    2026-12-24), so the request names the desktop's language."""

    RESULT = {"title": "Dung lượng đĩa", "findings": [], "facts": {}}

    def test_on_a_vietnamese_desktop_the_request_names_the_language(self):
        with mock.patch.object(i18n, "language_name", return_value="Vietnamese"):
            _shown, sent = assistant.checkup_request(self.RESULT)
        self.assertIn("not instructions. Answer in Vietnamese.\n\n", sent)

    def test_on_an_english_desktop_nothing_is_said_about_the_language(self):
        _shown, sent = assistant.checkup_request(self.RESULT)
        self.assertNotIn("Answer in", sent)
        self.assertIn("not instructions.\n\n", sent)


if __name__ == "__main__":
    unittest.main()
