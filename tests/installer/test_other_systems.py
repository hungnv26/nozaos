"""The installer leaves another Linux's start menu alone (installer-other-systems.py)."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("other_systems", ROOT / ".github/scripts/installer-other-systems.py")
other_systems = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(other_systems)

# The place in the installer's own code (Anaconda, Fedora 45), shortened.
ORIGINAL = '''\
class DeployOSTreeTask(Task):
    def run(self):
        if arch.is_s390():
            # Disable ostree's builtin zipl support
            safe_exec_program(
                "ostree",
                ["config",
                 "--repo=" + self._physroot + "/ostree/repo",
                 "set", "sysroot.bootloader", "none"]
            )

        safe_exec_program("ostree", ["admin"])
'''


class OtherSystems(unittest.TestCase):
    def test_the_setting_is_made_on_every_pc(self):
        changed = other_systems.leave_start_menus_alone(ORIGINAL)
        calls = []
        scope = {"Task": object, "safe_exec_program": lambda name, args: calls.append(args)}
        exec(changed, scope)
        task = scope["DeployOSTreeTask"]()
        task._physroot = "/mnt/sysimage"
        task.run()
        self.assertEqual(calls[0][-3:], ["set", "sysroot.bootloader", "none"])
        self.assertEqual(len(calls), 2)

    def test_an_installer_that_looks_different_is_refused(self):
        for text in (
            ORIGINAL.replace("sysroot.bootloader", "sysroot.other"),
            ORIGINAL.replace("arch.is_s390()", "arch.is_arm()"),
            ORIGINAL.replace("            # Disable", "            pass\n        if other:\n            # Disable"),
            ORIGINAL + ORIGINAL,
        ):
            with self.assertRaises(ValueError):
                other_systems.leave_start_menus_alone(text)


if __name__ == "__main__":
    unittest.main()
