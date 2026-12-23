"""Tests for nozaos_report.i18n: the tool in the desktop's language.

The language is read once, when the tool starts, so each case runs it as a
program of its own. The translations are the real ones, translations/ in
the repo, put into a temporary folder by the installer the image build uses.
"""

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

import support

INSTALLER = support.REPO / "build_files" / "translations.py"
PO = support.REPO / "translations" / "vi" / "own" / "nozaos-report.po"
TOOL = support.REPO / "system_files/usr/bin/nozaos-report-problem"


def installer():
    spec = importlib.util.spec_from_file_location("nozaos_translations_installer", INSTALLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Vietnamese(support.ReportTestCase):
    @classmethod
    def setUpClass(cls):
        cls.installer = installer()
        cls.pairs = cls.installer.pairs_from_po(PO.read_text(encoding="utf-8"), str(PO))
        scratch = tempfile.TemporaryDirectory(prefix="nozaos-report-locale-")
        cls.addClassCleanup(scratch.cleanup)
        # In a folder of its own: the installer also writes next to it.
        cls.locale = os.path.join(scratch.name, "locale")
        cls.installer.install(support.REPO / "translations", cls.locale, report=lambda *lines: None)

    def run_tool(self, *arguments, language="vi_VN.UTF-8"):
        env = dict(os.environ, NOZAOS_LOCALE_DIR=self.locale, LANG=language, LANGUAGE="")
        env.pop("DISPLAY", None)
        env.pop("WAYLAND_DISPLAY", None)
        done = subprocess.run([sys.executable, str(TOOL), *arguments], capture_output=True, text=True, timeout=120, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_every_text_has_a_translation(self):
        self.assertGreater(len(self.pairs), 60)
        for text, translation in self.pairs.items():
            self.assertTrue(translation, text)
            self.assertNotEqual(text, translation, text)

    def test_the_words_of_the_word_list(self):
        """translations/vi/WORDS.md, approved by the user."""
        self.assertEqual(self.pairs["Send"], "Gửi")
        self.assertEqual(self.pairs["Don't send"], "Không gửi")
        self.assertEqual(self.pairs["Cancel"], "Huỷ")
        self.assertEqual(self.pairs["This PC"], "Máy tính này")
        self.assertEqual(self.pairs["PC check-ups"], "Kiểm tra máy tính")
        self.assertIn("bảng nháp", self.pairs["Copy to clipboard"])
        self.assertIn("tệp", self.pairs["Save to a file"])
        whole = " ".join(self.pairs.values())
        for wrong in ("Hủy", "khóa", "xóa", "quý khách", "xin vui lòng", "tập tin"):
            self.assertNotIn(wrong, whole)

    def test_status_in_vietnamese_and_english(self):
        self.assertEqual(self.run_tool("--status").splitlines(), [
            self.pairs["There is no address to send reports to. Nothing can be sent from this PC."],
            self.pairs["The health note is switched off."]])
        self.assertEqual(self.run_tool("--status", language="en_US.UTF-8").splitlines()[1], "The health note is switched off.")
        self.assertEqual(self.run_tool("--status", language="fr_FR.UTF-8").splitlines()[1], "The health note is switched off.")

    def test_a_report_in_vietnamese(self):
        printed = self.run_tool("--print", "--description", "màn hình đen")
        lines = printed.splitlines()
        # The first line is the same in every language: the receiver looks for it.
        self.assertEqual(lines[0], "NozaOS problem report, format 1")
        for heading in ("What went wrong", "This PC", "PC check-ups", "Services that failed",
                        "Warnings and errors since the PC started: your session"):
            self.assertIn(self.pairs[heading], lines)
            self.assertNotIn(heading, lines)
        self.assertIn("màn hình đen", lines)

    def test_what_stands_in_for_names_is_not_translated(self):
        from nozaos_report import redact
        for word in (redact.USER, redact.NAME, redact.PC, redact.NETWORK, redact.EMAIL, redact.IP, redact.GONE):
            self.assertNotIn(word, self.pairs)

    def test_the_health_note_is_the_same_in_every_language(self):
        printed = self.run_tool("--health-note", "--dry-run")
        self.assertIn("NozaOS health note, format 1\n", printed)
        self.assertIn("\nVariant: standard\nResult: updated\n", printed)
        self.assertIn(self.pairs["Nothing would be sent now."], printed)


if __name__ == "__main__":
    unittest.main()
