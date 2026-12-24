"""Tests for the translation installer (build_files/translations.py) and the
checker (tools/translations.py). Plain unittest; no gettext tools needed."""

import gettext
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build_files"))
import translations as core  # noqa: E402

spec = importlib.util.spec_from_file_location("devtool", ROOT / "tools/translations.py")
dev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dev)

PO = r'''
# A comment
msgid ""
msgstr ""
"Language: vi\n"

msgid "Open"
msgstr "Mở"

msgctxt "@title:window"
msgid "Settings"
msgstr "Cài đặt"

msgid "1 folder"
msgid_plural "%1 folders"
msgstr[0] "%1 thư mục"

msgid ""
"Two lines\n"
"of \"text\""
msgstr ""
"Hai dòng\n"
"\"văn bản\""

msgid "Not done yet"
msgstr ""
'''


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class ReadingPo(unittest.TestCase):
    def test_entries(self):
        entries = core.parse_po(PO)
        self.assertEqual([e["text"] for e in entries], ["Open", "Settings", "1 folder", 'Two lines\nof "text"', "Not done yet"])
        self.assertEqual(entries[1]["context"], "@title:window")
        self.assertEqual(entries[2]["plural"], "%1 folders")
        self.assertEqual(entries[3]["translations"], ['Hai dòng\n"văn bản"'])

    def test_untranslated_entries_are_left_out_of_the_result(self):
        pairs = core.pairs_from_po(PO)
        self.assertNotIn("Not done yet", pairs)
        self.assertEqual(pairs["@title:window\x04Settings"], "Cài đặt")
        self.assertEqual(pairs["1 folder\x00%1 folders"], "%1 thư mục")

    def test_a_broken_file_is_refused(self):
        for bad in ('msgid "a\nmsgstr "b"', 'msgstr "no msgid"', 'msgid "a"\nmsgstr "b\\q"', "nonsense here"):
            with self.assertRaises(ValueError, msg=bad):
                core.parse_po(bad)


class WritingMo(unittest.TestCase):
    def test_round_trip(self):
        pairs = {"": core.header("vi"), "Open": "Mở", "ctx\x04Open": "Mở ra", "1 file\x00%1 files": "%1 tệp"}
        self.assertEqual(core.read_mo(core.write_mo(pairs)), pairs)

    def test_python_gettext_reads_the_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, locale_dir = Path(tmp) / "src", Path(tmp) / "locale"
            write(source / "vi/own/demo.po", PO)
            core.install(source, locale_dir, report=lambda line: None)
            vi = gettext.translation("demo", locale_dir, languages=["vi"])
            self.assertEqual(vi.gettext("Open"), "Mở")
            self.assertEqual(vi.pgettext("@title:window", "Settings"), "Cài đặt")
            self.assertEqual(vi.ngettext("1 folder", "%1 folders", 5), "%1 thư mục")
            self.assertEqual(vi.gettext("Not done yet"), "Not done yet")


