"""Tests for the list of groups and cards of the Settings app
(system_files/usr/share/nozaos/settings/groups.json, shown by
nozaos-settings, which is built from settings_app/).

Plain unittest; nothing is built and no desktop is needed. They check what
can be checked from the files alone: that the list is sound, that its texts
are where the translation tools look for them, and that every one of them
has its Vietnamese. Whether each page is really on a PC is for the program
itself to say there: nozaos-settings --check.

Run them from the top of the repo:

    python3 -m unittest discover -s tests/settings -v
"""

import json
import pathlib
import re
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / "system_files/usr/share/nozaos/settings/groups.json"
TEXTS = REPO / "settings_app/texts.cpp"
PO = REPO / "translations/vi/own/nozaos-settings.po"
LAUNCHER = REPO / "system_files/usr/share/applications/nozaos-settings.desktop"

# The .po reader the image build itself uses.
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / "build_files"))
import translations as core  # noqa: E402

GROUP_KEYS = {"id", "name", "icon", "cards", "rest"}
CARD_KEYS = {"page", "name", "description", "icon"}


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


def groups():
    return load()["groups"]


def cards():
    return [(group["id"], card) for group in groups() for card in group.get("cards", [])]


def texts_of_the_data_file():
    """Every name and description, in the order of the file."""
    found = []
    for group in groups():
        found.append(group["name"])
        for card in group.get("cards", []):
            found += [card["name"], card["description"]]
    return found


class TheListIsSound(unittest.TestCase):
    def test_top_level(self):
        data = load()
        self.assertLessEqual(set(data), {"about", "groups"})
        self.assertIsInstance(data["groups"], list)
        self.assertGreater(len(data["groups"]), 0)

    def test_every_group_has_id_name_and_icon(self):
        for group in groups():
            with self.subTest(group=group.get("id")):
                self.assertLessEqual(set(group), GROUP_KEYS, "a key the program does not know")
                self.assertRegex(group.get("id", ""), r"^[a-z][a-z0-9-]*$")
                self.assertTrue(group.get("name", "").strip())
                self.assertRegex(group.get("icon", ""), r"^[a-z0-9][a-z0-9.-]*$")

    def test_no_group_twice(self):
        ids = [group["id"] for group in groups()]
        self.assertEqual(len(ids), len(set(ids)))
        names = [group["name"] for group in groups()]
        self.assertEqual(len(names), len(set(names)))

    def test_every_card_has_page_name_description_and_icon(self):
        for group, card in cards():
            with self.subTest(group=group, page=card.get("page")):
                self.assertLessEqual(set(card), CARD_KEYS, "a key the program does not know")
                self.assertRegex(card.get("page", ""), r"^kcm_[A-Za-z0-9_-]+$")
                self.assertTrue(card.get("name", "").strip())
                self.assertTrue(card.get("description", "").strip())
                self.assertRegex(card.get("icon", ""), r"^[a-z0-9][a-z0-9.-]*$")

    def test_no_page_on_two_cards(self):
        pages = [card["page"] for _, card in cards()]
        twice = sorted({page for page in pages if pages.count(page) > 1})
        self.assertEqual(twice, [])

    def test_the_look_is_changed_in_one_place_only(self):
        # KDE's own theme page deletes the taskbar and the pinned apps when it
        # brings another look (2026-12-26).
        pages = [card["page"] for _, card in cards()]
        self.assertIn("kcm_nozaos_look", pages)
        self.assertNotIn("kcm_lookandfeel", pages)
        defaults = (REPO / "system_files/etc/xdg/kdeglobals").read_text(encoding="utf-8")
        self.assertIn("\n[KDE Control Module Restrictions]\nkcm_lookandfeel=false\n", defaults)

    def test_one_group_takes_the_pages_without_a_card(self):
        # Without it, a page KDE adds later would be reachable nowhere.
        rest = [group for group in groups() if group.get("rest")]
        self.assertEqual(len(rest), 1)
        self.assertIs(rest[0]["rest"], True)
        self.assertEqual(groups()[-1]["id"], rest[0]["id"], "the group for the rest comes last")
        self.assertNotIn("cards", rest[0])

    def test_every_other_group_has_cards(self):
        for group in groups():
            if not group.get("rest"):
                with self.subTest(group=group["id"]):
                    self.assertGreater(len(group.get("cards", [])), 0)

    def test_the_mockups_groups_are_there_in_its_order(self):
        wanted = [
            "System",
            "Bluetooth and devices",
            "Network and internet",
            "Personalization",
            "Apps",
            "Accounts",
            "Time and language",
            "Gaming",
            "Windows apps",
            "Update",
        ]
        names = [group["name"] for group in groups()]
        self.assertEqual([name for name in names if name in wanted], wanted)

    def test_every_nozaos_page_has_a_card(self):
        # The pages NozaOS adds (settings_pages/) are named after their
        # .json files; none of them should be left to "More settings".
        ours = sorted(path.stem for path in (REPO / "settings_pages").glob("*/kcm_nozaos_*.json"))
        self.assertGreater(len(ours), 0)
        pages = {card["page"] for _, card in cards()}
        self.assertEqual([page for page in ours if page not in pages], [])


