#!/usr/bin/env python3
"""Lets the installer work on a disk that has, or had, another Linux.

    installer-other-systems.py <the installer's installation.py>    (changed in place)

While it copies NozaOS to the disk, the installer's helper "ostree" looks for a
start menu it has to keep up to date. It takes the first EFI/<name>/grub.cfg on
the boot partition for its own, and stops the whole installation when it cannot
write a new one. On a PC with Windows and Ubuntu that file is Ubuntu's, and it
is still there after Ubuntu's own partition was deleted.

ostree has a setting for "there is no start menu to write": the start menu
NozaOS installs a moment later reads the list of systems by itself. bootc, which
does NozaOS's updates, always uses that setting; the installer uses it only on
IBM mainframes. This takes that condition away.
"""

import ast
import sys
from pathlib import Path

SETTING = '"set", "sysroot.bootloader", "none"]'
CONDITION = "        if arch.is_s390():\n"
ALWAYS = "        if True:  # NozaOS: on every PC, see installer-other-systems.py\n"


def leave_start_menus_alone(text):
    """The installer's code with the setting made on every PC."""
    if text.count(SETTING) != 1:
        raise ValueError(f"the setting is there {text.count(SETTING)} times, expected once")
    before, after = text.split(SETTING)
    start = before.rfind(CONDITION)
    # Only comments and the call itself may stand between the two.
    if start < 0 or before[start:].count("\n        if ") or before[start:].count("safe_exec_program(") != 1:
        raise ValueError("the condition is not the one expected")
    changed = before[:start] + ALWAYS + before[start + len(CONDITION):] + SETTING + after
    ast.parse(changed)
    return changed


def main(name):
    path = Path(name)
    path.write_text(leave_start_menus_alone(path.read_text(encoding="utf-8")), encoding="utf-8")
    print("installation.py: other systems' start menus are left alone")


if __name__ == "__main__":
    main(sys.argv[1])
