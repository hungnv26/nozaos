#!/usr/bin/env python3
"""Lets the installer start with the ordinary (US) keyboard for Vietnamese.

    installer-keyboard.py <folder with langtable's data>    (changed in place)

The installer picks a keyboard for the chosen language from langtable's lists.
For Vietnamese that is the layout "vn", whose number row types ă â ê ô and the
tone marks, not 1 2 3 4. Hardly anyone in Vietnam uses it: people type
Vietnamese on an ordinary keyboard with Telex or VNI, which is what NozaOS sets
up. With "vn" a password with digits in it would come out as something else.
The layout can still be picked in the installer's keyboard screen.
"""

import gzip
import re
import sys
from pathlib import Path

ENTRIES = (("languages.xml.gz", "language", "vi"), ("territories.xml.gz", "territory", "VN"))


def ordinary_keyboard(text, kind, name):
    """The list with "us" in place of "vn" for one language or country."""
    entry = re.compile(rf"<{kind}>\s*<{kind}Id>{name}</{kind}Id>.*?</keyboards>", re.S)
    found = entry.findall(text)
    if len(found) != 1:
        raise ValueError(f"{len(found)} entries for {name}, expected one")
    changed, count = re.subn(r"<keyboardId>vn</keyboardId>", "<keyboardId>us</keyboardId>", found[0])
    if count != 1:
        raise ValueError(f"the keyboard of {name} is not the one expected")
    return text.replace(found[0], changed)


def main(folder):
    for file, kind, name in ENTRIES:
        path = Path(folder) / file
        text = gzip.decompress(path.read_bytes()).decode("utf-8")
        path.write_bytes(gzip.compress(ordinary_keyboard(text, kind, name).encode("utf-8")))
        print(f"{file}: Vietnamese starts with the ordinary keyboard")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
