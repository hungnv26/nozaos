"""Word documents (.docx) and spreadsheets (.xlsx), made from plain text.

A model writes text. Asked for a Word file it used to look for a program to
turn its text into one, and on this system that took up to eight tries. So
write_file makes the real file itself when the name ends in .docx or .xlsx:

* a document from Markdown or HTML: headings, paragraphs, bold and italic,
  lists, tables;
* a spreadsheet from CSV, or from the tables in Markdown or HTML: one sheet a
  table, the first row as its heading, numbers as numbers, "=SUM(B2:B5)" as a
  formula.

Both are zip files with a few XML files in them. Nothing is read from
anywhere else, and nothing in the text is ever run.
"""

import csv
import html
import html.parser
import io
import re
import zipfile

KINDS = (".docx", ".xlsx")

# Office files that cannot be written as text, and are not made here.
NOT_TEXT = (".doc", ".xls", ".ppt", ".pptx", ".odt", ".ods", ".odp", ".pdf", ".docm", ".xlsm")

_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_VIETNAMESE = re.compile("[ăđơưĂĐƠƯẠ-ỹ]")
_NUMBER = re.compile(r"-?(0|[1-9]\d{0,14})(\.\d{1,10})?")


def _x(text):
    return html.escape(_BAD.sub("", text), quote=True)


# -- reading what the model wrote ---------------------------------------------
# A document is a list of blocks: ("heading", level, runs), ("text", runs),
# ("item", numbered, depth, list number, runs), ("table", rows of runs).
# `numbered` is None for a box to tick: the box stands where the dot would.
# A run is (text, bold, italic).
_INLINE = re.compile(r"\*\*(?P<b>.+?)\*\*|__(?P<b2>.+?)__|(?<![\w*])\*(?P<i>[^*\s](?:[^*]*[^*\s])?)\*(?![\w*])"
                     r"|(?<!\w)_(?P<i2>[^_\s](?:[^_]*[^_\s])?)_(?!\w)|`(?P<c>[^`]+)`|\[(?P<l>[^\]]+)\]\((?P<u>[^)\s]+)\)")


def _runs(text, bold=False, italic=False):
    runs, at = [], 0
    for found in _INLINE.finditer(text):
        if found.start() > at:
            runs.append((text[at:found.start()], bold, italic))
        strong, slanted = found["b"] or found["b2"], found["i"] or found["i2"]
        if strong:
            runs += _runs(strong, True, italic)
        elif slanted:
            runs += _runs(slanted, bold, True)
        elif found["c"]:
            runs.append((found["c"], bold, italic))
        else:
            address = "" if found["u"] == found["l"] else f" ({found['u']})"
            runs.append((found["l"] + address, bold, italic))
        at = found.end()
    if at < len(text):
        runs.append((text[at:], bold, italic))
    return runs


def _cells(line):
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line)]


_RULE = re.compile(r"\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*")
_ITEM = re.compile(r"(?P<space>\s*)(?:(?P<bullet>[-*+•–])|(?P<number>\d{1,3})[.)])\s+(?P<text>.*)")
_BOX = re.compile(r"\[([ xX])\]\s+(.*)")


