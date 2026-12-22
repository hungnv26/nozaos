#!/usr/bin/bash
# Checks a running NozaOS from the inside. The boot test fetches this script
# into its virtual machine and runs it there, as the logged-in test user, in a
# terminal on the desktop. Each check adds a PASS or FAIL line to a results
# file, which goes back to the CI machine together with the logs.
#
# Run before the theme is switched: several checks look at the defaults.

HOST="http://10.0.2.2:8642"
IMAGE="ghcr.io/hungnv26/nozaos"
WORK="$(mktemp -d /var/tmp/nozaos-checks.XXXXXX)"
RESULTS="${WORK}/results.txt"
passed=0
failed=0

# check <name> <command...>: the check passes if the command succeeds.
check() {
    local name="$1"
    shift
    if "$@" > "${WORK}/last.txt" 2>&1; then
        echo "PASS  ${name}" >> "${RESULTS}"
        passed=$((passed + 1))
    else
        echo "FAIL  ${name}" >> "${RESULTS}"
        sed 's/^/        /' "${WORK}/last.txt" | head -n 12 >> "${RESULTS}"
        failed=$((failed + 1))
    fi
    echo "${name}"
}

setting() { kreadconfig6 --file "$1" --group "$2" --key "$3"; }
setting_is() { [[ "$(setting "$1" "$2" "$3")" == "$4" ]] || { echo "$1 [$2] $3 is '$(setting "$1" "$2" "$3")', expected '$4'"; return 1; }; }
has_line() { grep -qxF "$1" "$2" || { echo "no line '$1' in $2"; return 1; }; }

### Identity and theme
check "The system calls itself NozaOS" has_line 'NAME="NozaOS"' /etc/os-release
check "The default theme is NozaOS Light" setting_is kdeglobals KDE LookAndFeelPackage org.nozaos.light.desktop
check "The icon theme is NozaOS" setting_is kdeglobals Icons Theme NozaOS
check "Folder icons come from the NozaOS set" test -s /usr/share/icons/NozaOS/places/scalable/folder.svg
check "Window frames are drawn by the NozaOS decoration" setting_is kwinrc org.kde.kdecoration2 theme __aurorae__svg__NozaOS

### Start menu
start_menu_on_taskbar() { grep -q '^plugin=org.nozaos.startmenu$' "${HOME}/.config/plasma-org.kde.plasma.desktop-appletsrc"; }
start_menu_loads_cleanly() {
    journalctl --user -b --no-pager 2> /dev/null | grep 'org\.nozaos\.startmenu' > "${WORK}/startmenu-log.txt"
    if grep -E 'Error|is not a type|not installed|Cannot assign|unavailable' "${WORK}/startmenu-log.txt"; then
        return 1
    fi
}
check "The taskbar holds the NozaOS start menu" start_menu_on_taskbar
check "The start menu loads without QML errors" start_menu_loads_cleanly

### Desktop and apps
desktop_icons() {
    local name
    for name in computer home trash nozaos-tips; do
        [[ -x "${HOME}/Desktop/${name}.desktop" ]] || { echo "${name}.desktop is missing from the desktop"; return 1; }
    done
}
apps_installed() {
    local app
    for app in firefox gwenview okular kcalc wine; do
        command -v "${app}" > /dev/null || { echo "${app} is not installed"; return 1; }
    done
}
folders_open_in_files() { [[ "$(xdg-mime query default inode/directory)" == "org.kde.dolphin.desktop" ]] || { echo "default is '$(xdg-mime query default inode/directory)'"; return 1; }; }
check "A new user gets the four desktop icons" desktop_icons
check "Folders open in Files" folders_open_in_files
check "The file manager is named Files" has_line 'Name=Files' /usr/share/applications/org.kde.dolphin.desktop
check "System Settings is named Settings" has_line 'Name=Settings' /usr/share/applications/systemsettings.desktop
check "Discover is named Store" has_line 'Name=Store' /usr/share/applications/org.kde.discover.desktop
check "System Monitor is named Task Manager" has_line 'Name=Task Manager' /usr/share/applications/org.kde.plasma-systemmonitor.desktop
check "Browser, viewers, calculator and Wine are installed" apps_installed
check "Settings has the Bluetooth & devices group" has_line 'Name=Bluetooth & devices' /usr/share/systemsettings/categories/settings-hardware.desktop
# The test presses Ctrl+Shift+Esc just before it starts these checks.
check "Ctrl+Shift+Esc is set for Task Manager" has_line 'X-KDE-Shortcuts=Meta+Esc,Ctrl+Shift+Esc' /usr/share/applications/org.kde.plasma-systemmonitor.desktop
check "Ctrl+Shift+Esc has opened Task Manager" pgrep -f plasma-systemmonitor

