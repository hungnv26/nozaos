#!/usr/bin/env bash
# Writes a NozaOS installer ISO onto a USB stick from a Mac, checks the
# written copy against the ISO, and ejects the stick.
#
#   sudo tools/write-usb.sh nozaos-x86_64.iso          list the sticks it could write to
#   sudo tools/write-usb.sh nozaos-x86_64.iso disk5    write to that stick
#
# EVERYTHING on the stick is erased. The script only writes to a disk that
# macOS reports as external, removable and no larger than 256 GB, and it asks
# for the disk's name to be typed once more before it starts.
#
# For Windows and Linux, see the user guide: this script is for macOS only.

set -euo pipefail

iso="${1:-}"
disk="${2:-}"
disk="${disk#/dev/}"
largest=$((256 * 1000 * 1000 * 1000))

if [[ -z "${iso}" || "${iso}" == -* ]]; then
    sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
fi
if [[ "$(uname)" != Darwin ]]; then
    echo "This script is for macOS." >&2
    exit 1
fi
if [[ ! -f "${iso}" ]]; then
    echo "No such file: ${iso}" >&2
    exit 1
fi

# One line of "diskutil info" output, by its label.
field() {
    sed -n "s/^ *$2: *//p" <<< "$1" | head -1
}

# Says why a disk must not be written to; says nothing if it may be.
objection() {
    local info="$1" bytes
    bytes="$(sed -n 's/^ *Disk Size:.*(\([0-9]*\) Bytes).*/\1/p' <<< "${info}")"
    [[ "$(field "${info}" "Device Location")" == External ]] || { echo "it is not an external disk"; return; }
    [[ "$(field "${info}" "Removable Media")" == Removable ]] || { echo "it is not a removable disk"; return; }
    [[ "$(field "${info}" "Whole")" == Yes ]] || { echo "it is a partition, not a whole disk"; return; }
    [[ -n "${bytes}" && "${bytes}" -le "${largest}" ]] || { echo "it is larger than 256 GB"; return; }
    [[ "${bytes}" -ge "$(stat -f %z "${iso}")" ]] || { echo "it is smaller than the ISO"; return; }
}

if [[ -z "${disk}" ]]; then
    echo "Sticks this script could write to:"
    found=0
    for candidate in $(diskutil list external physical | sed -n 's|^/dev/\(disk[0-9]*\) .*|\1|p'); do
        info="$(diskutil info "/dev/${candidate}")"
        if [[ -z "$(objection "${info}")" ]]; then
            echo "  ${candidate}  $(field "${info}" "Device / Media Name")  $(field "${info}" "Disk Size" | cut -d'(' -f1)"
            found=1
        fi
    done
    ((found)) || echo "  none. Plug the stick in and try again."
    exit 0
fi

if [[ "$(id -u)" -ne 0 ]]; then
    echo "Run this with sudo." >&2
    exit 1
fi

info="$(diskutil info "/dev/${disk}")"
why="$(objection "${info}")"
if [[ -n "${why}" ]]; then
    echo "Not writing to /dev/${disk}: ${why}." >&2
    exit 1
fi

iso_bytes="$(stat -f %z "${iso}")"
echo "Stick: /dev/${disk}  $(field "${info}" "Device / Media Name")  $(field "${info}" "Disk Size" | cut -d'(' -f1)"
echo "Image: ${iso} ($((iso_bytes / 1000000)) MB)"
echo
read -r -p "Everything on the stick will be erased. Type ${disk} to go on: " answer
if [[ "${answer}" != "${disk}" ]]; then
    echo "Nothing was written."
    exit 1
fi

echo "== Unmounting the stick"
diskutil unmountDisk "/dev/${disk}"

echo "== Writing (10 to 25 minutes on an ordinary stick; Ctrl-T shows progress)"
dd if="${iso}" of="/dev/r${disk}" bs=4m
sync

echo "== Checking the written copy against the ISO (a few minutes)"
# macOS may mount or probe the stick again after the write.
diskutil unmountDisk "/dev/${disk}" > /dev/null 2>&1 || true
if cmp -n "${iso_bytes}" "${iso}" "/dev/r${disk}"; then
    echo "The copy on the stick matches the ISO."
else
    echo "THE COPY DOES NOT MATCH THE ISO. Do not use the stick." >&2
    exit 1
fi

echo "== Ejecting"
diskutil eject "/dev/${disk}"
echo
echo "DONE. The stick is a NozaOS installer and can be unplugged."
