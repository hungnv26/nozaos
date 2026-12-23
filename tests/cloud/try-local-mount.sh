#!/usr/bin/env bash
# A cloud drive without a cloud: shows a folder of this PC as a drive in
# Files, through every real part of "Cloud drives" except the sign-in.
#
#     tests/cloud/try-local-mount.sh
#
# For a PC that runs NozaOS (or any desktop with systemd, rclone and
# fuse3). No account is needed and nothing leaves the PC: the "drive" is a
# throwaway folder, reached through rclone's "alias" kind. The real
# nozaos-cloud-drives connects it, the real unit nozaos-cloud@.service
# shows it, and the checks follow it through:
#
#     connect      the folder ~/Cloud drive test appears, with the file in it
#     write        a file saved there arrives in the throwaway folder
#     fault        rclone is killed; the unit brings the drive back
#     turn off     the folder is empty and cannot be written to
#     turn on      the files are back
#     disconnect   the folder, the sidebar entry, the sign-in entry and the
#                  fetched files are gone; the throwaway folder is untouched
#
# It uses the installed program and unit when there are any, otherwise the
# ones in this copy of the repo (the unit is then copied to
# ~/.config/systemd/user for the length of the test). rclone has to be
# installed as /usr/bin/rclone either way: the unit names it so.
#
# Everything it makes carries the name "try" and is taken away at the end,
# also when a check fails. Real drives that are connected are not touched.
# Exit code: 0 all checks passed, 1 a check failed, 2 the PC lacks something.

set -uo pipefail

repo="$(cd "$(dirname "$0")/../.." && pwd)"
name="try"
unit="nozaos-cloud@${name}.service"
folder="${HOME:?}/Cloud drive test"
config="${XDG_CONFIG_HOME:-${HOME}/.config}/nozaos-cloud"
cache="${XDG_CACHE_HOME:-${HOME}/.cache}/nozaos-cloud/${name}"
places="${XDG_DATA_HOME:-${HOME}/.local/share}/user-places.xbel"
own_unit="${XDG_CONFIG_HOME:-${HOME}/.config}/systemd/user/nozaos-cloud@.service"

checks=0
failed=0
copied_unit=0
source_folder=""

ok() {
    checks=$((checks + 1))
    printf '  ok    %s\n' "$1"
}
bad() {
    checks=$((checks + 1))
    failed=$((failed + 1))
    printf '  FAIL  %s\n' "$1"
}
# check "what is expected" command…: passes when the command succeeds.
check() {
    local what="$1"
    shift
    if "$@" > /dev/null 2>&1; then ok "${what}"; else bad "${what}"; fi
}
# check_not "what is expected" command…: passes when the command fails.
check_not() {
    local what="$1"
    shift
    if "$@" > /dev/null 2>&1; then bad "${what}"; else ok "${what}"; fi
}
lacking() {
    printf 'Cannot run: %s\n' "$1" >&2
    exit 2
}
step() { printf '\n== %s\n' "$1"; }

tool() { NOZAOS_CLOUD_STAND_IN="${source_folder}" "${command[@]}" "$@"; }
# By the name the kernel has it: on NozaOS /home is a link to /var/home.
kernel_folder="$(realpath "$(dirname "${folder}")")/$(basename "${folder}")"
listed() { grep -q " ${kernel_folder// /\\\\040} .* fuse\.rclone " /proc/self/mountinfo; }
# wait_for SECONDS command…: tries the command until it succeeds.
wait_for() {
    local tries=$(($1 * 2))
    shift
    while ((tries > 0)); do
        "$@" > /dev/null 2>&1 && return 0
        sleep 0.5
        tries=$((tries - 1))
    done
    return 1
}
# from_list WHAT: that field of the test drive in --list, "" when it is
# not listed.
from_list() {
    tool --list 2> /dev/null | python3 -c '
import json, sys
found = [drive for drive in json.load(sys.stdin)["drives"] if drive["name"] == sys.argv[1]]
print(found[0][sys.argv[2]] if found else "")' "${name}" "$1"
}
in_sidebar() { grep -q "<ID>nozaos-cloud/${name}</ID>" "${places}" 2> /dev/null; }
sidebar_reads() {
    python3 -c '
import sys, xml.etree.ElementTree as ET
text = open(sys.argv[1], encoding="utf-8").read()
assert text.count("<?xml") <= 1
assert ET.fromstring(text.encode()).tag == "xbel"' "${places}"
}
knows_remote() { rclone listremotes --config "${config}/rclone.conf" 2> /dev/null | grep -qx "${name}:"; }
mode_of() { stat -c '%a' "$1"; }
folder_is_empty() { [[ -d "${folder}" && -z "$(ls -A "${folder}" 2> /dev/null)" ]]; }
restarted() { [[ "$(systemctl --user show -P MainPID "${unit}")" != "$1" ]]; }

