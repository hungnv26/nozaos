#!/usr/bin/env bash
# Installs NozaOS into the empty space of a disk that already holds Windows,
# in QEMU, the way the user guide says: the disk picked, "Automatic" kept,
# nothing freed. Then it compares the disk with how it was, starts NozaOS, and
# starts Windows' own loader again.
#
# The disk is laid out as a Windows PC's is once somebody has deleted another
# Linux from it: Windows' 100 MB boot partition with a leftover folder of that
# Linux on it, its reserved partition, C:, 40 GB of nothing, and the recovery
# partition at the end. There is no Windows on it: C: is an NTFS partition with
# files of random data, and the loader is a small stand-in that says over the
# serial line that it was started. So what this shows is that the installer
# leaves Windows' partitions, files and loader alone; not that a real Windows
# starts afterwards, with BitLocker or without.
#
# Usage: iso-beside-windows.sh <iso> <output folder>

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ISO="$(realpath "$1")"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
PORT=8642
PASSWORD="nozaostest"
MARKER="windows-stand-in-started"

# The disk ends up some 15 GB large: put it where there is the most room.
ROOM="$(df --output=avail,target / /mnt | tail -n +2 | sort -rn | head -n 1 | awk '{ print $2 }')"
export WORK="${ROOM%/}/nozaos-beside-windows"
sudo install -d -o "$(id -un)" "${WORK}"
DISK="${WORK}/disk.raw"
# shellcheck source=.github/scripts/vm-lib.sh
source "${HERE}/vm-lib.sh"

failed=0
result() {
    echo "$1  $2" | tee -a "${OUT}/results.txt"
    [[ "$1" == ok ]] || failed=1
}
check() {
    local name="$1"
    shift
    if "$@"; then result ok "${name}"; else result FAIL "${name}"; fi
}

# A loader of its own for each job: what the text given as $2 says.
loader() {
    printf '%s\n' "$2" > "${WORK}/grub.cfg"
    grub-mkstandalone -O x86_64-efi -o "$1" --fonts= --themes= --locales= \
        --install-modules="part_gpt fat serial terminal echo sleep search search_fs_file chain halt normal configfile" \
        "boot/grub/grub.cfg=${WORK}/grub.cfg"
}

### The disk as Windows and the deleted Linux left it
truncate -s 62160M "${DISK}"
sgdisk -n 1:0:+100M -t 1:ef00 -c "1:EFI system partition" \
    -n 2:0:+16M -t 2:0c01 -c "2:Microsoft reserved partition" \
    -n 3:0:+20G -t 3:0700 -c "3:Basic data partition" \
    -n 4:-600M:0 -t 4:2700 -c "4:Recovery" "${DISK}" > /dev/null

open_disk() { LOOP="$(sudo losetup --find --show --partscan "${DISK}")"; sudo udevadm settle; }
close_disk() { sudo losetup -d "${LOOP}"; }

MOUNT="${WORK}/mount"
mkdir -p "${MOUNT}"
loader "${WORK}/bootmgfw.efi" "serial --unit=0 --speed=115200
terminal_output serial console
echo ${MARKER}
sleep 30"
open_disk
sudo mkfs.vfat -F 32 -n SYSTEM "${LOOP}p1" > /dev/null
sudo mkfs.ntfs -Q -F -L Windows "${LOOP}p3" > /dev/null
sudo mkfs.ntfs -Q -F -L Recovery "${LOOP}p4" > /dev/null
head -c 16M /dev/urandom | sudo dd of="${LOOP}p2" status=none

sudo mount "${LOOP}p1" "${MOUNT}"
sudo mkdir -p "${MOUNT}/EFI/Microsoft/Boot/Fonts" "${MOUNT}/EFI/Boot" "${MOUNT}/EFI/ubuntu"
sudo cp "${WORK}/bootmgfw.efi" "${MOUNT}/EFI/Microsoft/Boot/bootmgfw.efi"
sudo cp "${WORK}/bootmgfw.efi" "${MOUNT}/EFI/Boot/bootx64.efi"
# As full as Windows leaves it, about 30 MB.
head -c 18M /dev/urandom | sudo tee "${MOUNT}/EFI/Microsoft/Boot/Fonts/fonts.ttf" > /dev/null
head -c 64K /dev/urandom | sudo tee "${MOUNT}/EFI/Microsoft/Boot/BCD" > /dev/null
# What Ubuntu leaves there when its own partition is deleted. Its grub.cfg made
# the installer stop on the first real PC (2026-12-28).
for name in shimx64.efi grubx64.efi mmx64.efi; do
    head -c 1M /dev/urandom | sudo tee "${MOUNT}/EFI/ubuntu/${name}" > /dev/null