class TheWordsAreFit(unittest.TestCase):
    def test_lengths(self):
        # A card shows its name and its description on one line each; a
        # longer one is cut short with "…".
        for group, card in cards():
            with self.subTest(group=group, page=card["page"]):
                self.assertLessEqual(len(card["name"]), 32)
                self.assertLessEqual(len(card["description"]), 70)

    def test_descriptions_are_phrases(self):
        for group, card in cards():
            with self.subTest(group=group, page=card["page"]):
                self.assertFalse(card["description"].endswith("."), "no full stop: a phrase, not a sentence")
                self.assertTrue(card["description"][0].isupper() or not card["description"][0].isalpha())

    def test_no_name_that_is_not_ours_to_use(self):
        # The legal line of AGENTS.md: layout and behaviour only.
        whole = DATA.read_text(encoding="utf-8").lower()
        for word in ("microsoft", "segoe", "control panel", "windows update", "windows defender", "cortana", "copilot"):
            with self.subTest(word=word):
                self.assertNotIn(word, whole)

    def test_no_kde_or_fedora_names_in_our_words(self):
        # Texts are written for people who do not know Linux (AGENTS.md).
        for text in texts_of_the_data_file():
            with self.subTest(text=text):
                self.assertIsNone(re.search(r"\b(KDE|Plasma|Fedora|KWin|Wayland|X11|Flatpak)\b", text))


class TheTextsCanBeTranslated(unittest.TestCase):
    def texts_in_source(self):
        source = TEXTS.read_text(encoding="utf-8")
        return [
            match.group(1).replace('\\"', '"').replace("\\\\", "\\")
            for match in re.finditer(r'\bi18n\(\s*"((?:[^"\\\n]|\\.)*)"\s*\)', source)
        ]

    def test_texts_cpp_repeats_the_data_file(self):
        # tools/translations.py finds texts in source files only, so each
        # text of the data file is repeated in settings_app/texts.cpp.
        in_file = texts_of_the_data_file()
        in_source = self.texts_in_source()
        self.assertEqual(sorted(set(in_file) - set(in_source)), [], "in groups.json but not in texts.cpp")
        self.assertEqual(sorted(set(in_source) - set(in_file)), [], "in texts.cpp but no longer in groups.json")

    def test_every_text_has_its_vietnamese(self):
        entries = core.parse_po(PO.read_text(encoding="utf-8"), str(PO))
        have = {entry["text"]: entry["translations"] for entry in entries if entry["context"] is None}
        for text in texts_of_the_data_file():
            with self.subTest(text=text):
                self.assertIn(text, have)
                self.assertTrue(have[text] and all(have[text]), "not translated")

    def test_vietnamese_follows_the_word_list(self):
        # A few of the agreed words of translations/vi/WORDS.md, where a
        # slip is easy: the app is "Cài đặt", and the tone marks are KDE's.
        entries = core.parse_po(PO.read_text(encoding="utf-8"), str(PO))
        have = {entry["text"]: entry["translations"][0] for entry in entries if entry["translations"]}
        self.assertEqual(have["Settings"], "Cài đặt")
        self.assertEqual(have["Cancel"], "Huỷ")
        self.assertEqual(have["Apply"], "Áp dụng")
        self.assertEqual(have["Reset"], "Đặt lại")
        self.assertEqual(have["Defaults"], "Mặc định")
        for text, translation in have.items():
            with self.subTest(text=text):
                for wrong in ("Hủy", "khóa", "xóa", "hóa", "hòa"):
                    self.assertNotIn(wrong, translation)
                    self.assertNotIn(wrong.capitalize(), translation)


class TheLauncher(unittest.TestCase):
    def lines(self):
        return LAUNCHER.read_text(encoding="utf-8").splitlines()

    def test_starts_the_program(self):
        self.assertIn("Exec=nozaos-settings", self.lines())
        self.assertIn("Type=Application", self.lines())

    def test_is_named_in_vietnamese(self):
        self.assertIn("Name=Settings", self.lines())
        self.assertIn("Name[vi]=Cài đặt", self.lines())

    def test_does_not_take_the_place_of_kdes_settings_yet(self):
        # The owner decides when it does. Until then it is not in the
        # menu, and it claims neither Win+I nor KDE's Settings' name on
        # the message bus.
        lines = self.lines()
        self.assertIn("NoDisplay=true", lines)
        whole = "\n".join(lines)
        self.assertNotIn("X-KDE-Shortcuts", whole)
        self.assertNotIn("Meta+I", whole)
        self.assertNotIn("org.kde.systemsettings", whole)


if __name__ == "__main__":
    unittest.main()
