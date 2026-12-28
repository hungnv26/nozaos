"""Tests for /usr/bin/nozaos-look (change plan 21h): what happens to the
desktop's files when the look changes, there and back, and when it fails.

No desktop is needed: the programs it would call are replaced. That the
desktop then shows the right bars is checked on a booted system, in
.github/scripts/vm-checks.sh. Run from the top of the repo:

    python3 -m unittest discover -s tests/look -v
"""

import importlib.machinery
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
SHARE = REPO / "system_files/usr/share"

loader = importlib.machinery.SourceFileLoader("nozaos_look", str(REPO / "system_files/usr/bin/nozaos-look"))
look = importlib.util.module_from_spec(importlib.util.spec_from_loader("nozaos_look", loader))
with mock.patch.dict(os.environ):
    loader.exec_module(look)

# A desktop (1) and a taskbar (2) with a pinned app of the person's own and a
# tray whose icons are kept inside it.
DESKTOP = """[ActionPlugins][0]
RightButton;NoModifier=org.kde.contextmenu

[Containments][1]
lastScreen=0
plugin=org.kde.plasma.folder
wallpaperplugin=org.kde.image

[Containments][2]
location=4
plugin=org.kde.panel

[Containments][2][Applets][4]
plugin=org.nozaos.startmenu

[Containments][2][Applets][4][Shortcuts]
global=Alt+F1

[Containments][2][Applets][6]
plugin=org.kde.plasma.icontasks

[Containments][2][Applets][6][Configuration][General]
launchers=preferred://browser,applications:org.example.mine.desktop

[Containments][2][Applets][8]
plugin=org.kde.plasma.systemtray

[Containments][2][Applets][8][Applets][20]
plugin=org.kde.plasma.notifications

[Containments][2][Applets][8][Applets][20][Shortcuts]
global=Meta+N

[Containments][2][General]
AppletOrder=4;6;8

[ScreenMapping]
screenMapping=
"""
VIEWS = """[PlasmaViews][Panel 2]
floating=1

[PlasmaViews][Panel 2][Defaults]
thickness=44

[Updates]
performed=one,two
"""
DOCK = """
[Containments][{0}]
location=3
plugin=org.kde.panel

[Containments][{0}][Applets][{1}]
plugin=org.nozaos.logomenu
"""


def groups(text):
    return look.read_groups(text)


def as_set(text):
    return {(name, tuple(lines)) for name, lines in groups(text)}


class Files(unittest.TestCase):
    def test_a_file_comes_back_as_it_was_read(self):
        self.assertEqual(look.write_groups(groups(DESKTOP)).strip(), DESKTOP.strip())

    def test_values_that_look_like_groups_or_hold_equals_signs_survive(self):
        text = "[A][b c]\nkey=x=y\nlist=[1]\n\n[A]\nurl=file:///a%20b\n"
        self.assertEqual(look.write_groups(groups(text)).strip(), text.strip())

    def test_the_bars_are_taken_out_whole_and_nothing_else(self):
        rest, views, kept = look.take_out(groups(DESKTOP), groups(VIEWS))
        self.assertEqual({name[:2] for name, _ in kept["bars"]}, {("Containments", "2")})
        self.assertEqual(len(rest) + len(kept["bars"]), len(groups(DESKTOP)))
        self.assertFalse([name for name, _ in rest if name[:2] == ("Containments", "2")])
        self.assertEqual([name for name, _ in views], [("Updates",)])
        self.assertEqual(len(kept["views"]), 2)

    def test_a_tray_kept_next_to_its_bar_goes_along(self):
        text = DESKTOP + "\n[Containments][9]\nplugin=org.kde.plasma.private.systemtray\n"
        text = text.replace("[Containments][2][Applets][8]\n", "[Containments][2][Applets][8]\nSystrayContainmentId=9\n", 1)
        _, _, kept = look.take_out(groups(text), [])
        self.assertIn(("Containments", "9"), [name for name, _ in kept["bars"]])

    def test_keys_of_the_bars_widgets(self):
        _, _, kept = look.take_out(groups(DESKTOP), [])
        self.assertEqual(look.widget_keys(kept), ["activate widget 4", "activate widget 20"])


