#!/bin/bash
# The half of tools/push-to-pc.sh that runs on the NozaOS PC. That script
# copies this file over and runs it; see its top for what the whole does.
#
#     remote.sh system FILES.tar   as root: put the files in place
#     remote.sh desktop            as the logged-in user: restart the desktop
#     remote.sh reset              as root: put the image's /etc files back

set -euo pipefail

# Which /etc files were pushed, so that "reset" knows what to put back.
STATE_DIR="/var/lib/nozaos-push"
ETC_LIST="${STATE_DIR}/etc-files"

need_root() {
    if [[ "$(id -u)" -ne 0 ]]; then
        echo "This step has to run as root." >&2
        exit 1
    fi
}

usr_is_writable() {
    touch /usr/.nozaos-push-test 2> /dev/null && rm -f /usr/.nozaos-push-test
}

put_files() {
    local archive="$1"
    need_root

    if ! usr_is_writable; then
        echo "== Making /usr writable until the next restart"
        bootc usr-overlay
        if ! usr_is_writable; then
            echo "/usr is still read-only. Nothing was copied." >&2
            exit 1
        fi
    fi

    mkdir -p "${STATE_DIR}"
    tar -tf "${archive}" | sed -n 's|^\./etc/||p' | grep -v -e '/$' -e '^$' >> "${ETC_LIST}" || true
    sort -u -o "${ETC_LIST}" "${ETC_LIST}"

    # --no-overwrite-dir: leave the owner, mode and date of folders that are
    # already there (/usr, /etc and so on) as they are. no-timestamp: say
    # nothing about files dated after this PC's clock; push-to-pc.sh reports
    # a wrong clock in one line.
    echo "== Copying the files"
    tar -xf "${archive}" -C / --no-overwrite-dir --no-same-owner --warning=no-timestamp

    # The steps of build_files/build.sh that depend on the copied files.
    echo "== Refreshing what is made from the files"
    # "Default colours": the copy above has just replaced kdeglobals with the
    # repo's version, which is without the colours.
    grep -v -e '^#' -e '^Name=' /usr/share/color-schemes/NozaOSLight.colors >> /etc/xdg/kdeglobals
    # "App names and shortcuts"
    bash "$(dirname "$0")/tweaks.sh"
    # "Translations". KDE's own files are put aside the first time, so that
    # a corrected text replaces the one pushed before.
    rm -rf "$(dirname "$0")/translations"
    tar -xf "$(dirname "$0")/translations.tar" -C "$(dirname "$0")" --warning=no-timestamp
    python3 "$(dirname "$0")/translations.py" install --keep-originals "$(dirname "$0")/translations" /usr/share/locale
    python3 "$(dirname "$0")/pages.py" install "$(dirname "$0")/translations" \
        /usr/lib64/qt6/plugins/plasma/kcms /usr/share || true
    # "Icon cache"
    if command -v gtk-update-icon-cache > /dev/null; then
        gtk-update-icon-cache -q -f /usr/share/icons/hicolor
    fi
    # Give the new files the SELinux labels their places call for.
    if command -v restorecon > /dev/null && command -v selinuxenabled > /dev/null && selinuxenabled; then
        tar -tf "${archive}" | sed -n 's|^\./|/|p' | restorecon -f - || true
    fi
    # Pick up changed service and timer files.
    if [[ -d /run/systemd/system ]]; then
        systemctl daemon-reload
    fi

    echo "Copied. Files under /usr last until the next restart; files under /etc stay"
    echo "until they are put back with: tools/push-to-pc.sh --reset"
}

restart_desktop() {
    local runtime_dir
    runtime_dir="/run/user/$(id -u)"
    export XDG_RUNTIME_DIR="${runtime_dir}"
    export DBUS_SESSION_BUS_ADDRESS="unix:path=${runtime_dir}/bus"

    # Plasma keeps drawn theme parts and icons in these; they would hide a
    # changed file of the same name.
    rm -f "${HOME}"/.cache/plasma_theme_*.kcache "${HOME}"/.cache/plasma-svgelements* \
        "${HOME}"/.cache/ksvg-elements* "${HOME}"/.cache/icon-cache.kcache

    if ! systemctl --user is-active --quiet plasma-plasmashell.service 2> /dev/null; then
        echo "Nobody is logged in to the desktop as $(id -un), so there is nothing to restart."
        return
    fi
    echo "== Restarting the desktop"
    # The list of apps and Settings groups.
    kbuildsycoca6 > /dev/null 2>&1 || true
    # Window frames and other window manager settings.
    busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure > /dev/null 2>&1 || true
    # Taskbar, start menu and desktop.
    systemctl --user restart plasma-plasmashell.service
    echo "Restarted. Changed keyboard shortcuts work after logging out and in again;"
    echo "the login screen shows its changes after logging out."
}

reset_etc() {
    need_root
    if [[ ! -s "${ETC_LIST}" ]]; then
        echo "No pushed /etc files are on record. Nothing to put back."
        return
    fi
    # /usr/etc is the image's untouched copy of /etc. Without it there is no
    # telling what a file looked like, so nothing is changed.
    if [[ ! -d /usr/etc ]]; then
        echo "This system has no /usr/etc to restore from. Nothing was changed." >&2
        exit 1
    fi
    local file restored=0 removed=0
    while IFS= read -r file; do
        [[ -n "${file}" ]] || continue
        if [[ -e "/usr/etc/${file}" || -L "/usr/etc/${file}" ]]; then
            # Its folder may be gone with it (the empty etc/skel/Desktop).
            mkdir -p "$(dirname "/etc/${file}")"
            cp -a --remove-destination "/usr/etc/${file}" "/etc/${file}"
            restored=$((restored + 1))
        elif [[ -e "/etc/${file}" || -L "/etc/${file}" ]]; then
            # Not in the image at all: it was added by a push.
            rm -f "/etc/${file}"
            removed=$((removed + 1))
        fi
    done < "${ETC_LIST}"
    rm -f "${ETC_LIST}"
    echo "Put back ${restored} /etc files from the image and removed ${removed} that it does not have."
    echo "Restart the PC to drop the pushed files under /usr as well."
}

case "${1:-}" in
    system) put_files "${2:?give the archive of files}" ;;
    desktop) restart_desktop ;;
    reset) reset_etc ;;
    *)
        echo "Usage: remote.sh system FILES.tar | desktop | reset" >&2
        exit 2
        ;;
esac
