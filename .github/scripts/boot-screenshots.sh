#!/usr/bin/env bash
# Boots a NozaOS disk image in QEMU, takes screenshots of the boot splash,
# the login screen and the desktop in both themes, and runs the checks in
# vm-checks.sh inside the running system.
#
# Usage: boot-screenshots.sh <folder holding the qcow2> <output folder>
#
# The disk has to be built from disk_config/boot-test.toml: this script logs
# in with the test account that file creates. It exits with an error if a
# check inside the virtual machine failed or none reported back.

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DISK_DIR="$1"
OUT="$2"
TEST_PASSWORD="nozaostest"
PORT=8642

DISK="$(find "${DISK_DIR}" -name '*.qcow2' | head -n 1)"
if [[ -z "${DISK}" ]]; then
    echo "No qcow2 disk found under ${DISK_DIR}" >&2
    exit 1
fi

mkdir -p "${OUT}/vm"
OUT="$(cd "${OUT}" && pwd)"
WORK="$(mktemp -d)"
# shellcheck source=.github/scripts/vm-lib.sh
source "${HERE}/vm-lib.sh"

# The virtual machine fetches its checks from here and sends the results back.
python3 "${HERE}/vm-host.py" "${PORT}" "${OUT}/vm" "${HERE}/vm-checks.sh" &
HOST_PID=$!
trap 'kill "${HOST_PID}" 2> /dev/null || true' EXIT

start_vm -drive file="${DISK}",if=virtio,format=qcow2 -serial "file:${OUT}/serial.log"

# Boot: a frame every 2 seconds, so that the short-lived splash is caught.
for i in $(seq -w 1 30); do
    shot "boot-${i}"
    sleep 1
done

# Login screen.
sleep 30
shot "login-1"
sleep 30
shot "login-2"

# Log in as the test account.
monitor "sendkey ret"
sleep 2
type_text "${TEST_PASSWORD}"
shot "login-3-typed"
monitor "sendkey ret"

# Session start: a frame every 2 seconds, to catch the splash.
for i in $(seq 1 8); do
    shot "session-${i}"
    sleep 1
done

# Desktop, as a new user first sees it: the Tips window is open.
sleep 45
shot "desktop-1"
monitor "sendkey alt-f4"
sleep 5
shot "desktop-2-clean"

# Start menu: as it opens, then with a search typed in. The first Esc clears
# the search, the second closes the menu.
monitor "sendkey meta_l"
sleep 6
shot "start-1-home"
type_text "fire"
sleep 6
shot "start-2-search"
monitor "sendkey esc"
sleep 1
monitor "sendkey esc"
sleep 3

# Files, also maximised: Meta+Page Up maximises a window and puts it back.
launch "files"
sleep 15
shot "light-1-files"
monitor "sendkey meta_l-pgup"
sleep 4
shot "light-1-files-maximised"
monitor "sendkey meta_l-pgup"
sleep 4

# Settings, with its groups in the list on the left.
launch "settings"
sleep 15
shot "light-2-settings"

# Task Manager, by its Windows shortcut.
monitor "sendkey ctrl-shift-esc"
sleep 15
shot "light-3-task-manager"
monitor "sendkey alt-f4"
sleep 5

# Alt+Tab. The number is the pause in milliseconds between each key going
# down and coming back up: Alt down, Tab down, Tab up, Alt up. The switcher
# is open from the second step to the last, about 2.5 to 7.5 seconds in.
monitor "sendkey alt-tab 2500"
sleep 3
shot "light-4-switcher-a"
shot "light-4-switcher-b"
sleep 1
shot "light-4-switcher-c"
sleep 5

# The Windows shortcuts, by real key presses. Files and Settings, opened from
# the menu above, are closed first, so that the windows the checks and the
# dark screenshots find below are the ones Win+E and Win+I opened.
monitor "sendkey alt-f4"
sleep 4
monitor "sendkey alt-f4"
sleep 4
shot "keys-0-empty-desktop"