class WinN(unittest.TestCase):
    def test_bars_without_the_key_get_it_once(self):
        bars = look.take_out(groups(DESKTOP), [])[2]["bars"]
        self.assertEqual(look.with_win_n(bars), bars)
        without = [(name, lines) for name, lines in bars if lines != ["global=Meta+N"]]
        self.assertEqual(look.with_win_n(without), bars)

    def test_a_key_the_person_emptied_stays_empty(self):
        bars = look.take_out(groups(DESKTOP.replace("Meta+N", "")), [])[2]["bars"]
        self.assertEqual(look.with_win_n(bars), bars)


class Numbers(unittest.TestCase):
    def kept(self):
        return look.take_out(groups(DESKTOP), groups(VIEWS))[2]

    def test_free_numbers_stay(self):
        self.assertEqual(look.renumber(self.kept(), {1, 30}), self.kept())

    def test_taken_numbers_are_changed_everywhere(self):
        kept = look.renumber(self.kept(), {1, 6, 40})
        used = look.numbers(kept["bars"])
        self.assertFalse(used & {1, 6, 40})
        self.assertEqual(len(used), len(look.numbers(self.kept()["bars"])))
        text = look.write_groups(kept["bars"])
        order = re.search(r"AppletOrder=(.*)", text).group(1).split(";")
        # The order still names the same widgets, in the same order.
        names = [re.search(rf"\[Applets\]\[{number}\]\nplugin=(\S+)", text).group(1) for number in order]
        self.assertEqual(names, ["org.nozaos.startmenu", "org.kde.plasma.icontasks", "org.kde.plasma.systemtray"])
        bar = re.search(r"^\[Containments\]\[(\d+)\]$", text, re.M).group(1)
        self.assertEqual({name[1] for name, _ in kept["views"]}, {f"Panel {bar}"})
        self.assertIn("applications:org.example.mine.desktop", text)


class Wallpaper(unittest.TestCase):
    WHERE = ("Containments", "1", "Wallpaper", "org.kde.image", "General")

    def after(self, image=None, new="minimal"):
        text = DESKTOP
        if image is not None:
            text += f"\n[Containments][1][Wallpaper][org.kde.image][General]\nImage={image}\nFillMode=2\n"
        return dict(look.change_wallpaper(groups(text), new)).get(self.WHERE)

    def test_the_own_wallpaper_is_exchanged(self):
        wanted = "Image=file:///usr/share/wallpapers/NozaOS-minimal/"
        for image in (None, "file:///usr/share/wallpapers/NozaOS/", "/usr/share/wallpapers/NozaOS/contents/images/3840x2160.jpg"):
            self.assertIn(wanted, self.after(image), image)
        self.assertIn("Image=file:///usr/share/wallpapers/NozaOS/", self.after("file:///usr/share/wallpapers/NozaOS-minimal/", "nozaos"))

    def test_a_chosen_wallpaper_stays(self):
        for image in ("file:///home/me/Pictures/cat.jpg", "/usr/share/wallpapers/Next/", "file:///usr/share/wallpapers/NozaOSX/"):
            self.assertEqual(self.after(image), [f"Image={image}", "FillMode=2"])

    def test_a_desktop_that_shows_no_picture_is_left_alone(self):
        text = DESKTOP.replace("wallpaperplugin=org.kde.image", "wallpaperplugin=org.kde.color")
        self.assertEqual(look.change_wallpaper(groups(text), "minimal"), groups(text))


