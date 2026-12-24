#!/usr/bin/env python3
"""Puts the NozaOS translations (translations/ in the repo) into a system.

    translations.py install [--keep-originals] <translations folder> <locale folder>

Runs in the image build (build.sh), with /usr/share/locale as the locale
folder, and on a test PC (tools/push-to-pc-remote.sh). Plain Python, so that
neither needs the gettext tools.

Each language has up to three folders of .po files, one file per program:

    <language>/own/    NozaOS's own programs. The file is the whole
                       translation of that program.
    <language>/kde/    Text of KDE's programs that KDE has not translated
                       into this language. KDE's own translation wins
                       wherever it has one, so these stop mattering, one
                       text at a time, as KDE's catches up.
    <language>/names/  The NozaOS names of KDE's things ("Files" for
                       Dolphin, "This PC", "Recycle Bin"). These win over
                       KDE's translation.

    <language>/qt/     Text of the libraries that keep theirs in Qt's own
                       format and have none in this language: the search
                       box and the menu of a text field, standard buttons,
                       the names of drives. msgctxt is the Qt context.

The result is one ordinary translation file per program in the language's
own folder, so it works however the language was chosen: in the installer,
in Settings, or for one program from a terminal.
"""

import struct
import sys
from pathlib import Path

ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}


def unquote(text, where):
    """The string a quoted .po line stands for."""
    text = text.strip()
    if len(text) < 2 or text[0] != '"' or text[-1] != '"':
        raise ValueError(f"{where}: expected a quoted string, got {text!r}")
    out, i, body = [], 0, text[1:-1]
    while i < len(body):
        if body[i] == "\\":
            i += 1
            if i >= len(body) or body[i] not in ESCAPES:
                raise ValueError(f"{where}: unknown escape in {text!r}")
            out.append(ESCAPES[body[i]])
        elif body[i] == '"':
            raise ValueError(f"{where}: unescaped quote in {text!r}")
        else:
            out.append(body[i])
        i += 1
    return "".join(out)


def parse_po(text, name="po"):
    """The entries of a .po file: dicts with context (or None), text, plural
    (or None) and translations (a list: one item, or one per plural form).
    The header entry, with empty text, is left out."""
    entries = []
    entry, field = None, None

    def finish():
        nonlocal entry
        if entry is not None:
            forms = entry.pop("forms")
            entry["translations"] = [forms[i] for i in sorted(forms)]
            if entry["text"] != "" or entry["context"] is not None:
                entries.append(entry)
        entry = None

    for number, line in enumerate(text.splitlines(), 1):
        where = f"{name}:{number}"
        line = line.strip()
        if not line:
            finish()
            field = None
            continue
        if line.startswith("#"):
            continue
        if line.startswith('"'):
            if entry is None or field is None:
                raise ValueError(f"{where}: a string with nothing before it")
            if isinstance(field, int):
                entry["forms"][field] += unquote(line, where)
            else:
                entry[field] += unquote(line, where)
            continue
        keyword, _, rest = line.partition(" ")
        if keyword == "msgctxt":
            finish()
            entry = {"context": unquote(rest, where), "text": "", "plural": None, "forms": {}, "line": number}
            field = "context"
        elif keyword == "msgid":
            if entry is None or field != "context":
                finish()
                entry = {"context": None, "text": "", "plural": None, "forms": {}, "line": number}
            entry["text"] = unquote(rest, where)
            field = "text"
        elif keyword == "msgid_plural":
            if entry is None:
                raise ValueError(f"{where}: msgid_plural with no msgid")
            entry["plural"] = unquote(rest, where)
            field = "plural"
        elif keyword == "msgstr":
            if entry is None:
                raise ValueError(f"{where}: msgstr with no msgid")
            entry["forms"][0] = unquote(rest, where)
            field = 0
        elif keyword.startswith("msgstr[") and keyword.endswith("]"):
            if entry is None:
                raise ValueError(f"{where}: msgstr with no msgid")
            field = int(keyword[7:-1])
            entry["forms"][field] = unquote(rest, where)
        else:
            raise ValueError(f"{where}: cannot read {line!r}")
    finish()
    return entries


