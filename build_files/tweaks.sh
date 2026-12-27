#!/bin/bash
# Edits to files that come from packages: the names of KDE's apps and their
# keyboard shortcuts. build.sh runs this once while the image is built.
# tools/push-to-pc.sh also runs it on a test PC, so every step here has to
# give the same result when it is run a second time.

set -euo pipefail

### App names
# KDE's apps keep their own names in their windows, but the start menu,
# taskbar and search show the plain names a Windows user looks for. Each
# call sets the name in the app's menu entry and drops KDE's translations of
# the old name. The NozaOS name in another language follows as
# language=name; a language without one shows the English name.
rename_app() {
    local file="/usr/share/applications/$1" name="$2" edited translated="" pair
    shift 2
    if [[ ! -f "${file}" ]]; then
        echo "rename_app: ${file} does not exist" >&2
        return 1
    fi
    for pair in "$@"; do
        translated+="Name[${pair%%=*}]=${pair#*=}"$'\n'
    done
    edited="$(mktemp)"
    awk -v name="${name}" -v translated="${translated}" '
        /^\[/ { main = ($0 == "[Desktop Entry]") }
        main && /^Name=/ { print "Name=" name; printf "%s", translated; next }
        main && /^Name\[/ { next }
        { print }
    ' "${file}" > "${edited}"
    # Write into the existing file, which keeps its permissions and labels.
    cat "${edited}" > "${file}"
    rm "${edited}"
}

rename_app org.kde.dolphin.desktop "Files" vi="Tệp"
rename_app systemsettings.desktop "Settings" vi="Cài đặt"
rename_app org.kde.discover.desktop "Store" vi="Cửa hàng"
rename_app org.kde.konsole.desktop "Terminal" vi="Terminal"
rename_app org.kde.plasma-systemmonitor.desktop "Task Manager" vi="Trình quản lý tác vụ"
rename_app org.kde.kwrite.desktop "Text Editor" vi="Trình soạn văn bản"
rename_app org.kde.gwenview.desktop "Photos" vi="Ảnh"
rename_app org.kde.okular.desktop "Document Viewer" vi="Trình xem tài liệu"
rename_app org.kde.kcalc.desktop "Calculator" vi="Máy tính"
rename_app org.kde.kinfocenter.desktop "System Information" vi="Thông tin hệ thống"
rename_app org.kde.plasma-welcome.desktop "Tips" vi="Mẹo"
rename_app org.kde.kolourpaint.desktop "Paint" vi="Vẽ"
rename_app org.kde.skanpage.desktop "Scan" vi="Quét tài liệu"
rename_app org.kde.krdc.desktop "Remote Desktop" vi="Máy tính từ xa"
rename_app org.kde.plasma.camera.desktop "Camera" vi="Máy ảnh"
rename_app org.kde.ark.desktop "Archive Manager" vi="Trình quản lý tệp nén"
rename_app org.kde.spectacle.desktop "Screenshot" vi="Chụp màn hình"
rename_app org.kde.filelight.desktop "Disk Usage" vi="Mức dùng đĩa"
rename_app org.kde.partitionmanager.desktop "Disks" vi="Quản lý ổ đĩa"
rename_app org.kde.khelpcenter.desktop "Help" vi="Trợ giúp"
rename_app org.kde.plasma.emojier.desktop "Emoji" vi="Biểu tượng cảm xúc"
rename_app org.kde.kcharselect.desktop "Character Map" vi="Bảng ký tự"
rename_app firewall-config.desktop "Firewall" vi="Tường lửa"
# KDE Connect links a phone to the PC: messages, files, the clipboard.
rename_app org.kde.kdeconnect.app.desktop "Phone" vi="Điện thoại"

### Start menu clean-up
# Programs that stay installed and stay out of the menu and out of search:
# tools for administrators, second copies of something the menu already has,
# and helpers that another program opens when it needs them. hide_app marks
# the menu entry as not shown; "Open with" still offers the program.
hide_app() {
    local file="/usr/share/applications/$1" edited
    if [[ ! -f "${file}" ]]; then
        # What the base image carries changes from month to month.
        echo "hide_app: $1 is not in this image, so there is nothing to hide"
        return 0
    fi
    edited="$(mktemp)"
    awk '
        function flush() { if (main && !done) { print "NoDisplay=true"; done = 1 } }
        /^\[/ { flush(); main = ($0 == "[Desktop Entry]") }
        main && /^NoDisplay=/ { next }
        { print }
        END { flush() }
    ' "${file}" > "${edited}"
    cat "${edited}" > "${file}"
    rm "${edited}"
}

hide_app htop.desktop                              # a task manager for the terminal
hide_app nvtop.desktop                             # the same for graphics cards
hide_app org.dosbox-staging.dosbox-staging.desktop # shows an empty DOS prompt
hide_app org.kde.kate.desktop                      # a second text editor, for programmers
hide_app kdesystemsettings.desktop                 # a second entry for Settings
hide_app org.kde.kdeconnect.nonplasma.desktop      # Phone, for other desktops
hide_app org.kde.kdeconnect.sms.desktop            # opened from Phone
hide_app org.kde.kmenuedit.desktop                 # edits this menu
hide_app org.kde.kjournaldbrowser.desktop          # the system log
hide_app org.kde.drkonqi.coredump.gui.desktop      # crash records
hide_app org.kde.kfind.desktop                     # Files and search already find files
hide_app org.kde.krfb.desktop                      # shares the screen; Settings has a page for it
hide_app fcitx5-configtool.desktop                 # Settings has this as "Input Method"
hide_app org.kde.kwalletmanager.desktop            # the store of saved passwords
sed -i 's/^Icon=start-here-kde-plasma$/Icon=nozaos-tips/' /usr/share/applications/org.kde.plasma-welcome.desktop
# These name the picture of a thing (a camera, a keyboard), which has no tile
# of its own among the other apps.
sed -i 's/^Icon=camera-photo$/Icon=accessories-camera/' /usr/share/applications/org.kde.plasma.camera.desktop
sed -i 's/^Icon=preferences-desktop-emoticons$/Icon=nozaos-emoji/' /usr/share/applications/org.kde.plasma.emojier.desktop
sed -i 's/^Icon=input-keyboard$/Icon=nozaos-keyboard/' /usr/share/applications/kbd-layout-viewer5.desktop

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

### Themes
# Two looks, each light and dark, are all there is to pick from. Fedora's
# themes go. KDE's "Breeze" stays as a store that a theme without a part of
# its own takes it from; without this line in its description no list shows it.
themes=/usr/share/plasma/look-and-feel
rm -rf "${themes}"/org.fedoraproject.*.desktop "${themes}"/org.kde.breeze{dark,twilight}.desktop
python3 - "${themes}/org.kde.breeze.desktop/metadata.json" << 'PYTHON'
import json
import pathlib
import sys

file = pathlib.Path(sys.argv[1])
about = json.loads(file.read_text(encoding="utf-8"))
about.pop("KPackageStructure", None)
file.write_text(json.dumps(about, ensure_ascii=False, indent=4), encoding="utf-8")
PYTHON
# Fedora's defaults, which count where NozaOS says nothing, name its theme.
sed -i 's/^LookAndFeelPackage=org\.fedoraproject\..*/LookAndFeelPackage=org.nozaos.light.desktop/' \
    /usr/share/kde-settings/kde-profile/default/xdg/kdeglobals

### Icons
# Plasma tries a name's shorter forms inside one icon set before it looks in
# the next set: asked for "preferences-system-login", it took NozaOS's
# "preferences-system" gear and never reached the icon Breeze draws for the
# sign-in page. The same put a network card where the Wi-Fi strength belongs
# and a folder where "new folder" belongs. This links such Breeze icons into
# the NozaOS set, under inherited/, wherever the two are of different kinds:
# an action, a state or a settings page against a device, a place or an app.
# Icons of the same kind stay hidden: an encrypted drive is still drawn as a
# NozaOS drive.
unhide_inherited_icons() {
    local dir="/usr/share/icons/$1" parent parent_dir index list file folder extra
    local -a folders
    parent="$(sed -n 's/^Inherits=\([^,]*\).*/\1/p' "${dir}/index.theme")"
    parent_dir="/usr/share/icons/${parent}"
    if [[ -z "${parent}" || ! -f "${parent_dir}/index.theme" ]]; then
        echo "unhide_inherited_icons: $1 has no icon set to inherit from" >&2
        return 1
    fi

    # Start again from the set as it is shipped, so a second run adds nothing.
    rm -rf "${dir}/inherited"
    index="$(mktemp)"
    awk '
        /^\[/ { skip = ($0 ~ /^\[inherited\//) }
        skip { next }
        /^Directories=/ {
            count = split(substr($0, 13), listed, ",")
            kept = ""
            for (i = 1; i <= count; i++) {
                if (listed[i] != "" && listed[i] !~ /^inherited\//) {
                    kept = kept (kept == "" ? "" : ",") listed[i]
                }
            }
            print "Directories=" kept
            next
        }
        { print }
    ' "${dir}/index.theme" | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}' > "${index}"

    # Every Breeze file whose name NozaOS does not draw, but hides behind a
    # shorter name of another kind. The kind is the first folder of the path.
    list="$(mktemp)"
    {
        # -L: whole folders of the dark set are links to the light one's.
        (cd "${dir}" && find -L . -name '*.svg' -printf 'ours\t%P\n')
        (cd "${parent_dir}" && find . -name '*.svg' ! -path '*@*' -printf 'theirs\t%P\n')
    } | awk -F '\t' '
        function kind(path) {
            path = substr(path, 1, index(path, "/") - 1)
            # An app of another maker on a NozaOS tile is still an app.
            return path == "tiles" ? "apps" : path
        }
        function name(path,   count, parts) {
            count = split(path, parts, "/")
            sub(/\.svg$/, "", parts[count])
            return parts[count]
        }
        BEGIN {
            count = split("text application image audio inode video message model multipart", list, " ")
            for (i = 1; i <= count; i++) kinds[list[i]] = 1
        }
        $1 == "ours" { ours[name($2)] = kind($2); next }
        { files[++total] = $2 }
        END {
            for (i = 1; i <= total; i++) {
                icon = name(files[i])
                if (icon in ours) continue
                short = icon
                hidden = 0
                while (match(short, /-[^-]*$/)) {
                    short = substr(short, 1, RSTART - 1)
                    if (short in ours) {
                        if (ours[short] != kind(files[i])) wanted[icon] = 1
                        hidden = 1
                        break
                    }
                }
                # Down to one word that is also a kind of file, Plasma takes
                # the picture for such files: the sound volume in the taskbar
                # was drawn as a music file.
                if (!hidden && short in kinds && (short "-x-generic") in ours && kind(files[i]) != "mimetypes") {
                    wanted[icon] = 1
                }
            }
            for (i = 1; i <= total; i++) if (name(files[i]) in wanted) print files[i]
        }
    ' | sort | awk '
        # Breeze has files in a few folders its own index does not describe.
        # Nothing shows those, and programs complain about a folder without a size.
        NR == FNR { if (/^\[/) described[substr($0, 2, index($0, "]") - 2)] = 1; next }
        { folder = $0; sub(/\/[^\/]*$/, "", folder) }
        folder in described
    ' "${parent_dir}/index.theme" - > "${list}"
    if [[ ! -s "${list}" ]]; then
        echo "unhide_inherited_icons: found nothing to link in $1" >&2
        return 1
    fi

    while IFS= read -r file; do
        mkdir -p "${dir}/inherited/$(dirname "${file}")"
        # Relative, or the link leads nowhere for an app from the Store: it sees
        # these folders in another place (/run/host/share/icons). LibreOffice
        # closed itself while opening, because of one such picture.
        ln -sr "${parent_dir}/${file}" "${dir}/inherited/${file}"
    done < "${list}"

    # List the new folders in the set's index, each described as Breeze
    # describes the folder it mirrors.
    mapfile -t folders < <(sed 's|/[^/]*$||' "${list}" | sort -u)
    extra="$(printf ',inherited/%s' "${folders[@]}")"
    sed -i "s|^Directories=.*|&${extra}|" "${index}"
    for folder in "${folders[@]}"; do
        printf '\n[inherited/%s]\n' "${folder}" >> "${index}"
        awk -v section="[${folder}]" '
            /^\[/ { inside = ($0 == section); next }
            inside && NF && !/^#/
        ' "${parent_dir}/index.theme" >> "${index}"
    done
    cat "${index}" > "${dir}/index.theme"
    rm "${index}" "${list}"
    echo "unhide_inherited_icons: $1 now shows $(find "${dir}/inherited" -name '*.svg' | wc -l) icon files from ${parent}"
}

# Every app is on a tile of the same shape, also the ones NozaOS has no
# drawing for (Firefox, LibreOffice): their own logo, unchanged, on an empty
# tile. Before the step below, which looks at all names in a set.
# Apps from the Store get theirs on the PC (nozaos-icon-tiles.service).
/usr/libexec/nozaos-icon-tiles --system

unhide_inherited_icons NozaOS
unhide_inherited_icons NozaOS-dark
unhide_inherited_icons NozaOS-minimal
unhide_inherited_icons NozaOS-minimal-dark
