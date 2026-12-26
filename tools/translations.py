#!/usr/bin/env python3
"""Keeps the translations under translations/ honest. For people working on
NozaOS; an installed system only needs build_files/translations.py.

    tools/translations.py check
        Every .po file reads cleanly and every text in it is translated,
        with its placeholders, tags and line breaks intact. Every text in
        NozaOS's own programs has a translation in every language, and
        every launcher and Settings page has a translated name. The lint
        runs this.

    tools/translations.py update [program...]
        Rewrites <language>/own/*.po (all, or the named ones) to match the
        programs: new texts are
        added with an empty translation, texts no longer in the programs
        are dropped. Translations already written are kept.

    tools/translations.py gaps <locale folder> <language> <program>...
        Writes <language>/kde/<program>.po with the texts that KDE has in
        French (its most complete translation) but not in <language>, ready
        to be translated. <locale
        folder> is a copy of /usr/share/locale from an installed NozaOS.
        Texts already translated in the .po file are kept.

Where the texts of NozaOS's own programs come from:

    QML and C++   i18n("…"), i18nc("context", "…"), i18np("one", "many", n),
                  i18ncp("context", "one", "many", n)
    Python        _("…"), ngettext("one", "many", n)
    Shell         t "…"     (t is defined in each script that uses it)

The first argument must be one plain string in double quotes, or this tool
cannot find it and says so.
"""

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build_files"))
import pages  # noqa: E402  (the names of KDE's Settings pages, build_files/pages.py)
import translations as core  # noqa: E402  (the installer, build_files/translations.py)

SOURCE = ROOT / "translations"
# KDE's own product names, which no page of Settings should be called by.
KDE_WORDS = ("KDE", "Plasma", "KWin", "KRunner", "Breeze")

# NozaOS's own programs: translation file name -> where its text is.
PLASMOIDS = ROOT / "system_files/usr/share/plasma/plasmoids"
PAGES = ROOT / "settings_pages"
OWN = {
    "plasma_applet_org.nozaos.allapps": [PLASMOIDS / "org.nozaos.allapps"],
    "plasma_applet_org.nozaos.startmenu": [PLASMOIDS / "org.nozaos.startmenu"],
    "plasma_applet_org.nozaos.assistant": [PLASMOIDS / "org.nozaos.assistant"],
    "plasma_applet_org.nozaos.logomenu": [PLASMOIDS / "org.nozaos.logomenu"],
    "plasma_applet_org.nozaos.recyclebin": [PLASMOIDS / "org.nozaos.recyclebin"],
    "plasma_applet_org.nozaos.search": [PLASMOIDS / "org.nozaos.search"],
    "plasma_applet_org.nozaos.thispc": [PLASMOIDS / "org.nozaos.thispc"],
    "kcm_nozaos_accounts": [PAGES / "accounts"],
    "kcm_nozaos_ai": [PAGES / "ai"],
    "kcm_nozaos_gaming": [PAGES / "gaming"],
    "kcm_nozaos_language": [PAGES / "language"],
    "kcm_nozaos_look": [PAGES / "look"],
    "kcm_nozaos_security": [PAGES / "security"],
    "kcm_nozaos_taskbar": [PAGES / "taskbar"],
    "kcm_nozaos_update": [PAGES / "update"],
    "kcm_nozaos_windowsapps": [PAGES / "windowsapps"],
    "nozaos-ai": [ROOT / "system_files/usr/lib/nozaos-ai"],
    "nozaos-cloud": [ROOT / "system_files/usr/lib/nozaos-cloud"],
    "nozaos-menus": [ROOT / "system_files/usr/lib64/qt6/qml/org/nozaos/menus"],
    "nozaos-import": [ROOT / "system_files/usr/lib/nozaos-import"],
    "nozaos-report": [ROOT / "system_files/usr/lib/nozaos-report"],
    "nozaos-webapp": [ROOT / "webapp"],
    "nozaos-settings": [ROOT / "settings_app"],
    # The pages NozaOS adds to the Tips app; they name this file with i18nd().
    "nozaos-tips": [ROOT / "system_files/usr/share/plasma/plasma-welcome/extra-pages"],
    "nozaos": [ROOT / "system_files/usr/bin", ROOT / "system_files/usr/libexec"],
}

# Files whose Name, GenericName, Comment or Description people see, and
# which therefore need the same keys in every language.
NAMED = [
    "system_files/usr/share/applications/*.desktop",
    "system_files/usr/share/systemsettings/categories/*.desktop",
    "system_files/usr/share/plasma/plasma-welcome/*.desktop",
    "system_files/usr/share/plasma/plasmoids/*/metadata.json",
    "settings_pages/*/*.json",
]