clean_up() {
    # Whatever is left of the test drive, by hand, in case the program's
    # own disconnect is what failed.
    systemctl --user disable --now "${unit}" > /dev/null 2>&1
    fusermount3 -q -u -z "${folder}" 2> /dev/null
    if [[ -f "${config}/rclone.conf" ]]; then
        rclone config delete "${name}" --config "${config}/rclone.conf" 2> /dev/null
    fi
    rm -f "${config:?}/${name:?}.env"
    rm -rf "${cache:?}"
    if [[ -d "${folder}" ]]; then
        chmod 700 "${folder}" 2> /dev/null
        rmdir "${folder}" 2> /dev/null
    fi
    if in_sidebar; then
        printf 'The sidebar entry of the test drive is still in %s; remove "Cloud drive test" in Files.\n' "${places}" >&2
    fi
    if ((copied_unit)); then
        rm -f "${own_unit:?}"
        systemctl --user daemon-reload
    fi
    if [[ -n "${source_folder}" && -d "${source_folder}" ]]; then
        rm -rf "${source_folder:?}"
    fi
}

# ---- what the PC needs -------------------------------------------------

[[ -x /usr/bin/rclone ]] || lacking "rclone is not installed as /usr/bin/rclone (the package is rclone)"
command -v fusermount3 > /dev/null || lacking "fusermount3 is not installed (the package is fuse3)"
[[ -e /dev/fuse ]] || lacking "there is no /dev/fuse"
systemctl --user show-environment > /dev/null 2>&1 || lacking "systemctl --user does not answer; run this in a signed-in session"
command -v python3 > /dev/null || lacking "python3 is not installed"

if command -v nozaos-cloud-drives > /dev/null; then
    command=(nozaos-cloud-drives)
else
    command=(python3 "${repo}/system_files/usr/bin/nozaos-cloud-drives")
fi
if knows_remote || [[ -e "${folder}" ]] || [[ -e "${config}/${name}.env" ]]; then
    lacking "a test drive is left from an earlier run (${folder}, or \"${name}\" in ${config}); remove it first: ${command[*]} --disconnect ${name} --force"
fi
if ! systemctl --user cat "${unit}" > /dev/null 2>&1; then
    [[ -e "${own_unit}" ]] && lacking "${own_unit} is in the way"
    mkdir -p "$(dirname "${own_unit}")"
    cp "${repo}/system_files/usr/lib/systemd/user/nozaos-cloud@.service" "${own_unit}"
    copied_unit=1
    systemctl --user daemon-reload
fi

printf 'Program: %s\nUnit:    %s\nrclone:  %s\n' "${command[*]}" \
    "$(systemctl --user show -P FragmentPath "${unit}")" "$(rclone version | head -n 1)"

source_folder="$(mktemp -d)"
trap clean_up EXIT
printf 'hello from the cloud\n' > "${source_folder}/hello.txt"
mkdir "${source_folder}/Documents"
printf 'a letter\n' > "${source_folder}/Documents/letter.txt"
first_line=""
[[ -f "${places}" ]] && first_line="$(head -n 1 "${places}")"

