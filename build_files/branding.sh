#!/bin/bash
# Rewrites an os-release file so that the system presents itself as NozaOS.
#
# Usage: branding.sh <os-release file> <project url> <NozaOS version>
#
# The NozaOS version (build_files/version) is what people see: "NozaOS 0.1".
# VERSION_ID stays the Fedora release the image is built on, because tools
# pick their behaviour from it (the ISO builder chooses its installer by it).

set -oue pipefail

OS_RELEASE="$1"
REPO_URL="$2"
NOZAOS_VERSION="$3"

# Set KEY to VALUE: replace the line if the key exists, append it otherwise.
set_key() {
    local key="$1" value="$2"
    if grep -q "^${key}=" "${OS_RELEASE}"; then
        sed -i "s|^${key}=.*|${key}=${value}|" "${OS_RELEASE}"
    else
        echo "${key}=${value}" >> "${OS_RELEASE}"
    fi
}

VERSION_ID="$(sed -n 's/^VERSION_ID=//p' "${OS_RELEASE}" | tr -d '"')"

set_key NAME '"NozaOS"'
set_key PRETTY_NAME "\"NozaOS ${NOZAOS_VERSION}\""
set_key VERSION "\"${NOZAOS_VERSION} (built on Fedora ${VERSION_ID})\""
# The standard keys for a system that is delivered as an image.
set_key IMAGE_ID nozaos
set_key IMAGE_VERSION "${NOZAOS_VERSION}"
set_key DEFAULT_HOSTNAME '"nozaos"'
# Icon name looked up in the icon theme; shipped in system_files/.
set_key LOGO nozaos-logo-icon
set_key HOME_URL "\"${REPO_URL}\""
set_key DOCUMENTATION_URL "\"${REPO_URL}#readme\""
set_key SUPPORT_URL "\"${REPO_URL}/issues\""
set_key BUG_REPORT_URL "\"${REPO_URL}/issues\""

# Bug reports for NozaOS must not be routed to Fedora's trackers.
sed -i '/^REDHAT_BUGZILLA_/d; /^REDHAT_SUPPORT_/d' "${OS_RELEASE}"
