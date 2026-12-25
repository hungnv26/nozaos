"""Word files and spreadsheets made from what a model writes (change plan 19c)."""

import io
import unittest
import xml.etree.ElementTree as ElementTree
import zipfile

import support  # noqa: F401  (finds the package)

from nozaos_ai import documents

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

STORY = """# Danh sách: Đà Lạt

Pack **light**, bring a *warm* layer & a <coat>.

- jacket
  - long
- [ ] socks

1. Book
2. Pack

Then:

1. Rest

| Item | Cost |
|---|---:|
| Bus \\| train | 250 |

file_name_here and 2*3*4 stay.
"""


class Files(unittest.TestCase):
    def parts(self, made):
        with zipfile.ZipFile(io.BytesIO(made)) as pack:
            self.assertIsNone(pack.testzip())
            # Every part can be read, and every part that is promised is there.
            parts = {name: ElementTree.fromstring(pack.read(name)) for name in pack.namelist()}
        for entry in parts["[Content_Types].xml"]:
            if "PartName" in entry.attrib:
                self.assertIn(entry.attrib["PartName"][1:], parts)
        return parts

    def lines(self, text):
        body = self.parts(documents.word(text))["word/document.xml"]
        return ["".join(node.text or "" for node in paragraph.iter(W + "t")) for paragraph in body.iter(W + "p")]

    def cells(self, text, sheet=1):
        found = {}
        for cell in self.parts(documents.spreadsheet(text))[f"xl/worksheets/sheet{sheet}.xml"].iter(S + "c"):
            for kind in ("v", "f"):
                for node in cell.iter(S + kind):
                    found[cell.attrib["r"]] = (kind, node.text)
            for node in cell.iter(S + "t"):
                found[cell.attrib["r"]] = ("t", node.text)
        return found


class Word(Files):
    def test_markdown(self):
        lines = self.lines(STORY)
        for line in ("Danh sách: Đà Lạt", "Pack light, bring a warm layer & a <coat>.", "jacket", "long", "☐  socks", "Bus | train",
                     "file_name_here and 2*3*4 stay."):
            self.assertIn(line, lines)
        body = self.parts(documents.word(STORY))["word/document.xml"]
        self.assertEqual([node.attrib[W + "val"] for node in body.iter(W + "pStyle")], ["Heading1"])
        # Three lists, each with a number of its own: the last starts at 1.
        self.assertEqual([node.attrib[W + "val"] for node in body.iter(W + "numId")], ["1", "1", "2", "2", "4"])
        self.assertEqual(len(list(body.iter(W + "tr"))), 2)

    def test_a_web_page(self):
        page = ("<!DOCTYPE html><html><head><title>T</title><style>p{}</style></head><body><h1>The Cat</h1><p>On a <b>rocky</b>\n point &amp; more</p>"
                "<script>alert(1)</script><ul><li>one</li></ul><table><tr><th>A</th></tr><tr><td>1</td></tr></table></body></html>")
        self.assertEqual([line for line in self.lines(page) if line], ["The Cat", "On a rocky point & more", "one", "A", "1"])

    def test_nothing_and_odd_signs(self):
        for text in ("", "\n\n", "a\x00b\x0bc", "|", "| a |\n|---|", "```\ncode <x>\n```", "**", "# "):
            self.parts(documents.word(text))
        self.assertEqual(self.lines("a\x00b")[0], "ab")

    def test_plain_text_keeps_its_lines(self):
        self.assertEqual(self.lines("Dear Sam,\n\n2026. A year.\n3. not a list")[1], "2026. A year.3. not a list")


class Spreadsheet(Files):
    def test_csv(self):
        cells = self.cells('Item,Cost,Phone\n"Food, drink",350.5,0412345678\nTotal,=SUM(B2:B2),-3\n')
        self.assertEqual(cells["A2"], ("t", "Food, drink"))
        self.assertEqual(cells["B2"], ("v", "350.5"))
        self.assertEqual(cells["C2"], ("t", "0412345678"), "a phone number keeps its 0")
        self.assertEqual(cells["B3"], ("f", "SUM(B2:B2)"))
        self.assertEqual(cells["C3"], ("v", "-3"))

    def test_other_separators_and_a_fence(self):
        self.assertEqual(self.cells("```csv\na;b\n1,5;2\n```")["B2"], ("v", "2"))
        self.assertEqual(self.cells("a\tb\n1\t2")["B2"], ("v", "2"))

    def test_a_sheet_for_each_table(self):
        text = "# Jan/2026\n\n| A |\n|---|\n| 1 |\n\n# Jan/2026\n\n| A |\n|---|\n| 2 |\n"
        names = [sheet.attrib["name"] for sheet in self.parts(documents.spreadsheet(text))["xl/workbook.xml"].iter(S + "sheet")]
        self.assertEqual(names, ["Jan 2026", "Jan 2026 2"])
        self.assertEqual(self.cells(text, 2)["A2"], ("v", "2"))

    def test_nothing_and_many_columns(self):
        self.parts(documents.spreadsheet(""))
        self.assertIn("AB1", self.cells(",".join(["x"] * 28)))


class Names(unittest.TestCase):
    def test_only_these_two_are_made(self):
        for name in ("a.docx", "A.DOCX", "b.xlsx"):
            self.assertEqual(documents.make(name, "x")[:2], b"PK")
        for name in ("a.txt", "a.html", "docx", "a.csv"):
            self.assertIsNone(documents.make(name, "x"))


if __name__ == "__main__":
    unittest.main()