done
sudo tee "${MOUNT}/EFI/ubuntu/grub.cfg" > /dev/null << 'CFG'
search.fs_uuid 0f0e0d0c-1111-2222-3333-444455556666 root
set prefix=($root)'/boot/grub'
configfile $prefix/grub.cfg
CFG
df -h "${MOUNT}"
sudo umount "${MOUNT}"

sudo mount -t ntfs-3g "${LOOP}p3" "${MOUNT}"
sudo mkdir -p "${MOUNT}/Windows/System32" "${MOUNT}/Users/me/Documents"
for name in Windows/System32/ntoskrnl.exe Users/me/Documents/photos.zip; do
    head -c 150M /dev/urandom | sudo tee "${MOUNT}/${name}" > /dev/null
done
sudo umount "${MOUNT}"

# What has to be the same afterwards: where each partition is, its type and the
# number of its own by which Windows finds it, every byte of the three that are Windows' alone, and Windows' files
# on the boot partition, which the two systems share.
note() {
    local number
    local -a sums=()
    for number in 1 2 3 4; do
        sgdisk -i "${number}" "${DISK}" | grep -E "GUID|sector" > "${WORK}/$1-table-${number}"
        sgdisk -i "${number}" "${DISK}" >> "${OUT}/$1-partition-details.txt"
    done
    for number in 2 3 4; do
        sudo sha256sum "${LOOP}p${number}" | cut -d' ' -f1 > "${WORK}/$1-bytes-${number}" &
        sums+=("$!")
    done
    # These only: the web server for the VM runs in the background as well.
    wait "${sums[@]}"
    sudo mount -o ro "${LOOP}p1" "${MOUNT}"
    (cd "${MOUNT}/EFI/Microsoft" && sudo find . -type f -exec sha256sum {} + | sort -k 2) > "${WORK}/$1-boot-files"
    (cd "${MOUNT}/EFI/ubuntu" && sudo find . -type f -exec sha256sum {} + | sort -k 2) > "${WORK}/$1-other-linux"
    (cd "${MOUNT}" && sudo find . -type f | sort) > "${OUT}/$1-boot-partition.txt"
    df -h "${MOUNT}" >> "${OUT}/$1-boot-partition.txt"
    sudo umount "${MOUNT}"
    sgdisk -p "${DISK}" > "${OUT}/$1-partitions.txt"
}
note before
close_disk
cat "${OUT}/before-partitions.txt"

# shellcheck disable=SC2329  # called through check
started_windows() { grep -aq "${MARKER}" "$1"; }

# The stand-in has to start now, or its silence later would mean nothing.
start_vm -drive "file=${DISK},if=virtio,format=raw" -serial "file:${OUT}/windows-before.log"
sleep 25
stop_vm
check "Before: Windows' loader starts" started_windows "${OUT}/windows-before.log"

### The installation, by mouse and keyboard
installed=1
DISK="${DISK}" "${HERE}/iso-installer-screens.sh" "${ISO}" "${OUT}" install || installed=0
check "The installer finishes" test "${installed}" = 1

### What is left of Windows
open_disk
note after
close_disk
cat "${OUT}/after-partitions.txt"
# shellcheck disable=SC2329  # called through check
same() { cmp -s "${WORK}/before-$1" "${WORK}/after-$1"; }
names=("" "boot partition" "reserved partition" "C:" "recovery partition")
for number in 1 2 3 4; do
    check "Windows' ${names[number]} is where it was" same "table-${number}"
done
for number in 2 3 4; do
    check "Windows' ${names[number]} is the same to the last byte" same "bytes-${number}"
done
check "Windows' files on the boot partition are the same" same boot-files
check "The other Linux's files on the boot partition are the same" same other-linux
# The installer writes the boot partition's label its own way ("EFI System
# Partition"). Nothing goes by that label, so it is only shown.
diff "${OUT}/before-partition-details.txt" "${OUT}/after-partition-details.txt" | tee "${OUT}/partition-changes.txt" || true
check "NozaOS has partitions of its own" test "$(grep -cE '^ +[0-9]+ ' "${OUT}/after-partitions.txt")" -gt 4

