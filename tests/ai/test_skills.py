"""Tests for nozaos_ai.skills: reading SKILL.md files from the two skill folders."""

import os
import pathlib
import unittest

import support
from nozaos_ai import skills


class ParseTest(unittest.TestCase):
    def test_properties_and_text(self):
        properties, body = skills.parse(
            "---\nname: nozaos-update\ndescription: How updates work\n---\n\n# Updates\n\nThey arrive as a whole.\n")
        self.assertEqual(properties, {"name": "nozaos-update", "description": "How updates work"})
        self.assertEqual(body, "# Updates\n\nThey arrive as a whole.")

    def test_a_file_without_a_head_is_all_text(self):
        properties, body = skills.parse("# Just text\n\nname: not a property\n")
        self.assertEqual(properties, {})
        self.assertEqual(body, "# Just text\n\nname: not a property")

    def test_a_head_that_never_ends_is_text(self):
        text = "---\nname: broken\n\nThe rest."
        self.assertEqual(skills.parse(text), ({}, text))

    def test_a_value_may_hold_a_colon(self):
        properties, _ = skills.parse("---\ndescription: Use when: the Wi-Fi is down\n---\ntext")
        self.assertEqual(properties["description"], "Use when: the Wi-Fi is down")

    def test_spaces_around_names_and_values_are_dropped(self):
        properties, body = skills.parse("---\n  name :  spaced  \n---\n\n\n  text  \n")
        self.assertEqual(properties, {"name": "spaced"})
        self.assertEqual(body, "text")

    def test_lines_that_are_not_properties_are_skipped(self):
        properties, _ = skills.parse("---\nname: x\njust words\n: no name\n\n---\ntext")
        self.assertEqual(properties, {"name": "x"})

    def test_windows_line_endings(self):
        properties, body = skills.parse("---\r\nname: x\r\ndescription: y\r\n---\r\nFirst line.\r\n")
        self.assertEqual(properties, {"name": "x", "description": "y"})
        self.assertEqual(body, "First line.")

    def test_a_rule_further_down_stays_in_the_text(self):
        _, body = skills.parse("---\nname: x\n---\nabove\n\n---\n\nbelow")
        self.assertEqual(body, "above\n\n---\n\nbelow")

    def test_empty_text(self):
        self.assertEqual(skills.parse(""), ({}, ""))


class LoadTest(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.system = pathlib.Path(os.environ["NOZAOS_SKILLS_DIR"])
        self.own = self.home / ".local" / "share" / "nozaos" / "skills"

    def write(self, folder, text):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(text, encoding="utf-8")
        return str(folder / "SKILL.md")

    def test_the_folders_follow_the_environment(self):
        self.assertEqual(skills.folders(), [self.system, self.own])

    def test_the_system_folder_is_the_default(self):
        del os.environ["NOZAOS_SKILLS_DIR"]
        self.assertEqual(skills.folders()[0], pathlib.Path("/usr/share/nozaos/skills"))

    def test_no_folders_no_skills(self):
        self.assertEqual(skills.load(), {})

    def test_system_skills_are_found(self):
        path = self.write(self.system / "nozaos-update", "---\nname: nozaos-update\ndescription: How updates work\n---\nUpdates arrive whole.")
        self.write(self.system / "nozaos-settings", "---\nname: nozaos-settings\ndescription: Where settings live\n---\nOpen Settings.")
        found = skills.load()
        self.assertEqual(sorted(found), ["nozaos-settings", "nozaos-update"])
        self.assertEqual(found["nozaos-update"], {
            "name": "nozaos-update", "description": "How updates work",
            "text": "Updates arrive whole.", "path": path,
        })

    def test_a_skill_without_a_name_takes_its_folders(self):
        self.write(self.system / "plain", "Only text.")
        self.assertEqual(skills.load()["plain"]["name"], "plain")
        self.assertEqual(skills.load()["plain"]["description"], "")
        self.assertEqual(skills.load()["plain"]["text"], "Only text.")

    def test_a_persons_own_skill_is_added(self):
        self.write(self.system / "nozaos-update", "---\nname: nozaos-update\n---\nsystem")
        self.write(self.own / "my-printer", "---\nname: my-printer\n---\nmine")
        self.assertEqual(sorted(skills.load()), ["my-printer", "nozaos-update"])

    def test_a_persons_own_skill_wins_over_the_systems(self):
        self.write(self.system / "nozaos-update", "---\nname: nozaos-update\ndescription: the system's\n---\nsystem text")
        path = self.write(self.own / "nozaos-update", "---\nname: nozaos-update\ndescription: my own\n---\nmy text")
        found = skills.load()
        self.assertEqual(list(found), ["nozaos-update"])
        self.assertEqual(found["nozaos-update"]["description"], "my own")
        self.assertEqual(found["nozaos-update"]["text"], "my text")
        self.assertEqual(found["nozaos-update"]["path"], path)

    def test_it_is_the_name_that_counts_not_the_folder(self):
        self.write(self.system / "nozaos-update", "---\nname: nozaos-update\n---\nsystem text")
        self.write(self.own / "anything", "---\nname: nozaos-update\n---\nmy text")
        found = skills.load()
        self.assertEqual(list(found), ["nozaos-update"])
        self.assertEqual(found["nozaos-update"]["text"], "my text")

    def test_what_is_not_a_skill_is_passed_over(self):
        self.write(self.system / "real", "---\nname: real\n---\ntext")
        (self.system / "empty-folder").mkdir()
        (self.system / "README.md").write_text("not a skill")
        (self.system / "wrong-file").mkdir()
        (self.system / "wrong-file" / "skill.txt").write_text("not a skill either")
        self.assertEqual(list(skills.load()), ["real"])

    def test_a_file_that_is_not_proper_text_still_loads(self):
        folder = self.system / "odd"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_bytes(b"---\nname: odd\n---\ncaf\xe9 \xff")
        self.assertEqual(skills.load()["odd"]["name"], "odd")


class ShippedSkillsTest(support.CoreTestCase):
    """The skills in this repo, as far as they have been written."""

    FOLDER = support.REPO / "system_files" / "usr" / "share" / "nozaos" / "skills"

    def test_every_shipped_skill_has_a_name_a_description_and_text(self):
        if not self.FOLDER.is_dir():
            self.skipTest("no skills in the image yet")
        os.environ["NOZAOS_SKILLS_DIR"] = str(self.FOLDER)
        found = skills.load()
        folders = [entry for entry in self.FOLDER.iterdir() if entry.is_dir()]
        self.assertEqual(len(found), len(folders), "two skills share a name, or a folder has no SKILL.md")
        for name, skill in found.items():
            with self.subTest(skill=name):
                # The description is what tells an agent when to read the skill.
                self.assertTrue(skill["description"], "no description")
                self.assertTrue(skill["text"], "no text")


if __name__ == "__main__":
    unittest.main()
