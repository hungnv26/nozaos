#!/usr/bin/env bash
# Makes a small made-up Windows drive to try "Bring files from Windows" on,
# for when no real Windows drive is at hand.
#
#     tests/import/make-fake-windows-drive.sh image [FILE] [SIZE-IN-MB]
#         A disk image with an NTFS file system and a Windows-like tree on
#         it (default: ~/fake-windows.img, 200 MB). The image is attached
#         through udisks, filled, and left attached but NOT mounted, which
#         is how an old Windows drive looks before anyone clicked it in
#         Files. Needs mkfs.ntfs and udisksctl; asks for no password.
#
#     tests/import/make-fake-windows-drive.sh folder DIR
#         The same tree in a plain folder, for
#         nozaos-import-windows --list --drive DIR. Needs nothing.
#
# Run it as the person who will run the tool, on a PC with NozaOS. It writes
# only the file or folder it is given and refuses to replace one that exists.
#
# What is on the drive, and what the tool should make of it:
#     two people, An and Bình (plus Public, Default and defaultuser0, which
#       are not people)
#     An: Documents (with a folder, a file whose Vietnamese name is too long
#       for Linux, Windows junk and a .lnk shortcut that must be left out),
#       pictures that OneDrive moved to OneDrive/Pictures, Desktop, Downloads
#       with one 60 MB file so that the bar is seen moving, Music; bookmarks
#       in Chrome (3), Edge (1) and Firefox (2)
#     Bình: one document

set -euo pipefail

usage() {
    sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
}

# When the made-up files were last changed "on Windows". The copies must
# carry this time, not the time of the copy.
THEN="2021-03-04 05:06:07"

put() { # put FILE [TEXT]: a file with this text, folders as needed
    mkdir -p "$(dirname "$1")"
    printf '%s\n' "${2:-made-up file}" > "$1"
}

fill() { # fill ROOT: the Windows-like tree
    local root="$1" an="$1/Users/An" long

    mkdir -p "${root}/Windows/System32" "${root}/Program Files" \
        "${root}/Users/Public/Documents" "${root}/Users/Default" "${root}/Users/defaultuser0" \
        "${root}/\$RECYCLE.BIN"
    put "${root}/Users/desktop.ini" "[.ShellClassInfo]"
    put "${root}/Users/Bình/Documents/Của Bình.txt" "not An's"

    put "${an}/NTUSER.DAT" "never copied"
    put "${an}/Documents/Thư gửi bà.docx" "a letter"
    put "${an}/Documents/Thuế/2020.pdf" "tax 2020"
    put "${an}/Documents/Thuế/2021.pdf" "tax 2021"
    for number in 01 02 03 04 05 06 07 08 09 10 11 12; do
        put "${an}/Documents/Công việc/Báo cáo tháng ${number}.docx" "report ${number}"
    done
    # Left out by the tool, and counted in its summary: 3 of Windows's own
    # files and 1 shortcut.
    put "${an}/Documents/desktop.ini" "[.ShellClassInfo]"
    put "${an}/Documents/Thumbs.db" "thumbnails"
    put "${an}/Documents/\$RECYCLE.BIN/S-1-5-21/\$R1.txt" "deleted long ago"
    put "${an}/Documents/Word.lnk" "a shortcut"
    # A name Windows allows (under 255 characters) and Linux does not (over
    # 255 bytes). NTFS takes it; a Linux folder does not, which is fine.
    long="$(printf 'Báo cáo tổng kết hoạt động %.0s' 1 2 3 4 5 6 7)năm 2021.docx"
    put "${an}/Documents/${long}" "long name" 2> /dev/null ||
        echo "note: the file with the very long name was not made (this file system does not take it)"
    # Windows has such links in every Documents folder; they must not be followed.
    ln -s ../Music "${an}/Documents/My Music" 2> /dev/null ||
        echo "note: the link Documents/My Music was not made (this file system does not take links)"

    mkdir -p "${an}/OneDrive/Pictures/Hà Nội 2021"
    for number in 1 2 3 4 5 6; do
        head -c 300000 /dev/urandom > "${an}/OneDrive/Pictures/Hà Nội 2021/IMG_000${number}.jpg"
    done
    put "${an}/Desktop/Việc cần làm.txt" "to do"
    put "${an}/Desktop/Chrome.lnk" "a shortcut"
    mkdir -p "${an}/Downloads" "${an}/Music"
    head -c 60000000 /dev/urandom > "${an}/Downloads/setup-lớn.exe"
    head -c 4000000 /dev/urandom > "${an}/Music/Bài hát.mp3"
    put "${an}/AppData/Local/Temp/never-copied.tmp" "never copied"

    python3 - "${an}" << 'PY'
import json, pathlib, sqlite3, sys

account = pathlib.Path(sys.argv[1])
then = 1614834367  # 2021-03-04 05:06:07 UTC


def chrome(folder, bar, other):
    when = str((then + 11644473600) * 1000000)  # Chrome counts from 1601

    def urls(items):
        return [{"type": "url", "name": name, "url": url, "date_added": when} for name, url in items]

    path = account / "AppData/Local" / folder / "User Data/Default/Bookmarks"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "roots": {
        "bookmark_bar": {"type": "folder", "name": "Bookmarks bar", "children": urls(bar)},
        "other": {"type": "folder", "name": "Other bookmarks", "children": urls(other)},
        "synced": {"type": "folder", "name": "Mobile bookmarks", "children": []}}}), encoding="utf-8")


