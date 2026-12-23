"""Past defects, kept so that none comes back unnoticed (change plan 12g).

Each entry of incidents.json is a defect that reached a build or a test PC:
what was seen, why, and what now guards against it. A guard is either a
piece of text that has to stay in a file (the fix itself, or the check that
was added with it), or the name of a replay below that looks for the same
mistake anywhere in the repository.

A change that removes a guard fails here. That is the point: a fix and its
check are removed on purpose, with the incident's entry changed in the same
commit, or not at all.
"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INCIDENTS = json.loads((Path(__file__).parent / "incidents.json").read_text(encoding="utf-8"))


def typed_text_can_be_typed():
    """Every text the tests type into a virtual machine can be typed there.

    The typing helper presses one key for each character and knows the keys
    for small letters, digits and the signs in its own list (vm-lib.sh).
    """
    library = (ROOT / ".github/scripts/vm-lib.sh").read_text(encoding="utf-8")
    body = library[library.index("type_text() {"):]
    body = body[: body.index("\n}\n")]
    known = set(re.findall(r'^\s*"(.)"\) key=', body, re.MULTILINE))
    problems = []
    for script in sorted((ROOT / ".github/scripts").glob("*.sh")):
        for number, line in enumerate(script.read_text(encoding="utf-8").splitlines(), 1):
            found = re.match(r'\s*type_text "(.*)"\s*$', line)
            if not found:
                continue
            # What a ${...} stands for is not known here; the rest is.
            text = re.sub(r"\$\{[A-Za-z_]+\}|\$[0-9]", "", found.group(1))
            bad = sorted({char for char in text if not (char.islower() and char.isascii() or char.isdigit() or char in known)})
            if bad:
                problems.append(f"{script.name}:{number}: cannot type {' '.join(repr(char) for char in bad)}")
    return problems


def no_i18n_call_in_a_qml_comment():
    """No comment in NozaOS's QML spells a translation call with its bracket."""
    problems = []
    folders = [ROOT / "system_files/usr/share/plasma", ROOT / "settings_pages"]
    for folder in folders:
        for file in sorted(folder.rglob("*.qml")):
            for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                comment = line.split("//", 1)[1] if "//" in line and "://" not in line.split("//", 1)[0][-1:] else ""
                if re.search(r"\bx?i18nd?[cp]{0,2}\s*\(", comment):
                    problems.append(f"{file.relative_to(ROOT)}:{number}")
    return problems


REPLAYS = {
    "typed_text_can_be_typed": typed_text_can_be_typed,
    "no_i18n_call_in_a_qml_comment": no_i18n_call_in_a_qml_comment,
}


class Incidents(unittest.TestCase):
    def test_every_incident_is_described_and_guarded(self):
        seen = set()
        for incident in INCIDENTS:
            with self.subTest(incident=incident.get("id")):
                self.assertRegex(incident["id"], r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$")
                self.assertNotIn(incident["id"], seen)
                seen.add(incident["id"])
                for key in ("what", "cause"):
                    self.assertGreater(len(incident[key]), 20, key)
                self.assertTrue(incident["guards"], "an incident without a guard can come back")

    def test_every_guard_is_still_in_place(self):
        for incident in INCIDENTS:
            for guard in incident["guards"]:
                with self.subTest(incident=incident["id"], guard=guard):
                    if "replay" in guard:
                        self.assertIn(guard["replay"], REPLAYS)
                        self.assertEqual(REPLAYS[guard["replay"]](), [])
                    else:
                        file = ROOT / guard["file"]
                        self.assertTrue(file.is_file(), f"{guard['file']} is gone")
                        self.assertIn(guard["has"], file.read_text(encoding="utf-8"),
                                      f"{guard['file']} no longer holds the guard of {incident['id']}")

    def test_the_replays_catch_what_they_are_for(self):
        # The typing replay must know the helper's own list of signs, or it
        # would pass everything or nothing.
        library = (ROOT / ".github/scripts/vm-lib.sh").read_text(encoding="utf-8")
        self.assertIn('"-") key="minus"', library)
        self.assertNotIn('"T")', library)


if __name__ == "__main__":
    unittest.main()
