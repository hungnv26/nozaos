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
# Usage: iso-installer-screens.sh <iso> <output folder> [install]

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ISO="$1"
OUT="$2"

mkdir -p "${OUT}"
OUT="$(cd "${OUT}" && pwd)"
WORK="$(mktemp -d)"
# shellcheck source=.github/scripts/vm-lib.sh
source "${HERE}/vm-lib.sh"

qemu-img create -f qcow2 "${WORK}/disk.qcow2" 40G
start_vm -drive file="${WORK}/disk.qcow2",if=virtio,format=qcow2 -cdrom "${ISO}" \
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

# Alt+C is "Continue": accept the language and go on to the summary.
monitor "sendkey alt-c"
for seconds in 30 90; do
    sleep "$((seconds == 30 ? 30 : 60))"
    shot "installer-summary-${seconds}s"
done
if [[ "${3:-}" != "install" ]]; then
    stop_vm
    ls -l "${OUT}"
    exit 0
fi

# The points clicked are those of the summary screen at 1920x1080, read off
# the screenshots above. Alt+D is the "Done" button of each sub-screen.

# Installation Destination: the only disk is already chosen.
click 1105 466
sleep 15
shot "install-1-destination"
monitor "sendkey alt-d"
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
monitor "sendkey alt-d"
sleep 4
monitor "sendkey alt-d"
sleep 12
shot "install-5-summary-account-made"

# Keyboard and Time & Date keep their warning signs, and Begin Installation
# stays grey, until each has been opened once, even to accept what it shows.
# The Done button sits at the top left of each sub-screen.
click 808 462
sleep 12
shot "install-5a-keyboard"
click 52 52
sleep 10
click 820 606
sleep 15
shot "install-5b-time-and-date"
click 52 52
sleep 12
shot "install-5c-summary-ready"

# Begin Installation, then a screenshot every two minutes. The button sits
# lower than on the first summary screenshot: the yellow warning bar under it
# has gone now that nothing is left to complete.
click 1838 1025
for minute in 02 04 06 08 10 12 14 16 18 20 22 24; do
    sleep 120
    if ! vm_running; then
        echo "The virtual machine stopped during the installation." >&2
        break
    fi
    shot "install-6-progress-${minute}min"
done
stop_vm
ls -l "${OUT}"
