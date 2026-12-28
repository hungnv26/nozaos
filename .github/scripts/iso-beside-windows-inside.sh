#!/usr/bin/env bash
# Runs inside the NozaOS that iso-beside-windows.sh installed, in a terminal of
# the signed-in test user, and sends what it finds to the machine outside.
#
# Usage: iso-beside-windows-inside.sh first|second

HOST=10.0.2.2:8642
# The account the test makes in the installer; it exists nowhere else.
as_root() { echo nozaostest | sudo -S -p "" "$@"; }

{
    lsblk -o name,size,fstype,label,mountpoints
    efibootmgr 2>&1
    df -h / /boot /boot/efi
    as_root cat /ostree/repo/config
    as_root find /boot/efi/EFI /boot/grub2 /boot/loader/ /boot/bootupd-state.json -type f 2>&1
    if [[ "$1" == first ]]; then
        # An update writes a second version next to the running one and adds it
        # to the start-up list. A new kernel setting does the same without a
        # download.
        if as_root rpm-ostree kargs --append=nozaos.test=1 2>&1; then echo "change: ok"; else echo "change: failed"; fi
    else
        if grep -q "nozaos.test=1" /proc/cmdline; then echo "changed version: yes"; else echo "changed version: no"; fi
        systemctl --failed --no-legend
    fi
    echo "DONE"
} > "/tmp/$1.txt" 2>&1
curl -s --upload-file "/tmp/$1.txt" "${HOST}/$1.txt"
