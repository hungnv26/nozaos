#!/usr/bin/env bash
# Boots a NozaOS disk image in QEMU and saves screenshots of the boot splash,
# the login screen and the desktop, in the light theme and then the dark one.
#
# Usage: boot-screenshots.sh <folder holding the qcow2> <output folder>
#
# The disk has to be built from disk_config/boot-test.toml: this script logs
# in with the test account that file creates.

set -euo pipefail

DISK_DIR="$1"
OUT="$2"
TEST_PASSWORD="nozaostest"

DISK="$(find "${DISK_DIR}" -name '*.qcow2' | head -n 1)"
if [[ -z "${DISK}" ]]; then
    echo "No qcow2 disk found under ${DISK_DIR}" >&2
    exit 1
fi

mkdir -p "${OUT}"
WORK="$(mktemp -d)"
MON="${WORK}/monitor.sock"
cp /usr/share/OVMF/OVMF_VARS_4M.fd "${WORK}/vars.fd"

qemu-system-x86_64 \
    -enable-kvm -cpu host -smp 4 -m 8G -machine q35 \
    -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
    -drive if=pflash,format=raw,file="${WORK}/vars.fd" \
    -drive file="${DISK}",if=virtio,format=qcow2 \
    -device virtio-vga,xres=1920,yres=1080 -display none \
    -device qemu-xhci -device usb-kbd -device usb-tablet \
    -netdev user,id=net0 -device virtio-net-pci,netdev=net0 \
    -monitor "unix:${MON},server,nowait" \
    -serial "file:${OUT}/serial.log" \
    -daemonize -pidfile "${WORK}/qemu.pid"

monitor() {
    echo "$1" | socat - "UNIX-CONNECT:${MON}" > /dev/null
}

shot() {
    monitor "screendump ${WORK}/$1.ppm"
    sleep 1
    if [[ -s "${WORK}/$1.ppm" ]]; then
        pnmtopng "${WORK}/$1.ppm" > "${OUT}/$1.png" 2> /dev/null || true
    fi
}

# Types lower-case letters, digits and a few signs, one key at a time.
type_text() {
    local text="$1" i char key
    for ((i = 0; i < ${#text}; i++)); do
        char="${text:i:1}"
        case "${char}" in
            " ") key="spc" ;;
            "-") key="minus" ;;
            ".") key="dot" ;;
            "/") key="slash" ;;
            *) key="${char}" ;;
        esac
        monitor "sendkey ${key}"
        sleep 0.2
    done
}

# Opens the launcher, types into its search field and runs the first result.
launch() {
    monitor "sendkey meta_l"
    sleep 5
    type_text "$1"
    sleep 5
    monitor "sendkey ret"
}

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

# Desktop, as a new user first sees it.
sleep 45
shot "desktop-1"

# Close the welcome window.
monitor "sendkey alt-f4"
sleep 5
shot "desktop-2-clean"

# Launcher.
monitor "sendkey meta_l"
sleep 6
shot "desktop-3-launcher"
monitor "sendkey esc"
sleep 3

# File manager and the About page, in the light theme.
launch "dolphin"
sleep 15
shot "light-1-files"
# Meta+Page Up maximises the window, and again puts it back.
monitor "sendkey meta_l-pgup"
sleep 4
shot "light-1-files-maximised"
monitor "sendkey meta_l-pgup"
sleep 4
launch "about"
sleep 15
shot "light-2-about"

# Alt+Tab. The number is the pause in milliseconds between each key going
# down and coming back up: Alt down, Tab down, Tab up, Alt up. The switcher
# is open from the second step to the last, about 2.5 to 7.5 seconds in.
monitor "sendkey alt-tab 2500"
sleep 3
shot "light-3-switcher-a"
shot "light-3-switcher-b"
sleep 1
shot "light-3-switcher-c"
sleep 5

# Switch to the dark theme from a terminal; the open windows follow.
launch "konsole"
sleep 12
type_text "plasma-apply-lookandfeel -a org.nozaos.dark.desktop"
monitor "sendkey ret"
sleep 25
shot "dark-0-terminal"
type_text "exit"
monitor "sendkey ret"
sleep 5
shot "dark-1-about"
monitor "sendkey alt-f4"
sleep 5
shot "dark-2-files"
monitor "sendkey alt-f4"
sleep 5
shot "dark-3-desktop"
monitor "sendkey meta_l"
sleep 6
shot "dark-4-launcher"

monitor "quit" || true
sleep 2
if [[ -f "${WORK}/qemu.pid" ]]; then
    kill "$(cat "${WORK}/qemu.pid")" 2> /dev/null || true
fi

ls -l "${OUT}"
