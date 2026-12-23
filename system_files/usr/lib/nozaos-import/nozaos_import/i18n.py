"""The text people see, in the desktop's language.

English is the language the code is written in. Translations are ordinary
gettext files, /usr/share/locale/<language>/LC_MESSAGES/nozaos-import.mo,
made from translations/<language>/own/nozaos-import.po in the repo. A text
with no translation comes out in English.

    from .i18n import _, ngettext

    _("Copied.")
    _("Files of {person}").format(person=name)
    ngettext("{n} file", "{n} files", count).format(n=count)

The first argument of _() and the first two of ngettext() have to be plain
strings, because tools/translations.py finds them by reading the code.

The language is read once, when the program starts.
"""

import gettext
import os
import pathlib

DOMAIN = "nozaos-import"
SOURCE_LANGUAGE = "en"


def locale_dir():
    # NOZAOS_LOCALE_DIR is for tests.
    return os.environ.get("NOZAOS_LOCALE_DIR") or "/usr/share/locale"


def wanted_languages():
    """The languages asked for, most wanted first, read the way gettext
    reads them: the first of LANGUAGE, LC_ALL, LC_MESSAGES and LANG that is
    set, and LANGUAGE may hold several ("vi:fr").

    The list ends at the first English or C entry. English has no
    translation file, so without this "en_US:vi" (English first, then
    Vietnamese) would come out in Vietnamese.
    """
    listed = []
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name)
        if value:
            listed = value.split(":")
            break
    wanted = []
    for entry in listed:
        code = entry.split(".")[0].split("@")[0]
        if code in ("C", "POSIX") or code.split("_")[0] == SOURCE_LANGUAGE:
            break
        if entry:
            wanted.append(entry)
    return wanted


def load():
    """(translations, language in use) for the environment as it is now."""
    folder, wanted = locale_dir(), wanted_languages()
    try:
        found = gettext.find(DOMAIN, folder, wanted)
        translations = gettext.translation(DOMAIN, folder, wanted, fallback=True)
    except Exception:  # a damaged translation file must not stop the program
        return gettext.NullTranslations(), SOURCE_LANGUAGE
    # The file is <folder>/<language>/LC_MESSAGES/nozaos-import.mo.
    return translations, pathlib.Path(found).parent.parent.name if found else SOURCE_LANGUAGE


_translations, _language = load()
_ = _translations.gettext
ngettext = _translations.ngettext


def language():
    """The language the texts are in: "vi", or "en" when there is no
    translation for what the desktop is set to."""
    return _language


def size_text(count):
    """A number of bytes as people read it: "812 KB", "2.3 GB". Counted in
    steps of 1024 and named the way Windows names them."""
    count = max(0, int(count))
    if count < 1024:
        return ngettext("{n} byte", "{n} bytes", count).format(n=count)
    for unit in ("KB", "MB", "GB", "TB"):
        count /= 1024
        if count < 1024 or unit == "TB":
            break
    if count >= 10:
        return f"{round(count)} {unit}"
    tenths = min(99, round(count * 10))
    # The decimal mark differs between languages: "2.3 GB", "2,3 GB".
    return _("{whole}.{tenths} {unit}").format(whole=tenths // 10, tenths=tenths % 10, unit=unit)


def files_text(count):
    return ngettext("{n} file", "{n} files", count).format(n=count)
