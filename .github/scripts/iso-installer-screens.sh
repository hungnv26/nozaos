#!/usr/bin/env bash
# Starts the installer ISO in QEMU the way a person would and saves
# screenshots of the installer's first two screens: the language question,
# and the summary that follows it. Nothing is installed. The screenshots show
# that the ISO starts and what the installer looks like (logo, colours,
# wording, which questions it asks).
#
#
# With "install" as the third argument it goes on from there the way a person
# would, by mouse and keyboard: it picks the disk, makes an account, starts
# the installation and saves a screenshot every two minutes until the end, so
# that the progress and finish screens can be read too.
#
# With a language's English name as the fourth argument ("vietnamese") it
# picks that language on the first screen, by typing it into the search field.
#
# DISK in the environment names a disk image (raw) to install on instead of a new
# empty one, and WORK the scratch folder, which then outlives this script: see
# iso-beside-windows.sh.
#
# Usage: iso-installer-screens.sh <iso> <output folder> [install|look] [language]

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ISO="$1"
OUT="$2"

mkdir -p "${OUT}"
OUT="$(cd "${OUT}" && pwd)"
WORK="${WORK:-$(mktemp -d)}"
# shellcheck source=.github/scripts/vm-lib.sh
source "${HERE}/vm-lib.sh"

if [[ -n "${DISK:-}" ]]; then
    drive="file=${DISK},if=virtio,format=raw"
else
    qemu-img create -f qcow2 "${WORK}/disk.qcow2" 40G
    drive="file=${WORK}/disk.qcow2,if=virtio,format=qcow2"
fi
# The ISO first, whatever the disk could start. With -no-reboot QEMU ends when
# the installer restarts the PC.
start_vm -drive "${drive}" -no-reboot \
    -drive "file=${ISO},if=none,id=iso,media=cdrom,readonly=on" -device ide-cd,drive=iso,bootindex=0 \
    -serial "file:${OUT}/installer-serial.log"

# Pick the highlighted entry of the ISO's boot menu instead of waiting for it.
sleep 20
shot "installer-0-menu"
monitor "sendkey ret"

# The installer's first screen takes a minute or two to come up.
for seconds in 90 150; do
    sleep 60
    if ! vm_running; then
        echo "The virtual machine stopped before the installer came up." >&2
        exit 1
    fi
    shot "installer-${seconds}s"
done

# The buttons are clicked: their Alt keys differ from language to language.
# "Continue" is at the bottom right, "Done" at the top left of each sub-screen.
done_button() { click 52 52; }

if [[ -n "${4:-}" ]]; then
    type_text "$4"
    sleep 5
    shot "installer-language-found"
    click 600 200
    sleep 10
    shot "installer-language-chosen"
fi
click 1864 1051
for seconds in 30 90; do
    sleep "$((seconds == 30 ? 30 : 60))"
    shot "installer-summary-${seconds}s"
done
if [[ "${3:-}" != "install" ]]; then
    # The keyboard screen, with letters and digits typed into its test field:
    # they have to come out as typed.
    click 808 462
    sleep 12
    click 1400 230
    sleep 1
    type_text "abc 1234567890"
    sleep 2
    shot "installer-keyboard"
    stop_vm
    ls -l "${OUT}"
    exit 0
fi

# The points clicked are those of the summary screen at 1920x1080, read off
# the screenshots above.

# Installation Destination: the only disk is already chosen.
click 1105 466
sleep 15
shot "install-1-destination"
done_button
sleep 12
shot "install-2-summary-disk-chosen"

# User Creation: name, then the password twice. Done has to be pressed twice
# for a password the installer finds too simple.
click 1345 540
sleep 12
shot "install-3-user-empty"
type_text "noza"
monitor "sendkey tab"
sleep 1
monitor "sendkey tab"
sleep 1
monitor "sendkey tab"
sleep 1
monitor "sendkey tab"
sleep 1
type_text "nozaostest"
monitor "sendkey tab"
sleep 1
type_text "nozaostest"
sleep 2
shot "install-4-user-filled"
done_button
sleep 4
done_button
sleep 12
shot "install-5-summary-account-made"

# Keyboard and Time & Date keep their warning signs, and Begin Installation
# stays grey, until each has been opened once, even to accept what it shows.
click 808 462
sleep 12
shot "install-5a-keyboard"
done_button
sleep 10
click 820 606
sleep 15
shot "install-5b-time-and-date"
done_button
sleep 12
shot "install-5c-summary-ready"

# Begin Installation, then a screenshot every two minutes. The button sits
# lower than on the first summary screenshot: the yellow warning bar under it
# has gone now that nothing is left to complete.
click 1838 1025
last="" same=0
for minute in 02 04 06 08 10 12 14 16 18 20 22 24 26 28 30; do
    sleep 120
    if ! vm_running; then
        echo "The virtual machine stopped during the installation." >&2
        break
    fi
    shot "install-6-progress-${minute}min"
    # While it works the text or the bar moves. Three pictures alike, over
    # four minutes: it is at its last screen.
    now="$(sha256sum < "${OUT}/install-6-progress-${minute}min.png")"
    if [[ "${now}" == "${last}" ]]; then same=$((same + 1)); else same=0; fi
    last="${now}"
    ((same < 2)) || break
done
# "Reboot System": the system is closed the way it is on a PC.
if vm_running; then
    click 1838 1049
    for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do
        vm_running || break
        sleep 5
    done
    if vm_running; then
        shot "install-7-did-not-restart"
        echo "The installer did not restart the PC." >&2
        stop_vm
        exit 1
    fi
fi
stop_vm
ls -l "${OUT}"
