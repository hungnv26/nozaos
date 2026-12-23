#!/usr/bin/env bash
# Starts the installer ISO in QEMU the way a person would and saves
# screenshots of the installer's first two screens: the language question,
# and the summary that follows it. Nothing is installed. The screenshots show
# that the ISO starts and what the installer looks like (logo, colours,
# wording, which questions it asks).
#
# Usage: iso-installer-screens.sh <iso> <output folder>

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
stop_vm
ls -l "${OUT}"