# The assistant's box on the taskbar, by mouse and keyboard. Used a second
# time it once looked ready while the keys went to the desktop. Compared are
# parts of the screen: the grey "Ask NozaOS…" goes away when a letter arrives
# in the box, and stays when it went elsewhere. The picture at the box's left
# end is a button that opens the chat and closes it.
assistant_box() {
    click 1010 1048
    sleep 2
    monitor "sendkey ret"
    sleep 5
    monitor "sendkey esc"
    sleep 3
    click 1010 1048
    sleep 2
    part box-before 960 1036 140 24
    type_text "mmmmmmmm"
    sleep 2
    part box-after 960 1036 140 24
    shot "ask-1-typed"
    monitor "sendkey esc"
    sleep 3
    part screen-before 900 700 200 200
    click 899 1048
    sleep 5
    part screen-open 900 700 200 200
    shot "ask-2-opened-by-its-picture"
    click 899 1048
    sleep 4
    part screen-closed 900 700 200 200
    monitor "sendkey esc"
    sleep 2
    local name
    for name in box-before box-after screen-before screen-open screen-closed; do
        [[ -s "${WORK}/${name}.part" ]] || echo "FAIL  No picture to judge the assistant's box by: ${name}"
    done
    if same box-before box-after; then
        echo "FAIL  Typing into the taskbar's Ask NozaOS box a second time does not arrive there"
    fi
    if same screen-before screen-open; then
        echo "FAIL  The assistant's picture on the taskbar does not open the chat"
    fi
    if ! same screen-before screen-closed; then
        echo "FAIL  The assistant's picture on the taskbar does not close the chat"
    fi
}
assistant_box > "${OUT}/vm/ask-box.txt"
cat "${OUT}/vm/ask-box.txt"
monitor "sendkey meta_l-r"
sleep 6
shot "keys-1-win-r-run-box"
monitor "sendkey esc"
sleep 3
monitor "sendkey meta_l-e"
sleep 12
shot "keys-2-win-e-files"
monitor "sendkey meta_l-i"
sleep 12
shot "keys-3-win-i-settings"
monitor "sendkey meta_l-tab"
sleep 5
shot "keys-4-win-tab-all-windows"
monitor "sendkey esc"
sleep 3

# The checks, run in a terminal on the desktop. They look for the Files and
# Settings windows opened by the keys above, and for the Task Manager that
# Ctrl+Shift+Esc should open here.
monitor "sendkey ctrl-shift-esc"
sleep 10
launch "terminal"
sleep 12
type_text "curl -s 10.0.2.2:${PORT}/vm-checks.sh | bash"
shot "checks-0-typed"
monitor "sendkey ret"
if ! wait_for_line "${OUT}/vm/results.txt" "DONE" 900; then
    echo "The checks inside the virtual machine did not report back in time." >&2
fi
sleep 3
shot "checks-terminal"

# Switch to the dark theme from the same terminal; the open windows follow.
type_text "plasma-apply-lookandfeel -a org.nozaos.dark.desktop"
monitor "sendkey ret"
sleep 25
shot "dark-0-terminal"
type_text "exit"
monitor "sendkey ret"
sleep 5
shot "dark-1-settings"
monitor "sendkey alt-f4"
sleep 5
shot "dark-2-files"
monitor "sendkey alt-f4"
sleep 5
shot "dark-3-desktop"
monitor "sendkey meta_l"
sleep 6
shot "dark-4-start"
monitor "sendkey esc"
sleep 3

# The Minimal look, set from a terminal, then its search (the Windows key) and
# the assistant, and back again for the starts below. Not in the Vietnamese
# session further down: its Telex typing would make another word of "look".
launch "terminal"
sleep 12
type_text "nozaos-look set minimal"
monitor "sendkey ret"
sleep 30
shot "minimal-1-terminal"
monitor "sendkey meta_l"
sleep 6
shot "minimal-2-search"
monitor "sendkey esc"
sleep 3
monitor "sendkey meta_l-c"
sleep 6
shot "minimal-3-assistant"
monitor "sendkey meta_l-c"
sleep 3
# In the new look the terminal is opened anew, with the look's own search.
launch "terminal"
sleep 12
type_text "nozaos-look set nozaos"
monitor "sendkey ret"
sleep 30
shot "minimal-4-back"

