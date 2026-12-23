"""The entry in the sidebar of Files.

KDE keeps the sidebar ("places") in ~/.local/share/user-places.xbel, an
XML file that Files and every file dialog watch: a change shows at once.

The file is changed as text, not rebuilt: one <bookmark> block is put in
front of the closing </xbel>, or taken out again, and every other byte
stays as it was, the first line included. That matters. KDE's own code
breaks a places file whose first line is not the <?xml …?> line it expects
(it then writes a second one, and no XML reader takes the file any more),
and a file run through an XML library comes out with its first lines
rearranged. Before anything is written the result has to read as XML and
the first line has to be the old first line; if not, the file is left
alone.

An entry made here carries <ID>nozaos-cloud/NAME</ID>, which is how it is
found again; entries people made themselves are never touched.
"""

import os
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

from . import where

ICON = "folder-cloud"  # Breeze's plain cloud folder; never a maker's logo
BOOKMARKS = "http://www.freedesktop.org/standards/desktop-bookmarks"

BLOCK = re.compile(r"[ \t]*<bookmark\b[^>]*>.*?</bookmark>[ \t]*\n?", re.S)
ROOT = re.compile(r"<xbel\b[^>]*>")
END = re.compile(r"[ \t]*</xbel>\s*\Z")


def marker(name):
    return re.compile(r"<ID>\s*" + re.escape(f"nozaos-cloud/{name}") + r"\s*</ID>")


def read():
    """The file's text, or None when there is none."""
    try:
        return where.places_file().read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def sound(text):
    """Whether Files can read this: XML, an <xbel>, and one <?xml line at
    most (KDE's own fault leaves two)."""
    if text.count("<?xml") > 1:
        return False
    try:
        return ET.fromstring(text.encode("utf-8")).tag == "xbel"
    except ET.ParseError:
        return False


def addresses(text):
    """Where the entries of the file point."""
    return [entry.get("href", "") for entry in ET.fromstring(text.encode("utf-8")).iter("bookmark")]


def write(text, before):
    """Puts the new text in place of the old, in one step, if it is sound
    and still begins as the old one did."""
    if not sound(text) or text.split("\n", 1)[0] != before.split("\n", 1)[0]:
        return False
    path = where.places_file()
    handle, temporary = tempfile.mkstemp(prefix=".user-places.", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as file:
            file.write(text)
        shutil.copymode(path, temporary)
        os.replace(temporary, path)
    except OSError:
        with_no_error(os.unlink, temporary)
        return False
    return True


def with_no_error(call, *arguments):
    try:
        call(*arguments)
    except OSError:
        pass


def start_file():
    """No sidebar file yet: start from the one new accounts get. Files adds
    its usual folders to that one by itself; it would not add them to a
    file that held nothing but our entry."""
    path, new = where.places_file(), where.new_places_file()
    if not new.is_file():
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(new, path)
    return read()


def has(name, text=None):
    text = read() if text is None else text
    return bool(text) and any(marker(name).search(block) for block in BLOCK.findall(text))


def add(name, title, address):
    """Adds the entry for a drive. True when it is there afterwards: added
    now, there already, or the person has an entry of their own for the
    same place. False when the file could not be changed safely; nothing
    was written then."""
    text = read()
    if text is None:
        text = start_file()
        if text is None:
            return False
    if not sound(text):
        return False
    if has(name, text) or address in addresses(text):
        return True
    end = END.search(text)
    if end is None:
        return False
    root = ROOT.search(text)
    # The icon's tag needs the "bookmark" prefix; say what it stands for
    # here when the file's first tag does not.
    prefix = "" if root and "xmlns:bookmark=" in root.group(0) else f" xmlns:bookmark={quoteattr(BOOKMARKS)}"
    block = (
        f" <bookmark href={quoteattr(address)}>\n"
        f"  <title>{escape(title)}</title>\n"
        "  <info>\n"
        '   <metadata owner="http://freedesktop.org">\n'
        f"    <bookmark:icon{prefix} name={quoteattr(ICON)}/>\n"
        "   </metadata>\n"
        '   <metadata owner="http://www.kde.org">\n'
        f"    <ID>nozaos-cloud/{escape(name)}</ID>\n"
        "   </metadata>\n"
        "  </info>\n"
        " </bookmark>\n"
    )
    head = text[: end.start()]
    if head and not head.endswith("\n"):
        head += "\n"
    return write(head + block + text[end.start():], text)


def remove(name):
    """Takes the entry for a drive out. True when it is gone afterwards."""
    text = read()
    if text is None or not has(name, text):
        return True
    if not sound(text):
        return False
    found = marker(name)
    changed = BLOCK.sub(lambda block: "" if found.search(block.group(0)) else block.group(0), text)
    return write(changed, text)