def _markdown(text):
    blocks, waiting, lists, code = [], [], 0, False
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    def flush():
        if waiting:
            blocks.append(("text", _runs("\n".join(waiting))))
            waiting.clear()

    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if line.strip().startswith("```"):
            flush()
            code = not code
            continue
        if code:
            blocks.append(("text", [(line, False, False)]))
            continue
        if not line.strip():
            flush()
            continue
        heading = re.fullmatch(r"\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*", line)
        if heading:
            flush()
            blocks.append(("heading", len(heading[1]), _runs(heading[2])))
            continue
        if "|" in line and index < len(lines) and "|" in lines[index] and _RULE.fullmatch(lines[index]):
            flush()
            rows = [_cells(line)]
            index += 1
            while index < len(lines) and "|" in lines[index] and lines[index].strip():
                rows.append(_cells(lines[index]))
                index += 1
            blocks.append(("table", [[_runs(cell) for cell in row] for row in rows]))
            continue
        if re.fullmatch(r"\s*([-*_])(\s*\1){2,}\s*", line):
            flush()
            continue
        item = _ITEM.fullmatch(line)
        # A line of a paragraph that only begins like a list ("2026. ...").
        if item and not (waiting and item["number"] not in (None, "1")):
            flush()
            words = item["text"]
            box = _BOX.fullmatch(words)
            if box:
                words = ("☐  " if box[1] == " " else "☑  ") + box[2]
            before = blocks[-1] if blocks else None
            if not (before and before[0] == "item"):
                lists += 1
            depth = min(len(item["space"].expandtabs(4)) // 2, 3)
            blocks.append(("item", None if box else item["number"] is not None, depth, lists, _runs(words)))
            continue
        waiting.append(line.strip())
    flush()
    return blocks


class _Page(html.parser.HTMLParser):
    """HTML as blocks. What a page runs or looks like is left out."""

    SILENT = ("script", "style", "title", "head", "template")
    ENDS = ("p", "div", "section", "article", "header", "footer", "blockquote", "pre", "ul", "ol", "table", "body", "main", "figure", "hr")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.runs, self.silent = [], [], 0
        self.bold = self.italic = 0
        self.lists, self.count = [], 0
        self.heading = 0
        self.item = None
        self.rows = self.row = self.cell = None

    def _flush(self):
        runs, self.runs = self.runs, []
        while runs and not runs[0][0].strip():
            runs.pop(0)
        while runs and not runs[-1][0].strip():
            runs.pop()
        if not runs:
            return
        runs[0] = (runs[0][0].lstrip(), *runs[0][1:])
        runs[-1] = (runs[-1][0].rstrip(), *runs[-1][1:])
        if self.cell is not None:
            self.cell += ([("\n", False, False)] if self.cell else []) + runs
        elif self.heading:
            self.blocks.append(("heading", self.heading, runs))
        elif self.item:
            self.blocks.append(("item", *self.item, runs))
        else:
            self.blocks.append(("text", runs))

    def handle_starttag(self, tag, attrs):
        if tag in self.SILENT:
            self.silent += tag != "head"
        elif tag in ("b", "strong", "th"):
            if tag == "th":
                self._cell()
            else:
                self.bold += 1
        elif tag in ("i", "em"):
            self.italic += 1
        elif tag == "br":
            self.runs.append(("\n", False, False))
        elif re.fullmatch("h[1-6]", tag):
            self._flush()
            self.heading = int(tag[1])
        elif tag in ("ul", "ol"):
            self._flush()
            if not self.lists:
                self.count += 1
            self.lists.append(tag == "ol")
        elif tag == "li":
            self._flush()
            self.item = (bool(self.lists and self.lists[-1]), min(max(len(self.lists) - 1, 0), 3), self.count)
        elif tag == "table":
            self._flush()
            self.rows = []
        elif tag == "tr" and self.rows is not None:
            self._row()
            self.row = []
        elif tag == "td":
            self._cell()
        elif tag in self.ENDS:
            self._flush()

    def _cell(self):
        self._flush()
        if self.cell is not None and self.row is not None:
            self.row.append(self.cell)
        self.cell = [] if self.row is not None else None

    def _row(self):
        self._flush()
        if self.cell is not None and self.row is not None:
            self.row.append(self.cell)
        self.cell = None
        if self.row:
            self.rows.append(self.row)
        self.row = None

    def handle_endtag(self, tag):
        if tag in self.SILENT:
            self.silent -= tag != "head" and self.silent > 0
        elif tag in ("b", "strong"):
            self.bold = max(0, self.bold - 1)
        elif tag in ("i", "em"):
            self.italic = max(0, self.italic - 1)
        elif re.fullmatch("h[1-6]", tag):
            self._flush()
            self.heading = 0
        elif tag == "li":
            self._flush()
            self.item = None
        elif tag in ("ul", "ol"):
            self._flush()
            if self.lists:
                self.lists.pop()
            self.item = None
        elif tag == "tr" and self.rows is not None:
            self._row()
        elif tag == "table" and self.rows is not None:
            self._row()
            if self.rows:
                self.blocks.append(("table", self.rows))
            self.rows = None
        elif tag in self.ENDS:
            self._flush()

    def handle_data(self, data):
        if self.silent:
            return
        text = re.sub(r"\s+", " ", data)
        if text.strip() or self.runs:
            self.runs.append((text, self.bold > 0, self.italic > 0))

    def close(self):
        super().close()
        self._flush()


_HTML = re.compile(r"\s*(<!doctype html|<html|<head|<body|<(h[1-6]|p|div|table|ul|ol|section|article)\b[^>]*>)", re.IGNORECASE)


def blocks_of(text):
    if not _HTML.match(text):
        return _markdown(text)
    page = _Page()
    page.feed(text)
    page.close()
    return page.blocks


# -- a Word document ------------------------------------------------------------
_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_TYPES = _HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' \
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' \
    '<Default Extension="xml" ContentType="application/xml"/>{parts}</Types>'
_RELATIONS = _HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{parts}</Relationships>'
_OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
_FONT = "Liberation Sans"


def _relation(number, kind, target):
    return f'<Relationship Id="rId{number}" Type="{_OFFICE}{kind}" Target="{target}"/>'


def _word_runs(runs, bold=False):
    out = []
    for text, strong, slanted in runs:
        look = ("<w:b/>" if strong or bold else "") + ("<w:i/>" if slanted else "")
        look = f"<w:rPr>{look}</w:rPr>" if look else ""
        for number, part in enumerate(text.split("\n")):
            if number:
                out.append("<w:r><w:br/></w:r>")
            if part:
                out.append(f'<w:r>{look}<w:t xml:space="preserve">{_x(part)}</w:t></w:r>')
    return "".join(out)


def _paragraph(runs, look="", bold=False):
    return f"<w:p>{f'<w:pPr>{look}</w:pPr>' if look else ''}{_word_runs(runs, bold)}</w:p>"


def _word_table(rows):
    columns = max(len(row) for row in rows)
    # The page is 9638 twentieths of a point wide between its margins.
    width = 9638 // columns
    edges = "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>'
                    for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    out = [f'<w:tbl><w:tblPr><w:tblW w:w="{width * columns}" w:type="dxa"/><w:tblBorders>{edges}</w:tblBorders>'
           '<w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'
           f'<w:tblGrid>{f"""<w:gridCol w:w="{width}"/>""" * columns}</w:tblGrid>']
    for number, row in enumerate(rows):
        out.append("<w:tr>" + ("<w:trPr><w:tblHeader/></w:trPr>" if number == 0 else ""))
        for cell in [*row, *[[]] * (columns - len(row))]:
            shade = '<w:shd w:val="clear" w:color="auto" w:fill="EDEDED"/>' if number == 0 else ""
            out.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}</w:tcPr>'
                       + _paragraph(cell, '<w:spacing w:before="40" w:after="40"/>', bold=number == 0) + "</w:tc>")
        out.append("</w:tr>")
    return "".join(out) + "</w:tbl>" + _paragraph([])


