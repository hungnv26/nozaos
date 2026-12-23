#!/usr/bin/bash
# The part of the nightly run that happens on the test PC. tools/nightly.sh
# copies this file and .github/scripts/vm-checks.sh to the PC and starts it
# there over SSH, as the account that is signed in to the desktop.
#
#     nightly-pc.sh [--sleep] [--force]
#
# It runs the checks the boot test runs in its virtual machine, then the
# ones only a real PC can answer: is the graphics card's own driver drawing
# the desktop, is there sound, is the network up, did anything fail to
# start, how long did starting take, and (with --sleep) does the PC come
# back from sleep with its network. Everything is written to one folder,
# whose name is the last line this script prints.
#
# --sleep puts the PC to sleep for half a minute. It is skipped when a key
# or the mouse is touched in the ten seconds before, so that a run started
# by day does not black out the screen of somebody at work; --force sleeps
# anyway.

set -u

do_sleep=0
force=0
for arg in "$@"; do
    case "${arg}" in
        --sleep) do_sleep=1 ;;
        --force) force=1 ;;
        *) echo "Unknown option: ${arg}" >&2; exit 2 ;;
    esac
done

HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d /var/tmp/nozaos-nightly.XXXXXX)"
RESULTS="${WORK}/results.txt"
INFO="${WORK}/info.txt"

# Over SSH there is no desktop around this script. These lines point it at
# the desktop of the same account, so that windows can be opened and the
# desktop's services asked.
XDG_RUNTIME_DIR="/run/user/$(id -u)"
export XDG_RUNTIME_DIR
export DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR}/bus"
WAYLAND_DISPLAY="$(find "${XDG_RUNTIME_DIR}" -maxdepth 1 -name 'wayland-[0-9]*' ! -name '*.lock' -printf '%f\n' 2> /dev/null | sort | head -n 1)"
export WAYLAND_DISPLAY
export XDG_CURRENT_DESKTOP=KDE XDG_SESSION_TYPE=wayland QT_QPA_PLATFORM=wayland
export KDE_FULL_SESSION=true KDE_SESSION_VERSION=6
# The language the desktop was started in.
while IFS= read -r line; do
    export "${line?}"
done < <(systemctl --user show-environment 2> /dev/null | grep -E '^(LANG|LANGUAGE)=')

check() {
    local name="$1"
    shift
    if "$@" > "${WORK}/last.txt" 2>&1; then
        echo "PASS  ${name}" >> "${RESULTS}"
    else
        echo "FAIL  ${name}" >> "${RESULTS}"
        sed 's/^/        /' "${WORK}/last.txt" | head -n 12 >> "${RESULTS}"
    fi
    echo "${name}"
}

### The desktop
desktop_is_up() {
    [[ -n "${WAYLAND_DISPLAY}" ]] || { echo "no desktop is running for $(id -un): nobody is signed in"; return 1; }
    pgrep -u "$(id -u)" -x plasmashell > /dev/null || { echo "the taskbar and desktop (plasmashell) are not running"; return 1; }
    pgrep -u "$(id -u)" -x kwin_wayland > /dev/null || { echo "the window manager is not running"; return 1; }
}
check "Somebody is signed in and the desktop is running" desktop_is_up
have_desktop=0
desktop_is_up > /dev/null 2>&1 && have_desktop=1

### The checks of the boot test
if ((have_desktop)); then
    bash "${HERE}/vm-checks.sh" installed pc > "${WORK}/vm-checks.log" 2>&1
    checks_folder="$(sed -n 's/^Results and logs are in //p' "${WORK}/vm-checks.log" | tail -n 1)"
    if [[ -s "${checks_folder}/results.txt" ]]; then
        grep -v '^DONE' "${checks_folder}/results.txt" >> "${RESULTS}"
        cp "${checks_folder}/info.txt" "${WORK}/vm-info.txt" 2> /dev/null || true
    else
        {
            echo "FAIL  The boot test's checks ran to the end"
            tail -n 8 "${WORK}/vm-checks.log" | sed 's/^/        /'
        } >> "${RESULTS}"
    fi
