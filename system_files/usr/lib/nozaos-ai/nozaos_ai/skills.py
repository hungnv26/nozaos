"""Skills: documented text files that tell an agent how NozaOS works.

A skill is a folder holding SKILL.md, which starts with a few lines of
"name: value" between two "---" lines (name and description), followed by
the text itself. This is the layout coding agents already use, so the same
files serve the built-in assistant and any other agent.

System skills live in /usr/share/nozaos/skills; a person's own in
~/.local/share/nozaos/skills, which wins when both have the same name.
"""

import os
import pathlib

SYSTEM_FOLDER = pathlib.Path("/usr/share/nozaos/skills")


def folders():
    data = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    override = os.environ.get("NOZAOS_SKILLS_DIR")
    system = pathlib.Path(override) if override else SYSTEM_FOLDER
    return [system, pathlib.Path(data) / "nozaos" / "skills"]


def parse(text):
    """Returns (properties, body) of a SKILL.md."""
    properties, body = {}, text
    if text.startswith("---"):
        head, separator, rest = text[3:].partition("\n---")
        if separator:
            body = rest.lstrip("\n")
            for line in head.splitlines():
                name, colon, value = line.partition(":")
                if colon and name.strip():
                    properties[name.strip()] = value.strip().strip("\"'")
    return properties, body.strip()


def load():
    """All skills by name: {"name", "description", "text", "path"}."""
    found = {}
    for folder in folders():
        try:
            entries = sorted(folder.iterdir())
        except OSError:  # no such folder, or one that may not be read
            continue
        for entry in entries:
            path = entry / "SKILL.md"
            if not path.is_file():
                continue
            try:
                properties, body = parse(path.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            name = properties.get("name") or entry.name
            found[name] = {"name": name, "description": properties.get("description", ""), "text": body, "path": str(path)}
    return found