class There(unittest.TestCase):
    """The whole change, with the programs replaced."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = pathlib.Path(folder.name)
        (self.config / look.BARS).write_text(DESKTOP, encoding="utf-8")
        (self.config / look.VIEWS).write_text(VIEWS, encoding="utf-8")
        (self.config / "kwinrc").write_text("[Plugins]\nblurEnabled=true\n", encoding="utf-8")
        (self.config / "kdeglobals").write_text("[General]\nAccentColor=1,2,3\n", encoding="utf-8")
        self.calls = []
        self.fails = ""
        self.widgets = [{"org.nozaos.startmenu"}, look.MUST_HAVE["minimal"]]
        for name, instead in (
                ("CONFIG", self.config), ("HOME", self.config / "nozaos-look"), ("run", self.run_program),
                ("read_setting", self.read), ("write_setting", self.write), ("ask_desktop", self.ask),
                ("stop_desktop", lambda: self.calls.append("stop")), ("start_desktop", lambda: self.calls.append("start")),
                ("widgets_on_bars", lambda wait=0: self.widgets.pop(0) if len(self.widgets) > 1 else self.widgets[0])):
            patch = mock.patch.object(look, name, instead)
            patch.start()
            self.addCleanup(patch.stop)

    def run_program(self, *command, **_named):
        self.calls.append(" ".join(command))
        if self.fails and self.fails in command:
            self.fails = ""
            raise look.Failed("it broke")
        return "Version=262" if command[:3] == ("systemctl", "--user", "show") else ""

    def read(self, file, group, key):
        text = (self.config / file).read_text(encoding="utf-8")
        return look.value(dict(groups(text)).get(tuple(group), []), key) or ""

    def write(self, file, group, key, text):
        path = self.config / file
        whole = look.without(groups(path.read_text(encoding="utf-8")), group, key)
        names = [name for name, _ in whole]
        if tuple(group) not in names:
            whole.append((tuple(group), []))
        path.write_text(look.write_groups([(name, [*lines, f"{key}={text}"] if name == tuple(group) else lines)
                                           for name, lines in whole]), encoding="utf-8")

    def ask(self, script):
        if "loadTemplate" in script:
            self.calls.append(script)
            with open(self.config / look.BARS, "a", encoding="utf-8") as file:
                file.write(DOCK.format(2, 4) if "minimal" in script else
                           "[Containments][2]\nplugin=org.kde.panel\n\n[Containments][2][Applets][4]\nplugin=org.nozaos.startmenu\n")
        return ""

    def text(self, name=look.BARS):
        return (self.config / name).read_text(encoding="utf-8")

    def test_there_and_back(self):
        look.change_look("nozaos", "minimal", "dark", "pine", "dark")
        self.assertIn('loadTemplate("org.nozaos.desktop.minimal")', self.calls)
        self.assertNotIn("org.nozaos.startmenu", self.text())
        self.assertIn("ButtonsOnLeft=XIA", self.text("kwinrc"))
        self.assertNotIn("AccentColor", self.text("kdeglobals"))
        self.assertIn("plasma-apply-colorscheme NozaOSMinimalDarkPine", self.calls)
        self.assertEqual(look.state()["bars"], "minimal")
        # What the person changes in the other look is kept as well.
        self.write("kwinrc", ["org.kde.kdecoration2"], "ButtonsOnLeft", "X")

        self.calls.clear()
        self.widgets = [{"org.nozaos.startmenu"}]
        look.change_look("minimal", "nozaos", "dark", "pine", "dark", "pine")
        self.assertFalse([call for call in self.calls if "loadTemplate" in call])
        self.assertLessEqual(as_set(DESKTOP), as_set(self.text()))
        self.assertNotIn("org.nozaos.logomenu", self.text())
        self.assertEqual(as_set(self.text(look.VIEWS)), as_set(VIEWS))
        self.assertNotIn("ButtonsOnLeft", self.text("kwinrc"))
        self.assertIn("plasma-apply-colorscheme --accent-color 1,2,3", self.calls)

        self.widgets = [look.MUST_HAVE["minimal"]]
        look.change_look("nozaos", "minimal", "dark", "pine", "dark")
        self.assertIn("org.nozaos.logomenu", self.text())
        self.assertIn("ButtonsOnLeft=X\n", self.text("kwinrc"))

    def check_everything_is_as_before(self):
        self.assertEqual(self.text(), DESKTOP)
        self.assertEqual(self.text(look.VIEWS), VIEWS)
        self.assertIn("AccentColor=1,2,3", self.text("kdeglobals"))
        self.assertNotIn("ButtonsOnLeft", self.text("kwinrc"))
        self.assertEqual(look.state()["bars"], "nozaos")
        self.assertFalse((look.HOME / "nozaos.json").exists())

    def test_bars_that_do_not_come_up_put_everything_back(self):
        self.widgets = [set()]
        with self.assertRaisesRegex(look.Failed, "everything is as it was"):
            look.change_look("nozaos", "minimal", "dark", "blue", "light")
        self.check_everything_is_as_before()
        self.assertEqual(self.calls.count("start"), 2)
        # Back to light, although dark was asked for together with the look.
        self.assertIn("plasma-apply-lookandfeel --apply org.nozaos.light.desktop", self.calls)

    def test_a_desktop_that_does_not_start_puts_everything_back(self):
        self.widgets = [None]
        with self.assertRaises(look.Failed):
            look.change_look("nozaos", "minimal", "dark", "blue", "light")
        self.check_everything_is_as_before()

    def test_a_theme_that_cannot_be_applied_leaves_the_desktop_running(self):
        self.fails = "plasma-apply-lookandfeel"
        with self.assertRaises(look.Failed):
            look.change_look("nozaos", "minimal", "dark", "blue", "light")
        self.assertNotIn("stop", self.calls)
        self.check_everything_is_as_before()


class OtherPage(There):
    """KDE's own theme page can exchange the bars as well, and says nothing to
    nozaos-look (found 2026-12-26 on the X280: Standard with the dock)."""

    test_there_and_back = test_bars_that_do_not_come_up_put_everything_back = None
    test_a_desktop_that_does_not_start_puts_everything_back = None
    test_a_theme_that_cannot_be_applied_leaves_the_desktop_running = None

    def setUp(self):
        super().setUp()
        self.standard = self.text()
        (self.config / look.BARS).write_text(
            DESKTOP[:DESKTOP.index("[Containments][2]\n")] + DOCK.format(148, 149), encoding="utf-8")

    def test_it_goes_by_the_bars_that_are_there(self):
        self.assertEqual(look.state()["bars"], "nozaos")
        self.assertEqual(look.current()[0], "minimal")
        (self.config / look.BARS).write_text(self.standard, encoding="utf-8")
        look.keep_state(bars="minimal")
        self.assertEqual(look.current()[0], "nozaos")

    def test_bars_nobody_can_tell_leave_it_to_what_was_written_down(self):
        look.keep_state(bars="minimal")
        for text in ("", self.standard + DOCK.format(148, 149), self.standard.replace("org.nozaos.startmenu", "x")):
            (self.config / look.BARS).write_text(text, encoding="utf-8")
            self.assertEqual(look.current()[0], "minimal")
        (self.config / look.BARS).unlink()
        self.assertEqual(look.current()[0], "minimal")

    def test_back_to_standard_brings_the_taskbar(self):
        self.widgets = [{"org.nozaos.startmenu"}]
        with mock.patch("builtins.print"):
            look.set_look(["nozaos", "light"])
        self.assertNotIn("org.nozaos.logomenu", self.text())
        self.assertIn('loadTemplate("org.nozaos.desktop.taskbar")', self.calls)
        self.assertIn("org.nozaos.logomenu", (look.HOME / "minimal.json").read_text(encoding="utf-8"))

    def test_setting_the_look_that_is_there_writes_it_down(self):
        with mock.patch("builtins.print"):
            look.set_look(["minimal"])
        self.assertNotIn("stop", self.calls)
        self.assertEqual(look.state()["bars"], "minimal")

    def test_bars_that_changed_a_moment_ago_are_not_put_away_as_the_old_ones(self):
        self.widgets = [look.MUST_HAVE["minimal"]]
        look.change_look("nozaos", "minimal", "light", "blue", "light")
        self.assertFalse((look.HOME / "nozaos.json").exists())
        self.assertFalse([call for call in self.calls if "loadTemplate" in call])
        self.assertEqual(self.text().count("org.nozaos.logomenu"), 1)


class Followed(There):
    """A theme picked on the first page of Settings."""

    test_there_and_back = test_bars_that_do_not_come_up_put_everything_back = None
    test_a_desktop_that_does_not_start_puts_everything_back = None
    test_a_theme_that_cannot_be_applied_leaves_the_desktop_running = None

    def setUp(self):
        super().setUp()
        self.widgets = [look.MUST_HAVE["minimal"]]

    def pick(self, package):
        self.write("kdeglobals", ["KDE"], "LookAndFeelPackage", package)
        look.follow()

    def test_the_other_looks_theme_brings_its_bars(self):
        self.pick("org.nozaos.minimal.dark.desktop")
        self.assertIn("org.nozaos.logomenu", self.text())
        self.assertEqual(look.state()["bars"], "minimal")
        self.assertIn("org.example.mine", (look.HOME / "nozaos.json").read_text(encoding="utf-8"))
        self.assertEqual(self.calls.count("stop"), 1)

    def test_a_theme_of_the_same_look_or_of_somebody_else_leaves_the_bars(self):
        for package in ("org.nozaos.dark.desktop", "org.example.theme"):
            self.pick(package)
        self.assertNotIn("stop", self.calls)
        self.assertEqual(self.text(), DESKTOP)

    def test_bars_mixed_by_hand_are_left_alone(self):
        look.keep_state(bars="minimal")
        self.pick("org.nozaos.minimal.dark.desktop")
        self.assertNotIn("stop", self.calls)
        self.assertEqual(self.text(), DESKTOP)


class Fenced(Followed):
    """Asked for by a command that may not stop and start the desktop, as the
    assistant's: the service makes the change."""

    test_the_other_looks_theme_brings_its_bars = test_bars_mixed_by_hand_are_left_alone = None
    test_a_theme_of_the_same_look_or_of_somebody_else_leaves_the_bars = None

    def setUp(self):
        super().setUp()
        self.may, self.service, self.let_go = False, True, []
        patch = mock.patch.object(look, "ACCENTS", SHARE / "nozaos/accents.json")
        patch.start()
        self.addCleanup(patch.stop)

    def run_program(self, *command, **named):
        if command[:3] == ("systemctl", "--user", "show"):
            return "Version=262" if self.may else ""  # an error, there
        if command[0] == "plasma-apply-lookandfeel" and self.service and self.let_go:
            self.service = False  # the change itself applies the theme once more
            self.pick(command[2])
        return super().run_program(*command, **named)

    def test_the_service_makes_the_change_with_the_accent_asked_for(self):
        look.set_look(["minimal", "light", "pine"], lambda: self.let_go.append(1))
        self.assertEqual(self.let_go, [1])
        self.assertEqual(look.state()["bars"], "minimal")
        self.assertEqual(look.current(), ("minimal", "light", "pine"))
        self.assertIn("plasma-apply-colorscheme NozaOSMinimalLightPine", self.calls)
        self.assertEqual(self.calls.count("stop"), 1)

    def test_when_the_service_does_nothing_it_says_so(self):
        self.service = False
        with self.assertRaisesRegex(look.Failed, "not changed"):
            look.leave_to_service("minimal", "light", "pine", "blue", lambda: None, wait=0)
        self.assertEqual(look.state()["accent"], "blue")
        self.assertEqual(self.text(), DESKTOP)

    def test_who_may_does_it_directly(self):
        self.may = True
        look.set_look(["minimal"], lambda: self.let_go.append(1))
        self.assertEqual(self.let_go, [])
        self.assertEqual(look.state()["bars"], "minimal")