def mo_key(entry):
    """What a compiled translation file lists an entry under."""
    key = entry["text"]
    if entry["plural"] is not None:
        key += "\0" + entry["plural"]
    if entry["context"] is not None:
        key = entry["context"] + "\x04" + key
    return key


def pairs_from_po(text, name="po"):
    """{key: translation} for the translated entries of a .po file."""
    pairs = {}
    for entry in parse_po(text, name):
        forms = entry["translations"]
        if not forms or not all(forms):
            continue
        pairs[mo_key(entry)] = "\0".join(forms)
    return pairs


def read_mo(data):
    """{key: translation} of a compiled translation file, header included
    under the empty key."""
    if len(data) < 20:
        raise ValueError("too short to be a translation file")
    magic = struct.unpack("<I", data[:4])[0]
    if magic == 0x950412DE:
        order = "<"
    elif magic == 0xDE120495:
        order = ">"
    else:
        raise ValueError("not a compiled translation file")
    _, count, originals, translations = struct.unpack(order + "4I", data[4:20])
    pairs = {}
    for index in range(count):
        length, offset = struct.unpack(order + "2I", data[originals + 8 * index : originals + 8 * index + 8])
        key = data[offset : offset + length].decode()
        length, offset = struct.unpack(order + "2I", data[translations + 8 * index : translations + 8 * index + 8])
        pairs[key] = data[offset : offset + length].decode()
    return pairs


def header(language):
    return (
        "Project-Id-Version: nozaos\n"
        f"Language: {language}\n"
        "MIME-Version: 1.0\n"
        "Content-Type: text/plain; charset=UTF-8\n"
        "Content-Transfer-Encoding: 8bit\n"
        f"Plural-Forms: {PLURAL_FORMS.get(language, 'nplurals=2; plural=(n != 1);')}\n"
    )


# How many forms a language has for "1 file" against "5 files". Vietnamese
# has one. A language added later needs its line here.
PLURAL_FORMS = {"vi": "nplurals=1; plural=0;"}


def write_mo(pairs):
    """The bytes of a compiled translation file holding these pairs."""
    keys = sorted(pairs, key=lambda key: key.encode())
    originals = [key.encode() for key in keys]
    translations = [pairs[key].encode() for key in keys]
    count = len(keys)
    originals_table = 28
    translations_table = originals_table + 8 * count
    offset = translations_table + 8 * count
    table_o, table_t, data = [], [], bytearray()
    for text in originals:
        table_o.append(struct.pack("<II", len(text), offset + len(data)))
        data += text + b"\0"
    for text in translations:
        table_t.append(struct.pack("<II", len(text), offset + len(data)))
        data += text + b"\0"
    head = struct.pack("<IIIIIII", 0x950412DE, 0, count, originals_table, translations_table, 0, 0)
    return head + b"".join(table_o) + b"".join(table_t) + bytes(data)


# Qt's own format, for the libraries that keep their text in it (.qm files:
# Kirigami, the desktop style of Qt Quick, Solid, Qt itself). A text is found
# by its context (the class or QML file it belongs to), its source text and a
# comment that tells two uses apart; the comment is empty in every file here.
QM_MAGIC = bytes.fromhex("3cb86418caef9c95cd211cbf60a1bddd")
QM_HASHES, QM_MESSAGES, QM_NUMERUS, QM_DEPENDENCIES, QM_LANGUAGE = 0x42, 0x69, 0x88, 0x96, 0xA7
QM_END, QM_TRANSLATION, QM_SOURCE, QM_CONTEXT, QM_COMMENT = 1, 3, 6, 7, 8


def qm_hash(data):
    """The hash Qt looks a text up by (its "ELF hash" of source and comment)."""
    value = 0
    for byte in data:
        value = ((value << 4) + byte) & 0xFFFFFFFF
        high = value & 0xF0000000
        if high:
            value ^= high >> 24
        value &= ~high & 0xFFFFFFFF
    return value or 1


