"""The texts in the desktop's language.

The language is read once, when the program starts, so each case runs the
command in a process of its own with the language set in its environment.
The translation is the real one, translations/vi/own/nozaos-cloud.po, made
into a .mo file with the functions the image build uses.
"""

import ast
import importlib.util
import json
import pathlib
import shutil
import tempfile

import support
from nozaos_cloud import i18n, providers

INSTALLER = support.REPO / "build_files" / "translations.py"
PO = support.REPO / "translations" / "vi" / "own" / "nozaos-cloud.po"
CODE = support.LIBRARY / "nozaos_cloud"


def installer():
    spec = importlib.util.spec_from_file_location("nozaos_translations_installer", INSTALLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def vietnamese():
    """{English text: Vietnamese text} as the .po file has it."""
    return installer().pairs_from_po(PO.read_text(encoding="utf-8"), str(PO))


class TranslationFile(support.CloudTestCase):
    def test_the_tests_run_in_english(self):
        self.assertEqual(i18n.language(), "en")
        self.assertEqual(i18n.DOMAIN, "nozaos-cloud")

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
        self.assertEqual(translated["Cloud drives"], "Ổ đĩa đám mây")
        self.assertEqual(translated["Open folder"], "Mở thư mục")
        self.assertEqual(translated["Cancel"], "Huỷ")
        self.assertEqual(translated["Close"], "Đóng")
        everything = " ".join(translated.values())
        for wrong in ("tập tin", "Hủy", "khóa", "xóa", "tùy", "quý khách", "vui lòng"):
            self.assertNotIn(wrong, everything)

    def test_the_names_of_products_and_makers_are_never_translated(self):
        for english, translation in vietnamese().items():
            for name in ("OneDrive", "Dropbox", "Google Drive", "Google", "NozaOS", "rclone"):
                self.assertEqual(english.count(name), translation.count(name), english)
        self.assertEqual([provider.label() for provider in providers.OFFERED],
                         ["OneDrive (Microsoft)", "Google Drive (Google)", "Dropbox"])

    def test_the_menu_entry_has_the_same_name(self):
        entry = support.LAUNCHER.read_text(encoding="utf-8")
        lines = dict(line.split("=", 1) for line in entry.splitlines() if "=" in line)
        self.assertEqual(lines["Name"], "Cloud drives")
        self.assertEqual(lines["Name[vi]"], vietnamese()["Cloud drives"])


class Vietnamese(support.CloudTestCase):
    @classmethod
    def setUpClass(cls):
        folder = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-cloud-locale-"))
        cls.addClassCleanup(shutil.rmtree, folder, ignore_errors=True)
        cls.locale = folder / "locale"
        target = cls.locale / "vi" / "LC_MESSAGES" / "nozaos-cloud.mo"
        target.parent.mkdir(parents=True)
        tools = installer()
        pairs = dict(vietnamese())
        pairs.setdefault("", tools.header("vi"))
        target.write_bytes(tools.write_mo(pairs))

    def command(self, *arguments, **language):
        for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
            self.environment.pop(name, None)
        return self.run_command(*arguments, NOZAOS_LOCALE_DIR=str(self.locale), **language)

    def test_a_vietnamese_desktop_gets_vietnamese(self):
        self.with_places()
        code, out, err = self.command("--connect", "dropbox", LANGUAGE="vi")
        self.assertEqual(code, 0, err)
        self.assertIn("Trình duyệt của bạn sẽ mở trang đăng nhập.", err)
        status = json.loads(out)
        self.assertEqual(status["message"], f"Đang bật. Các tệp của ổ nằm trong {self.home / 'Dropbox'}.")
        # The folder keeps the product's own name.
        self.assertEqual((status["title"], status["place"]), ("Dropbox", str(self.home / "Dropbox")))
        code, _out, err = self.command("--disconnect", "dropbox", LANG="vi_VN.UTF-8")
        self.assertEqual((code, err), (0, "Đã ngắt kết nối. Không có gì trên đám mây bị xoá.\n"))

    def test_problems_are_told_in_vietnamese(self):
        self.with_places()
        self.behave(sign_in="no_network")
        code, _out, err = self.command("--connect", "onedrive", LANGUAGE="vi")
        self.assertEqual(code, 1)
        self.assertIn("Không có kết nối Internet.", err)

    def test_an_english_desktop_gets_english(self):
        for language in ({"LANGUAGE": "en_US"}, {"LANG": "C.UTF-8"}, {"LANGUAGE": "en_US:vi"}, {}):
            code, _out, err = self.command("--mount", "nosuch", **language)
            self.assertEqual(code, 1)
            self.assertIn("There is no connected drive named nosuch.", err, language)


if __name__ == "__main__":
    support.unittest.main()
