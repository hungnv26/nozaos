#!/usr/bin/env bash
# The nightly run on real PCs (change plan 12c). Run on the Mac; it drives
# each test PC over SSH, so that no key of the project ever sits on a test
# PC.
#
#     tools/nightly.sh user@pc [user@pc ...]
#
#     --update     fetch the newest NozaOS on the PC and restart into it first
#     --go-back    after the checks, go back to the previous version, see that
#                  it starts, and return (the weekly rehearsal of "go back")
#     --sleep      also put the PC to sleep for half a minute and wake it
#     --force      sleep even when somebody is using the PC
#     --accept-errors  add tonight's log errors to the PC's list of known ones
#     --issue      when a check fails, open an issue in the repo with the
#                  failed checks (their names and reasons, not the PC's log)
#
# Without --update nothing on the PC is changed or restarted: the checks run
# against what is installed and signed in right now.
#
# What a PC needs for this:
#   * NozaOS installed, and SSH key login from the Mac (see push-to-pc.sh);
#   * for --update, --go-back and --sleep: sudo without a password for the
#     account, and an account that signs in by itself after a restart
#     (Settings > Accounts on the PC). Without the second, the run reports
#     "nobody is signed in" after its restart and stops there for that PC.
#
# Results go to output/nightly/<pc>/<date>/ and one line per run is added to
# output/nightly/<pc>/history.tsv. The exit status is 0 only when every
# check on every PC passed and the log holds no new error.

set -euo pipefail
cd "$(dirname "$0")/.."

update=0
go_back=0
accept=0
issue=0
pc_options=()
pcs=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --update) update=1 ;;
        --go-back) go_back=1 ;;
        --sleep | --force) pc_options+=("$1") ;;
        --accept-errors) accept=1 ;;
        --issue) issue=1 ;;
        -h | --help)
            sed -n '2,/^$/s/^# \{0,1\}//p' "$0"
            exit 0
            ;;
        -*)
            echo "Unknown option: $1" >&2
            exit 2
            ;;
        *) pcs+=("$1") ;;
    esac
    shift