class SlowPc(There):
    """See-through bars on a PC without a graphics chip (21j)."""

    test_there_and_back = test_bars_that_do_not_come_up_put_everything_back = None
    test_a_desktop_that_does_not_start_puts_everything_back = None
    test_a_theme_that_cannot_be_applied_leaves_the_desktop_running = None
    renderer = "OpenGL renderer string: llvmpipe (LLVM 21, 256 bits)"

    def setUp(self):
        super().setUp()
        (self.config / "kwinrc").write_text("[Windows]\nPlacement=Centered\n", encoding="utf-8")

    def run_program(self, *command, **_named):
        super().run_program(*command)
        return f's "KWin\\n{self.renderer}\\nX"' if "supportInformation" in command else ""

    def test_plain_in_minimal_and_as_before_after_it(self):
        look.plain_on_slow_pc("minimal")
        self.assertIn("blurEnabled=false", self.text("kwinrc"))
        look.plain_on_slow_pc("nozaos")
        self.assertNotIn("blurEnabled", self.text("kwinrc"))

    def test_a_choice_of_the_persons_own_stays(self):
        self.write("kwinrc", ["Plugins"], "blurEnabled", "true")
        look.plain_on_slow_pc("minimal")
        self.assertIn("blurEnabled=true", self.text("kwinrc"))
        look.plain_on_slow_pc("nozaos")
        self.assertIn("blurEnabled=true", self.text("kwinrc"))

    def test_a_graphics_chip_keeps_them_see_through(self):
        self.renderer = "OpenGL renderer string: Mesa Intel(R) UHD Graphics 620"
        look.plain_on_slow_pc("minimal")
        self.assertNotIn("blurEnabled", self.text("kwinrc"))