### Windows apps
exe_opens_with_wine() {
    test -f /usr/share/applications/wine.desktop || { echo "wine.desktop does not exist"; return 1; }
    [[ "$(xdg-mime query default application/x-ms-dos-executable)" == "wine.desktop" ]] || { echo "default is '$(xdg-mime query default application/x-ms-dos-executable)'"; return 1; }
}
# The first run of Wine sets up the user's Windows folder, which takes a
# while. It must not stop to ask for anything: a question nobody answers ends
# in the timeout. Whatever Wine left running is stopped afterwards.
wine_runs() {
    local status=0
    WINEDEBUG=err+all,+mscoree,+appwizcpl timeout 150 wine cmd /c echo nozaos-wine-ok > "${WORK}/wine.txt" 2>&1 || status=$?
    echo "wine exit status ${status}" >> "${WORK}/wine.txt"
    timeout 30 wineserver -k > /dev/null 2>&1 || true
    grep -q 'nozaos-wine-ok' "${WORK}/wine.txt" || { wine_diagnosis > "${WORK}/wine-diagnosis.txt" 2>&1; return 1; }
}
# What to know when Wine fails: the security labels and denials around it, and
# whether it runs once SELinux only reports instead of refusing. Uses the test
# account's password from disk_config/boot-test.toml to become root.
wine_diagnosis() {
    as_root() { echo nozaostest | sudo -S -p '' "$@"; }
    denials() { as_root journalctl -b --no-pager -o cat -g 'avc: +denied' 2> /dev/null; as_root ausearch -m avc -ts boot 2> /dev/null | grep denied; }
    try_wine() {
        rm -rf "${HOME}/.wine"
        WINEDEBUG=-all timeout "$1" wine cmd /c echo "nozaos-wine-$2" 2>&1 | grep -v -E 'MESA|radv' | tail -n 5
        timeout 30 wineserver -k > /dev/null 2>&1 || true
    }
    echo "## who and mode"; id -Z; getenforce; systemctl is-active auditd; grep -v '^#' /etc/selinux/semanage.conf | grep .
    echo "## mounts"; grep -E ' (/|/sysroot|/usr|/var) ' /proc/mounts
    echo "## labels of the stored files"
    as_root sh -c 'ls -dZ /sysroot/composefs /sysroot/ostree/repo/objects /sysroot/ostree/repo/objects/00 2>&1; find /sysroot/ostree/repo/objects/00 /sysroot/composefs -type f 2> /dev/null | head -n 3 | xargs -r ls -Z'
    echo "## denials so far"; denials | tail -n 30
    if ! denials | grep -q .; then
        echo "## none recorded: switching the quiet rules off and trying again"
        as_root semodule -DB
        try_wine 90 quiet-rules-off
        as_root semodule -B
        echo "## denials now"; denials | tail -n 40
    fi
    echo "## rules that would allow what was denied"
    denials | sed -nE 's/.*denied +\{ ([a-z_ ]+) \}.*scontext=[^:]+:[^:]+:([^:]+):.*tcontext=[^:]+:[^:]+:([^:]+):.*tclass=([a-z_]+).*/(allow \2 \3 (\4 (\1)))/p' | sort -u | tee "${WORK}/nozaos-wine-test.cil"
    if [[ -s "${WORK}/nozaos-wine-test.cil" ]]; then
        echo "## with those rules loaded"
        as_root semodule -i "${WORK}/nozaos-wine-test.cil"
        try_wine 150 with-rules
        as_root semodule -r nozaos-wine-test
    fi
}
check ".exe files open with Wine" exe_opens_with_wine
check "Wine runs a Windows command" wine_runs
check "The Windows apps launcher is in the menu" test -x /usr/bin/nozaos-windows-apps -a -f /usr/share/applications/nozaos-windows-apps.desktop

### App store
flathub_set_up() { flatpak remotes --system --columns=name | grep -qx flathub; }
preinstall_not_broken() { ! systemctl is-failed --quiet nozaos-flatpak-preinstall.service; }
check "Flathub is set up as an app source" flathub_set_up
check "The app preinstall timer is enabled" systemctl is-enabled --quiet nozaos-flatpak-preinstall.timer
check "The app preinstall service has not failed" preinstall_not_broken

