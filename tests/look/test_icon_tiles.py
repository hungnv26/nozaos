"""Tests for /usr/libexec/nozaos-icon-tiles: which apps get their logo on a
tile, and what is written for them.

Made-up apps in a temporary folder; no desktop is needed. That KDE takes the
tiles is checked on a booted system, in .github/scripts/vm-checks.sh. Run from
the top of the repo:

    python3 -m unittest discover -s tests/look -v
"""

import base64
import gzip
import importlib.machinery
import importlib.util
import pathlib
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
import zlib
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
SHARE = REPO / "system_files/usr/share"
USER = REPO / "system_files/usr/lib/systemd/user"

loader = importlib.machinery.SourceFileLoader("icon_tiles", str(REPO / "system_files/usr/libexec/nozaos-icon-tiles"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("icon_tiles", loader))
loader.exec_module(tool)

DRAWING = ('<?xml version="1.0"?><!DOCTYPE svg><svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" fill="red">'
           '<metadata>made by hand</metadata><circle cx="50" cy="50" r="50"/></svg>')
IMAGE, GROUP = f"{{{tool.SVG}}}image", f"{{{tool.SVG}}}g"


def png(side):
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))  # noqa: E731
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\xff\0\0\xff" * side) * side)) + chunk(b"IEND", b""))


class Tiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        top = pathlib.Path(folder.name)
        self.system, self.home, self.store = top / "usr", top / "home", top / "store"
        for theme in tool.SETS:
            self.write(self.system / f"icons/{theme}/apps/scalable/systemsettings.svg", "<svg/>")
            for size in tool.SIZES:
                self.write(self.system / f"nozaos/icon-tiles/{theme}/{size}.svg",
                           (SHARE / f"nozaos/icon-tiles/{theme}/{size}.svg").read_text(encoding="utf-8"))
        self.calls = []
        for name, value in {"SYSTEM": self.system, "HOME_DATA": self.home, "FRAMES": self.system / "nozaos/icon-tiles",
                            "ELSEWHERE": [self.home, self.store]}.items():
            patch = mock.patch.object(tool, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(tool.subprocess, "run", lambda command, **_: self.calls.append(command))
        patch.start()
        self.addCleanup(patch.stop)
        patch = mock.patch("builtins.print")
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())

    def app(self, place, icon, data=None, size="128x128", ending="png", more=""):
        self.write(place / f"applications/{icon.replace('/', '_')}.desktop",
                   f"[Desktop Entry]\nType=Application\nName=An app\nIcon={icon}\n{more}\n[Desktop Action new]\nIcon=another\n")
        if data is not None:
            self.write(place / f"icons/hicolor/{size}/apps/{icon}.{ending}", data)

    def names(self, top, theme="NozaOS-minimal"):
        return sorted(str(path.relative_to(top / "icons" / theme / "tiles")) for path in (top / "icons" / theme).glob("tiles/*/*"))

    def read(self, name, top=None, theme="NozaOS-minimal"):
        return ElementTree.fromstring(((top or self.system) / "icons" / theme / "tiles" / name).read_text(encoding="utf-8"))

    def test_an_app_nozaos_does_not_draw_gets_both_sizes_in_both_sets(self):
        self.app(self.system, "firefox", png(128))
        self.assertEqual(tool.main(["--system"]), 0)
        for theme in tool.SETS:
            self.assertEqual(self.names(self.system, theme), ["scalable/firefox.svg", "small/firefox.svg"])

    def test_the_logo_is_the_maker_s_own_unchanged_and_in_the_middle(self):
        data = png(128)
        self.app(self.system, "firefox", data)
        tool.main(["--system"])
        for size, side in (("scalable", 37), ("small", 44)):
            image = self.read(f"{size}/firefox.svg").find(IMAGE)
            text = image.get(f"{{{tool.XLINK}}}href").partition("base64,")[2]
            self.assertEqual(base64.b64decode(text), data)
            place = [float(image.get(key)) for key in ("x", "y", "width", "height")]
            self.assertEqual(place, [(64 - side) / 2] * 2 + [side] * 2)

    def test_a_picture_of_the_right_size_is_taken(self):
        self.app(self.system, "firefox", png(512), "512x512")
        for side in (16, 32, 64, 256):
            self.write(self.system / f"icons/hicolor/{side}x{side}/apps/firefox.png", png(side))
        tool.main(["--system"])
        for size, wanted in (("scalable", 64), ("small", 32)):
            text = self.read(f"{size}/firefox.svg").find(IMAGE).get(f"{{{tool.XLINK}}}href").partition("base64,")[2]
            self.assertEqual(tool.png_size(base64.b64decode(text)), (wanted, wanted))

    def test_a_drawing_is_scaled_into_the_square(self):
        for name, data in (("plain", DRAWING.format(box="0 0 100 100").encode()),
                           ("packed", gzip.compress(DRAWING.format(box="0 0 100 100").encode()))):
            self.app(self.system, name, data, "scalable", "svg")
        self.app(self.system, "wide", DRAWING.format(box="10 0 200 100"), "scalable", "svg")
        tool.main(["--system"])
        for name in ("plain", "packed"):
            group = self.read(f"scalable/{name}.svg").find(f"{GROUP}/{GROUP}")
            self.assertEqual(group.get("transform"), "translate(13.5 13.5) scale(0.37)")
            self.assertEqual(group.get("fill"), "red")
            self.assertEqual([part.tag.partition("}")[2] for part in group], ["circle"])
        self.assertEqual(self.read("scalable/wide.svg").find(f"{GROUP}/{GROUP}").get("transform"), "translate(11.65 22.75) scale(0.185)")

    def test_what_lies_beside_a_drawing_s_page_is_cut_off(self):
        """Wine keeps the smaller sizes of its pictures there."""
        inside = tool.from_drawing(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="8 8 256 256"><rect x="272" y="220" '
                                   b'width="48" height="48"/></svg>', 12, 40)
        root = ElementTree.fromstring(f'<svg xmlns="{tool.SVG}">{inside}</svg>')
        page = root.find(f"{{{tool.SVG}}}mask")[0]
        self.assertEqual([float(page.get(key)) for key in ("x", "y", "width", "height")], [12, 12, 40, 40])
        self.assertEqual(root.find(GROUP).get("mask"), "url(#nozaos-page)")

    def test_what_gets_no_tile(self):
        self.app(self.system, "systemsettings", png(128))  # NozaOS has a drawing
        self.app(self.system, "a-settings-page", png(128), more="NoDisplay=true")
        self.app(self.system, "for-gnome", png(128), more="OnlyShowIn=GNOME;")
        self.app(self.system, "/home/me/site.png")
        self.app(self.system, "no-picture-anywhere")
        self.app(self.system, "broken", b"<svg this is no drawing", "scalable", "svg")
        self.app(self.system, "empty", png(128)[:8] + b"\0" * 20)
        tool.main(["--system"])
        self.assertEqual(self.names(self.system), [])

    def test_an_app_from_the_store_gets_its_tile_in_the_account(self):
        self.app(self.system, "firefox", png(128))
        tool.main(["--system"])
        self.app(self.store, "org.example.Send", png(512), "512x512")
        self.app(self.home, "firefox")
        tool.main([])
        self.assertEqual(self.names(self.home), ["scalable/org.example.Send.svg", "small/org.example.Send.svg"])
        self.assertEqual(self.names(self.system), ["scalable/firefox.svg", "small/firefox.svg"])

    def test_the_desktop_is_told_only_when_something_changed(self):
        self.app(self.store, "org.example.Send", png(128))
        tool.main([])
        self.assertEqual(len(self.calls), 6)
        tool.main([])
        self.assertEqual(len(self.calls), 6)

    def test_a_removed_app_takes_its_tile_along(self):
        self.app(self.store, "org.example.Send", png(128))
        tool.main([])
        (self.store / "applications/org.example.Send.desktop").unlink()
        tool.main([])
        self.assertEqual(self.names(self.home), [])
        self.assertEqual(len(self.calls), 12)


    def test_an_app_removed_while_it_works_is_noticed(self):
        self.app(self.store, "org.example.Send", png(128))
        real, removed = tool.put, []

        def put(folder, made):
            changed = real(folder, made)
            if not removed:
                removed.append((self.store / "applications/org.example.Send.desktop").unlink())
            return changed

        with mock.patch.object(tool, "put", put):
            tool.main([])
        self.assertEqual(self.names(self.home), [])


