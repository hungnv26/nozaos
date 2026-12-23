"""Bookmarks from Chrome, Edge and Firefox on the Windows drive, written as
one bookmarks HTML file per browser.

The HTML file is the old Netscape format, which every browser can import.
This program does not write into Firefox's own database: the person imports
the file in two steps, which the last screen spells out.

Read from the Windows drive:

    Chrome   AppData/Local/Google/Chrome/User Data/<profile>/Bookmarks    (JSON)
    Edge     AppData/Local/Microsoft/Edge/User Data/<profile>/Bookmarks   (JSON)
    Firefox  AppData/Roaming/Mozilla/Firefox/Profiles/*/places.sqlite     (SQLite)

Firefox's database is copied to a temporary folder first and read there, so
that SQLite never opens a file on the Windows drive.

Bookmarks in memory are a list of nodes. A folder is
{"name": …, "children": […], "role": "toolbar" | "other" | None} and a
bookmark is {"name": …, "url": …, "added": seconds since 1970}.
"""

import html
import json
import os
import shutil
import sqlite3
import tempfile

from .drives import child
from .i18n import _
from .windows import find

BROWSERS = {"chrome": "Chrome", "edge": "Edge", "firefox": "Firefox"}  # in the order they are offered

USER_DATA = {
    "chrome": ("AppData", "Local", "Google", "Chrome", "User Data"),
    "edge": ("AppData", "Local", "Microsoft", "Edge", "User Data"),
}
FIREFOX_PROFILES = ("AppData", "Roaming", "Mozilla", "Firefox", "Profiles")

# Chrome counts time in microseconds from the year 1601.
SECONDS_1601_TO_1970 = 11644473600
LARGEST = 256 * 1024 * 1024  # a bookmarks file larger than this is not one


def folder(name, children, role=None):
    return {"name": name, "children": children, "role": role}


def is_folder(node):
    return "children" in node


def count(nodes):
    """How many bookmarks, not counting folders."""
    return sum(count(node["children"]) if is_folder(node) else 1 for node in nodes)


def without_empty(nodes):
    return [node for node in nodes if not is_folder(node) or count(node["children"])]


def sources(account):
    """{browser: [(profile name, file)]} for the browsers with a bookmarks
    file in this Windows account."""
    found = {}
    for browser, steps in USER_DATA.items():
        data = find(account, *steps)
        files = []
        for name in profile_names(data):
            path = child(os.path.join(data, name), "Bookmarks")
            if path and os.path.isfile(path) and not os.path.islink(path):
                files.append((name, path))
        if files:
            found[browser] = files
    profiles = find(account, *FIREFOX_PROFILES)
    files = []
    for name in listed(profiles):
        path = child(os.path.join(profiles, name), "places.sqlite")
        if path and os.path.isfile(path) and not os.path.islink(path):
            files.append((name.split(".", 1)[-1], path))
    if files:
        found["firefox"] = files
    return {browser: found[browser] for browser in BROWSERS if browser in found}


def listed(directory):
    if not directory:
        return []
    try:
        return sorted(os.listdir(directory), key=str.casefold)
    except OSError:
        return []


def profile_names(user_data):
    """Chrome's profile folders: "Default", then "Profile 1", "Profile 2"…"""
    names = [name for name in listed(user_data) if name.casefold() == "default" or name.casefold().startswith("profile ")]
    return sorted(names, key=lambda name: (name.casefold() != "default", name.casefold()))


def read(browser, files):
    """The bookmarks of one browser. With several profiles that have
    bookmarks, each profile becomes a folder. Unreadable files count as
    empty: a broken bookmarks file must not stop the copy of the documents."""
    profiles = []
    for name, path in files:
        try:
            nodes = read_firefox(path) if browser == "firefox" else read_chrome(path)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error, RecursionError):
            continue
        if count(nodes):
            profiles.append((name, nodes))
    if len(profiles) == 1:
        return profiles[0][1]
    return [folder(name, nodes) for name, nodes in profiles]


# --- Chrome and Edge -------------------------------------------------------


def read_chrome(path):
    if os.path.getsize(path) > LARGEST:
        raise ValueError("too large to be a bookmarks file")
    with open(path, "rb") as file:
        roots = json.loads(file.read().decode("utf-8", errors="replace"))["roots"]
    named = (
        ("bookmark_bar", _("Bookmarks bar"), "toolbar"),
        ("other", _("Other bookmarks"), "other"),
        ("synced", _("Mobile bookmarks"), None),
    )
    nodes = []
    for key, name, role in named:
        root = roots.get(key)
        if isinstance(root, dict):
            nodes.append(folder(name, chrome_children(root, 0), role))
    return without_empty(nodes)