### Signed updates
# skopeo checks an image's signature against the policy before it copies any
# data, so "Copying blob" in its output means the signature was accepted.
# The copy itself is not needed and is stopped after a short while.
signature_accepted() {
    timeout 90 skopeo copy "docker://${IMAGE}:latest" "dir:${WORK}/image" > "${WORK}/skopeo-good.txt" 2>&1 &
    local pid=$! waited=0
    until grep -q 'Copying blob' "${WORK}/skopeo-good.txt" 2> /dev/null; do
        if ! kill -0 "${pid}" 2> /dev/null || ((waited > 80)); then
            cat "${WORK}/skopeo-good.txt"
            return 1
        fi
        sleep 2
        waited=$((waited + 2))
    done
    kill "${pid}" 2> /dev/null
    wait "${pid}" 2> /dev/null
    rm -rf "${WORK}/image"
}
# The same image must be refused when the policy names a different key.
wrong_key_refused() {
    openssl ecparam -name prime256v1 -genkey -noout 2> /dev/null | openssl ec -pubout -out "${WORK}/wrong.pub" 2> /dev/null || return 1
    jq --arg image "${IMAGE}" --arg key "${WORK}/wrong.pub" \
        '.transports.docker[$image][0].keyPath = $key' /etc/containers/policy.json > "${WORK}/wrong-policy.json" || return 1
    if timeout 90 skopeo --policy "${WORK}/wrong-policy.json" copy "docker://${IMAGE}:latest" "dir:${WORK}/image2" > "${WORK}/skopeo-bad.txt" 2>&1; then
        echo "the copy went through with the wrong key"
        return 1
    fi
    rm -rf "${WORK}/image2"
    if grep -q 'Copying blob' "${WORK}/skopeo-bad.txt"; then
        cat "${WORK}/skopeo-bad.txt"
        return 1
    fi
}
policy_names_key() { jq -e --arg image "${IMAGE}" '.transports.docker[$image][0].type == "sigstoreSigned"' /etc/containers/policy.json; }
check "The update policy requires a signature on NozaOS images" policy_names_key
check "The published image's signature is accepted" signature_accepted
check "The image is refused when checked against another key" wrong_key_refused

### Only on a system installed from the ISO: "vm-checks.sh installed"
origin_is_signed_image() { rpm-ostree status | grep -q "ostree-image-signed:docker://${IMAGE}"; }
if [[ "${1:-}" == "installed" ]]; then
    check "Updates come from the signed NozaOS image" origin_is_signed_image
fi

echo "DONE  passed=${passed} failed=${failed}" >> "${RESULTS}"

### Logs for whoever reads the test run
{
    echo "## rpm-ostree status"; rpm-ostree status 2>&1 | head -n 20
    echo; echo "## packages"; rpm -q wine firefox plasma-workspace kwin 2>&1
    echo; echo "## flatpak remotes"; flatpak remotes --system -d 2>&1
    echo; echo "## flatpak apps"; flatpak list --system --app --columns=application 2>&1
    echo; echo "## preinstall service"; systemctl status nozaos-flatpak-preinstall.service nozaos-flatpak-preinstall.timer --no-pager 2>&1 | head -n 40
    echo; echo "## start menu log lines"; cat "${WORK}/startmenu-log.txt" 2> /dev/null
    echo; echo "## skopeo, right key"; head -n 8 "${WORK}/skopeo-good.txt" 2> /dev/null
    echo; echo "## skopeo, wrong key"; head -n 8 "${WORK}/skopeo-bad.txt" 2> /dev/null
    echo; echo "## disk"; df -h / /var 2>&1
} > "${WORK}/info.txt" 2>&1
journalctl --user -b --no-pager > "${WORK}/journal-user.txt" 2>&1

curl -s -T "${WORK}/info.txt" "${HOST}/info.txt"
curl -s -T "${WORK}/journal-user.txt" "${HOST}/journal-user.txt"
curl -s -T "${WORK}/wine.txt" "${HOST}/wine.txt"
if [[ -f "${WORK}/wine-diagnosis.txt" ]]; then
    curl -s -T "${WORK}/wine-diagnosis.txt" "${HOST}/wine-diagnosis.txt"
fi
# Last, because the CI machine waits for this one.
curl -s -T "${RESULTS}" "${HOST}/results.txt"

echo
cat "${RESULTS}"
