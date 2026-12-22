#!/bin/bash
# Builds NozaOS on top of the base image. Runs once, inside the container
# build, as root. Anything written under /usr or /etc here ships in the image.

set -ouex pipefail

REPO_URL="https://github.com/hungnv26/nozaos"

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

### Packages
# Extra RPMs to bake into the image, from any repo enabled on the base image.
# Desktop apps belong in Flatpak, not here.
PACKAGES=(
    rsms-inter-fonts   # Inter, the NozaOS interface font
)

if [[ ${#PACKAGES[@]} -gt 0 ]]; then
    dnf5 install -y "${PACKAGES[@]}"
fi
