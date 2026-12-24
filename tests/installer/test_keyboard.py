"""Tests for .github/scripts/installer-keyboard.py: the keyboard the installer
starts with when Vietnamese is chosen."""

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".github/scripts/installer-keyboard.py"
spec = importlib.util.spec_from_file_location("installer_keyboard", SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def entry(name, keyboard, names=""):
    return (f"<language>\n <languageId>{name}</languageId>{names}<keyboards>\n"
            f"<keyboard><keyboardId>{keyboard}</keyboardId><rank>1000</rank></keyboard></keyboards></language>\n")


class Keyboard(unittest.TestCase):
    def test_only_vietnamese_changes(self):
        names = "<names><name><languageId>vi</languageId><trName>x</trName></name></names>"
        text = entry("de", "de(nodeadkeys)", names) + entry("vi", "vn", names) + entry("xx", "vn")
        self.assertEqual(tool.ordinary_keyboard(text, "language", "vi"),
                         entry("de", "de(nodeadkeys)", names) + entry("vi", "us", names) + entry("xx", "vn"))

    def test_a_changed_list_is_an_error_and_not_a_guess(self):
        for text in (entry("de", "de"), entry("vi", "us")):
            with self.assertRaises(ValueError):
                tool.ordinary_keyboard(text, "language", "vi")


if __name__ == "__main__":
    unittest.main()