stop_vm

# A second start of the same disk with Secure Boot switched on. It logs in,
# asks the system whether Secure Boot is on and sends the answer back. The
# test fails if the answer is not "enabled".
sleep 5
SECURE_BOOT=1 start_vm -drive file="${DISK}",if=virtio,format=qcow2 \
    -serial "file:${OUT}/serial-secure-boot.log"
sleep 100
shot "secure-boot-1-login"
monitor "sendkey ret"
sleep 2
type_text "${TEST_PASSWORD}"
monitor "sendkey ret"
sleep 60
shot "secure-boot-2-desktop"
launch "terminal"
sleep 12
type_text "mokutil --sb-state | tee sb.txt"
monitor "sendkey ret"
sleep 3
# Lower-case letters only: type_text cannot press Shift for a capital.
type_text "curl -s --upload-file sb.txt 10.0.2.2:${PORT}/secure-boot.txt"
monitor "sendkey ret"
wait_for_line "${OUT}/vm/secure-boot.txt" "SecureBoot" 60 || true
shot "secure-boot-3-terminal"

# The PC's own ID, against the one noted by the checks in the first start.
type_text "sh sameid.sh"
monitor "sendkey ret"
wait_for_line "${OUT}/vm/same-id.txt" "ID" 60 || true

# Set the whole system to Vietnamese, as the installer does for someone who
# picks that language, with the script the checks left behind.
type_text "sh setvi.sh"
monitor "sendkey ret"
sleep 3
type_text "${TEST_PASSWORD}"
monitor "sendkey ret"
sleep 15
shot "vi-0-language-set"
stop_vm

# A third start: the login screen, the desktop, the start menu and Settings
# in Vietnamese. Screenshots only; the checks above are the pass or fail.
sleep 5
start_vm -drive file="${DISK}",if=virtio,format=qcow2 -serial "file:${OUT}/serial-vietnamese.log"
sleep 100
shot "vi-1-login"
monitor "sendkey ret"
sleep 2
type_text "${TEST_PASSWORD}"
monitor "sendkey ret"
sleep 75
shot "vi-2-desktop"
monitor "sendkey meta_l"
sleep 6
shot "vi-3-start"
monitor "sendkey esc"
sleep 3
monitor "sendkey meta_l-i"
sleep 15
shot "vi-4-settings"
monitor "sendkey meta_l-e"
sleep 12
shot "vi-5-files"
stop_vm
ls -l "${OUT}" "${OUT}/vm"

# The verdict.
echo
secure_boot=1
if grep -q '^SecureBoot enabled' "${OUT}/vm/secure-boot.txt" 2> /dev/null; then
    echo "Secure Boot: the system started and reached the desktop with Secure Boot on."
    secure_boot=0
else
    echo "Secure Boot: NOT confirmed; see the secure-boot screenshots."
fi
same_id=1
if grep -q '^ID kept' "${OUT}/vm/same-id.txt" 2> /dev/null; then
    echo "The PC's own ID: the same after a restart."
    same_id=0
else
    echo "The PC's own ID: NOT the same after a restart, or no answer."
    cat "${OUT}/vm/same-id.txt" 2> /dev/null || true
fi
if [[ ! -f "${OUT}/vm/results.txt" ]] || ! grep -q '^DONE' "${OUT}/vm/results.txt"; then
    echo "No complete results came back from the virtual machine."
    exit 1
fi
cat "${OUT}/vm/results.txt"
cat "${OUT}/vm/ask-box.txt"
if grep -q '^FAIL' "${OUT}/vm/results.txt" "${OUT}/vm/ask-box.txt"; then
    exit 1
fi
exit "$((secure_boot || same_id))"
