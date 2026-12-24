"""Tests for build_files/pages.py, on small programs made here: a 64-bit file
with nothing in it but the block of Qt data that the tool reads and writes."""

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build_files"))
import pages  # noqa: E402


def cbor(value):
    if isinstance(value, bool):
        return b"\xf5" if value else b"\xf4"
    if isinstance(value, int):
        return pages.write_head(0, value)
    if isinstance(value, str):
        return pages.write_text(value)
    return pages.write_head(5, len(value)) + b"".join(cbor(key) + cbor(item) for key, item in value.items())


def program(texts, padding=0, kind=pages.QT_METADATA):
    data = b"\x01\x06\x0c\x00" + cbor({2: "org.kde.KPluginFactory", 4: {"KPlugin": {**texts, "Enabled": True}, "X": 7}})
    data += bytes(padding)
    owner = b"qt-project!\0"
    note = struct.pack("<III", len(owner), len(data), kind) + owner + data
    names = b"\0" + pages.SECTION + b"\0.shstrtab\0"
    tail = b"THE REST OF THE PROGRAM"
    table = 64 + len(note) + len(names) + len(tail)
    head = bytearray(64)
    head[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<Q", head, 0x28, table)
    struct.pack_into("<HHH", head, 0x3A, 64, 3, 2)

    def section(name, offset, size):
        return struct.pack("<IIQQQQIIQQ", name, 0, 0, 0, offset, size, 0, 0, 0, 0)

    sections = section(0, 0, 0) + section(1, 64, len(note)) + section(len(pages.SECTION) + 2, 64 + len(note), len(names))
    return bytes(head) + note + names + tail + sections


TEXTS = {"Name": "Sound", "Name[de]": "Ton", "Name[en_GB]": "Sound", "Name[sr@latin]": "Zvuk",
         "Description": "Volume", "Description[de]": "Lautstärke"}


class Pages(unittest.TestCase):
    def test_a_name_is_added_and_the_rest_stays(self):
        old = program(TEXTS, padding=60)
        new = pages.changed(old, {"Name[vi]": "Âm thanh", "Description[vi]": "Âm lượng"})
        self.assertEqual(len(new), len(old))
        read = pages.read(new)
        self.assertEqual(read["Name[vi]"], "Âm thanh")
        self.assertEqual(read["Description[vi]"], "Âm lượng")
        for key in ("Name", "Name[de]", "Name[sr@latin]", "Description", "Description[de]"):
            self.assertEqual(read[key], TEXTS[key])
        start, end = pages.block(old)
        self.assertEqual(old[:start], new[:start])
        self.assertEqual(old[end:], new[end:])

    def test_doing_it_twice_changes_nothing(self):
        wanted = {"Name[vi]": "Âm thanh"}
        once = pages.changed(program(TEXTS, padding=60), wanted)
        self.assertEqual(pages.changed(once, wanted), once)

    def test_room_comes_from_names_that_say_nothing(self):
        read = pages.read(pages.changed(program(TEXTS), {"Name[vi]": "Âm"}))
        self.assertEqual(read["Name[vi]"], "Âm")
        self.assertNotIn("Name[en_GB]", read)
        self.assertIn("Name[sr@latin]", read)

    def test_the_description_gives_way_to_the_name(self):
        read = pages.read(pages.changed(program(TEXTS), {"Name[vi]": "Âm thanh", "Description[vi]": "x" * 200}))
        self.assertEqual(read["Name[vi]"], "Âm thanh")
        self.assertNotIn("Description[vi]", read)
        self.assertEqual(read["Name[de]"], "Ton")

    def test_no_room_is_said_and_not_forced(self):
        with self.assertRaises(pages.PageError):
            pages.changed(program(TEXTS), {"Name[vi]": "x" * 300})

    def test_an_unknown_file_is_refused(self):
        with self.assertRaises(pages.PageError):
            pages.read(b"#!/bin/sh\n" + bytes(100))
        with self.assertRaises(pages.PageError):
            pages.read(program(TEXTS, kind=1))

    def test_the_english_name_can_change(self):
        read = pages.read(pages.changed(program(TEXTS, padding=60), {"Name": "Audio"}))
        self.assertEqual(read["Name"], "Audio")

    def test_a_changed_english_name_keeps_no_old_copy(self):
        """British English must not go on showing the old name."""
        read = pages.read(pages.changed(program(TEXTS, padding=60), {"Name": "Audio"}))
        self.assertNotEqual(read.get("Name[en_GB]", "Audio"), "Sound")

    def test_install(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "vi").mkdir()
            (folder / "plugins/systemsettings").mkdir(parents=True)
            (folder / "share/applications").mkdir(parents=True)
            (folder / "share/systemsettings/categories").mkdir(parents=True)
            (folder / "vi/pages.json").write_text(json.dumps(
                {"kcm_pulseaudio": {"name": "Âm thanh"}, "kcm_gone": {"name": "Không"},
                 "settings-fonts": {"name": "Phông chữ"}}))
            page = folder / "plugins/systemsettings/kcm_pulseaudio.so"
            page.write_bytes(program(TEXTS, padding=60))
            page.chmod(0o755)
            group = folder / "share/systemsettings/categories/settings-fonts.desktop"
            group.write_text("[Desktop Entry]\nName=Fonts\n")
            entry = folder / "share/applications/kcm_pulseaudio.desktop"
            entry.write_text("[Desktop Entry]\nName=Sound\nName[de]=Ton\nExec=x\n")
            said = []
            self.assertEqual(pages.install(folder, folder / "plugins", folder / "share", said.append), [])
            self.assertEqual(pages.read(page.read_bytes())["Name[vi]"], "Âm thanh")
            self.assertEqual(page.stat().st_mode & 0o777, 0o755)
            self.assertIn("Name[vi]=Âm thanh\n", entry.read_text())
            self.assertIn("Name[de]=Ton\n", entry.read_text())
            self.assertEqual(group.read_text(), "[Desktop Entry]\nName=Fonts\nName[vi]=Phông chữ\n")
            self.assertTrue(any("kcm_gone is not in this image" in line for line in said))
            self.assertEqual(sorted(path.name for path in page.parent.iterdir()), [page.name])


if __name__ == "__main__":
    unittest.main()