# An installation that stopped half way must not have harmed Windows either:
# everything about Windows is looked at in both cases, NozaOS only if it is there.
# The program inside shuts NozaOS down when it is done.
# shellcheck disable=SC2329  # called through check
shut_down() {
    local waited=0 off=0
    while vm_running && ((waited < 120)); do
        sleep 5
        waited=$((waited + 5))
    done
    vm_running || off=1
    if ((off)); then rm -f "${WORK}/qemu.pid"; else stop_vm; fi
    ((off))
}
nozaos_starts() {
### NozaOS starts
python3 "${HERE}/vm-host.py" "${PORT}" "${OUT}" "${HERE}/iso-beside-windows-inside.sh" &
HOST_PID=$!
trap 'kill "${HOST_PID}" 2> /dev/null || true' EXIT
# With the start-up list the installer left in the firmware.
KEEP_VARS=1 start_vm -drive "file=${DISK},if=virtio,format=raw" -serial "file:${OUT}/nozaos.log"
for second in 04 08 12 16; do
    sleep 3
    shot "nozaos-0-start-${second}s"
done
sleep 100
shot "nozaos-1-login"
monitor "sendkey ret"
sleep 2
type_text "${PASSWORD}"
monitor "sendkey ret"
sleep 75
shot "nozaos-2-desktop"
monitor "sendkey alt-f4"
sleep 5
launch "terminal"
sleep 15
type_text "curl -s 10.0.2.2:${PORT}/iso-beside-windows-inside.sh | bash -s first"
monitor "sendkey ret"
wait_for_line "${OUT}/first.txt" "DONE" 240 || true
# (It may have shut down already.)
shot "nozaos-3-terminal" || true
check "NozaOS starts and signs in" test -s "${OUT}/first.txt"
check "NozaOS takes a change of its start-up, as an update makes" grep -q "^change: ok" "${OUT}/first.txt"
cat "${OUT}/first.txt" 2> /dev/null || true
check "NozaOS shuts down" shut_down

# Started again: the changed version has to come up, and that is where a start
# menu that is not kept up to date would show the old one.
KEEP_VARS=1 start_vm -drive "file=${DISK},if=virtio,format=raw" -serial "file:${OUT}/nozaos-2.log"
sleep 110
monitor "sendkey ret"
sleep 2
type_text "${PASSWORD}"
monitor "sendkey ret"
sleep 60
monitor "sendkey alt-f4"
sleep 5
launch "terminal"
sleep 15
type_text "curl -s 10.0.2.2:${PORT}/iso-beside-windows-inside.sh | bash -s second"
monitor "sendkey ret"
wait_for_line "${OUT}/second.txt" "DONE" 120 || true
# (It may have shut down already.)
shot "nozaos-4-second-start" || true
check "The changed version starts" grep -q "^changed version: yes" "${OUT}/second.txt"
cat "${OUT}/second.txt" 2> /dev/null || true
check "NozaOS shuts down after the second start" shut_down

open_disk
note end
close_disk
# shellcheck disable=SC2329  # called through check
same_at_end() { cmp -s "${WORK}/before-$1" "${WORK}/end-$1"; }
check "At the end: Windows' files on the boot partition are the same" same_at_end boot-files
check "At the end: the other Linux's files are the same" same_at_end other-linux

}
[[ "${installed}" == 0 ]] || nozaos_starts

### Windows starts, picked in the PC's boot menu
# The boot menu is a stick here whose loader does what the menu would: it
# starts Windows' own loader from the boot partition.
mkdir -p "${WORK}/stick"
loader "${WORK}/menu.efi" "insmod part_gpt
insmod fat
search --no-floppy --file /EFI/Microsoft/Boot/bootmgfw.efi --set=root
chainloader /EFI/Microsoft/Boot/bootmgfw.efi
boot"
truncate -s 64M "${WORK}/stick.img"
mkfs.vfat -F 32 "${WORK}/stick.img" > /dev/null
mmd -i "${WORK}/stick.img" ::/EFI ::/EFI/BOOT
mcopy -i "${WORK}/stick.img" "${WORK}/menu.efi" ::/EFI/BOOT/BOOTX64.EFI
# (The disk has a place in the start-up order too: the firmware here shows a
# loader only the disks that have one.)
start_vm -drive "file=${DISK},if=none,id=disk,format=raw" -device virtio-blk-pci,drive=disk,bootindex=1 \
    -drive "file=${WORK}/stick.img,if=none,id=stick,format=raw" -device usb-storage,drive=stick,bootindex=0 \
    -serial "file:${OUT}/windows-after.log"
sleep 40
shot "windows-after"
stop_vm
check "After: Windows' loader starts" started_windows "${OUT}/windows-after.log"

echo
cat "${OUT}/results.txt"
exit "${failed}"