STRING = r'"((?:[^"\\\n]|\\.)*)"'
# i18n("text"), i18nc("context", "text"), i18np("one", "many", n) and so on;
# with a "d" (i18nd, i18ndc, ...) the first string is the name of the
# translation file to look in, which the Tips pages need: they are loaded by
# a KDE program, whose own translation file a plain i18n() would search.
I18N_CALL = re.compile(r"\b(x?i18nd?(?:c|p|cp)?)\s*\(\s*")
ARGUMENT = re.compile(r"\s*" + STRING + r"\s*([,)])")
SHELL_CALL = re.compile(r'(?<![\w.-])t\s+"((?:[^"\\$`]|\\.)*)"')
C_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "'": "'"}


def c_string(body):
    """The text of a C, QML or JavaScript string literal's inside."""
    out, i = [], 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body):
            i += 1
            if body[i] == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", body[i + 1 : i + 5] or ""):
                out.append(chr(int(body[i + 1 : i + 5], 16)))
                i += 4
            else:
                out.append(C_ESCAPES.get(body[i], "\\" + body[i]))
        else:
            out.append(body[i])
        i += 1
    return "".join(out)


def texts_in_qml_or_cpp(path, problems):
    found = []
    source = path.read_text(encoding="utf-8")
    for match in I18N_CALL.finditer(source):
        kind = match.group(1).lstrip("x")
        named = kind.startswith("i18nd")
        kind = kind.replace("i18nd", "i18n", 1)
        wanted = {"i18n": 1, "i18nc": 2, "i18np": 2, "i18ncp": 3}[kind] + named
        position, strings = match.end(), []
        while len(strings) < wanted:
            argument = ARGUMENT.match(source, position)
            if argument is None:
                break
            strings.append(c_string(argument.group(1)))
            position = argument.end()
            if argument.group(2) == ")":
                break
        if len(strings) < wanted:
            line = source.count("\n", 0, match.start()) + 1
            problems.append(f"{path.relative_to(ROOT)}:{line}: {kind}() needs {wanted} plain string(s) in double quotes first")
            continue
        if named:
            strings = strings[1:]
        context = strings[0] if kind in ("i18nc", "i18ncp") else None
        rest = strings[1:] if context is not None else strings
        plural = rest[1] if kind in ("i18np", "i18ncp") else None
        found.append((context, rest[0], plural))
    return found


def texts_in_python(path, problems):
    found = []
    tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("_", "ngettext")
    ]
    for node in sorted(calls, key=lambda node: (node.lineno, node.col_offset)):
        wanted = 1 if node.func.id == "_" else 2
        strings = [a.value for a in node.args[:wanted] if isinstance(a, ast.Constant) and isinstance(a.value, str)]
        if len(strings) < wanted:
            problems.append(f"{path.relative_to(ROOT)}:{node.lineno}: {node.func.id}() needs {wanted} plain string(s) first")
            continue
        found.append((None, strings[0], strings[1] if wanted == 2 else None))
    return found


def texts_in_shell(path, problems):
    try:
        source = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []
    if not source.startswith("#!") or "sh" not in source.splitlines()[0]:
        return []
    found = []
    for match in SHELL_CALL.finditer(source):
        # Inside double quotes the shell keeps \n as two characters, which is
        # what kdialog and printf turn into a line break; \" and \\ lose
        # their backslash.
        text = re.sub(r'\\(["\\])', r"\1", match.group(1))
        found.append((None, text, None))
    return found


def own_texts(domain, problems):
    """The texts of one of NozaOS's programs, in the order they appear,
    without repeats, with the places each is used."""
    texts = {}
    for folder in OWN[domain]:
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.suffix in (".qml", ".js", ".cpp", ".h"):
                found = texts_in_qml_or_cpp(path, problems)
            elif path.suffix == ".py":
                found = texts_in_python(path, problems)
            elif path.suffix == "" or path.suffix == ".sh":
                found = texts_in_shell(path, problems)
            else:
                continue
            for key in found:
                texts.setdefault(key, []).append(str(path.relative_to(ROOT)))
    return texts


