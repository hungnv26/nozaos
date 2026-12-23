#!/usr/bin/env python3
"""Writes the files that give KDE's apps their NozaOS names inside their own
windows: "Files" in the title bar of Dolphin, "Task Manager" for System
Monitor, and "Welcome to NozaOS" in the first-boot wizard.

    python3 tools/make-app-names.py

The menu names are set in build_files/tweaks.sh. A window title is different:
the app builds it from text compiled into the program, and the only way to
change that text without rebuilding the app is the one translators use. So
this writes a small "translation" for a variant of English that exists only
on NozaOS, en@nozaos, holding nothing but the changed names. The file
etc/xdg/plasma-localerc makes that variant the first language of the desktop;
every other piece of text falls through to plain English.

Someone who picks another language in Settings gets KDE's own names in that
language, unless the language is in TRANSLATED below.

Each entry below is: the app's translation file, the text as the app has it
(with its context, if it has one), and the NozaOS text.
"""

import struct
from pathlib import Path

LANGUAGE = "en@nozaos"
OUT = Path(__file__).resolve().parent.parent / "system_files/usr/share/locale" / LANGUAGE / "LC_MESSAGES"

NAMES = {
    "dolphin": [
        (None, "Dolphin", "Files"),
    ],
    "plasma-systemmonitor": [
        (None, "System Monitor", "Task Manager"),
        ("@action", "About System Monitor", "About Task Manager"),
        ("@menu-action", "About System Monitor", "About Task Manager"),
    ],
    "systemsettings": [
        (None, "System Settings", "Settings"),
    ],
    "plasma-discover": [
        (None, "Discover", "Store"),
    ],
    "konsole": [
        (None, "Konsole", "Terminal"),
        ("@title", "Konsole", "Terminal"),
    ],
    # The sidebar of Files and of every "Open" and "Save" window.
    "kio6": [
        ("@item", "Devices", "This PC"),
        ("@item:inmenu", "Devices", "This PC"),
        ("@item", "Removable Devices", "Removable drives"),
        ("KFile System Bookmarks", "Trash", "Recycle Bin"),
    ],
    "plasma-welcome": [
        ("@title", "Welcome Center", "NozaOS Tips"),
        ("@action:inmenu", "About Welcome Center", "About NozaOS Tips"),
    ],
    "org.kde.plasmasetup": [
        (None, "Welcome to<br/><b>Plasma Desktop</b>", "Welcome to<br/><b>NozaOS</b>"),
        (None, "Make Plasma yours", "Make NozaOS yours"),
    ],
}

# The same names in other languages: the NozaOS name in English -> the name
# in that language. Written as translations/<language>/names/*.po, which the
# image build lays over KDE's own translation of that language (see
# build_files/translations.py). A language not listed here shows KDE's names.
TRANSLATED = {
    "vi": {
        "Files": "Tệp",
        "Task Manager": "Trình quản lý tác vụ",
        "About Task Manager": "Giới thiệu Trình quản lý tác vụ",
        "Settings": "Cài đặt",
        "Store": "Cửa hàng",
        "Terminal": "Terminal",
        "This PC": "Máy tính này",
        "Removable drives": "Ổ đĩa di động",
        "Recycle Bin": "Thùng rác",
        "NozaOS Tips": "Mẹo dùng NozaOS",
        "About NozaOS Tips": "Giới thiệu Mẹo dùng NozaOS",
        "Welcome to<br/><b>NozaOS</b>": "Chào mừng đến với<br/><b>NozaOS</b>",
        "Make NozaOS yours": "Biến NozaOS thành của bạn",
    },
}

HEADER = (
    "Project-Id-Version: nozaos\n"
    f"Language: {LANGUAGE}\n"
    "MIME-Version: 1.0\n"
    "Content-Type: text/plain; charset=UTF-8\n"
    "Content-Transfer-Encoding: 8bit\n"
)


def mo_file(entries):
    """The bytes of a gettext .mo file holding these (context, text, new text) entries."""
    pairs = {"": HEADER}
    for context, text, new_text in entries:
        key = text if context is None else f"{context}\x04{text}"
        pairs[key] = new_text
    keys = sorted(pairs, key=lambda k: k.encode())
    originals = [k.encode() for k in keys]
    translations = [pairs[k].encode() for k in keys]

    count = len(keys)
    originals_table = 28
    translations_table = originals_table + 8 * count
    offset = translations_table + 8 * count
    table_o, table_t, data = b"", b"", b""
    for text in originals:
        table_o += struct.pack("<II", len(text), offset + len(data))
        data += text + b"\0"
    for text in translations:
        table_t += struct.pack("<II", len(text), offset + len(data))
        data += text + b"\0"
    header = struct.pack("<IIIIIII", 0x950412DE, 0, count, originals_table, translations_table, 0, 0)
    return header + table_o + table_t + data


def po_string(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = set()
    for domain, entries in NAMES.items():
        path = OUT / f"{domain}.mo"
        path.write_bytes(mo_file(entries))
        wanted.add(path.name)
        print(path.relative_to(OUT.parents[5]))
    for path in OUT.glob("*.mo"):
        if path.name not in wanted:
            path.unlink()
    for language, names in TRANSLATED.items():
        folder = OUT.parents[5] / "translations" / language / "names"
        folder.mkdir(parents=True, exist_ok=True)
        wanted = set()
        for domain, entries in NAMES.items():
            lines = [
                f"# {domain}: the NozaOS names of this KDE program's things, in {language}.",
                "# They win over KDE's own translation. Made by: tools/make-app-names.py",
                'msgid ""',
                'msgstr ""',
                f'"Language: {language}\\n"',
                '"Content-Type: text/plain; charset=UTF-8\\n"',
                "",
            ]
            for context, text, new_text in entries:
                if context is not None:
                    lines.append(f"msgctxt {po_string(context)}")
                lines += [f"msgid {po_string(text)}", f"msgstr {po_string(names[new_text])}", ""]
            path = folder / f"{domain}.po"
            path.write_text("\n".join(lines), encoding="utf-8")
            wanted.add(path.name)
            print(path.relative_to(OUT.parents[5]))
        for path in folder.glob("*.po"):
            if path.name not in wanted:
                path.unlink()


if __name__ == "__main__":
    main()