def read_qm(data):
    """{(context, source text, comment): [translation, ...]} and the other
    blocks of the file, {block number: bytes}."""
    if data[:16] != QM_MAGIC:
        raise ValueError("not a .qm file")
    blocks, position = {}, 16
    while position < len(data):
        (size,) = struct.unpack(">I", data[position + 1 : position + 5])
        blocks[data[position]] = data[position + 5 : position + 5 + size]
        position += 5 + size
    messages, body, position = {}, blocks.pop(QM_MESSAGES, b""), 0
    blocks.pop(QM_HASHES, None)
    parts = {QM_TRANSLATION: []}
    while position < len(body):
        tag = body[position]
        position += 1
        if tag == QM_END:
            key = tuple(parts.get(part, b"").decode("utf-8") for part in (QM_CONTEXT, QM_SOURCE, QM_COMMENT))
            messages[key] = [text.decode("utf-16-be") for text in parts[QM_TRANSLATION]]
            parts = {QM_TRANSLATION: []}
            continue
        (size,) = struct.unpack(">I", body[position : position + 4])
        size = 0 if size == 0xFFFFFFFF else size
        text = body[position + 4 : position + 4 + size]
        position += 4 + size
        if tag == QM_TRANSLATION:
            parts[tag].append(text)
        else:
            parts[tag] = text
    return messages, blocks


def write_qm(messages, language, blocks=None):
    """The bytes of a .qm file. blocks carries over what read_qm gave besides
    the texts (a file's plural rules, the files it draws in)."""
    blocks = dict(blocks or {})
    blocks.setdefault(QM_LANGUAGE, language.encode("ascii"))

    def part(tag, data):
        return bytes([tag]) + struct.pack(">I", len(data)) + data

    body, table = b"", []
    # In the order Qt's own tool writes them: by context, source, comment.
    ordered = sorted(messages.items(), key=lambda item: [part.encode("utf-8") for part in item[0]])
    for (context, text, comment), translations in ordered:
        table.append((qm_hash((text + comment).encode("utf-8")), len(body)))
        for translation in translations:
            body += part(QM_TRANSLATION, translation.encode("utf-16-be"))
        body += part(QM_COMMENT, comment.encode("utf-8"))
        body += part(QM_SOURCE, text.encode("utf-8"))
        body += part(QM_CONTEXT, context.encode("utf-8"))
        body += bytes([QM_END])
    out = QM_MAGIC + part(QM_LANGUAGE, blocks[QM_LANGUAGE])
    if QM_DEPENDENCIES in blocks:
        out += part(QM_DEPENDENCIES, blocks[QM_DEPENDENCIES])
    if table:
        out += part(QM_HASHES, b"".join(struct.pack(">II", *row) for row in sorted(table)))
        out += part(QM_MESSAGES, body)
    if QM_NUMERUS in blocks:
        out += part(QM_NUMERUS, blocks[QM_NUMERUS])
    return out


def qt_messages_from_po(text, name="<po>"):
    """A translations/<language>/qt/*.po file as write_qm takes it: msgctxt
    is the Qt context."""
    messages = {}
    for entry in parse_po(text, name):
        if entry["text"] and entry["translations"] and all(entry["translations"]):
            messages[(entry["context"] or "", entry["text"], "")] = list(entry["translations"])
    return messages


def install_qt(language_dir, out_dir, qt_dir, report, keep_originals):
    """The Qt-format files of one language: <name>_qt.qm next to the .mo
    files, where KDE's libraries look, and qtbase_<language>.qm in Qt's own
    folder. A text the file already has wins, as with KDE's .mo files."""
    written = 0
    language = language_dir.name
    for po in sorted((language_dir / "qt").glob("*.po")):
        ours = qt_messages_from_po(po.read_text(encoding="utf-8"), str(po))
        target = out_dir / f"{po.stem}.qm" if po.stem.endswith("_qt") else Path(qt_dir) / f"{po.stem}_{language}.qm"
        original = target
        if keep_originals:
            original = target.parent / ".before-nozaos" / target.name
            if not original.exists():
                original.parent.mkdir(parents=True, exist_ok=True)
                original.write_bytes(target.read_bytes() if target.exists() else b"")
        data = original.read_bytes() if original.exists() else b""
        messages, blocks = read_qm(data) if data else ({}, {})
        before = len(messages)
        for key, value in ours.items():
            messages.setdefault(key, value)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(write_qm(messages, language, blocks))
        target.chmod(0o644)
        written += 1
        report(f"{language}/{target.name}: {len(messages) - before} added, {len(messages)} in all")
    return written


