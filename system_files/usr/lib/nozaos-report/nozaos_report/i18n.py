"""The text people see, in the desktop's language.

Built the same way as nozaos_ai/i18n.py: ordinary gettext files,
/usr/share/locale/<language>/LC_MESSAGES/nozaos-report.mo, made from
translations/<language>/own/nozaos-report.po in the repo. A text with no
translation comes out in English.

    from .i18n import _

    _("Saved.")
    _("Could not reach {host}.").format(host=host)

The first argument of _() has to be a plain string, because
tools/translations.py finds the texts by reading the code.

The words that stand in for what was taken out of a report ("[user]",
"[ip]") and the first line of a report are not translated: the receiver and
the tests look for them.
"""

import gettext
import os

DOMAIN = "nozaos-report"
SOURCE_LANGUAGE = "en"


def locale_dir():
    # NOZAOS_LOCALE_DIR is for tests.
    return os.environ.get("NOZAOS_LOCALE_DIR") or "/usr/share/locale"


def wanted_languages():
    """The languages asked for, most wanted first: the first of LANGUAGE,
    LC_ALL, LC_MESSAGES and LANG that is set. The list ends at the first
    English or C entry, because English has no translation file."""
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
    try:
        return gettext.translation(DOMAIN, locale_dir(), wanted_languages(), fallback=True)
    except Exception:  # a damaged translation file must not stop the tool
        return gettext.NullTranslations()


_translations = load()
_ = _translations.gettext