def quote(text):
    """A string as .po lines."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\t", "\\t").replace("\r", "\\r")
    parts = escaped.split("\n")
    if len(parts) == 1:
        return f'"{escaped}"'
    lines = [part + "\\n" for part in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
    return '""\n' + "\n".join(f'"{line}"' for line in lines)


def po_text(language, entries, intro):
    """A .po file. entries: (context, text, plural, [translations], [comment lines])."""
    out = [f"# {line}".rstrip() for line in intro]
    out += ['msgid ""', 'msgstr ""']
    out += [f'"{line}\\n"' for line in core.header(language).splitlines()]
    out.append("")
    for context, text, plural, translations, comments in entries:
        out += [f"#. {line}" for line in comments]
        if context is not None:
            out.append(f"msgctxt {quote(context)}")
        out.append(f"msgid {quote(text)}")
        if plural is not None:
            out.append(f"msgid_plural {quote(plural)}")
            forms = translations or [""]
            out += [f"msgstr[{index}] {quote(form)}" for index, form in enumerate(forms)]
        else:
            out.append(f"msgstr {quote(translations[0] if translations else '')}")
        out.append("")
    return "\n".join(out)


def languages():
    return sorted(path.name for path in SOURCE.iterdir() if path.is_dir()) if SOURCE.is_dir() else []


def existing(path):
    """{(context, text, plural): [translations]} of a .po file, or {}."""
    if not path.exists():
        return {}
    return {
        (e["context"], e["text"], e["plural"]): e["translations"]
        for e in core.parse_po(path.read_text(encoding="utf-8"), str(path))
    }


def update(only=()):
    problems = []
    unknown = [domain for domain in only if domain not in OWN]
    if unknown:
        print(f"Not one of NozaOS's programs: {' '.join(unknown)}", file=sys.stderr)
        return 2
    for language in languages():
        for domain in only or OWN:
            texts = own_texts(domain, problems)
            path = SOURCE / language / "own" / f"{domain}.po"
            if not texts:
                continue
            old = existing(path)
            entries = [
                (context, text, plural, old.get((context, text, plural), []), sorted(set(places)))
                for (context, text, plural), places in texts.items()
            ]
            intro = [
                f"{domain}: one of NozaOS's own programs, in {language}.",
                "Kept in step with the program by: tools/translations.py update",
            ]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(po_text(language, entries, intro), encoding="utf-8")
            empty = sum(1 for e in entries if not e[3] or not all(e[3]))
            print(f"{path.relative_to(ROOT)}: {len(entries)} texts, {empty} to translate")
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


# What must be the same in a text and its translation.
PLACEHOLDER = re.compile(r"%(?:\d+|n)|\{[A-Za-z_][A-Za-z0-9_]*\}|%\([A-Za-z_]+\)[sd]|%[sd]")
TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9]*(?:\s[^<>]*)?/?>")
ENTITY = re.compile(r"&(?:amp|lt|gt|quot|apos|nbsp);")


def tag_names(text):
    return sorted(re.sub(r"\s.*?(/?>)$", r"\1", tag, flags=re.S) for tag in TAG.findall(text))


def faults(text, translation, plural=False):
    """What is wrong with one translation, as short phrases."""
    found = []
    if not translation:
        return ["not translated"]
    wanted, got = sorted(PLACEHOLDER.findall(text)), sorted(PLACEHOLDER.findall(translation))
    # "1 file" may be written without its number where the language has one
    # form for every count; nothing else may lose a placeholder.
    if wanted != got and not (plural and set(got) >= set(wanted) - {"%1", "%n"} and set(got) <= set(wanted)):
        found.append(f"placeholders differ: {' '.join(wanted) or 'none'} against {' '.join(got) or 'none'}")
    if tag_names(text) != tag_names(translation):
        found.append(f"tags differ: {' '.join(tag_names(text)) or 'none'} against {' '.join(tag_names(translation)) or 'none'}")
    if sorted(ENTITY.findall(text)) != sorted(ENTITY.findall(translation)):
        found.append("the &…; codes differ")
    if text.endswith("\n") != translation.endswith("\n"):
        found.append("the line break at the end differs")
    if (text[:1] == " ") != (translation[:1] == " ") or (text[-1:] == " ") != (translation[-1:] == " "):
        found.append("the space at the start or end differs")
    if "\x04" in translation or "\0" in translation:
        found.append("holds a control character")
    return found


def check_named(problems):
    """Launchers, Settings groups and pages have a name in every language."""
    for pattern in NAMED:
        for path in sorted(ROOT.glob(pattern)):
            shown = str(path.relative_to(ROOT))
            if path.suffix == ".json":
                data = json.loads(path.read_text(encoding="utf-8")).get("KPlugin", {})
                keys = [key for key in ("Name", "Description") if key in data]
                have = set(data)
            else:
                lines = path.read_text(encoding="utf-8").splitlines()
                section, have = "", set()
                for line in lines:
                    if line.startswith("["):
                        section = line
                    elif "=" in line and section == "[Desktop Entry]":
                        have.add(line.split("=", 1)[0])
                if "NoDisplay=true" in lines or "Hidden=true" in lines:
                    continue
                keys = [key for key in ("Name", "GenericName", "Comment") if key in have]
            for language in languages():
                for key in keys:
                    if f"{key}[{language}]" not in have:
                        problems.append(f"{shown}: no {key}[{language}]")


def check_pages(problems):
    """KDE's Settings pages: every page has a name that is a clean, short line."""
    files = {language: SOURCE / language / "pages.json" for language in languages()}
    for language, path in files.items():
        shown = path.relative_to(ROOT)
        if not path.is_file():
            problems.append(f"{shown}: missing")
            continue
        listed = json.loads(path.read_text(encoding="utf-8"))
        for page in pages.NAMES:
            if page not in listed:
                problems.append(f"{shown}: {page} has a NozaOS name but none in {language}")
        for page, texts in listed.items():
            for key in ("name", "description"):
                text = texts.get(key, "-" if key == "description" else "")
                if not text or text != text.strip() or "\n" in text or len(text) > 80:
                    problems.append(f"{shown}: {page}: the {key} is empty, untidy or too long")
            for word in KDE_WORDS:
                if word in texts.get("name", ""):
                    problems.append(f"{shown}: {page}: the name says {word}")


