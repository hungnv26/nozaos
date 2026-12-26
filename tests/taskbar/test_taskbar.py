"""Tests for the taskbar (change plan 15c): the layout a new account gets,
the step that brings an older account in line with it, and which apps the
All apps grid shows for what is typed.

Nothing is built and no desktop is needed. The scripts are the real ones
(layout.js, the script inside nozaos-user-updates, the menus' match.js);
they run in Qt's own JavaScript, the one Plasma runs them in, against a
stand-in for the desktop (fake_desktop.js). That shows what the scripts ask
of the desktop, not that the desktop does it: the check on a booted system
is in .github/scripts/vm-checks.sh.

They need Qt's "qml" tool (Fedora: qt6-qtdeclarative-devel, the package
that also has qmllint). Run them from the top of the repo:

    python3 -m unittest discover -s tests/taskbar -v
"""

import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
PLASMA = REPO / "system_files/usr/share/plasma"
LAYOUT = PLASMA / "layout-templates/org.nozaos.desktop.taskbar/contents/layout.js"
WIDGET = PLASMA / "plasmoids/org.nozaos.allapps"
# What the All apps popup and the start menu share.
MENUS = REPO / "system_files/usr/lib64/qt6/qml/org/nozaos/menus"
STEPS = REPO / "system_files/usr/libexec/nozaos-user-updates"
SWITCH = REPO / "system_files/usr/bin/nozaos-taskbar"
ICONS = REPO / "system_files/usr/share/icons"
PO = REPO / "translations/vi/own/plasma_applet_org.nozaos.allapps.po"

START, SEARCH, ALL_APPS, ASSISTANT, TASKS = (
    "org.nozaos.startmenu",
    "org.kde.milou",
    "org.nozaos.allapps",
    "org.nozaos.assistant",
    "org.kde.plasma.icontasks",
)
SPACER, TRAY, CLOCK = "org.kde.plasma.panelspacer", "org.kde.plasma.systemtray", "org.kde.plasma.digitalclock"

# What the layout pinned until 15c: Files, the browser, Settings and Task
# Manager. The step may take these away, and nothing else.
OLD_PINS = (
    "preferred://filemanager,preferred://browser,"
    "applications:systemsettings.desktop,applications:org.kde.plasma-systemmonitor.desktop"
)


def qml_tool():
    for name in ("qml-qt6", "qml6", "/usr/lib64/qt6/bin/qml", "/usr/lib/qt6/bin/qml", "qml"):
        found = shutil.which(name)
        if found:
            return found
    return None


def run_qml(files):
    """Runs run.qml out of the given files; returns what it reported."""
    tool = qml_tool()
    if tool is None:
        raise AssertionError("Qt's qml tool is not installed (Fedora: qt6-qtdeclarative-devel)")
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            pathlib.Path(folder, name).write_text(text, encoding="utf-8")
        # Without the first setting Qt writes to the system log, not to us.
        environment = dict(os.environ, QT_FORCE_STDERR_LOGGING="1", QT_QPA_PLATFORM="offscreen")
        done = subprocess.run(
            [tool, "-a", "core", "run.qml"], cwd=folder, env=environment, capture_output=True, text=True, timeout=60, check=False
        )
    for line in done.stderr.splitlines():
        if "RESULT " in line:
            return json.loads(line.split("RESULT ", 1)[1])
    raise AssertionError(f"the script did not finish:\n{done.stderr}")


RUN_QML = """import QtQml
import "{module}" as Script
QtObject {{
    Component.onCompleted: {{
        try {{
            console.warn("RESULT " + JSON.stringify(Script.run()))
        }} catch (error) {{
            console.warn("FAILED " + error)
        }}
        Qt.quit()
    }}
}}
"""


def on_a_desktop(script, panels):
    """Runs one of the desktop scripts against a stand-in desktop that starts
    with the given panels. Returns what it printed and the panels after."""
    harness = "\n".join(
        [
            "function run() {",
            "var printed = []",
            "function print(text) { printed.push(String(text)) }",
            (HERE / "fake_desktop.js").read_text(encoding="utf-8"),
            f"var desktop = makeDesktop({json.dumps(panels)})",
            "function panels() { return desktop.panels }",
            "function Panel() { return desktop.newPanel() }",
            script,
            "return { printed: printed.join(''), panels: desktop.describe() }",
            "}",
        ]
    )
    return run_qml({"harness.js": harness, "run.qml": RUN_QML.format(module="harness.js")})