done
if ((${#pcs[@]} == 0)); then
    echo "Give at least one PC, for example: tools/nightly.sh tester@192.168.1.50" >&2
    exit 2
fi

SSH=(ssh -o BatchMode=yes -o ConnectTimeout=10)
REPO="${NOZAOS_REPO:-hungnv26/nozaos}"
today="$(date +%Y-%m-%d)"
worst=0

say() { printf '%s  %s\n' "$(date +%H:%M:%S)" "$*"; }

# Waits until the PC answers over SSH again, at most the given seconds.
wait_for_pc() {
    local pc="$1" seconds="$2" waited=0
    until "${SSH[@]}" "${pc}" true 2> /dev/null; do
        ((waited >= seconds)) && return 1
        sleep 10
        waited=$((waited + 10))
    done
}

# Restarts the PC and waits for it to be back. The connection drops while
# the command is still running, which is not an error here.
restart_pc() {
    local pc="$1"
    "${SSH[@]}" "${pc}" 'sudo -n systemctl reboot' 2> /dev/null || true
    sleep 30
    wait_for_pc "${pc}" 600
}

# After a restart: waits until the account's desktop is running, at most
# five minutes. That only happens when the account signs in by itself.
wait_for_desktop() {
    local pc="$1" waited=0
    # The quoted text runs on the PC, where the $(…) belongs.
    # shellcheck disable=SC2016
    until "${SSH[@]}" "${pc}" 'pgrep -u "$(id -u)" -x plasmashell > /dev/null' 2> /dev/null; do
        ((waited >= 300)) && return 1
        sleep 10
        waited=$((waited + 10))
    done
    # The desktop's own start-up work (the once-per-account steps, the
    # taskbar) takes a little longer than its first process.
    sleep 45
}

version_of() {
    "${SSH[@]}" "$1" "rpm-ostree status --json | jq -r '[.deployments[] | select(.booted)][0].version // \"unknown\"'" 2> /dev/null || echo unknown
}

run_pc() {
    local pc="$1" name out remote status=0 notes=()
    name="${pc#*@}"
    out="output/nightly/${name}/${today}"
    mkdir -p "${out}"
    : > "${out}/run.log"
    say "${name}: starting"

    if ! wait_for_pc "${pc}" 20; then
        echo "FAIL  The PC answers over SSH" > "${out}/results.txt"
        echo "DONE  passed=0 failed=1" >> "${out}/results.txt"
        say "${name}: does not answer"
        record "${name}" "${out}" unknown "the PC did not answer"
        return 1
    fi

    if ((update)); then
        say "${name}: fetching the newest version"
        "${SSH[@]}" "${pc}" 'sudo -n rpm-ostree upgrade 2>&1 | tail -n 5' >> "${out}/run.log" 2>&1 || notes+=("the update could not be fetched")
        if "${SSH[@]}" "${pc}" "rpm-ostree status --json | jq -e '[.deployments[] | select(.staged)] | length > 0' > /dev/null"; then
            say "${name}: restarting into it"
            restart_pc "${pc}" || notes+=("the PC did not come back after the restart")
            wait_for_desktop "${pc}" || notes+=("nobody is signed in after the restart")
        else
            notes+=("no newer version to restart into")
        fi
    fi

    say "${name}: running the checks"
    "${SSH[@]}" "${pc}" 'rm -rf /var/tmp/nozaos-nightly-tools && mkdir -p /var/tmp/nozaos-nightly-tools'
    scp -q -o BatchMode=yes tools/nightly-pc.sh .github/scripts/vm-checks.sh "${pc}:/var/tmp/nozaos-nightly-tools/"
    # No option may be an empty array on the Mac's old bash, hence the ${…+…}.
    "${SSH[@]}" "${pc}" "bash /var/tmp/nozaos-nightly-tools/nightly-pc.sh ${pc_options[*]+${pc_options[*]}}" >> "${out}/run.log" 2>&1 || true
    remote="$(tail -n 1 "${out}/run.log")"
    if [[ "${remote}" == /var/tmp/nozaos-nightly.* ]]; then
        scp -q -o BatchMode=yes "${pc}:${remote}/results.txt" "${pc}:${remote}/info.txt" "${pc}:${remote}/errors.txt" "${pc}:${remote}/journal-errors.txt" "${out}/" || true
        "${SSH[@]}" "${pc}" "rm -rf '${remote}' /var/tmp/nozaos-nightly-tools /var/tmp/nozaos-checks.*" || true
    fi
    if [[ ! -s "${out}/results.txt" ]]; then
        echo "FAIL  The checks ran on the PC and reported back" > "${out}/results.txt"
        tail -n 6 "${out}/run.log" | sed 's/^/        /' >> "${out}/results.txt"
    fi

    # Errors in the log that this PC has not shown before.
    local known="output/nightly/${name}/known-errors.txt"
    : > "${out}/new-errors.txt"
    if [[ -s "${out}/errors.txt" ]]; then
        if [[ ! -e "${known}" ]]; then
            cp "${out}/errors.txt" "${known}"
            notes+=("first run: $(wc -l < "${known}" | tr -d ' ') kinds of log error taken as this PC's starting list")
        else
            comm -13 <(sort -u "${known}") <(sort -u "${out}/errors.txt") > "${out}/new-errors.txt"
            if ((accept)); then
                sort -u "${known}" "${out}/errors.txt" > "${known}.new" && mv "${known}.new" "${known}"
                : > "${out}/new-errors.txt"
            fi
        fi
    fi
    if [[ -s "${out}/new-errors.txt" ]]; then
        {
            echo "FAIL  The log holds no error this PC has not shown before"
            head -n 12 "${out}/new-errors.txt" | cut -c1-160 | sed 's/^/        /'
        } >> "${out}/results.txt"
    elif [[ -s "${out}/errors.txt" ]]; then
        echo "PASS  The log holds no error this PC has not shown before" >> "${out}/results.txt"
    fi

    # Once a week: go back to the version before, see it start, and return.
    if ((go_back)); then
        local newest older
        newest="$(version_of "${pc}")"
        say "${name}: going back to the previous version"
        if "${SSH[@]}" "${pc}" 'sudo -n rpm-ostree rollback' >> "${out}/run.log" 2>&1 && restart_pc "${pc}"; then
            older="$(version_of "${pc}")"
            if [[ "${older}" != "${newest}" && "${older}" != unknown ]] && wait_for_desktop "${pc}"; then
                echo "PASS  Going back starts the previous version (${older})" >> "${out}/results.txt"
            else
                echo "FAIL  Going back starts the previous version" >> "${out}/results.txt"
                echo "        running after going back: ${older}; before: ${newest}" >> "${out}/results.txt"
            fi
            say "${name}: returning to ${newest}"
            "${SSH[@]}" "${pc}" 'sudo -n rpm-ostree rollback' >> "${out}/run.log" 2>&1 || true
            restart_pc "${pc}" || true
            if [[ "$(version_of "${pc}")" == "${newest}" ]]; then
                echo "PASS  Returning starts the newest version again" >> "${out}/results.txt"
            else
                echo "FAIL  Returning starts the newest version again" >> "${out}/results.txt"
                echo "        running now: $(version_of "${pc}"), expected ${newest}" >> "${out}/results.txt"
            fi
        else
            echo "FAIL  Going back starts the previous version" >> "${out}/results.txt"
            echo "        the PC kept no previous version, or did not come back" >> "${out}/results.txt"
        fi
    fi

    grep -v '^DONE' "${out}/results.txt" > "${out}/results.tmp" && mv "${out}/results.tmp" "${out}/results.txt"
    local passed failed
    passed="$(grep -c '^PASS' "${out}/results.txt" || true)"
    failed="$(grep -c '^FAIL' "${out}/results.txt" || true)"
    echo "DONE  passed=${passed} failed=${failed}" >> "${out}/results.txt"
    ((failed == 0)) || status=1

    local version note_text=""
    version="$(sed -n 's/^version=//p' "${out}/info.txt" 2> /dev/null || true)"
    ((${#notes[@]} == 0)) || note_text="$(printf '%s; ' "${notes[@]}")"
    record "${name}" "${out}" "${version:-unknown}" "${note_text%; }"

    say "${name}: ${passed} passed, ${failed} failed${note_text:+ (${note_text%; })}"
    grep -A3 '^FAIL' "${out}/results.txt" | grep -v '^PASS' | cut -c1-200 || true

    if ((status != 0 && issue)); then
        {
            echo "The nightly run of ${today} on the test PC \"$(sed -n 's/^model=//p' "${out}/info.txt")\" (${version:-unknown}, $(sed -n 's/^variant=//p' "${out}/info.txt")) had ${failed} failed check(s)."
            echo
            echo '```'
            grep -A4 '^FAIL' "${out}/results.txt" | grep -v '^PASS' | cut -c1-200
            echo '```'
        } > "${out}/issue.md"
        gh issue create --repo "${REPO}" --title "Nightly run ${today}: ${failed} check(s) failed on ${version:-a test PC}" --body-file "${out}/issue.md" >> "${out}/run.log" 2>&1 ||
            say "${name}: the issue could not be opened"
    fi
    return "${status}"
}

# One line per run: date, version, passed, failed, seconds to start, new
# kinds of log error, notes.
record() {
    local name="$1" out="$2" version="$3" remark="$4" history="output/nightly/$1/history.tsv"
    [[ -e "${history}" ]] || printf 'date\tversion\tpassed\tfailed\tstart_seconds\tnew_errors\tnotes\n' > "${history}"
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "${today}" "${version}" \
        "$(grep -c '^PASS' "${out}/results.txt" || true)" "$(grep -c '^FAIL' "${out}/results.txt" || true)" \
        "$(sed -n 's/^start_seconds=//p' "${out}/info.txt" 2> /dev/null | head -n 1)" \
        "$(grep -c . "${out}/new-errors.txt" 2> /dev/null || true)" "${remark}" >> "${history}"
}

for pc in "${pcs[@]}"; do
    run_pc "${pc}" || worst=1
done
exit "${worst}"
