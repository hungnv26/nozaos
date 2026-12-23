#!/usr/bin/env bash
# Puts the NozaOS look on an installer ISO: packs installer/product/ and the
# NozaOS logo into images/product.img on the ISO. The installer (Anaconda)
# lays that file over itself when it starts, which replaces Fedora's logo and
# colours and the version number in its headings.
#
# Usage: add-installer-branding.sh <iso>     (the ISO is changed in place)
#
# Needs xorriso, cpio and implantisomd5 (package "isomd5sum").

set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
ISO="$1"
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

volume_id() { xorriso -indev "$1" -pvd_info 2> /dev/null | sed -n 's/^Volume Id *: *//p'; }
boot_setup() { xorriso -indev "$1" -report_el_torito plain 2> /dev/null | grep -E '^El Torito (catalog|boot img) ' | awk '{ $NF = ""; print }'; }

### The add-on image: a compressed cpio archive of files to lay over the installer
mkdir -p "${WORK}/tree"
cp -a "${REPO}/installer/product/." "${WORK}/tree/"
cp "${REPO}/system_files/usr/share/nozaos/logos/nozaos-logo-dark.svg" \
    "${WORK}/tree/usr/share/anaconda/pixmaps/nozaos-logo.svg"
# The version the installer shows in its headings; see the note in
# installer/product/usr/lib/systemd/system/anaconda.service.d/.
printf '[Main]\nProduct=NozaOS\nVersion=%s\n' "$(cat "${REPO}/build_files/version")" \
    > "${WORK}/tree/usr/share/anaconda/nozaos.buildstamp"
(cd "${WORK}/tree" && find . | LC_ALL=C sort | cpio --quiet -o -H newc -R 0:0 | gzip -9) > "${WORK}/product.img"
echo "product.img: $(wc -c < "${WORK}/product.img") bytes, $(find "${WORK}/tree" -type f | wc -l) files"

### Add it to the ISO, keeping everything that makes the ISO start a PC
before_id="$(volume_id "${ISO}")"
boot_setup "${ISO}" > "${WORK}/boot-before.txt"
xorriso -indev "${ISO}" -outdev "${WORK}/new.iso" -boot_image any replay \
    -map "${WORK}/product.img" /images/product.img
mv "${WORK}/new.iso" "${ISO}"

### Check the result
after_id="$(volume_id "${ISO}")"
if [[ "${after_id}" != "${before_id}" ]]; then
    echo "The ISO's volume name changed from '${before_id}' to '${after_id}'; the installer finds its files by that name." >&2
    exit 1
fi
boot_setup "${ISO}" > "${WORK}/boot-after.txt"
if [[ "$(wc -l < "${WORK}/boot-before.txt")" != "$(wc -l < "${WORK}/boot-after.txt")" ]]; then
    echo "The ISO's boot entries changed:" >&2
    diff "${WORK}/boot-before.txt" "${WORK}/boot-after.txt" >&2 || true
    exit 1
fi
xorriso -indev "${ISO}" -find /images/product.img 2> /dev/null | grep -q product.img

# The ISO carries a checksum of itself for the boot menu's "Test this media"
# entry; it has to be written again after a change.
implantisomd5 --force "${ISO}" > /dev/null
echo "Added /images/product.img to ${ISO} (volume '${after_id}')."
