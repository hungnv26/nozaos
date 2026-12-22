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

### Packages
# Extra RPMs to bake into the image, from any repo enabled on the base image.
# Desktop apps belong in Flatpak, not here.
PACKAGES=(
)

if [[ ${#PACKAGES[@]} -gt 0 ]]; then
    dnf5 install -y "${PACKAGES[@]}"
fi