class Installing(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source, self.locale = Path(self.tmp.name) / "src", Path(self.tmp.name) / "locale"
        # What KDE ships: it has "Trash" and its own name for Dolphin.
        kde = {"": core.header("vi"), "Trash": "Thùng rác của KDE", "Dolphin": "Dolphin"}
        target = self.locale / "vi/LC_MESSAGES/dolphin.mo"
        target.parent.mkdir(parents=True)
        target.write_bytes(core.write_mo(kde))

    def result(self):
        return core.read_mo((self.locale / "vi/LC_MESSAGES/dolphin.mo").read_bytes())

    def test_kde_wins_over_a_gap_file_and_a_name_wins_over_kde(self):
        write(self.source / "vi/kde/dolphin.po", 'msgid "Trash"\nmsgstr "Ours"\n\nmsgid "9 folders"\nmsgstr "9 thư mục"\n')
        write(self.source / "vi/names/dolphin.po", 'msgid "Dolphin"\nmsgstr "Tệp"\n')
        core.install(self.source, self.locale, report=lambda line: None)
        got = self.result()
        self.assertEqual(got["Trash"], "Thùng rác của KDE")
        self.assertEqual(got["9 folders"], "9 thư mục")
        self.assertEqual(got["Dolphin"], "Tệp")

    def test_a_program_kde_has_not_translated_at_all_gets_a_file(self):
        write(self.source / "vi/kde/kcalc.po", 'msgid "Clear"\nmsgstr "Xoá"\n')
        core.install(self.source, self.locale, report=lambda line: None)
        got = core.read_mo((self.locale / "vi/LC_MESSAGES/kcalc.mo").read_bytes())
        self.assertEqual(got["Clear"], "Xoá")
        self.assertIn("nplurals=1", got[""])

    def test_a_corrected_text_replaces_the_earlier_one_on_a_test_pc(self):
        write(self.source / "vi/kde/dolphin.po", 'msgid "9 folders"\nmsgstr "first try"\n')
        core.install(self.source, self.locale, report=lambda line: None, keep_originals=True)
        write(self.source / "vi/kde/dolphin.po", 'msgid "9 folders"\nmsgstr "9 thư mục"\n')
        core.install(self.source, self.locale, report=lambda line: None, keep_originals=True)
        self.assertEqual(self.result()["9 folders"], "9 thư mục")
        self.assertEqual(self.result()["Trash"], "Thùng rác của KDE")

    def test_a_program_cannot_be_both_ours_and_kdes(self):
        write(self.source / "vi/own/dolphin.po", 'msgid "a"\nmsgstr "b"\n')
        write(self.source / "vi/kde/dolphin.po", 'msgid "a"\nmsgstr "b"\n')
        with self.assertRaises(ValueError):
            core.install(self.source, self.locale, report=lambda line: None)


class QtFormat(unittest.TestCase):
    MESSAGES = {
        ("SearchField", "Search…", ""): ["Tìm kiếm…"],
        ("TextFieldContextMenu", "Copy", ""): ["Chép"],
        ("MobileTextActionsToolBarImpl", "Copy", ""): ["Chép"],
        ("", "%1 on %2", "%1 is sharename, %2 is servername"): ["%1 trên %2"],
    }

    def test_round_trip(self):
        data = core.write_qm(self.MESSAGES, "vi")
        messages, blocks = core.read_qm(data)
        self.assertEqual(messages, self.MESSAGES)
        self.assertEqual(blocks[core.QM_LANGUAGE], b"vi")
        self.assertEqual(core.write_qm(messages, "vi", blocks), data)

    def test_the_hash_is_the_one_qt_looks_texts_up_by(self):
        # Values read from a .qm file written by Qt's own tool.
        self.assertEqual(core.qm_hash(b"Copy"), 0x4A679)
        self.assertEqual(core.qm_hash(b""), 1)

    def test_installing(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, locale_dir = Path(tmp) / "src", Path(tmp) / "share/locale"
            write(source / "vi/qt/demo_qt.po", 'msgctxt "SearchField"\nmsgid "Search…"\nmsgstr "Tìm kiếm…"\n')
            write(source / "vi/qt/qtbase.po", 'msgctxt "QLineEdit"\nmsgid "&Copy"\nmsgstr "&Chép"\n')
            # A text the library's own file already has stays as it is.
            theirs = locale_dir / "vi/LC_MESSAGES/demo_qt.qm"
            theirs.parent.mkdir(parents=True)
            theirs.write_bytes(core.write_qm({("SearchField", "Search…", ""): ["Tìm…"], ("A", "b", ""): ["c"]}, "vi"))
            self.assertEqual(core.install(source, locale_dir, report=lambda line: None), 2)
            messages, _ = core.read_qm(theirs.read_bytes())
            self.assertEqual(messages[("SearchField", "Search…", "")], ["Tìm…"])
            self.assertEqual(messages[("A", "b", "")], ["c"])
            messages, _ = core.read_qm((Path(tmp) / "share/qt6/translations/qtbase_vi.qm").read_bytes())
            self.assertEqual(messages, {("QLineEdit", "&Copy", ""): ["&Chép"]})


class Checking(unittest.TestCase):
    def test_what_counts_as_a_fault(self):
        self.assertEqual(dev.faults("Open %1", "Mở %1"), [])
        self.assertEqual(dev.faults("%1 of %2", "%2 trên %1"), [])
        self.assertTrue(dev.faults("Open %1", "Mở"))
        self.assertTrue(dev.faults("Open {name}", "Mở {ten}"))
        self.assertTrue(dev.faults("<b>Open</b>", "Mở"))
        self.assertTrue(dev.faults("A &amp; B", "A và B"))
        self.assertTrue(dev.faults("Name: ", "Tên:"))
        self.assertTrue(dev.faults("Line\n", "Dòng"))
        self.assertEqual(dev.faults("Open", ""), ["not translated"])
        # One form for every count: the number may be left out of it.
        self.assertEqual(dev.faults("%1 folders", "nhiều thư mục", plural=True), [])

    def test_texts_are_found_in_qml_python_and_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            problems = []
            write(tmp / "a.qml", 'Label { text: i18n("Open") }\nLabel { text: i18nc("@title", "Settings") }\n'
                                  'Label { text: i18np("1 file", "%1 files", n) }\nLabel { text: i18n(variable) }\n')
            write(tmp / "b.py", 'print(_("Hello {name}").format(name=1))\nprint(ngettext("1 app", "{n} apps", 2))\nprint(_(x))\n')
            write(tmp / "c", '#!/usr/bin/bash\nkdialog --title "$(t "Games")" --yesno "$(t "Line one\\n\\nSteam\'s page?")"\n')
            saved = dev.ROOT
            dev.ROOT = tmp
            try:
                qml = dev.texts_in_qml_or_cpp(tmp / "a.qml", problems)
                py = dev.texts_in_python(tmp / "b.py", problems)
                sh = dev.texts_in_shell(tmp / "c", problems)
            finally:
                dev.ROOT = saved
            self.assertEqual(qml, [(None, "Open", None), ("@title", "Settings", None), (None, "1 file", "%1 files")])
            self.assertEqual(py, [(None, "Hello {name}", None), (None, "1 app", "{n} apps")])
            self.assertEqual(sh, [(None, "Games", None), (None, "Line one\\n\\nSteam's page?", None)])
            self.assertEqual(len(problems), 2)  # i18n(variable) and _(x)


class Merge(unittest.TestCase):
    """One file by itself, for the installer."""

    def test_its_own_translation_wins(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "a.po").write_text('msgid "Disk"\nmsgstr "Ổ"\n\nmsgid "Time"\nmsgstr "Giờ"\n', encoding="utf-8")
            (folder / "a.mo").write_bytes(core.write_mo({"": core.header("vi"), "Disk": "Đĩa"}))
            self.assertEqual(core.merge(folder / "a.po", folder / "a.mo", folder / "out/b.mo"), 1)
            pairs = core.read_mo((folder / "out/b.mo").read_bytes())
            self.assertEqual((pairs["Disk"], pairs["Time"]), ("Đĩa", "Giờ"))
            self.assertIn("Language: vi", pairs[""])


if __name__ == "__main__":
    unittest.main()