fi

### Hardware
# Which of the two NozaOS versions this is. An image older than the file
# says nothing; the loaded driver answers then.
variant="$(cat /usr/share/nozaos/variant 2> /dev/null || true)"
if [[ -z "${variant}" ]]; then
    variant=standard
    lsmod | grep -q '^nvidia ' && variant=nvidia
fi

# The window manager says what draws the desktop. "llvmpipe" and its kin
# mean the processor is drawing it because no graphics driver works: the
# desktop still shows, which is why only a check catches it.
renderer() {
    busctl --user --timeout=20 call org.kde.KWin /KWin org.kde.KWin supportInformation 2> /dev/null |
        sed 's/\\n/\n/g' | sed -n 's/^OpenGL renderer string: //p' | head -n 1
}
graphics_driver() {
    local name
    name="$(renderer)"
    echo "drawn by: ${name:-nothing reported}"
    [[ -n "${name}" ]] || return 1
    if grep -q -i -E 'llvmpipe|softpipe|swrast|software' <<< "${name}"; then
        echo "that is the processor, not the graphics card"
        return 1
    fi
    if [[ "${variant}" == nvidia ]]; then
        grep -q -i nvidia <<< "${name}" || { echo "this is the Nvidia version, but the Nvidia driver is not the one drawing"; return 1; }
        nvidia-smi --query-gpu=name,driver_version --format=csv,noheader || { echo "nvidia-smi does not answer"; return 1; }
    fi
}
# A sound output that is a real device, and a sound played into it to the
# end. Played at volume nought: the check is of the path, not of the ears.
sound_works() {
    local sink file
    sink="$(env -u DISPLAY pactl get-default-sink 2> /dev/null)"
    echo "output: ${sink:-none}"
    [[ -n "${sink}" && "${sink}" != auto_null ]] || { echo "no sound device: the output is a stand-in that plays nothing"; return 1; }
    file="$(find /usr/share/sounds -name '*.oga' -o -name '*.wav' 2> /dev/null | sort | head -n 1)"
    [[ -n "${file}" ]] || { echo "no sound file to play"; return 1; }
    timeout 20 pw-play --volume 0 "${file}" || { echo "playing ${file} failed"; return 1; }
}
network_is_up() {
    local state tries=0
    while ((tries++ < 12)); do
        # "check" asks again now, which an account over SSH may not be
        # allowed to; the plain form gives what was last found.
        state="$(nmcli networking connectivity check 2> /dev/null)"
        [[ -n "${state}" ]] || state="$(nmcli networking connectivity 2> /dev/null)"
        [[ "${state}" == full ]] && break
        sleep 5
    done
    nmcli -t -f DEVICE,TYPE,STATE device 2> /dev/null | grep -v -E ':(loopback|wifi-p2p|bridge|tun):'
    [[ "${state}" == full ]] || { echo "connection to the internet: ${state:-unknown}"; return 1; }
}
nothing_failed_to_start() {
    local system user
    system="$(systemctl --failed --no-legend --plain 2> /dev/null | awk '{print $1}')"
    user="$(systemctl --user --failed --no-legend --plain 2> /dev/null | awk '{print $1}')"
    [[ -z "${system}${user}" ]] || { echo "failed: ${system} ${user}"; return 1; }
}
# From the kernel taking over to the login screen. The firmware's own time
# before that is the PC maker's and is recorded, not judged.
LIMIT_SECONDS="${NOZAOS_NIGHTLY_START_LIMIT:-90}"
start_time() {
    local line seconds
    line="$(systemd-analyze time 2> /dev/null | head -n 1)"
    echo "${line}"
    seconds="$(python3 - "${line}" << 'PY'
import re, sys
total = 0.0
for part in ("kernel", "initrd", "userspace"):
    found = re.search(r"((?:\d+min )?[\d.]+s) \(" + part + r"\)", sys.argv[1])
    if not found:
        continue
    minutes = re.search(r"(\d+)min", found.group(1))
    total += (int(minutes.group(1)) * 60 if minutes else 0) + float(re.search(r"([\d.]+)s", found.group(1)).group(1))
print(round(total, 1))
PY
)"
    echo "start_seconds=${seconds}" >> "${INFO}"
    [[ "${seconds}" != 0.0 ]] || { echo "the start-up time could not be read"; return 1; }
    python3 -c 'import sys; sys.exit(0 if float(sys.argv[1]) <= float(sys.argv[2]) else 1)' "${seconds}" "${LIMIT_SECONDS}" ||
        { echo "starting took ${seconds} s, more than the ${LIMIT_SECONDS} s allowed"; return 1; }
}

