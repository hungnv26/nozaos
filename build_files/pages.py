#!/usr/bin/env python3
"""Gives KDE's Settings pages their NozaOS and their Vietnamese names.

    python3 pages.py install TRANSLATIONS PLUGIN_FOLDER SHARE_FOLDER

The name of a page in the list of Settings is not in a translation file. It is
inside the page's program, in a block of data that Qt reads before it loads
the program: the name and the description, once per language. KDE has no
Vietnamese there for about 40 pages, so those stayed English.

This writes the names from translations/<language>/pages.json into that block,
and the English names of NAMES below. The block cannot grow. Room comes from
entries nobody sees: a "British English" name that is letter for letter the
plain name, which is what KDE shows without it, and names for a variant such as
sr@latin, which KDE never asks for (tried with kcmshell6 on 2026-12-24: it
looks for "sr_RS" and "sr"). When that is not enough, the Vietnamese
description is left out and only the name is written. A page without room for
the name is left as it was and named in the output.

Nothing else in the program changes, and its size stays the same.

The groups that hold several pages (settings-*) are plain text files in
SHARE_FOLDER/systemsettings/categories, and get their names there.
"""

import json
import os
import re
import struct
import sys
import tempfile
from pathlib import Path

# KDE's own product names, in plain words. The words are those of the cards in
# usr/share/nozaos/settings/groups.json where there is a card for the page.
NAMES = {
    "kcm_plasmasearch": "Search",
    "kcm_krunnersettings": "Run and Search",
    "kcm_kwallet": "Saved Passwords",
    "kcm_desktoptheme": "Desktop Style",
    "kcm_kwin_scripts": "Window Scripts",
    "kcm_qtquicksettings": "Drawing of Windows",
}
SECTION = b".note.qt.metadata"
QT_METADATA = 0x74510001
PLUGIN_DATA = 4  # QtPluginMetaDataKeys::MetaData


class PageError(Exception):
    pass


# -- the block in the program ---------------------------------------------------
def block(program):
    """(start, end) of the data in a 64-bit program: a map in CBOR, after the
    four bytes of Qt's own header."""
    if program[:4] != b"\x7fELF" or program[4] != 2 or program[5] != 1:
        raise PageError("not a 64-bit program")
    table, = struct.unpack_from("<Q", program, 0x28)
    size, count, names = struct.unpack_from("<HHH", program, 0x3A)
    sections = [struct.unpack_from("<IIQQQQIIQQ", program, table + number * size) for number in range(count)]
    texts = sections[names][4]
    for section in sections:
        start = texts + section[0]
        if program[start:program.index(b"\0", start)] == SECTION:
            offset = section[4]
            name_size, data_size, kind = struct.unpack_from("<III", program, offset)
            if kind != QT_METADATA:
                raise PageError("an unknown kind of Qt data")
            data = offset + 12 + (name_size + 3 & ~3)
            return data + 4, data + data_size
    raise PageError("no Qt data")


def head(data, at):
    """(major type, value or None for "until the end mark", next place)"""
    major, short = data[at] >> 5, data[at] & 31
    at += 1
    if short < 24:
        return major, short, at
    if short == 31:
        return major, None, at
    if short > 27:
        raise PageError("the Qt data could not be read")
    size = 1 << short - 24
    return major, int.from_bytes(data[at:at + size], "big"), at + size


def write_head(major, value):
    for short, size in ((None, 0), (24, 1), (25, 2), (26, 4), (27, 8)):
        if short is None:
            if value < 24:
                return bytes([major << 5 | value])
        elif value < 1 << 8 * size:
            return bytes([major << 5 | short]) + value.to_bytes(size, "big")
    raise PageError("too large")


def write_text(text):
    raw = text.encode("utf-8")
    return write_head(3, len(raw)) + raw


def after(data, at):
    """The place after the item that starts at `at`."""
    major, value, at = head(data, at)
    if major in (0, 1, 7):
        return at
    if major in (2, 3):
        if value is None:
            raise PageError("the Qt data could not be read")
        return at + value
    if major == 6:
        return after(data, at)
    left = value if major == 4 or value is None else value * 2
    while data[at] != 0xFF if left is None else left:
        at = after(data, at)
        left = left if left is None else left - 1
    return at + (left is None)


def text_at(data, at):
    major, value, start = head(data, at)
    return data[start:start + value].decode("utf-8") if major == 3 and value is not None else None


def entries(data, at):
    """[(key, start, start of the value, end)] of the map at `at`."""
    major, left, place = head(data, at)
    if major != 5:
        raise PageError("the Qt data is not what was expected")
    found = []
    while data[place] != 0xFF if left is None else len(found) < left:
        value = after(data, place)
        end = after(data, value)
        kind, number, _next = head(data, place)
        found.append((number if kind == 0 else text_at(data, place), place, value, end))
        place = end
    return found


