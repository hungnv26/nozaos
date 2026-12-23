"""The text people see, in the desktop's language.

English is the language the code is written in. Translations are ordinary
gettext files, /usr/share/locale/<language>/LC_MESSAGES/nozaos-ai.mo, made
from translations/<language>/own/nozaos-ai.po in the repo. A text with no
translation comes out in English.

    from .i18n import _, ngettext

    _("Saved.")
    _("Could not reach {host}.").format(host=host)
    ngettext("{n} file", "{n} files", count).format(n=count)

The first argument of _() and the first two of ngettext() have to be plain
strings, because tools/translations.py finds them by reading the code.

Text written for the model (its rules, the descriptions of actions, the
skills) is not translated: models follow English best. The model is told
which language the desktop is in instead; see language_name().

The language is read once, when the core starts. It only changes when the
person signs in again.
"""

import gettext
import os
import pathlib

DOMAIN = "nozaos-ai"
SOURCE_LANGUAGE = "en"

# English names of the languages NozaOS is translated into, for telling the
# model which one to answer in. A language added later needs its line here;
# until then the model is given the code ("fr"), which it also understands.
LANGUAGE_NAMES = {"vi": "Vietnamese"}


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
    except Exception:  # a damaged translation file must not stop the core
        return gettext.NullTranslations(), SOURCE_LANGUAGE
    # The file is <folder>/<language>/LC_MESSAGES/nozaos-ai.mo.
    return translations, pathlib.Path(found).parent.parent.name if found else SOURCE_LANGUAGE


_translations, _language = load()
_ = _translations.gettext
ngettext = _translations.ngettext


def language():
    """The language the texts are in: "vi", or "en" when there is no
    translation for what the desktop is set to."""
    return _language


def language_name():
    """The language in use as an English word ("Vietnamese"), for the
    model. Empty when the texts are in English."""
    if _language == SOURCE_LANGUAGE:
        return ""
    return LANGUAGE_NAMES.get(_language.split("_")[0].split("@")[0], _language)