# ---- connect -------------------------------------------------------------

step "Connect"
check "the program connects the drive" tool --connect "${name}"
if [[ "$(from_list mounted)" == "True" ]]; then ok "--list shows the drive as on"; else bad "--list shows the drive as on (state: $(from_list state), $(from_list message))"; fi
check "the kernel lists ${folder} as an rclone drive" listed
check "the file from the drive is in the folder" grep -qx 'hello from the cloud' "${folder}/hello.txt"
check "so is the file in a folder of the drive" grep -qx 'a letter' "${folder}/Documents/letter.txt"
check "the unit is running" systemctl --user is-active --quiet "${unit}"
check "the unit starts at every sign-in" systemctl --user is-enabled --quiet "${unit}"
if [[ "$(mode_of "${config}/rclone.conf")" == "600" ]]; then ok "rclone's file is for the person only (600)"; else bad "rclone's file has mode $(mode_of "${config}/rclone.conf"), not 600"; fi
if [[ "$(mode_of "${config}")" == "700" ]]; then ok "so is its folder (700)"; else bad "the config folder has mode $(mode_of "${config}"), not 700"; fi
check "the drive is in the sidebar file of Files" in_sidebar
check "the sidebar file still reads as XML, with one <?xml line at most" sidebar_reads
if [[ -n "${first_line}" ]]; then
    if [[ "$(head -n 1 "${places}")" == "${first_line}" ]]; then ok "its first line is unchanged"; else bad "the first line of the sidebar file changed"; fi
fi

step "Write through the folder"
if printf 'saved on the PC\n' > "${folder}/from-pc.txt"; then ok "a file can be saved in the folder"; else bad "a file can be saved in the folder"; fi
check "it arrives in the drive within half a minute" wait_for 30 grep -qx 'saved on the PC' "${source_folder}/from-pc.txt"

step "A fault: rclone is killed"
pid="$(systemctl --user show -P MainPID "${unit}")"
if [[ "${pid}" =~ ^[1-9][0-9]*$ ]] && kill -9 "${pid}"; then
    wait_for 30 restarted "${pid}"
    check "the unit brought the drive back by itself" wait_for 60 grep -qx 'hello from the cloud' "${folder}/hello.txt"
else
    bad "the unit's rclone could not be found to kill (MainPID=${pid})"
fi

step "Turn off"
check "the program turns the drive off" tool --unmount "${name}"
check_not "the folder is no longer a drive" listed
check "it is an empty, ordinary folder" folder_is_empty
check_not "nothing can be saved in it while the drive is off" touch "${folder}/stray.txt"
check_not "the unit no longer starts at sign-in" systemctl --user is-enabled --quiet "${unit}"
check_not "the unit stopped without a fault" systemctl --user is-failed --quiet "${unit}"
check "the drive is still in the sidebar" in_sidebar

step "Turn on"
check "the program turns the drive on" tool --mount "${name}"
check "the files are back" grep -qx 'saved on the PC' "${folder}/from-pc.txt"

step "Disconnect"
check "the program disconnects the drive" tool --disconnect "${name}"
check_not "the folder is no longer a drive" listed
check_not "the folder is gone" test -e "${folder}"
check_not "rclone's file no longer has the drive" knows_remote
check_not "the sidebar entry is gone" in_sidebar
check "the sidebar file still reads as XML" sidebar_reads
check_not "the unit's note of the folder is gone" test -e "${config}/${name}.env"
check_not "the fetched files are gone" test -e "${cache}"
check_not "the unit is stopped" systemctl --user is-active --quiet "${unit}"
if [[ -z "$(from_list name)" ]]; then ok "--list no longer has it"; else bad "--list no longer has it"; fi
check "nothing in the drive itself was deleted" test -f "${source_folder}/hello.txt" -a -f "${source_folder}/Documents/letter.txt" -a -f "${source_folder}/from-pc.txt"

printf '\n%d checks, %d failed\n' "${checks}" "${failed}"
((failed == 0))