def value_of(data, at, key):
    for name, _start, value, _end in entries(data, at):
        if name == key:
            return value
    raise PageError(f"the Qt data has no {key}")


def plugin_map(data):
    """The place of the map that holds Name, Name[de], Description, ..."""
    return value_of(data, value_of(data, 0, PLUGIN_DATA), "KPlugin")


def read(program):
    """{key: text} of a page's program."""
    start, end = block(program)
    data = program[start:end]
    return {key: text_at(data, value) for key, _start, value, _end in entries(data, plugin_map(data))
            if isinstance(key, str) and text_at(data, value) is not None}


def names_only(wanted):
    return {key: text for key, text in wanted.items() if key.startswith("Name")}


def changed(program, wanted):
    """The program with these texts in place of, or besides, those it has."""
    start, end = block(program)
    data = program[start:end]
    at = plugin_map(data)
    items = entries(data, at)
    now = read(program)
    if all(now.get(key) == text for key, text in wanted.items()):
        return program
    for drop_variants, texts in ((False, wanted), (True, wanted), (True, names_only(wanted))):
        keep = []
        for key, first, _value, last in items:
            match = re.fullmatch(r"(\w+)\[(.+)\]", key) if isinstance(key, str) else None
            same = match and key in now and now[key] == now.get(match[1])
            if key not in texts and not same and not (drop_variants and match and "@" in match[2]):
                keep.append(data[first:last])
        keep += [write_text(key) + write_text(text) for key, text in texts.items()]
        new = data[:at] + write_head(5, len(keep)) + b"".join(keep) + data[after(data, at):after(data, 0)]
        if len(new) <= len(data):
            break
    else:
        raise PageError(f"no room: {len(new) - len(data)} bytes short")
    result = program[:start] + new + bytes(len(data) - len(new)) + program[end:]
    check = read(result)
    if len(result) != len(program) or any(check.get(key) != text for key, text in texts.items()):
        raise PageError("the result does not read back")
    return result


# -- the pages ------------------------------------------------------------------
def wanted_texts(source):
    """{page: {"Name": ..., "Name[vi]": ..., "Description[vi]": ...}}"""
    wanted = {page: {"Name": name} for page, name in NAMES.items()}
    for path in sorted(Path(source).glob("*/pages.json")):
        language = path.parent.name
        for page, texts in json.loads(path.read_text(encoding="utf-8")).items():
            entry = wanted.setdefault(page, {})
            entry[f"Name[{language}]"] = texts["name"]
            if texts.get("description"):
                entry[f"Description[{language}]"] = texts["description"]
    return wanted


def write(path, content):
    """Puts the content in the file's place in one step, so that a program
    that has the old file open keeps it."""
    status = path.stat()
    handle, temporary = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(handle, "wb") as file:
        file.write(content)
    os.chmod(temporary, status.st_mode & 0o7777)
    os.replace(temporary, path)


def desktop_file(text, wanted):
    """The page's entry for the search, with the same names. A desktop file
    calls the description Comment."""
    lines = text.splitlines()
    first = lines.index("[Desktop Entry]")
    last = next((number for number in range(first + 1, len(lines)) if lines[number].startswith("[")), len(lines))
    part = lines[first + 1:last]
    for key, words in wanted.items():
        key = key.replace("Description", "Comment")
        part = [line for line in part if not line.startswith(key + "=")]
        plain = key.split("[")[0] + "="
        place = max((number for number, line in enumerate(part) if line.startswith(plain)), default=-1)
        part.insert(place + 1, f"{key}={words}")
    return "\n".join(lines[:first + 1] + part + lines[last:]) + "\n"


def install(source, plugins, share, report=print):
    """Returns the pages that could not be named."""
    failed, done = [], 0
    for page, wanted in sorted(wanted_texts(source).items()):
        if page.startswith("settings-"):
            group = Path(share) / "systemsettings/categories" / (page + ".desktop")
            if group.is_file():
                write(group, desktop_file(group.read_text(encoding="utf-8"), wanted).encode("utf-8"))
                done += 1
            else:
                report(f"pages.py: the group {page} is not in this image")
            continue
        programs = sorted(Path(plugins).rglob(page + ".so"))
        if not programs:
            report(f"pages.py: {page} is not in this image")
        for program in programs:
            try:
                old = program.read_bytes()
                new = changed(old, wanted)
            except PageError as error:
                report(f"pages.py: {program.name} keeps its names: {error}")
                failed.append(page)
                continue
            if new != old:
                write(program, new)
            done += 1
        entry = Path(share) / "applications" / (page + ".desktop")
        if entry.is_file():
            write(entry, desktop_file(entry.read_text(encoding="utf-8"), wanted).encode("utf-8"))
    report(f"pages.py: {done} Settings pages and groups named")
    return failed


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] != "install":
        sys.exit(__doc__)
    sys.exit(1 if install(*sys.argv[2:]) else 0)
