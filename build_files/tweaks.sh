#!/bin/bash
# Edits to files that come from packages: the names of KDE's apps and their
# keyboard shortcuts. build.sh runs this once while the image is built.
# tools/push-to-pc.sh also runs it on a test PC, so every step here has to
# give the same result when it is run a second time.

set -euo pipefail

### App names
# KDE's apps keep their own names in their windows, but the start menu,
# taskbar and search show the plain names a Windows user looks for. Each
# call sets the name in the app's menu entry and drops the translations of
# the old name, so that the new one shows in every language.
rename_app() {
    local file="/usr/share/applications/$1" name="$2" edited
    if [[ ! -f "${file}" ]]; then
        echo "rename_app: ${file} does not exist" >&2
        return 1
    fi
    edited="$(mktemp)"
    awk -v name="${name}" '
        /^\[/ { main = ($0 == "[Desktop Entry]") }
        main && /^Name=/ { print "Name=" name; next }
        main && /^Name\[/ { next }
        { print }
    ' "${file}" > "${edited}"
    # Write into the existing file, which keeps its permissions and labels.
    cat "${edited}" > "${file}"
    rm "${edited}"
}

rename_app org.kde.dolphin.desktop "Files"
rename_app systemsettings.desktop "Settings"
rename_app org.kde.discover.desktop "Store"
rename_app org.kde.konsole.desktop "Terminal"
rename_app org.kde.plasma-systemmonitor.desktop "Task Manager"
rename_app org.kde.kwrite.desktop "Text Editor"
rename_app org.kde.gwenview.desktop "Photos"
rename_app org.kde.okular.desktop "Document Viewer"
rename_app org.kde.kcalc.desktop "Calculator"
rename_app org.kde.kinfocenter.desktop "System Information"
rename_app org.kde.plasma-welcome.desktop "Tips"
sed -i 's/^Icon=start-here-kde-plasma$/Icon=nozaos-tips/' /usr/share/applications/org.kde.plasma-welcome.desktop

### Shortcuts
# Plasma's shortcut service takes an app's default keys from the app's two
# desktop files (under applications/ and kglobalaccel/) and from nowhere
# else: it does not read system-wide config under /etc/xdg.
#
# set_shortcuts <desktop file> <section> <keys>: sets the keys of one section
# of the file, "Desktop Entry" for the app itself or "Desktop Action X" for
# one of its actions, in both places. Shortcuts that belong to the window
# manager, not to an app, are in system_files/etc/skel/.config/kglobalshortcutsrc.
set_shortcuts() {
    local id="$1" section="$2" keys="$3" file edited found=0
    for file in "/usr/share/applications/${id}" "/usr/share/kglobalaccel/${id}"; do
        [[ -f "${file}" ]] || continue
        edited="$(mktemp)"
        awk -v section="[${section}]" -v keys="${keys}" '
            function flush() { if (inside && !done) { print "X-KDE-Shortcuts=" keys; done = 1 } }
            /^\[/ { flush(); inside = ($0 == section) }
            inside && /^X-KDE-Shortcuts=/ { if (!done) { print "X-KDE-Shortcuts=" keys; done = 1 } next }
            { print }
            END { flush() }
        ' "${file}" > "${edited}"
        cat "${edited}" > "${file}"
        rm "${edited}"
        awk -v section="[${section}]" -v keys="${keys}" '
            /^\[/ { inside = ($0 == section) }
            inside && $0 == "X-KDE-Shortcuts=" keys { ok = 1 }
            END { exit !ok }
        ' "${file}"
        found=1
    done
    if ((!found)); then
        echo "set_shortcuts: no desktop file ${id}" >&2
        return 1
    fi
}

# Ctrl+Shift+Esc opens Task Manager, next to Plasma's own Meta+Esc.
set_shortcuts org.kde.plasma-systemmonitor.desktop "Desktop Entry" "Meta+Esc,Ctrl+Shift+Esc"
# Win+R and Win+S open the run and search box, next to Plasma's own keys.
set_shortcuts org.kde.krunner.desktop "Desktop Entry" "Alt+Space,Alt+F2,Search,Meta+R,Meta+S"
# The screen recorder gives up Win+R for that and keeps Win+Shift+R.
set_shortcuts org.kde.spectacle.desktop "Desktop Action RecordRegion" "Meta+Shift+R"
