# shellcheck shell=bash
# Helpers for driving a QEMU virtual machine from a CI job: start it, take
# screenshots, press keys. Sourced by the test scripts in this folder, which
# set OUT (where screenshots go) and WORK (a scratch folder) first.

MON="${WORK}/monitor.sock"

# Starts QEMU in the background with a 1920x1080 screen, UEFI firmware and
# user-mode networking. Arguments are added to the command line: the drives.
#
# With SECURE_BOOT=1 the firmware is the one that enforces Secure Boot, with
# the usual Microsoft keys enrolled, as on a PC from a shop: it refuses a boot
# loader or kernel that is not signed by a key it knows.
start_vm() {
    local code=/usr/share/OVMF/OVMF_CODE_4M.fd vars=/usr/share/OVMF/OVMF_VARS_4M.fd
    local -a machine=(-machine q35)
    if [[ "${SECURE_BOOT:-0}" == 1 ]]; then
        code=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd
        vars=/usr/share/OVMF/OVMF_VARS_4M.ms.fd
        machine=(-machine "q35,smm=on" -global "driver=cfi.pflash01,property=secure,value=on")
    fi
    cp "${vars}" "${WORK}/vars.fd"
    qemu-system-x86_64 \
        -enable-kvm -cpu host -smp 4 -m 8G "${machine[@]}" \
        -drive if=pflash,format=raw,readonly=on,file="${code}" \
        -drive if=pflash,format=raw,file="${WORK}/vars.fd" \
        -device virtio-vga,xres=1920,yres=1080 -display none \
        -device qemu-xhci -device usb-kbd -device usb-tablet \
        -netdev user,id=net0 -device virtio-net-pci,netdev=net0 \
        -monitor "unix:${MON},server,nowait" \
        -daemonize -pidfile "${WORK}/qemu.pid" \
        "$@"
}

vm_running() {
    [[ -f "${WORK}/qemu.pid" ]] && kill -0 "$(cat "${WORK}/qemu.pid")" 2> /dev/null
}

stop_vm() {
    monitor "quit" || true
    sleep 2
    if vm_running; then
        kill "$(cat "${WORK}/qemu.pid")" 2> /dev/null || true
    fi
    rm -f "${WORK}/qemu.pid"
}

# Sends one command to the QEMU monitor.
monitor() {
    echo "$1" | socat - "UNIX-CONNECT:${MON}" > /dev/null
}

# Saves the screen as ${OUT}/<name>.png.
shot() {
    monitor "screendump ${WORK}/$1.ppm"
    sleep 1
    if [[ -s "${WORK}/$1.ppm" ]]; then
        pnmtopng "${WORK}/$1.ppm" > "${OUT}/$1.png" 2> /dev/null || true
        rm -f "${WORK}/$1.ppm"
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
            ":") key="shift-semicolon" ;;
            "|") key="shift-backslash" ;;
            "_") key="shift-minus" ;;
            *) key="${char}" ;;
        esac
        monitor "sendkey ${key}"
        sleep 0.2
    done
}

# Opens the start menu, types into its search field and runs the first result.
launch() {
    monitor "sendkey meta_l"
    sleep 5
    type_text "$1"
    sleep 5
    monitor "sendkey ret"
}

# Waits until a file exists and holds a line starting with the given text.
# Returns 1 if that has not happened after the given number of seconds.
# Taps Shift now and then, so that the idle desktop does not blank its screen.
wait_for_line() {
    local file="$1" text="$2" seconds="$3" waited=0
    until grep -q "^${text}" "${file}" 2> /dev/null; do
        if ((waited >= seconds)); then
            return 1
        fi
        sleep 5
        waited=$((waited + 5))
        if ((waited % 30 == 0)); then
            monitor "sendkey shift"
        fi
    done
}