class Shipped(unittest.TestCase):
    """The parts the program names are in the image."""

    def test_themes_layouts_and_wallpapers(self):
        for name in look.PACKAGES.values():
            package = SHARE / "plasma/look-and-feel" / name
            for part in ("metadata.json", "contents/defaults", "contents/previews/preview.png"):
                self.assertTrue((package / part).is_file(), f"{name}: {part}")
        for (which, _), name in look.PACKAGES.items():
            defaults = (SHARE / "plasma/look-and-feel" / name / "contents/defaults").read_text(encoding="utf-8")
            buttons = {"nozaos": ("M", "IAX"), "minimal": ("XIA", "")}[which]
            self.assertIn(f"ButtonsOnLeft={buttons[0]}\nButtonsOnRight={buttons[1]}\n", defaults)
        for which, name in look.TEMPLATES.items():
            layout = (SHARE / "plasma/layout-templates" / name / "contents/layout.js").read_text(encoding="utf-8")
            for widget in look.MUST_HAVE[which]:
                self.assertIn(widget, layout)
        for folder in look.WALLPAPERS.values():
            self.assertTrue((REPO / "system_files" / folder.lstrip("/") / "metadata.json").is_file())

    def test_every_accent_has_its_colours(self):
        accents = json.loads((SHARE / "nozaos/accents.json").read_text(encoding="utf-8"))
        self.assertIn("blue", accents)
        page = (REPO / "settings_pages/look/ui/main.qml").read_text(encoding="utf-8")
        for name, accent in accents.items():
            ending = "" if name == "blue" else name.capitalize()
            for mode in ("light", "dark"):
                scheme = f"NozaOSMinimal{mode.capitalize()}{ending}"
                text = (SHARE / "color-schemes" / f"{scheme}.colors").read_text(encoding="utf-8")
                self.assertIn(f"ColorScheme={scheme}\n", text)
                self.assertRegex(page, rf'name: "{name}".*{mode}: "{accent[mode]}"')

    def test_the_program_says_how_it_is_used(self):
        done = subprocess.run([str(REPO / "system_files/usr/bin/nozaos-look")], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 2)
        self.assertIn("nozaos-look set WORD", done.stderr)


if __name__ == "__main__":
    unittest.main()
