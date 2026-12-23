#!/usr/bin/env bash
# Installs NozaOS from an installer ISO onto an empty disk in QEMU, with
# nobody at the keyboard, then boots the installed system, logs in and runs
# the checks in vm-checks.sh there.
#
# Usage: iso-install-test.sh <folder holding the iso> <output folder>
#
# The ISO has to be built from disk_config/iso-test.toml, which answers the
# installer's questions and creates the test account used here.

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ISO_DIR="$1"
OUT="$2"
TEST_PASSWORD="nozaostest"
PORT=8642
INSTALL_MINUTES=60

ISO="$(find "${ISO_DIR}" -name '*.iso' | head -n 1)"
if [[ -z "${ISO}" ]]; then
    echo "No ISO found under ${ISO_DIR}" >&2
    exit 1
fi

mkdir -p "${OUT}/vm"
OUT="$(cd "${OUT}" && pwd)"
WORK="$(mktemp -d)"
# shellcheck source=.github/scripts/vm-lib.sh
source "${HERE}/vm-lib.sh"

DISK="${WORK}/disk.qcow2"
qemu-img create -f qcow2 "${DISK}" 40G

### Install
# The empty disk cannot boot, so the firmware starts the ISO. With -no-reboot
# QEMU exits when the installer restarts the machine, which is how this
# script knows that the installation finished.
start_vm -drive file="${DISK}",if=virtio,format=qcow2 -cdrom "${ISO}" \
    -no-reboot -serial "file:${OUT}/install-serial.log"

# Pick the highlighted entry of the ISO's boot menu instead of waiting for it.
sleep 20
shot "install-00-menu"
monitor "sendkey ret"

minute=0
while vm_running; do
    if ((minute >= INSTALL_MINUTES)); then
        shot "install-timeout"
        stop_vm
        echo "The installer did not finish within ${INSTALL_MINUTES} minutes." >&2
        exit 1
    fi
    sleep 60
    minute=$((minute + 1))
    if vm_running; then
        shot "install-$(printf '%02d' "${minute}")"
    fi
done
rm -f "${WORK}/qemu.pid"
echo "The installer finished after about ${minute} minutes."

### First boot of the installed system
python3 "${HERE}/vm-host.py" "${PORT}" "${OUT}/vm" "${HERE}/vm-checks.sh" &
HOST_PID=$!
trap 'kill "${HOST_PID}" 2> /dev/null || true' EXIT

start_vm -drive file="${DISK}",if=virtio,format=qcow2 -serial "file:${OUT}/serial.log"

sleep 90
shot "installed-1-login"
sleep 30
shot "installed-2-login"

monitor "sendkey ret"
sleep 2
type_text "${TEST_PASSWORD}"
monitor "sendkey ret"
sleep 75
shot "installed-3-desktop"

# Close the Tips window, then run the checks in a terminal.
monitor "sendkey alt-f4"
sleep 5
# One of the checks looks for the Task Manager that this should open.
# Win+E and Win+I by real key presses; the checks look for the windows.
monitor "sendkey meta_l-e"
sleep 12
monitor "sendkey meta_l-i"
sleep 12
monitor "sendkey ctrl-shift-esc"
sleep 10
launch "terminal"
sleep 15
type_text "curl -s 10.0.2.2:${PORT}/vm-checks.sh | bash -s installed"
monitor "sendkey ret"
if ! wait_for_line "${OUT}/vm/results.txt" "DONE" 900; then
    echo "The checks inside the installed system did not report back in time." >&2
    # Whatever kept the desktop from coming up, the reason is in the system's
    # log. Fetch it from a text console, which needs no graphics.
    shot "installed-4-no-results"
    monitor "sendkey ctrl-alt-f3"
    sleep 6
    type_text "tester"
    monitor "sendkey ret"
    sleep 3
    type_text "${TEST_PASSWORD}"
    monitor "sendkey ret"
    sleep 6
    # Only lower-case letters and a few signs can be typed here: the first
    # try used "curl -T", lost the capital and sent nothing.
    type_text "journalctl -b -p 5 | tail -n 4000 | tee j.txt | wc -l"
    monitor "sendkey ret"
    sleep 20
    # The desktop's own lines at any level, and what is set for graphics:
    # the Nvidia version came up as a black screen with a mouse pointer.
    type_text "journalctl -b | grep -i -e plasmashell -e kwin -e nvidia -e egl -e drm | tail -n 600 >> j.txt"
    monitor "sendkey ret"
    sleep 10
    type_text "env | grep -i -e nv -e gbm -e glx -e kwin >> j.txt; lsmod | grep -i -e nv -e virtio_gpu >> j.txt"
    monitor "sendkey ret"
    sleep 5
    # Whether the home folder carries the labels the login screen's helper
    # may write to (it could not set the wallet up at the first sign-in),
    # and what the system refused since it started.
    type_text "ls -ladn / /home /var /var/home /var/home/tester /var/home/tester/.local /var/home/tester/.local/share >> j.txt 2>&1"
    monitor "sendkey ret"
    sleep 3
    type_text "ls -lad --context / /home /var /var/home /var/home/tester /var/home/tester/.local /var/home/tester/.local/share >> j.txt 2>&1"
    monitor "sendkey ret"
    sleep 3
    type_text "ps -e --context | grep -e plasmalogin -e kwallet -e ksecretd >> j.txt; getenforce >> j.txt"
    monitor "sendkey ret"
    sleep 3
    type_text "sudo ausearch -m avc -ts boot > a.txt 2>&1; grep denied a.txt | tail -n 60 >> j.txt"
    monitor "sendkey ret"
    sleep 4
    type_text "${TEST_PASSWORD}"
    monitor "sendkey ret"
    sleep 12
    type_text "curl -s --upload-file j.txt 10.0.2.2:${PORT}/journal-console.txt"
    monitor "sendkey ret"
    wait_for_line "${OUT}/vm/journal-console.txt" "" 60 || true
    shot "installed-5-text-console"
fi
sleep 3
shot "installed-4-checks"

stop_vm
ls -l "${OUT}" "${OUT}/vm"

echo
if [[ ! -f "${OUT}/vm/results.txt" ]] || ! grep -q '^DONE' "${OUT}/vm/results.txt"; then
    echo "No complete results came back from the installed system."
    exit 1
fi
cat "${OUT}/vm/results.txt"
if grep -q '^FAIL' "${OUT}/vm/results.txt"; then
    exit 1
fi