def _word_styles(language):
    sizes = {1: 36, 2: 30, 3: 26, 4: 24, 5: 22, 6: 22}
    headings = "".join(
        f'<w:style w:type="paragraph" w:styleId="Heading{level}"><w:name w:val="heading {level}"/><w:basedOn w:val="Normal"/>'
        f'<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="{280 if level < 3 else 200}" w:after="100"/>'
        f'<w:outlineLvl w:val="{level - 1}"/></w:pPr><w:rPr><w:b/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr></w:style>'
        for level, size in sizes.items())
    return (_HEAD + f'<w:styles {_W}><w:docDefaults><w:rPrDefault><w:rPr>'
            f'<w:rFonts w:ascii="{_FONT}" w:hAnsi="{_FONT}" w:cs="{_FONT}" w:eastAsia="{_FONT}"/><w:sz w:val="22"/><w:szCs w:val="22"/>'
            f'<w:lang w:val="{language}"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="276" w:lineRule="auto"/>'
            '</w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            f'{headings}</w:styles>')


def _word_lists(count):
    def levels(numbered):
        out = []
        for depth in range(4):
            shape = ("decimal", f"%{depth + 1}.") if numbered else ("bullet", "•◦▪•"[depth])
            out.append(f'<w:lvl w:ilvl="{depth}"><w:start w:val="1"/><w:numFmt w:val="{shape[0]}"/><w:lvlText w:val="{shape[1]}"/><w:lvlJc w:val="left"/>'
                       f'<w:pPr><w:ind w:left="{500 * (depth + 1)}" w:hanging="360"/></w:pPr></w:lvl>')
        return "".join(out)

    # Each list has its two numbers, so that a second list starts at 1 again.
    kinds = "".join(f'<w:abstractNum w:abstractNumId="{kind}"><w:multiLevelType w:val="hybridMultilevel"/>{levels(kind == 1)}</w:abstractNum>' for kind in (0, 1))
    uses = "".join(
        f'<w:num w:numId="{2 * number - 1}"><w:abstractNumId w:val="0"/></w:num>'
        f'<w:num w:numId="{2 * number}"><w:abstractNumId w:val="1"/>'
        + "".join(f'<w:lvlOverride w:ilvl="{depth}"><w:startOverride w:val="1"/></w:lvlOverride>' for depth in range(4)) + "</w:num>"
        for number in range(1, count + 1))
    return _HEAD + f"<w:numbering {_W}>{kinds}{uses}</w:numbering>"


def word(text):
    """A .docx with this text in it, as bytes."""
    blocks = blocks_of(text)
    body, lists = [], 1
    for block in blocks:
        if block[0] == "heading":
            body.append(_paragraph(block[2], f'<w:pStyle w:val="Heading{block[1]}"/>'))
        elif block[0] == "item":
            _kind, numbered, depth, number, runs = block
            lists = max(lists, number)
            if numbered is None:
                body.append(_paragraph(runs, f'<w:spacing w:after="60"/><w:ind w:left="{500 * (depth + 1)}" w:hanging="360"/>'))
                continue
            body.append(_paragraph(runs, f'<w:numPr><w:ilvl w:val="{depth}"/><w:numId w:val="{2 * number - (not numbered)}"/></w:numPr>'
                                         '<w:spacing w:after="60"/>'))
        elif block[0] == "table":
            body.append(_word_table(block[1]))
        else:
            body.append(_paragraph(block[1]))
    page = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
    main = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    return _zip({
        "[Content_Types].xml": _TYPES.format(parts="".join(
            f'<Override PartName="/word/{name}.xml" ContentType="{main}{kind}+xml"/>'
            for name, kind in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering")))),
        "_rels/.rels": _RELATIONS.format(parts=_relation(1, "officeDocument", "word/document.xml")),
        "word/_rels/document.xml.rels": _RELATIONS.format(
            parts=_relation(1, "styles", "styles.xml") + _relation(2, "numbering", "numbering.xml")),
        "word/document.xml": _HEAD + f'<w:document {_W}><w:body>{"".join(body) or _paragraph([])}{page}</w:body></w:document>',
        "word/styles.xml": _word_styles("vi-VN" if _VIETNAMESE.search(text) else "en-US"),
        "word/numbering.xml": _word_lists(lists),
    })


# -- a spreadsheet ----------------------------------------------------------------
_S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'


def _plain(runs):
    return "".join(text for text, _bold, _italic in runs).strip()


def _csv(text):
    text = text.strip("\n")
    first = text.split("\n", 1)[0]
    mark = max((",", ";", "\t"), key=first.count)
    return [[cell.strip() for cell in row] for row in csv.reader(io.StringIO(text), delimiter=mark, skipinitialspace=True) if any(cell.strip() for cell in row)]


def sheets_of(text):
    """[(name, rows)]: the tables of Markdown or HTML, each named after the
    heading above it, or the one table CSV is."""
    sheets, title = [], ""
    fenced = re.fullmatch(r"\s*```\w*\n(.*?)\n?```\s*", text, re.DOTALL)
    text = fenced[1] if fenced else text
    for block in blocks_of(text):
        if block[0] == "heading":
            title = _plain(block[2])
        elif block[0] == "table":
            sheets.append((title, [[_plain(cell) for cell in row] for row in block[1]]))
            title = ""
    if not sheets:
        sheets = [("", _csv(text))]
    named, used = [], set()
    for number, (name, rows) in enumerate(sheets, 1):
        name = re.sub(r"[\[\]:*?/\\']", " ", name).strip()[:28] or f"Sheet{number}"
        while name.lower() in used:
            name = f"{name[:25]} {number}"
        used.add(name.lower())
        named.append((name, rows))
    return named


def _column(index):
    letters = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def _cell(place, value, heading):
    look = ' s="1"' if heading else ""
    if not value:
        return ""
    if _NUMBER.fullmatch(value) and not heading:
        return f'<c r="{place}"{look}><v>{value}</v></c>'
    if len(value) > 1 and value.startswith("=") and not heading:
        return f'<c r="{place}"{look}><f>{_x(value[1:])}</f></c>'
    return f'<c r="{place}" t="inlineStr"{look}><is><t>{_x(value)}</t></is></c>'


def _sheet(rows):
    columns = max((len(row) for row in rows), default=1)
    widths = [min(60, max([8, *(len(row[at]) + 2 for row in rows if at < len(row) and not row[at].startswith("="))])) for at in range(columns)]
    cols = "".join(f'<col min="{at}" max="{at}" width="{width}" customWidth="1"/>' for at, width in enumerate(widths, 1))
    body = "".join(
        f'<row r="{number}">' + "".join(_cell(f"{_column(at)}{number}", value, number == 1) for at, value in enumerate(row)) + "</row>"
        for number, row in enumerate(rows, 1))
    still = ('<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
             if len(rows) > 1 else "")
    return _HEAD + f"<worksheet {_S}>{still}<cols>{cols}</cols><sheetData>{body}</sheetData></worksheet>"


def spreadsheet(text):
    """An .xlsx with this text's tables in it, as bytes."""
    sheets = sheets_of(text)
    main = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    numbers = range(1, len(sheets) + 1)
    font = f'<name val="{_FONT}"/>'
    files = {
        "[Content_Types].xml": _TYPES.format(parts=f'<Override PartName="/xl/workbook.xml" ContentType="{main}sheet.main+xml"/>'
                                             f'<Override PartName="/xl/styles.xml" ContentType="{main}styles+xml"/>'
                                             + "".join(f'<Override PartName="/xl/worksheets/sheet{n}.xml" ContentType="{main}worksheet+xml"/>' for n in numbers)),
        "_rels/.rels": _RELATIONS.format(parts=_relation(1, "officeDocument", "xl/workbook.xml")),
        "xl/_rels/workbook.xml.rels": _RELATIONS.format(parts="".join(_relation(n, "worksheet", f"worksheets/sheet{n}.xml") for n in numbers)
                                                        + _relation(len(sheets) + 1, "styles", "styles.xml")),
        "xl/workbook.xml": _HEAD + f'<workbook {_S} xmlns:r="{_OFFICE[:-1]}"><sheets>'
                           + "".join(f'<sheet name="{_x(name)}" sheetId="{n}" r:id="rId{n}"/>' for n, (name, _rows) in enumerate(sheets, 1))
                           + '</sheets><calcPr calcId="0" fullCalcOnLoad="1"/></workbook>',
        "xl/styles.xml": _HEAD + f'<styleSheet {_S}><fonts count="2"><font><sz val="11"/>{font}</font><font><b/><sz val="11"/>{font}</font></fonts>'
                         '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
                         '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
                         '<cellXfs count="2"><xf fontId="0"/><xf fontId="1" applyFont="1"/></cellXfs></styleSheet>',
    }
    for number, (_name, rows) in enumerate(sheets, 1):
        files[f"xl/worksheets/sheet{number}.xml"] = _sheet(rows)
    return _zip(files)


def _zip(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as pack:
        for name, text in files.items():
            # One fixed date: the same text makes the same file.
            pack.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), text.encode("utf-8"), zipfile.ZIP_DEFLATED)
    return out.getvalue()


def make(path, text):
    """The bytes for a file with this name, or None when it is plain text."""
    name = path.lower()
    if name.endswith(".docx"):
        return word(text)
    if name.endswith(".xlsx"):
        return spreadsheet(text)
    return None
