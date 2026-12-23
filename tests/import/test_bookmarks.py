"""Bookmarks: Chrome's and Edge's JSON, Firefox's database, and the HTML
file they become."""

import json
import os
import sqlite3
import unittest
from unittest import mock

import support
from nozaos_import import bookmarks, windows

CHROME = "Users/An/AppData/Local/Google/Chrome/User Data"
EDGE = "Users/An/AppData/Local/Microsoft/Edge/User Data"
FIREFOX = "Users/An/AppData/Roaming/Mozilla/Firefox/Profiles"

# 2021-03-04 05:06:07 UTC the way Chrome writes it: microseconds since 1601.
CHROME_THEN = str((support.THEN + 11644473600) * 1000000)


def chrome_json(bar=(), other=(), synced=()):
    """A Bookmarks file as Chrome writes it. Items are ("name", "url") for a
    bookmark and ("name", [items]) for a folder."""
    def nodes(items):
        made = []
        for name, value in items:
            if isinstance(value, str):
                made.append({"type": "url", "name": name, "url": value, "date_added": CHROME_THEN, "guid": "g"})
            else:
                made.append({"type": "folder", "name": name, "children": nodes(value), "date_added": CHROME_THEN})
        return made

    def root(name, items):
        return {"type": "folder", "name": name, "children": nodes(items), "date_added": CHROME_THEN}

    return json.dumps({"checksum": "0", "version": 1, "roots": {
        "bookmark_bar": root("Bookmarks bar", bar), "other": root("Other bookmarks", other),
        "synced": root("Mobile bookmarks", synced)}})