{
    echo "variant=${variant}"
    echo "version=$(rpm-ostree status --json 2> /dev/null | jq -r '[.deployments[] | select(.booted)][0].version // "unknown"')"
    echo "kernel=$(uname -r)"
    echo "model=$(cat /sys/class/dmi/id/product_family 2> /dev/null || cat /sys/class/dmi/id/product_name 2> /dev/null)"
    echo "language=${LANG:-}"
} > "${INFO}"

if ((have_desktop)); then
    check "The graphics card's own driver draws the desktop" graphics_driver
    echo "renderer=$(renderer)" >> "${INFO}"
    check "Sound has a real output and plays" sound_works
fi
check "The network is connected" network_is_up
check "Nothing failed to start" nothing_failed_to_start
check "Starting took no longer than ${LIMIT_SECONDS} seconds" start_time

### Sleep and wake
# True when a key, a button or the pointer was used in the last ten seconds.
somebody_is_there() {
    local bytes
    bytes="$(for device in /dev/input/event*; do
        sudo -n timeout 10 head -c 1 "${device}" 2> /dev/null &
    done | wc -c)"
    ((bytes > 0))
}
sleeps_and_wakes() {
    local before after
    grep -q mem /sys/power/state || { echo "this PC has no sleep state"; return 1; }
    before="$(date +%s)"
    # Sleeps now; the PC's clock wakes it after 30 seconds.
    sudo -n rtcwake --mode mem --seconds 30 || { echo "the PC refused to sleep"; return 1; }
    after="$(date +%s)"
    echo "asleep and awake again in $((after - before)) s"
    ((after - before >= 25)) || { echo "it came straight back: it did not sleep"; return 1; }
    journalctl -b -k --since "-3min" --no-pager 2> /dev/null | grep -q -E 'PM: suspend exit' || { echo "the log has no line about leaving sleep"; return 1; }
    sleep 5
    desktop_is_up
}
if ((do_sleep)); then
    if ((!force)) && somebody_is_there; then
        echo "SKIP  Sleep and wake: somebody is using the PC" >> "${RESULTS}"
    else
        check "The PC sleeps and wakes, with the desktop still there" sleeps_and_wakes
        check "The network is back after waking" network_is_up
        if ((have_desktop)); then
            check "The graphics driver still draws the desktop after waking" graphics_driver
        fi
    fi
fi

### Errors in the log
# Every error line since the PC started, with the parts that change from
# start to start (numbers, addresses, ids) blanked, each kind once. The Mac
# compares the list with the one it keeps for this PC: a line never seen
# before is what the run reports.
journalctl -b -p 3 --no-pager -o cat 2> /dev/null |
    sed -E 's/0x[0-9a-fA-F]+/0x#/g; s/[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}/#id#/g; s/([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}/#mac#/g; s/[0-9]+/#/g' |
    sort -u > "${WORK}/errors.txt"
journalctl -b -p 3 --no-pager -o short-iso 2> /dev/null | tail -n 400 > "${WORK}/journal-errors.txt"

passed="$(grep -c '^PASS' "${RESULTS}")"
failed="$(grep -c '^FAIL' "${RESULTS}")"
echo "DONE  passed=${passed} failed=${failed}" >> "${RESULTS}"
echo
grep -v '^PASS' "${RESULTS}"
echo "${WORK}"