chrome("Google/Chrome", [("VnExpress", "https://vnexpress.net/"), ("Thư", "https://mail.example.com/?a=1&b=2")],
       [("Đọc sau", "https://example.org/later")])
chrome("Microsoft/Edge", [("Tin tức", "https://example.org/news")], [])

path = account / "AppData/Roaming/Mozilla/Firefox/Profiles/ab12cd34.default-release/places.sqlite"
path.parent.mkdir(parents=True, exist_ok=True)
database = sqlite3.connect(path)
database.executescript("""
    CREATE TABLE moz_places (id INTEGER PRIMARY KEY, url LONGVARCHAR, title LONGVARCHAR);
    CREATE TABLE moz_bookmarks (id INTEGER PRIMARY KEY, type INTEGER, fk INTEGER DEFAULT NULL, parent INTEGER,
        position INTEGER, title LONGVARCHAR, dateAdded INTEGER, lastModified INTEGER, guid TEXT);
""")
when = then * 1000000
rows = [(1, 2, None, 0, 0, "", "root________"), (2, 2, None, 1, 0, "menu", "menu________"),
        (3, 2, None, 1, 1, "toolbar", "toolbar_____"), (4, 2, None, 1, 2, "tags", "tags________"),
        (5, 2, None, 1, 3, "unfiled", "unfiled_____"),
        (10, 2, None, 2, 0, "Nấu ăn", "folder______"),
        (11, 1, 1, 10, 0, "Phở", "pho_________"), (12, 1, 2, 3, 0, "Bún chả", "buncha______")]
database.executemany("INSERT INTO moz_places (id, url, title) VALUES (?, ?, ?)",
                     [(1, "https://example.org/pho", "Phở"), (2, "https://example.org/bun-cha", "Bún chả")])
database.executemany("INSERT INTO moz_bookmarks (id, type, fk, parent, position, title, dateAdded, guid) "
                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [row[:6] + (when, row[6]) for row in rows])
database.commit()
database.close()
PY

    # Every file gets the old time, links left alone.
    find "${root}" -type f -exec touch -d "${THEN}" {} +
}

case "${1:-}" in
    folder)
        [[ $# -eq 2 ]] || usage
        target="$2"
        if [[ -e "${target}" ]]; then
            echo "${target} exists already; give a folder that does not, or remove it yourself." >&2
            exit 1
        fi
        mkdir -p "${target}"
        fill "${target}"
        echo
        echo "Made ${target}. Try:"
        echo "    nozaos-import-windows --list --drive '${target}'"
        echo "    nozaos-import-windows --copy --drive '${target}' --person An --dry-run"
        echo "    nozaos-import-windows --drive '${target}'        (the windows)"
        ;;
    image)
        image="${2:-${HOME}/fake-windows.img}"
        megabytes="${3:-200}"
        format="$(command -v mkfs.ntfs || command -v mkntfs || true)"
        if [[ -z "${format}" ]]; then
            echo "mkfs.ntfs is not on this PC. Use the 'folder' form instead; see the top of this script." >&2
            exit 1
        fi
        if ! command -v udisksctl > /dev/null; then
            echo "udisksctl is not on this PC. Use the 'folder' form instead." >&2
            exit 1
        fi
        if [[ -e "${image}" ]]; then
            echo "${image} exists already; give another name, or remove it yourself." >&2
            exit 1
        fi
        if [[ "${megabytes}" -lt 120 ]]; then
            echo "The tree needs about 70 MB; give 120 or more." >&2
            exit 1
        fi

        truncate -s "${megabytes}M" "${image}"
        "${format}" --force --quick --label "Windows" "${image}" > /dev/null

        # "Mapped file /home/an/fake-windows.img as /dev/loop0."
        said="$(udisksctl loop-setup --file "${image}" --no-user-interaction)"
        device="$(sed -n 's/.* as \(\/dev\/[A-Za-z0-9]*\).*/\1/p' <<< "${said}")"
        if [[ -z "${device}" ]]; then
            echo "Could not tell which device the image became. udisks said: ${said}" >&2
            exit 1
        fi
        # Mounted for writing just this once, to fill it.
        udisksctl mount --block-device "${device}" --no-user-interaction > /dev/null
        where="$(lsblk -n -o MOUNTPOINT "${device}" | head -n 1)"
        if [[ -z "${where}" || ! -d "${where}" ]]; then
            echo "The image was attached as ${device} but is not mounted." >&2
            exit 1
        fi
        fill "${where}"
        sync
        udisksctl unmount --block-device "${device}" --no-user-interaction > /dev/null

        echo
        echo "Made ${image}, attached as ${device} and not mounted. Try:"
        echo "    lsblk -o NAME,FSTYPE,LABEL,SIZE,MOUNTPOINT ${device}"
        echo "    nozaos-import-windows --list             (mounts it read-only, lists, unmounts)"
        echo "    nozaos-import-windows --copy --drive ${device} --person An --dry-run"
        echo "    nozaos-import-windows                    (the windows)"
        echo "After a copy, 'findmnt ${device}' should print nothing: the tool unmounts what it mounted."
        echo
        echo "When done:"
        echo "    udisksctl loop-delete --block-device ${device}"
        echo "    rm '${image}'"
        ;;
    *)
        usage
        ;;
esac
