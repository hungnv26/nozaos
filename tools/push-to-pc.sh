#!/usr/bin/env bash
# Copies everything under system_files/ onto an installed NozaOS PC over SSH
# and restarts its desktop, so that a change shows in seconds, without
# building an image. For trying things out on a test PC: the change still has
# to be committed and built to reach anyone else.
#
#     tools/push-to-pc.sh user@pc               copy the files, restart the desktop
#     tools/push-to-pc.sh --no-restart user@pc  copy the files only
#     tools/push-to-pc.sh --reset user@pc       put the PC's /etc files back
#
# The address can also be given in NOZAOS_PC. Run it in a terminal: the PC
# asks for its account password, because the files are written as root.
#
# Once, on the PC, to let the Mac in:
#
#     sudo systemctl enable --now sshd
#
# What happens on the PC (tools/push-to-pc-remote.sh does it):
#
#   * /usr is read-only on NozaOS. It is made writable until the next restart
#     ("bootc usr-overlay"). A restart brings back the files of the installed
#     image, so nothing pushed under /usr can be left behind by mistake.
#   * Files under /etc are different: they STAY after a restart, and the PC
#     then keeps its own copy of them through later updates. --reset puts the
#     image's copies back. Do that before judging an update on that PC.
#
# It also runs build_files/tweaks.sh there (app names and shortcuts) and puts
# the translations in (translations/, build_files/translations.py and pages.py). What it
# does not do is the rest of build_files/build.sh: added packages, the SELinux
# rules, the boot splash and the system name need a built image. Files under
# etc/skel and the taskbar layout only reach accounts created afterwards.

set -euo pipefail
cd "$(dirname "$0")/.."

restart=1
action="push"
pc="${NOZAOS_PC:-}"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --no-restart) restart=0 ;;
        --reset) action="reset" ;;
        -h | --help)
            sed -n '2,/^$/s/^# \{0,1\}//p' "$0"
            exit 0
            ;;
        -*)
            echo "Unknown option: $1" >&2
            exit 2
            ;;
        *) pc="$1" ;;
    esac
    shift
done
if [[ -z "${pc}" ]]; then
    echo "Give the PC's address, for example: tools/push-to-pc.sh user@192.168.1.50" >&2
    exit 2
fi

# One connection is shared by the steps below, so that SSH asks for a password
# or key once.
[[ -d "${HOME}/.ssh" ]] || (umask 077 && mkdir "${HOME}/.ssh")
ssh_opts=(-o ControlMaster=auto -o "ControlPath=${HOME}/.ssh/nozaos-push-%C" -o ControlPersist=120)
# The command for the PC is put together here on purpose, so SC2029 (the note
# that it expands on this side) does not apply.
# shellcheck disable=SC2029
on_pc() { ssh "${ssh_opts[@]}" "$@"; }

# Paths on the PC are relative to the account's home folder, where SSH
# commands start.
remote_dir=".cache/nozaos-push"

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT
cp tools/push-to-pc-remote.sh "${work}/remote.sh"
cp build_files/tweaks.sh "${work}/tweaks.sh"
cp build_files/translations.py "${work}/translations.py"
cp build_files/pages.py "${work}/pages.py"
tar -cf "${work}/translations.tar" --exclude .DS_Store translations

if [[ "${action}" == "push" ]]; then
    # The files are packed as root's, the way the image build installs them.
    # macOS tar would also pack Finder's extra attributes; leave those out.
    if tar --version 2> /dev/null | grep -q bsdtar; then
        owner=(--uid 0 --gid 0 --uname root --gname root --no-xattrs --no-mac-metadata)
    else
        owner=(--owner=root:0 --group=root:0)
    fi
    COPYFILE_DISABLE=1 tar -cf "${work}/files.tar" "${owner[@]}" \
        --exclude .gitkeep --exclude .DS_Store -C system_files .
    count="$(tar -tf "${work}/files.tar" | grep -vc '/$')"
    echo "== Sending ${count} files to ${pc}"
else
    echo "== Sending the reset script to ${pc}"
    : > "${work}/files.tar"
fi
tar -cf - -C "${work}" files.tar remote.sh tweaks.sh translations.py pages.py translations.tar |
    on_pc "${pc}" "mkdir -p ${remote_dir} && tar -xf - -C ${remote_dir} --warning=no-timestamp"

# A PC whose clock is wrong still takes the files, but it is worth knowing:
# a wrong clock also breaks secure web pages and update checks.
pc_clock="$(on_pc "${pc}" "date +%s" || true)"
if [[ "${pc_clock}" =~ ^[0-9]+$ ]]; then
    drift=$((pc_clock - $(date +%s)))
    if [[ "${drift#-}" -gt 120 ]]; then
        if [[ "${drift}" -lt 0 ]]; then way="behind"; else way="ahead of"; fi
        minutes=$(((${drift#-} + 30) / 60))
        if [[ "${minutes}" -ge 120 ]]; then
            amount="about $(((minutes + 30) / 60)) hours"
        else
            amount="${minutes} minutes"
        fi
        echo "NOTE: the PC's clock is ${amount} ${way} this computer's. Check its date and time."
    fi
fi

# The step that needs root. sudo can only ask for the password in a terminal.
if on_pc "${pc}" "sudo -n true" 2> /dev/null; then
    tty_opt=()
elif [[ -t 0 ]]; then
    tty_opt=(-t)
    echo "== The PC will ask for its account password"
else
    echo "The PC needs its account password for sudo. Run this script in a terminal." >&2
    exit 1
fi
if [[ "${action}" == "push" ]]; then
    root_step="system ${remote_dir}/files.tar"
else
    root_step="reset"
fi
on_pc ${tty_opt[@]+"${tty_opt[@]}"} "${pc}" "sudo bash ${remote_dir}/remote.sh ${root_step}"

if [[ "${action}" == "push" && "${restart}" -eq 1 ]]; then
    on_pc "${pc}" "bash ${remote_dir}/remote.sh desktop"
fi
echo "== Done"
