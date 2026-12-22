#!/bin/bash
# Builds NozaOS on top of the base image. Runs once, inside the container
# build, as root. Anything written under /usr or /etc here ships in the image.

set -ouex pipefail

REPO_URL="https://github.com/hungnv26/nozaos"
# Where installed systems get their updates from.
IMAGE_REF="ghcr.io/hungnv26/nozaos"

### Packages
# RPMs baked into the image, from the repos enabled on the base image. These
# come first, so that the NozaOS files copied in below win over package files.
# Keep this list short: most apps belong in Flatpak, installed from the Store.
PACKAGES=(
    rsms-inter-fonts   # Inter, the NozaOS interface font
    firefox            # a web browser that works before any Flatpak is installed
    gwenview           # Photos: the image viewer
    okular             # PDF and document viewer
    kcalc              # calculator
    wine               # runs Windows programs: .exe and .msi files open with it
)

dnf5 install -y "${PACKAGES[@]}"

### System files
# Everything under system_files/ in the git repo is copied to / as is.
cp -avf "/ctx/system_files"/. /

### Identity
# Rename the system in os-release. ID and ID_LIKE are left as the base image
# sets them ("fedora-remix" and "fedora") so that tools which pick their
# behaviour from them (the ISO builder, package tooling) keep working.
/ctx/branding.sh "$(realpath /usr/lib/os-release)" "${REPO_URL}"

### Default colours
# Programs read their colours from kdeglobals. Add the NozaOS Light colours to
# the system-wide copy, so that a new user gets them before choosing anything.
grep -v -e '^#' -e '^Name=' /usr/share/color-schemes/NozaOSLight.colors >> /etc/xdg/kdeglobals

### Default wallpaper
# Fedora's own themes and its lock screen settings name their wallpaper
# "Fedora", a link that Fedora keeps for exactly this purpose. Point it at
# the NozaOS wallpaper, so that the first-boot wizard and the lock screen get
# it too. The NozaOS themes name the NozaOS wallpaper directly.
ln -sfn NozaOS /usr/share/wallpapers/Fedora

### App names
# KDE's apps keep their own names in their windows, but the start menu,
# taskbar and search show the plain names a Windows user looks for. Each
# call sets the name in the app's menu entry and drops the translations of
# the old name, so that the new one shows in every language.
rename_app() {
    local file="/usr/share/applications/$1" name="$2"
    if [[ ! -f "${file}" ]]; then
        echo "rename_app: ${file} does not exist" >&2
        return 1
    fi
    awk -v name="${name}" '
        /^\[/ { main = ($0 == "[Desktop Entry]") }
        main && /^Name=/ { print "Name=" name; next }
        main && /^Name\[/ { next }
        { print }
    ' "${file}" > /tmp/renamed.desktop
    # Write into the existing file, which keeps its permissions and labels.
    cat /tmp/renamed.desktop > "${file}"
    rm /tmp/renamed.desktop
}

rename_app org.kde.dolphin.desktop "Files"
rename_app systemsettings.desktop "Settings"
rename_app org.kde.discover.desktop "Store"
rename_app org.kde.konsole.desktop "Terminal"
rename_app org.kde.plasma-systemmonitor.desktop "Task Manager"
rename_app org.kde.kwrite.desktop "Text Editor"
rename_app org.kde.gwenview.desktop "Photos"
rename_app org.kde.okular.desktop "Document Viewer"
rename_app org.kde.kcalc.desktop "Calculator"
rename_app org.kde.kinfocenter.desktop "System Information"
rename_app org.kde.plasma-welcome.desktop "Tips"
sed -i 's/^Icon=start-here-kde-plasma$/Icon=nozaos-tips/' /usr/share/applications/org.kde.plasma-welcome.desktop

### Shortcuts
# Ctrl+Shift+Esc opens Task Manager, next to Plasma's own Meta+Esc. Plasma's
# shortcut service takes an app's default keys from these two files and from
# nowhere else: it does not read system-wide config under /etc/xdg.
for file in /usr/share/applications/org.kde.plasma-systemmonitor.desktop \
    /usr/share/kglobalaccel/org.kde.plasma-systemmonitor.desktop; do
    sed -i 's/^X-KDE-Shortcuts=.*/X-KDE-Shortcuts=Meta+Esc,Ctrl+Shift+Esc/' "${file}"
    grep -q '^X-KDE-Shortcuts=Meta+Esc,Ctrl+Shift+Esc$' "${file}"
done

### Trimming
# KDE's tool for switching debug output on shows up as a page in Settings.
# Take it out, unless another package has come to need it.
if rpm -q kdebugsettings > /dev/null && rpm -e --test kdebugsettings 2> /dev/null; then
    rpm -e kdebugsettings
fi

### SELinux
# Extra rules, each explained in its file. -n: build the policy without trying
# to load it into the kernel of the machine that builds the image.
semodule -n -i /usr/share/nozaos/selinux/nozaos-wine.cil

### App store
# The Store installs apps from Flathub. Add Flathub as a system-wide source,
# unless the base image already has.
if ! grep -rqs 'flathub' /etc/flatpak/remotes.d /usr/share/flatpak/remotes.d; then
    curl --fail --silent --show-error --location --retry 3 \
        --output /etc/flatpak/remotes.d/flathub.flatpakrepo \
        https://dl.flathub.org/repo/flathub.flatpakrepo
fi
# Installs the apps listed in /usr/share/flatpak/preinstall.d on a new system.
systemctl enable nozaos-flatpak-preinstall.timer

### Signed updates
# Accept a NozaOS image only if it carries a signature made with the NozaOS
# key, whose public half is /etc/pki/containers/nozaos.pub. The installer
# switches new systems to checking this on every update (disk_config/iso.toml).
jq --arg image "${IMAGE_REF}" '.transports.docker[$image] = [{
        "type": "sigstoreSigned",
        "keyPath": "/etc/pki/containers/nozaos.pub",
        "signedIdentity": {"type": "matchRepository"}
    }]' /etc/containers/policy.json > /tmp/policy.json
cat /tmp/policy.json > /etc/containers/policy.json
rm /tmp/policy.json

### Icon cache
# The logo is added to the hicolor icon theme by system_files/, so its cache
# has to be rebuilt for toolkits that rely on it.
gtk-update-icon-cache -f /usr/share/icons/hicolor

### Boot splash
# The boot splash starts from the initramfs, which the base image ships
# prebuilt. Rebuild it so that it picks up the NozaOS watermark from
# /usr/share/plymouth/themes/spinner/. Same invocation as the base image's
# own documentation gives for images that change the initramfs.
KERNEL_VERSION="$(rpm -q --queryformat='%{VERSION}-%{RELEASE}.%{ARCH}' kernel-core)"
export DRACUT_NO_XATTR=1
dracut --no-hostonly --kver "${KERNEL_VERSION}" --reproducible --add ostree \
    -f "/usr/lib/modules/${KERNEL_VERSION}/initramfs.img"
chmod 0600 "/usr/lib/modules/${KERNEL_VERSION}/initramfs.img"