def chrome_children(node, depth):
    children = []
    if depth > 200:
        return children
    for item in node.get("children") or []:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "folder":
            children.append(folder(str(item.get("name") or ""), chrome_children(item, depth + 1)))
        elif item.get("type") == "url" and item.get("url"):
            try:
                added = max(0, int(item.get("date_added") or 0) // 1000000 - SECONDS_1601_TO_1970)
            except (TypeError, ValueError):
                added = 0
            url = str(item["url"])
            children.append({"name": str(item.get("name") or url), "url": url, "added": added})
    return children


# --- Firefox ---------------------------------------------------------------

# The fixed names Firefox gives the tops of its bookmark tree.
FIREFOX_ROOTS = ("toolbar_____", "menu________", "unfiled_____", "mobile______")


def read_firefox(path):
    if os.path.getsize(path) > LARGEST:
        raise ValueError("too large to be a bookmarks file")
    with tempfile.TemporaryDirectory(prefix="nozaos-import-") as work:
        copy = os.path.join(work, "places.sqlite")
        shutil.copyfile(path, copy)
        # Changes Firefox had not yet folded into the main file.
        journal = path + "-wal"
        if os.path.isfile(journal) and os.path.getsize(journal) <= LARGEST:
            try:
                shutil.copyfile(journal, copy + "-wal")
            except OSError:
                pass
        connection = sqlite3.connect(copy)
        try:
            rows = connection.execute(
                "SELECT b.id, b.type, b.parent, b.title, b.dateAdded, b.guid, p.url "
                "FROM moz_bookmarks b LEFT JOIN moz_places p ON p.id = b.fk "
                "ORDER BY b.parent, b.position, b.id"
            ).fetchall()
        finally:
            connection.close()
    below, by_guid = {}, {}
    for row in rows:
        below.setdefault(row[2], []).append(row)
        if row[5]:
            by_guid[row[5]] = row[0]
    names = {
        "toolbar_____": (_("Bookmarks toolbar"), "toolbar"),
        "menu________": (_("Bookmarks menu"), None),
        "unfiled_____": (_("Other bookmarks"), "other"),
        "mobile______": (_("Mobile bookmarks"), None),
    }
    nodes = []
    for guid in FIREFOX_ROOTS:
        if guid in by_guid:
            name, role = names[guid]
            nodes.append(folder(name, firefox_children(below, by_guid[guid], {by_guid[guid]}), role))
    return without_empty(nodes)


def firefox_children(below, parent, seen):
    children = []
    for identity, kind, _parent, title, added, _guid, url in below.get(parent, []):
        if identity in seen:  # a damaged database could go round in a circle
            continue
        if kind == 2:
            children.append(folder(title or "", firefox_children(below, identity, seen | {identity})))
        elif kind == 1 and url and not url.startswith("place:"):
            # "place:" entries are saved searches ("Most Visited"), not pages.
            children.append({"name": title or url, "url": url, "added": max(0, int(added or 0) // 1000000)})
    return children


# --- Writing ---------------------------------------------------------------


def as_html(nodes, title):
    """The bookmarks as a bookmarks HTML file's text."""
    lines = [
        "<!DOCTYPE NETSCAPE-Bookmark-file-1>",
        '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
        f"<TITLE>{html.escape(title)}</TITLE>",
        f"<H1>{html.escape(title)}</H1>",
        "<DL><p>",
    ]
    write_nodes(nodes, 1, lines)
    lines.append("</DL><p>")
    return "\n".join(lines) + "\n"


def write_nodes(nodes, depth, lines):
    indent = "    " * depth
    for node in nodes:
        if is_folder(node):
            mark = {"toolbar": ' PERSONAL_TOOLBAR_FOLDER="true"', "other": ' UNFILED_BOOKMARKS_FOLDER="true"'}
            lines.append(f"{indent}<DT><H3{mark.get(node.get('role'), '')}>{html.escape(node['name'])}</H3>")
            lines.append(f"{indent}<DL><p>")
            write_nodes(node["children"], depth + 1, lines)
            lines.append(f"{indent}</DL><p>")
        else:
            added = f' ADD_DATE="{node["added"]}"' if node.get("added") else ""
            lines.append(f'{indent}<DT><A HREF="{html.escape(node["url"], quote=True)}"{added}>'
                         f"{html.escape(node['name'])}</A>")
