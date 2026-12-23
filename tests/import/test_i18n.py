"""The texts in the desktop's language.

The language is read once, when the program starts, so each case runs the
command in a process of its own with the language set in its environment.
The translation is the real one, translations/vi/own/nozaos-import.po, made
into a .mo file with the functions the image build uses.
"""

import ast
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import support
from nozaos_import import i18n

INSTALLER = support.REPO / "build_files" / "translations.py"
PO = support.REPO / "translations" / "vi" / "own" / "nozaos-import.po"
CODE = support.REPO / "system_files" / "usr" / "lib" / "nozaos-import" / "nozaos_import"


def installer():
    spec = importlib.util.spec_from_file_location("nozaos_translations_installer", INSTALLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def vietnamese():
    """{English text: Vietnamese text} as the .po file has it. A text with a
    form for many is under "one\\0many"."""
    return installer().pairs_from_po(PO.read_text(encoding="utf-8"), str(PO))


class EnglishTest(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual([i18n.size_text(count) for count in (0, 1, 1023, 1024, 1536, 10 * 1024, 5 * 1024**2 + 1,
                                                              int(2.34 * 1024**3), 238 * 1024**3, 3 * 1024**4)],
                         ["0 bytes", "1 byte", "1023 bytes", "1.0 KB", "1.5 KB", "10 KB", "5.0 MB", "2.3 GB", "238 GB",
                          "3.0 TB"])

    def test_counts(self):
        self.assertEqual([i18n.files_text(count) for count in (0, 1, 2)], ["0 files", "1 file", "2 files"])

    def test_the_tests_run_in_english(self):
        self.assertEqual(i18n.language(), "en")


class TranslationFileTest(unittest.TestCase):
    def test_every_text_of_the_program_is_in_the_file_and_no_other(self):
        used = set()
        for path in sorted(CODE.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), str(path))):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("_", "ngettext"):
                    wanted = 1 if node.func.id == "_" else 2
                    texts = [a.value for a in node.args[:wanted] if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                    self.assertEqual(len(texts), wanted, f"{path.name}:{node.lineno}: the text is not a plain string")
                    used.add("\0".join(texts))
        translated = vietnamese()
        self.assertEqual(sorted(used - set(translated)), [], "texts with no Vietnamese")
        self.assertEqual(sorted(set(translated) - used - {""}), [], "translations of texts that are gone")
        self.assertNotIn("", [translated[text] for text in used])

    def test_the_words_of_the_word_list(self):
        translated = vietnamese()
        self.assertEqual(translated["Bring files from Windows"], "Chuyển tệp từ Windows")
        self.assertEqual(translated["Open folder"], "Mở thư mục")
        self.assertEqual(translated["Windows drive"], "Ổ đĩa Windows")
        everything = " ".join(translated.values())
        for wrong in ("tập tin", "Hủy", "khóa", "xóa", "tùy"):
            self.assertNotIn(wrong, everything)

    def test_the_menu_entry_has_both_languages(self):
        entry = (support.REPO / "system_files/usr/share/applications/nozaos-import-windows.desktop").read_text(encoding="utf-8")
        lines = dict(line.split("=", 1) for line in entry.splitlines() if "=" in line)
        self.assertEqual(lines["Name"], "Bring files from Windows")
        self.assertEqual(lines["Name[vi]"], vietnamese()["Bring files from Windows"])
        self.assertEqual(lines["Exec"], support.COMMAND.name)
        for key in ("Comment", "Comment[vi]", "Keywords", "Keywords[vi]", "Icon"):
            self.assertTrue(lines.get(key), key)


class VietnameseTest(support.ImportTestCase):
    @classmethod
    def setUpClass(cls):
        folder = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-import-locale-"))
        cls.addClassCleanup(shutil.rmtree, folder, ignore_errors=True)
        cls.locale = folder / "locale"
        target = cls.locale / "vi" / "LC_MESSAGES" / "nozaos-import.mo"
        target.parent.mkdir(parents=True)
        tools = installer()
        pairs = dict(vietnamese())
        pairs.setdefault("", tools.header("vi"))
        target.write_bytes(tools.write_mo(pairs))

    def command(self, *arguments, **language):
        environment = {name: value for name, value in os.environ.items()
                       if name not in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG", "PYTHONPATH")}
        environment.update(language)
        environment.update({"NOZAOS_LOCALE_DIR": str(self.locale), "PYTHONDONTWRITEBYTECODE": "1"})
        done = subprocess.run([sys.executable, str(support.COMMAND), *arguments], capture_output=True, text=True,
                              env=environment, timeout=120)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def test_a_vietnamese_desktop_gets_vietnamese_texts_and_folder_names(self):
        self.windows({"Users/An/Documents/a.txt": b"a" * 2400, "Users/An/Pictures/p.jpg": b"p"})
        said = self.command("--copy", "--drive", str(self.drive), "--person", "An", LANGUAGE="vi")
        self.assertIn("Chuyển tệp từ Windows\n", said)
        self.assertIn("Đã sao chép: 2 tệp (2,3 KB)\n", said)
        self.assertIn("Không có gì trên ổ đĩa Windows bị thay đổi.\n", said)
        self.assertEqual((self.home / "Documents" / "Từ Windows" / "a.txt").stat().st_size, 2400)
        self.assertTrue((self.home / "Pictures" / "Từ Windows" / "p.jpg").is_file())
        self.assertEqual(len(list((self.home / "Documents" / "Từ Windows").glob("Tóm tắt*.txt"))), 1)

    def test_lang_alone_is_enough(self):
        self.windows({"Users/An/Documents/a.txt": b"a"})
        said = self.command("--copy", "--drive", str(self.drive), "--dry-run", LANG="vi_VN.UTF-8")
        self.assertIn("Đây là lượt chạy thử.", said)

    def test_an_english_desktop_gets_english(self):
        self.windows({"Users/An/Documents/a.txt": b"a"})
        for language in ({"LANGUAGE": "en_US"}, {"LANG": "C.UTF-8"}, {"LANGUAGE": "en_US:vi"}, {}):
            said = self.command("--copy", "--drive", str(self.drive), "--dry-run", **language)
            self.assertIn("This was a trial run.", said, language)

    def test_the_list_is_json_in_any_language(self):
        self.windows({"Users/An/Documents/a.txt": b"a"})
        listed = json.loads(self.command("--list", "--drive", str(self.drive), LANGUAGE="vi"))
        self.assertEqual(listed["drives"][0]["people"][0]["has"]["documents"]["files"], 1)

    @unittest.skipUnless(shutil.which("xdg-user-dir"), "needs xdg-user-dir")
    def test_folders_the_desktop_named_in_vietnamese(self):
        # What a desktop set up in Vietnamese writes for its folders.
        support.write(self.home / ".config" / "user-dirs.dirs",
                      'XDG_DOCUMENTS_DIR="$HOME/Tài liệu"\nXDG_PICTURES_DIR="$HOME/Ảnh"\n')
        self.windows({"Users/An/Documents/a.txt": b"a", "Users/An/Pictures/p.jpg": b"p"})
        self.command("--copy", "--drive", str(self.drive), "--person", "An", "--what", "documents,pictures", LANGUAGE="vi")
        self.assertTrue((self.home / "Tài liệu" / "Từ Windows" / "a.txt").is_file())
        self.assertTrue((self.home / "Ảnh" / "Từ Windows" / "p.jpg").is_file())
        self.assertFalse((self.home / "Documents").exists())


if __name__ == "__main__":
    unittest.main()