def firefox_database(path, toolbar=(), menu=(), unfiled=()):
    """A places.sqlite with the two tables bookmarks live in, laid out as
    Firefox lays them out. Items are as for chrome_json()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(path)
    database.executescript("""
        CREATE TABLE moz_places (id INTEGER PRIMARY KEY, url LONGVARCHAR, title LONGVARCHAR);
        CREATE TABLE moz_bookmarks (id INTEGER PRIMARY KEY, type INTEGER, fk INTEGER DEFAULT NULL, parent INTEGER,
            position INTEGER, title LONGVARCHAR, keyword_id INTEGER, folder_type TEXT, dateAdded INTEGER,
            lastModified INTEGER, guid TEXT, syncStatus INTEGER NOT NULL DEFAULT 0, syncChangeCounter INTEGER NOT NULL DEFAULT 1);
    """)
    when = support.THEN * 1000000
    rows = [(1, 2, None, 0, 0, "", "root________"), (2, 2, None, 1, 0, "menu", "menu________"),
            (3, 2, None, 1, 1, "toolbar", "toolbar_____"), (4, 2, None, 1, 2, "tags", "tags________"),
            (5, 2, None, 1, 3, "unfiled", "unfiled_____"), (6, 2, None, 1, 4, "mobile", "mobile______")]
    for row in rows:
        database.execute("INSERT INTO moz_bookmarks (id, type, fk, parent, position, title, dateAdded, guid) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", row[:6] + (when, row[6]))
    counter = [100]

    def add(parent, items):
        for position, (name, value) in enumerate(items):
            counter[0] += 1
            identity = counter[0]
            if isinstance(value, str):
                database.execute("INSERT INTO moz_places (id, url, title) VALUES (?, ?, ?)", (identity, value, name))
                database.execute("INSERT INTO moz_bookmarks (id, type, fk, parent, position, title, dateAdded, guid) "
                                 "VALUES (?, 1, ?, ?, ?, ?, ?, ?)", (identity, identity, parent, position, name, when, f"g{identity}"))
            elif value is None:  # a dividing line in the menu
                database.execute("INSERT INTO moz_bookmarks (id, type, parent, position, dateAdded, guid) "
                                 "VALUES (?, 3, ?, ?, ?, ?)", (identity, parent, position, when, f"g{identity}"))
            else:
                database.execute("INSERT INTO moz_bookmarks (id, type, parent, position, title, dateAdded, guid) "
                                 "VALUES (?, 2, ?, ?, ?, ?, ?)", (identity, parent, position, name, when, f"g{identity}"))
                add(identity, value)

    add(3, toolbar)
    add(2, menu)
    add(5, unfiled)
    # A tag: Firefox files the page a second time below the tags folder.
    add(4, [("news", [("Tagged copy", "https://example.org/news")])])
    database.commit()
    database.close()
    return path


def outline(nodes):
    """Bookmark nodes as nested lists, to compare with."""
    return [[node["name"], outline(node["children"])] if bookmarks.is_folder(node) else (node["name"], node["url"])
            for node in nodes]


class ChromeTest(support.ImportTestCase):
    def test_folders_and_bookmarks(self):
        self.windows({f"{CHROME}/Default/Bookmarks": chrome_json(
            bar=[("Báo", "https://vnexpress.net/"), ("Work", [("Mail", "https://mail.example.com/?a=1&b=2"), ("Empty", [])])],
            other=[("Later", "https://example.org/later")])})
        nodes = bookmarks.read_chrome(str(self.drive / CHROME / "Default" / "Bookmarks"))
        self.assertEqual(outline(nodes), [
            ["Bookmarks bar", [("Báo", "https://vnexpress.net/"),
                               ["Work", [("Mail", "https://mail.example.com/?a=1&b=2"), ["Empty", []]]]]],
            ["Other bookmarks", [("Later", "https://example.org/later")]]])
        self.assertEqual(bookmarks.count(nodes), 3)
        self.assertEqual((nodes[0]["role"], nodes[1]["role"]), ("toolbar", "other"))
        self.assertEqual(nodes[0]["children"][0]["added"], support.THEN)

    def test_chrome_and_edge_are_found_in_a_windows_account(self):
        self.windows({f"{CHROME}/Default/Bookmarks": chrome_json(bar=[("A", "https://a.example/")]),
                      f"{EDGE}/Default/Bookmarks": chrome_json(other=[("B", "https://b.example/")]),
                      f"{CHROME}/Default/History": b"not looked at"})
        found = bookmarks.sources(windows.profile(self.drive, "An"))
        self.assertEqual(list(found), ["chrome", "edge"])
        self.assertEqual(found["chrome"], [("Default", str(self.drive / CHROME / "Default" / "Bookmarks"))])
        self.assertEqual(outline(bookmarks.read("edge", found["edge"])), [["Other bookmarks", [("B", "https://b.example/")]]])

    def test_several_profiles_become_folders(self):
        self.windows({f"{CHROME}/Default/Bookmarks": chrome_json(bar=[("A", "https://a.example/")]),
                      f"{CHROME}/Profile 2/Bookmarks": chrome_json(bar=[("B", "https://b.example/")]),
                      f"{CHROME}/Profile 3/Bookmarks": chrome_json(),  # no bookmarks: left out
                      f"{CHROME}/System Profile/Bookmarks": chrome_json(bar=[("no", "https://no.example/")])})
        found = bookmarks.sources(windows.profile(self.drive, "An"))
        self.assertEqual([name for name, _path in found["chrome"]], ["Default", "Profile 2", "Profile 3"])
        nodes = bookmarks.read("chrome", found["chrome"])
        self.assertEqual([node["name"] for node in nodes], ["Default", "Profile 2"])
        self.assertEqual(bookmarks.count(nodes), 2)

    def test_a_broken_file_is_no_bookmarks(self):
        self.windows({f"{CHROME}/Default/Bookmarks": b'{"roots": {"bookmark_bar": {"children": [{"type": "url"',
                      f"{EDGE}/Default/Bookmarks": b'["not", "a", "bookmarks", "file"]'})
        found = bookmarks.sources(windows.profile(self.drive, "An"))
        self.assertEqual(bookmarks.read("chrome", found["chrome"]), [])
        self.assertEqual(bookmarks.read("edge", found["edge"]), [])


class FirefoxTest(support.ImportTestCase):
    def test_folders_and_bookmarks(self):
        self.windows()
        path = firefox_database(
            self.drive / FIREFOX / "ab12cd34.default-release" / "places.sqlite",
            toolbar=[("Tin tức", "https://example.org/news"), ("Most Visited", "place:sort=8&maxResults=10")],
            menu=[("Recipes", [("Phở", "https://example.org/pho"), ("line", None), ("Deep", [("Bún", "https://example.org/bun")])])],
            unfiled=[("Untitled", "https://example.org/untitled")])
        nodes = bookmarks.read_firefox(str(path))
        self.assertEqual(outline(nodes), [
            ["Bookmarks toolbar", [("Tin tức", "https://example.org/news")]],
            ["Bookmarks menu", [["Recipes", [("Phở", "https://example.org/pho"), ["Deep", [("Bún", "https://example.org/bun")]]]]]],
            ["Other bookmarks", [("Untitled", "https://example.org/untitled")]]])
        self.assertEqual(bookmarks.count(nodes), 4, "the tagged copy and the saved search are not bookmarks")
        self.assertEqual(nodes[0]["role"], "toolbar")
        self.assertEqual(nodes[0]["children"][0]["added"], support.THEN)

    def test_the_database_on_the_drive_is_not_opened_by_sqlite(self):
        self.windows()
        path = firefox_database(self.drive / FIREFOX / "x.default" / "places.sqlite", menu=[("A", "https://a.example/")])
        before = support.snapshot(self.drive)
        connected = []
        real = sqlite3.connect

        def connect(database, *more, **named):
            connected.append(str(database))
            return real(database, *more, **named)

        with mock.patch("sqlite3.connect", side_effect=connect):
            self.assertEqual(bookmarks.count(bookmarks.read_firefox(str(path))), 1)
        self.assertEqual(len(connected), 1)
        self.assertFalse(connected[0].startswith(str(self.drive)))
        self.assertFalse(os.path.exists(connected[0]), "the temporary copy was left behind")
        self.assertEqual(support.snapshot(self.drive), before, "the Windows drive was touched")

    def test_firefox_is_found_and_empty_profiles_are_left_out(self):
        self.windows({f"{FIREFOX}/zz.broken/places.sqlite": b"this is not a database"})
        firefox_database(self.drive / FIREFOX / "ab12cd34.default-release" / "places.sqlite", menu=[("A", "https://a.example/")])
        firefox_database(self.drive / FIREFOX / "ef56.default" / "places.sqlite")
        found = bookmarks.sources(windows.profile(self.drive, "An"))
        self.assertEqual([name for name, _path in found["firefox"]], ["default-release", "default", "broken"])
        self.assertEqual(outline(bookmarks.read("firefox", found["firefox"])), [["Bookmarks menu", [("A", "https://a.example/")]]])

    def test_no_browsers(self):
        self.windows({"Users/An/Documents/a.txt": b"a"})
        self.assertEqual(bookmarks.sources(windows.profile(self.drive, "An")), {})


class HtmlTest(unittest.TestCase):
    def test_the_file_every_browser_imports(self):
        nodes = [
            bookmarks.folder("Bookmarks bar", [
                {"name": "Tom & Jerry <fans>", "url": 'https://example.org/?q="cat"&lang=vi', "added": support.THEN},
                bookmarks.folder("Việc", [{"name": "Thư", "url": "https://mail.example.com/", "added": 0}]),
            ], "toolbar"),
            bookmarks.folder("Other bookmarks", [], "other"),
        ]
        self.assertEqual(bookmarks.as_html(nodes, "Bookmarks from Chrome"), "\n".join([
            "<!DOCTYPE NETSCAPE-Bookmark-file-1>",
            '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
            "<TITLE>Bookmarks from Chrome</TITLE>",
            "<H1>Bookmarks from Chrome</H1>",
            "<DL><p>",
            '    <DT><H3 PERSONAL_TOOLBAR_FOLDER="true">Bookmarks bar</H3>',
            "    <DL><p>",
            f'        <DT><A HREF="https://example.org/?q=&quot;cat&quot;&amp;lang=vi" ADD_DATE="{support.THEN}">'
            "Tom &amp; Jerry &lt;fans&gt;</A>",
            "        <DT><H3>Việc</H3>",
            "        <DL><p>",
            '            <DT><A HREF="https://mail.example.com/">Thư</A>',
            "        </DL><p>",
            "    </DL><p>",
            '    <DT><H3 UNFILED_BOOKMARKS_FOLDER="true">Other bookmarks</H3>',
            "    <DL><p>",
            "    </DL><p>",
            "</DL><p>",
            "",
        ]))


if __name__ == "__main__":
    unittest.main()
