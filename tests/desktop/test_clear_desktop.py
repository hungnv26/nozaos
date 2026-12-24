"""The step of nozaos-user-updates that takes NozaOS's four icons off the
desktop of an account made before the start menu had a place for them."""

import os
import pathlib
import re
import subprocess
import tempfile
import unittest

STEPS = pathlib.Path(__file__).resolve().parents[2] / "system_files/usr/libexec/nozaos-user-updates"
OURS = {
    "trash.desktop": "[Desktop Entry]\nType=Link\nName=Recycle Bin\nName[vi]=Thùng rác\nURL=trash:/\n",
    "computer.desktop": "[Desktop Entry]\nType=Application\nName=This PC\nExec=nozaos-this-pc\n",
    "nozaos-tips.desktop": "[Desktop Entry]\nType=Application\nName=NozaOS Tips\nExec=plasma-welcome\n",
    "home.desktop": "[Desktop Entry]\nType=Link\nName=Home\nURL[$e]=$HOME\n",
}


class ClearDesktop(unittest.TestCase):
    def left_after(self, files, runs=1):
        """Runs the real program with every other step ticked off."""
        with tempfile.TemporaryDirectory() as folder:
            home = pathlib.Path(folder)
            desktop, config, programs = home / "Desktop", home / ".config", home / "bin"
            for path in (desktop, config, programs):
                path.mkdir()
            for name, text in files.items():
                (desktop / name).write_text(text, encoding="utf-8")
            others = [name for name in re.findall(r"(?m)^step (\S+)", STEPS.read_text(encoding="utf-8")) if name != "2026-12-clear-desktop"]
            (config / "nozaos-user-updates").write_text("\n".join(others) + "\n", encoding="utf-8")
            (programs / "xdg-user-dir").write_text(f'#!/bin/sh\necho "{desktop}"\n', encoding="utf-8")
            (programs / "xdg-user-dir").chmod(0o755)
            environment = {"HOME": folder, "PATH": f"{programs}:{os.environ['PATH']}"}
            for _ in range(runs):
                subprocess.run(["bash", str(STEPS)], env=environment, check=True, timeout=30)
            self.assertIn("2026-12-clear-desktop", (config / "nozaos-user-updates").read_text(encoding="utf-8").split())
            return sorted(path.name for path in desktop.iterdir())

    def test_the_four_icons_go(self):
        self.assertEqual(self.left_after(OURS), [])

    def test_everything_else_stays(self):
        mine = {
            "report.odt": "text",
            "firefox.desktop": "[Desktop Entry]\nName=Firefox\nExec=firefox\n",
            # Renamed, and pointed somewhere else.
            "home.desktop": OURS["home.desktop"].replace("Name=Home", "Name=My things"),
            "computer.desktop": OURS["computer.desktop"].replace("nozaos-this-pc", "dolphin /mnt"),
        }
        self.assertEqual(self.left_after({**OURS, **mine}), sorted(mine))

    def test_an_empty_desktop_is_no_error(self):
        self.assertEqual(self.left_after({}, runs=2), [])


if __name__ == "__main__":
    unittest.main()