def install(source, locale_dir, report=print, keep_originals=False, qt_dir=None):
    """Writes every language's translation files under locale_dir. Returns
    how many files were written.

    keep_originals is for a PC that this runs on more than once (a test PC):
    KDE's file is put aside the first time and merged from every time, so
    that a text corrected in translations/ replaces the earlier one. An
    image build starts from KDE's files and needs none of that."""
    written = 0
    for language_dir in sorted(path for path in Path(source).iterdir() if path.is_dir()):
        language = language_dir.name
        out_dir = Path(locale_dir) / language / "LC_MESSAGES"
        domains = {}
        for kind in ("own", "kde", "names"):
            for po in sorted((language_dir / kind).glob("*.po")):
                domains.setdefault(po.stem, {})[kind] = pairs_from_po(po.read_text(encoding="utf-8"), str(po))
        out_dir.mkdir(parents=True, exist_ok=True)
        for domain, kinds in sorted(domains.items()):
            target = out_dir / f"{domain}.mo"
            if "own" in kinds:
                if len(kinds) > 1:
                    raise ValueError(f"{language}/{domain}: a program is either NozaOS's own or KDE's, not both")
                pairs = dict(kinds["own"])
                added = len(pairs)
            else:
                original = target
                if keep_originals:
                    original = out_dir / ".before-nozaos" / f"{domain}.mo"
                    if not original.exists():
                        original.parent.mkdir(exist_ok=True)
                        original.write_bytes(target.read_bytes() if target.exists() else b"")
                data = original.read_bytes() if original.exists() else b""
                pairs = read_mo(data) if data else {}
                before = len(pairs)
                for key, value in kinds.get("kde", {}).items():
                    pairs.setdefault(key, value)
                added = len(pairs) - before
                for key, value in kinds.get("names", {}).items():
                    if pairs.get(key) != value:
                        added += 1
                    pairs[key] = value
            pairs.setdefault("", header(language))
            target.write_bytes(write_mo(pairs))
            target.chmod(0o644)
            written += 1
            report(f"{language}/{domain}: {added} added, {len(pairs) - 1} in all")
        written += install_qt(language_dir, out_dir, qt_dir or Path(locale_dir).parent / "qt6/translations", report, keep_originals)
    return written


def merge(po, original, out):
    """One translation file by itself: the original with the texts of the .po
    that it does not have. For the installer, which is not in the image. A
    program with no translation of its own gets just the texts of the .po."""
    original = Path(original)
    pairs = read_mo(original.read_bytes()) if original.is_file() else {"": header(Path(out).parent.parent.name)}
    before = len(pairs)
    for key, value in pairs_from_po(Path(po).read_text(encoding="utf-8"), str(po)).items():
        if key:
            pairs.setdefault(key, value)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_bytes(write_mo(pairs))
    return len(pairs) - before


def main(arguments):
    keep = "--keep-originals" in arguments
    arguments = [argument for argument in arguments if argument != "--keep-originals"]
    if len(arguments) == 3 and arguments[0] == "install":
        quiet = []
        count = install(arguments[1], arguments[2], report=quiet.append, keep_originals=keep)
        added = sum(int(line.split(": ")[1].split(" ")[0]) for line in quiet)
        print(f"translations: {count} files written, {added} texts added")
        return 0
    if len(arguments) == 4 and arguments[0] == "merge":
        print(f"{arguments[3]}: {merge(*arguments[1:])} texts added")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