def check():
    problems = []
    count = 0
    for language in languages():
        forms = int(re.search(r"nplurals=(\d+)", core.PLURAL_FORMS.get(language, "nplurals=2")).group(1))
        for path in sorted((SOURCE / language).rglob("*.po")):
            shown = str(path.relative_to(ROOT))
            try:
                entries = core.parse_po(path.read_text(encoding="utf-8"), shown)
            except ValueError as error:
                problems.append(str(error))
                continue
            seen = set()
            for entry in entries:
                count += 1
                where = f"{shown}:{entry['line']}"
                key = core.mo_key(entry)
                if key in seen:
                    problems.append(f"{where}: the same text is in this file twice")
                seen.add(key)
                translations = entry["translations"] or [""]
                if entry["plural"] is not None and len(translations) != forms:
                    problems.append(f"{where}: {len(translations)} plural form(s), {language} has {forms}")
                for translation in translations:
                    for fault in faults(entry["plural"] or entry["text"], translation, entry["plural"] is not None):
                        problems.append(f"{where}: {fault}: {entry['text'][:60]!r}")
        for domain in OWN:
            texts = own_texts(domain, problems)
            path = SOURCE / language / "own" / f"{domain}.po"
            have = existing(path)
            for key in texts:
                if key not in have:
                    problems.append(f"{path.relative_to(ROOT)}: missing {key[1][:60]!r} (run tools/translations.py update)")
            for key in have:
                if key not in texts:
                    problems.append(f"{path.relative_to(ROOT)}: {key[1][:60]!r} is no longer in the program (run tools/translations.py update)")
    check_named(problems)
    check_pages(problems)
    for problem in problems[:200]:
        print(problem)
    if len(problems) > 200:
        print(f"… and {len(problems) - 200} more")
    print(f"{count} translated texts checked in {', '.join(languages()) or 'no language'}: {len(problems)} problem(s)")
    return 1 if problems else 0


# The translators' own names and addresses, as text or as context: KDE shows no
# credit when these are left alone, and there is no name to put there.
SKIP = {"NAME OF TRANSLATORS", "EMAIL OF TRANSLATORS"}


def gaps(locale_dir, language, domains):
    locale_dir = Path(locale_dir)
    for domain in domains:
        french = core.read_mo((locale_dir / "fr/LC_MESSAGES" / f"{domain}.mo").read_bytes())
        target = locale_dir / language / "LC_MESSAGES" / f"{domain}.mo"
        have = core.read_mo(target.read_bytes()) if target.exists() else {}
        path = SOURCE / language / "kde" / f"{domain}.po"
        old = existing(path)
        entries = []
        for key in french:
            if key == "" or key in have:
                continue
            context, _, rest = key.rpartition("\x04")
            context = context if "\x04" in key else None
            text, _, plural = rest.partition("\0")
            plural = plural if "\0" in rest else None
            if text in SKIP or context in SKIP:
                continue
            entries.append((context, text, plural, old.get((context, text, plural), []), []))
        if not entries:
            print(f"{domain}: nothing missing")
            continue
        intro = [
            f"{domain}: text of this KDE program that KDE has not translated into {language}.",
            "KDE's own translation wins wherever it has one.",
            "The list of texts is made by: tools/translations.py gaps",
        ]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(po_text(language, entries, intro), encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {len(entries)} texts")
    return 0


def main(arguments):
    if arguments == ["check"]:
        return check()
    if arguments[:1] == ["update"]:
        return update(arguments[1:])
    if len(arguments) >= 4 and arguments[0] == "gaps":
        return gaps(arguments[1], arguments[2], arguments[3:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