def the_step():
    """The script the "tidy taskbar" step hands to the desktop."""
    source = STEPS.read_text(encoding="utf-8")
    found = re.search(r"^tidy_taskbar\(\) \{\n.*?script='\n(.*?)\n    '\n", source, re.S | re.M)
    if found is None:
        raise AssertionError("no script in tidy_taskbar() of nozaos-user-updates")
    return found.group(1)


def taskbar(*types, pins=None):
    """A panel with these widgets; `pins` is what its task list has pinned
    (None: never written, as on a taskbar NozaOS did not make)."""
    widgets = []
    for kind in types:
        widget = {"type": kind}
        if kind == TASKS and pins is not None:
            widget["settings"] = {"General": {"launchers": pins}}
        widgets.append(widget)
    return {"widgets": widgets}


def before_15c(pins=OLD_PINS):
    return taskbar(SPACER, START, SEARCH, ASSISTANT, TASKS, SPACER, TRAY, CLOCK, pins=pins)


def pins_of(panel):
    place = panel["order"].index(TASKS)
    return panel["settings"][place].get("General", {}).get("launchers")


class TheLayoutOfANewAccount(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = on_a_desktop(LAYOUT.read_text(encoding="utf-8"), [])
        cls.panel = cls.result["panels"][0]

    def test_one_taskbar(self):
        self.assertEqual(len(self.result["panels"]), 1)

    def test_the_all_apps_button_is_right_after_start(self):
        order = self.panel["order"]
        self.assertEqual(order.count(ALL_APPS), 1)
        self.assertEqual(order.index(ALL_APPS), order.index(START) + 1, order)

    def test_there_is_no_search_button(self):
        self.assertNotIn(SEARCH, self.panel["order"])

    def test_the_rest_keeps_its_order(self):
        order = [kind for kind in self.panel["order"] if kind in (START, SEARCH, ALL_APPS, ASSISTANT, TASKS, TRAY, CLOCK)]
        self.assertEqual(order, [START, ALL_APPS, ASSISTANT, TASKS, TRAY, CLOCK])

    def test_nothing_is_pinned(self):
        # Written, and empty: left unwritten, the task list pins four apps
        # of its own.
        self.assertEqual(pins_of(self.panel), "")

    def test_the_button_has_no_key(self):
        place = self.panel["order"].index(ALL_APPS)
        self.assertEqual(self.panel["settings"][place], {})

    def test_no_app_is_named_in_the_layout(self):
        text = LAYOUT.read_text(encoding="utf-8")
        self.assertNotRegex(text, r"preferred://|applications:")


class TheStepForOlderAccounts(unittest.TestCase):
    def test_the_old_default_gets_the_button_and_loses_its_pins(self):
        result = on_a_desktop(the_step(), [before_15c()])
        panel = result["panels"][0]
        self.assertEqual(panel["order"], [SPACER, START, SEARCH, ALL_APPS, ASSISTANT, TASKS, SPACER, TRAY, CLOCK])
        self.assertEqual(pins_of(panel), "")
        self.assertIn("taskbars 1 buttons added 1 pins cleared 1", result["printed"])
        # The running task list is told, so the pins go without a restart.
        self.assertEqual(panel["reloads"][panel["order"].index(TASKS)], 1)

    def test_a_list_somebody_changed_is_kept(self):
        for mine in (
            "preferred://filemanager,preferred://browser",  # two taken off
            OLD_PINS + ",applications:org.kde.kcalc.desktop",  # one added
            ",".join(reversed(OLD_PINS.split(","))),  # the same four, moved
            "",  # all taken off
        ):
            with self.subTest(pins=mine):
                result = on_a_desktop(the_step(), [before_15c(pins=mine)])
                panel = result["panels"][0]
                self.assertEqual(pins_of(panel), mine)
                self.assertEqual(panel["order"].index(ALL_APPS), panel["order"].index(SEARCH) + 1)
                self.assertIn("buttons added 1 pins cleared 0", result["printed"])

    def test_a_new_account_is_left_as_it_is(self):
        new = taskbar(SPACER, START, SEARCH, ALL_APPS, ASSISTANT, TASKS, SPACER, TRAY, CLOCK, pins="")
        result = on_a_desktop(the_step(), [new])
        panel = result["panels"][0]
        self.assertEqual(panel["order"], [SPACER, START, SEARCH, ALL_APPS, ASSISTANT, TASKS, SPACER, TRAY, CLOCK])
        self.assertEqual(pins_of(panel), "")
        self.assertIn("taskbars 1 buttons added 0 pins cleared 0", result["printed"])

    def test_a_button_somebody_moved_stays_where_it_is(self):
        moved = taskbar(SPACER, START, SEARCH, ASSISTANT, TASKS, ALL_APPS, SPACER, TRAY, CLOCK, pins="")
        panel = on_a_desktop(the_step(), [moved])["panels"][0]
        self.assertEqual(panel["order"], [SPACER, START, SEARCH, ASSISTANT, TASKS, ALL_APPS, SPACER, TRAY, CLOCK])

    def test_twice_is_the_same_as_once(self):
        script = the_step()
        once = on_a_desktop(script, [before_15c()])["panels"]
        twice = on_a_desktop(script + "\n" + script, [before_15c()])
        self.assertEqual(twice["panels"][0]["order"], once[0]["order"])
        self.assertEqual(pins_of(twice["panels"][0]), "")
        self.assertIn("buttons added 0 pins cleared 0", twice["printed"])

    def test_without_search_the_button_follows_the_start_button(self):
        panel = on_a_desktop(the_step(), [taskbar(SPACER, START, TASKS, SPACER, CLOCK, pins=OLD_PINS)])["panels"][0]
        self.assertEqual(panel["order"], [SPACER, START, ALL_APPS, TASKS, SPACER, CLOCK])

    def test_a_taskbar_without_the_start_menu_is_somebody_s_own(self):
        own = taskbar("org.kde.plasma.kickoff", SEARCH, TASKS, CLOCK, pins=OLD_PINS)
        result = on_a_desktop(the_step(), [own, before_15c()])
        theirs, ours = result["panels"]
        self.assertEqual(theirs["order"], ["org.kde.plasma.kickoff", SEARCH, TASKS, CLOCK])
        self.assertEqual(pins_of(theirs), OLD_PINS)
        self.assertIn(ALL_APPS, ours["order"])
        self.assertIn("taskbars 1 buttons added 1 pins cleared 1", result["printed"])

    def test_the_step_is_on_the_list(self):
        source = STEPS.read_text(encoding="utf-8")
        self.assertRegex(source, r"(?m)^step 2026-12-tidy-taskbar tidy_taskbar$")
        # The pins it looks for are the ones the layout used to write.
        self.assertIn(f'var oldPins = "{OLD_PINS}"', the_step())


def the_switch(what, about="search"):
    """The script nozaos-taskbar hands to the desktop."""
    start = {"search": "^", "hide": r'^\[\[ "\$1" == hide \]\] && '}[about]
    found = re.search(start + r"script='\n(.*?)\n'\n", SWITCH.read_text(encoding="utf-8"), re.S | re.M)
    if found is None:
        raise AssertionError("no script in nozaos-taskbar")
    return f'var what = "{what}"\n{found.group(1)}'


class WhenTheBarHides(unittest.TestCase):
    BAR = [SPACER, START, ALL_APPS, ASSISTANT, TASKS, SPACER, TRAY, CLOCK]
    TOP = ["org.nozaos.logomenu", SPACER, TRAY, "org.nozaos.search", CLOCK]
    DOCK = [ALL_APPS, ASSISTANT, TASKS, "org.nozaos.recyclebin"]

    def after(self, what, *panels, was="none"):
        """What it says, and how each bar hides afterwards."""
        script = (f'panels().forEach(function (panel) {{ panel.hiding = "{was}" }})\n' + the_switch(what, "hide")
                  + '\nprint(";" + panels().map(function (panel) { return panel.hiding }).join(" "))')
        return on_a_desktop(script, [taskbar(*kinds, pins="") for kinds in panels])["printed"]

    def test_each_way(self):
        for what, hiding in (("never", "none"), ("covered", "dodgewindows"), ("always", "autohide")):
            with self.subTest(what=what):
                self.assertEqual(self.after(what, self.BAR, was="autohide"), f"hide-bar {what};{hiding}")

    def test_in_the_minimal_look_it_is_the_dock(self):
        self.assertEqual(self.after("covered", self.TOP, self.DOCK), "hide-bar covered;none dodgewindows")

    def test_get_changes_nothing(self):
        self.assertEqual(self.after("get", self.BAR, was="dodgewindows"), "hide-bar covered;dodgewindows")
        self.assertEqual(self.after("get", self.BAR, was="windowsgobelow"), "hide-bar other;windowsgobelow")

    def test_somebody_s_own_bar_is_left_alone(self):
        own = ["org.kde.plasma.kickoff", TASKS, CLOCK]
        self.assertEqual(self.after("always", own), "hide-bar none;none")

    def test_a_new_dock_gives_way_and_a_new_taskbar_stays(self):
        dock = PLASMA / "layout-templates/org.nozaos.desktop.minimal/contents/layout.js"
        self.assertIn('\ndock.hiding = "dodgewindows"\n', dock.read_text(encoding="utf-8"))
        self.assertNotIn("hiding", LAYOUT.read_text(encoding="utf-8"))


class TheSearchButton(unittest.TestCase):
    WITH = [SPACER, START, SEARCH, ALL_APPS, ASSISTANT, TASKS, SPACER, TRAY, CLOCK]
    WITHOUT = [kind for kind in WITH if kind != SEARCH]

    def after(self, what, *panels):
        result = on_a_desktop(the_switch(what), [taskbar(*kinds, pins="") for kinds in panels])
        return result["printed"], [panel["order"] for panel in result["panels"]]

    def test_hide_and_show(self):
        self.assertEqual(self.after("hide", self.WITH), ("search-button hidden", [self.WITHOUT]))
        self.assertEqual(self.after("show", self.WITHOUT), ("search-button shown", [self.WITH]))

    def test_what_is_so_already_stays(self):
        self.assertEqual(self.after("hide", self.WITHOUT), ("search-button hidden", [self.WITHOUT]))
        moved = [START, ALL_APPS, SEARCH, TASKS]
        self.assertEqual(self.after("show", moved), ("search-button shown", [moved]))

    def test_get_changes_nothing(self):
        self.assertEqual(self.after("get", self.WITH), ("search-button shown", [self.WITH]))
        self.assertEqual(self.after("get", self.WITHOUT), ("search-button hidden", [self.WITHOUT]))

    def test_every_nozaos_taskbar_and_no_other(self):
        own = ["org.kde.plasma.kickoff", SEARCH, TASKS]
        self.assertEqual(self.after("hide", self.WITH, own, self.WITH), ("search-button hidden", [self.WITHOUT, own, self.WITHOUT]))
        self.assertEqual(self.after("hide", own), ("search-button none", [own]))

    def test_the_step_comes_after_the_ones_that_place_their_button(self):
        steps = re.findall(r"(?m)^step (\S+)", STEPS.read_text(encoding="utf-8"))
        mine = steps.index("2026-12-search-off-taskbar")
        self.assertGreater(mine, steps.index("2026-12-tidy-taskbar"))
        self.assertGreater(mine, steps.index("2026-12-assistant-on-taskbar"))


def ranks(cases):
    """What match.js makes of [typed, name, kind] cases."""
    module = (MENUS / "match.js").as_uri()
    harness = "\n".join(
        [
            f'.import "{module}" as Match',
            "function run() {",
            f"return {json.dumps(cases)}.map(function (one) {{ return Match.rank(Match.plain(one[0]), one[1], one[2]) }})",
            "}",
        ]
    )
    return run_qml({"harness.js": harness, "run.qml": RUN_QML.format(module="harness.js")})


class WhatTheGridShows(unittest.TestCase):
    def test_typing(self):
        cases = [
            # typed, name, kind, wanted answer (-1: not shown; 0 is best)
            ("", "Files", "File Manager", 0),
            ("fil", "Files", "File Manager", 0),
            ("FIL", "Files", "File Manager", 0),
            ("mon", "System Monitor", "", 1),
            ("office", "LibreOffice Writer", "Word Processor", 2),
            ("brow", "Firefox", "Web Browser", 3),
            ("web br", "Firefox", "Web Browser", 3),
            # Not everything that is an "application" or an "editor".
            ("ca", "Menu Editor", "Edit Applications", -1),
            ("zzq", "Files", "File Manager", -1),
            # Vietnamese without its tone marks, and with them.
            ("tep", "Tệp", "Trình quản lý tệp", 0),
            ("tệp", "Tệp", "Trình quản lý tệp", 0),
            ("may tinh", "Máy tính này", "", 0),
            ("dia", "Quản lý ổ đĩa", "", 1),
            ("đĩa", "Quản lý ổ đĩa", "", 1),
            ("cai dat", "Cài đặt", "", 0),
            # A name that is missing does not stop the search.
            ("x", None, None, -1),
        ]
        got = ranks([case[:3] for case in cases])
        for (typed, name, kind, wanted), answer in zip(cases, got):
            with self.subTest(typed=typed, name=name, kind=kind):
                self.assertEqual(answer, wanted)


class TheListByLetter(unittest.TestCase):
    def ask(self, function, values):
        harness = "\n".join([
            f'.import "{(MENUS / "match.js").as_uri()}" as Match',
            f"function run() {{ return {json.dumps(values)}.map(function (one) {{ return Match.{function}(one) }}) }}",
        ])
        return run_qml({"harness.js": harness, "run.qml": RUN_QML.format(module="harness.js")})

    def test_the_heading_of_a_name(self):
        names = ["Files", "Ảnh", "Điện thoại", "Ổ đĩa đám mây", "ứng dụng", "7-Zip", "(x)", "", None]
        self.assertEqual(self.ask("letter", names), ["F", "A", "D", "O", "U", "#", "#", "#", "#"])

    def test_an_app_has_one_id_whichever_list_it_comes_from(self):
        ids = ["org.kde.dolphin.desktop", "applications:org.kde.dolphin.desktop", "preferred://browser", "", None]
        self.assertEqual(self.ask("appId", ids), ["applications:org.kde.dolphin.desktop"] * 2 + ["preferred://browser", "", ""])


class TheWidgetAsPackaged(unittest.TestCase):
    def test_name_picture_and_no_claim_on_the_windows_key(self):
        data = json.loads((WIDGET / "metadata.json").read_text(encoding="utf-8"))
        plugin = data["KPlugin"]
        self.assertEqual(plugin["Id"], "org.nozaos.allapps")
        self.assertEqual(plugin["Name"], "All apps")
        self.assertEqual(plugin["Name[vi]"], "Tất cả ứng dụng")
        self.assertEqual(plugin["Icon"], "nozaos-all-apps")
        # The Windows key opens the widget that says it is the launcher
        # menu; that stays the start menu alone.
        self.assertNotIn("X-Plasma-Provides", data)

    def test_the_picture_is_in_every_place_it_is_looked_for(self):
        for folder in ("NozaOS/apps/scalable", "NozaOS-dark/apps/scalable", "hicolor/scalable/apps"):
            path = ICONS / folder / "nozaos-all-apps.svg"
            with self.subTest(folder=folder):
                self.assertTrue(path.exists(), path)
                # Drawn in the colour of the text around it.
                self.assertIn('class="ColorScheme-Text"', path.read_text(encoding="utf-8"))

    def test_the_widget_takes_no_key(self):
        for path in sorted((WIDGET / "contents").rglob("*")):
            if path.is_file():
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"globalShortcut|Meta\+", path.name)

    def test_every_text_has_its_vietnamese(self):
        po = PO.read_text(encoding="utf-8")
        texts = set()
        for path in sorted((WIDGET / "contents").rglob("*.qml")):
            texts.update(re.findall(r'\bi18n\("((?:[^"\\]|\\.)*)"\)', path.read_text(encoding="utf-8")))
        self.assertTrue(texts)
        for text in sorted(texts):
            with self.subTest(text=text):
                self.assertRegex(po, r'msgid "' + re.escape(text) + r'"\nmsgstr "[^"]+"')

    def test_only_the_behaviour_is_borrowed(self):
        # The legal line (AGENTS.md, rule 5; change plan 15): no other
        # system's names for its launcher, in the widget or its drawing.
        names = re.compile(r"launchpad|spotlight|mission control|\b(dock|mac|macos|apple|microsoft)\b", re.I)
        files = [path for path in sorted(WIDGET.rglob("*")) if path.is_file()]
        files += [PO, ICONS / "NozaOS/apps/scalable/nozaos-all-apps.svg"]
        for path in files:
            with self.subTest(file=path.name):
                self.assertIsNone(names.search(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
