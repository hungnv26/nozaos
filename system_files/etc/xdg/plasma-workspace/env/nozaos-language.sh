# Read by the desktop when someone logs in, before anything is on screen.
#
# In English, KDE's apps carry their NozaOS names in their windows: "Files"
# for Dolphin, "Task Manager", "This PC", "Recycle Bin". Those names live in
# a variant of English that exists only on NozaOS, en@nozaos (see
# tools/make-app-names.py), and this puts that variant first in the list of
# languages the desktop looks for text in.
#
# In any other language the list is left alone, so that the language chosen
# in the installer or in Settings > Region & Language is the one shown. The
# NozaOS names for those languages are part of the language's own files (see
# translations/ in the repo).
#
# An account that has picked its languages by hand in Settings has its own
# list; the desktop applies it after this file, and this file stays out.
if [ -z "$(kreadconfig6 --file plasma-localerc --group Translations --key LANGUAGE 2> /dev/null)" ]; then
    nozaos_lang="$(kreadconfig6 --file plasma-localerc --group Formats --key LANG 2> /dev/null)"
    nozaos_lang="${nozaos_lang:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
    nozaos_lang="${nozaos_lang%%.*}"
    case "${nozaos_lang}" in
        "" | C | POSIX | en_US) export LANGUAGE="en@nozaos:en_US" ;;
        en_*) export LANGUAGE="en@nozaos:${nozaos_lang}:en_US" ;;
        *) unset LANGUAGE ;;
    esac
    unset nozaos_lang
fi

# An account in another language than the PC's, with no formats of its own:
# it gets the formats of its language. Without this the desktop writes the
# PC's down in the next moment, and a Vietnamese account on an English PC has
# an American clock from then on (Settings > Region formats, put back to the
# defaults, leaves an account like that).
nozaos_lang="$(kreadconfig6 --file plasma-localerc --group Translations --key LANGUAGE 2> /dev/null)"
if [ -n "${nozaos_lang}" ] && [ -z "$(kreadconfig6 --file plasma-localerc --group Formats --key LANG 2> /dev/null)" ]; then
    nozaos_lang="${nozaos_lang%%[_@:.]*}"
    case "${LANG:-en}" in
        "${nozaos_lang}"*) ;;
        *) nozaos-language set-formats "${nozaos_lang}" 2> /dev/null || true ;;
    esac
fi
unset nozaos_lang