class AsShipped(unittest.TestCase):
    def test_the_sets_know_the_folder(self):
        for theme in tool.SETS:
            index = (SHARE / f"icons/{theme}/index.theme").read_text(encoding="utf-8")
            for size in tool.SIZES:
                self.assertIn(f"tiles/{size}", index.partition("Directories=")[2].partition("\n")[0].split(","))
                self.assertIn(f"\n[tiles/{size}]\n", index)
                self.assertEqual((SHARE / f"nozaos/icon-tiles/{theme}/{size}.svg").read_text(encoding="utf-8").count("<!-- logo "), 1)

    def test_nozaos_s_own_apps_are_tiles_in_the_minimal_look(self):
        """Not the picture of a thing, such as a computer or a folder, which
        has no tile there. A name with no picture gets its tile on the PC."""
        drawn = {part: {path.stem for path in (SHARE / f"icons/NozaOS-minimal/{part}/scalable").glob("*.svg")}
                 for part in ("apps", "places", "devices", "mimetypes")}
        things = (drawn["places"] | drawn["devices"] | drawn["mimetypes"]) - drawn["apps"]
        self.assertIn("computer", things)
        for path in sorted((SHARE / "applications").glob("*.desktop")):
            app = tool.entry(path)
            if tool.shown(app):
                with self.subTest(app=path.name):
                    self.assertNotIn(app["Icon"], things)

    def test_it_runs_at_sign_in_and_after_an_install(self):
        self.assertTrue((USER / "graphical-session.target.wants/nozaos-icon-tiles.service").exists())
        self.assertTrue((USER / "paths.target.wants/nozaos-icon-tiles.path").exists())


if __name__ == "__main__":
    unittest.main()
