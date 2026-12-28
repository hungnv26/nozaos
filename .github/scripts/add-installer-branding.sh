#!/usr/bin/env bash
# Puts the NozaOS look on an installer ISO: packs installer/product/ and the
# NozaOS logo into images/product.img on the ISO. The installer (Anaconda)
# lays that file over itself when it starts, which replaces Fedora's logo and
# colours and the version number in its headings. It also gives the installer
# the texts it has no Vietnamese for (translations/vi/installer/), and two
# corrections: it leaves another Linux's start menu alone, and the Nvidia
# version's installer does not try the free Nvidia driver.
#
# Usage: add-installer-branding.sh <iso>     (the ISO is changed in place)
#
# Needs xorriso, cpio, unsquashfs (package "squashfs-tools"), python3 and
# implantisomd5 (package "isomd5sum").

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

### The installer in other languages: its own translation, completed with ours
xorriso -osirrox on -indev "${ISO}" -extract /images/install.img "${WORK}/install.img" 2> /dev/null
for po in "${REPO}"/translations/*/installer/*.po; do
    language="$(basename "$(dirname "$(dirname "${po}")")")"
    mo="usr/share/locale/${language}/LC_MESSAGES/$(basename "${po}" .po).mo"
    rm -rf "${WORK}/original"
    unsquashfs -quiet -no-progress -no-xattrs -dest "${WORK}/original" "${WORK}/install.img" "${mo}" || true
    if [[ ! -f "${WORK}/original/${mo}" ]]; then
        echo "${mo}: the installer has none of its own"
        # The installer program itself does have one, so then it has moved, and
        # ours would go to the wrong place too.
        [[ "${mo}" != */anaconda.mo ]] || exit 1
    fi
    python3 "${REPO}/build_files/translations.py" merge "${po}" "${WORK}/original/${mo}" "${WORK}/tree/${mo}"
    # The installer's folders are read-only, and stay so when taken out.
    [[ ! -d "${WORK}/original" ]] || chmod -R u+w "${WORK}/original"
done

### The ordinary keyboard for Vietnamese, see installer-keyboard.py
rm -rf "${WORK}/original"
unsquashfs -quiet -no-progress -no-xattrs -dest "${WORK}/original" "${WORK}/install.img" \
    'usr/lib/python3*/site-packages/langtable/data'
chmod -R u+w "${WORK}/original"
data="$(cd "${WORK}/original" && find usr -type d -path '*/langtable/data')"
"${REPO}/.github/scripts/installer-keyboard.py" "${WORK}/original/${data}"
mkdir -p "${WORK}/tree/${data}"
cp "${WORK}/original/${data}/languages.xml.gz" "${WORK}/original/${data}/territories.xml.gz" "${WORK}/tree/${data}/"

### Another Linux's start menu on the disk, see installer-other-systems.py
rm -rf "${WORK}/original"
unsquashfs -quiet -no-progress -no-xattrs -dest "${WORK}/original" "${WORK}/install.img" \
    'usr/lib*/python3*/site-packages/pyanaconda/modules/payloads/payload/rpm_ostree/installation.py'
chmod -R u+w "${WORK}/original"
code="$(cd "${WORK}/original" && find usr -name installation.py)"
"${REPO}/.github/scripts/installer-other-systems.py" "${WORK}/original/${code}"
mkdir -p "${WORK}/tree/$(dirname "${code}")"
cp "${WORK}/original/${code}" "${WORK}/tree/${code}"
rm -f "${WORK}/install.img"

### No free Nvidia driver in the installer of the Nvidia version
# That driver (nouveau) needs files for newer cards that the installer does not
# carry: it gave up with three red lines on the first screen (GeForce RTX 3060
# Ti, 2026-12-28), and the installer went on with the plain display. The
# installed system does without that driver too (build_files/build.sh). It is
# loaded in the first seconds, so the setting has to be in the start-up files
# (initrd.img) as well: the kernel unpacks an archive added at their end.
start_files=()
xorriso -osirrox on -indev "${ISO}" -extract /osbuild.ks "${WORK}/osbuild.ks" 2> /dev/null
if grep -q '^bootc switch .*:nvidia$' "${WORK}/osbuild.ks"; then
    mkdir -p "${WORK}/start/etc/modprobe.d" "${WORK}/tree/etc/modprobe.d"
    echo "blacklist nouveau" > "${WORK}/start/etc/modprobe.d/nozaos-nouveau.conf"
    cp "${WORK}/start/etc/modprobe.d/nozaos-nouveau.conf" "${WORK}/tree/etc/modprobe.d/"
    xorriso -osirrox on -indev "${ISO}" -extract /images/pxeboot/initrd.img "${WORK}/initrd.img" 2> /dev/null
    chmod u+w "${WORK}/initrd.img"
    # An archive has to begin at a multiple of four bytes.
    truncate -s %4 "${WORK}/initrd.img"
    (cd "${WORK}/start" && find . -mindepth 1 | LC_ALL=C sort | cpio --quiet -o -H newc -R 0:0) >> "${WORK}/initrd.img"
    start_files=(-map "${WORK}/initrd.img" /images/pxeboot/initrd.img)
    echo "initrd.img: the free Nvidia driver stays out"
fi

(cd "${WORK}/tree" && find . | LC_ALL=C sort | cpio --quiet -o -H newc -R 0:0 | gzip -9) > "${WORK}/product.img"
echo "product.img: $(wc -c < "${WORK}/product.img") bytes, $(find "${WORK}/tree" -type f | wc -l) files"

### Add it to the ISO, keeping everything that makes the ISO start a PC
before_id="$(volume_id "${ISO}")"
boot_setup "${ISO}" > "${WORK}/boot-before.txt"
xorriso -indev "${ISO}" -outdev "${WORK}/new.iso" -boot_image any replay \
    -map "${WORK}/product.img" /images/product.img "${start_files[@]}"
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
