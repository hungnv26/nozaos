#!/bin/bash
# Rewrites an os-release file so that the system presents itself as NozaOS.
#
# Usage: branding.sh <os-release file> <project url>

set -oue pipefail

OS_RELEASE="$1"
REPO_URL="$2"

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
set_key PRETTY_NAME "\"NozaOS ${VERSION_ID}\""
set_key DEFAULT_HOSTNAME '"nozaos"'
# Icon name looked up in the icon theme; shipped in system_files/.
set_key LOGO nozaos-logo-icon
set_key HOME_URL "\"${REPO_URL}\""
set_key DOCUMENTATION_URL "\"${REPO_URL}#readme\""
set_key SUPPORT_URL "\"${REPO_URL}/issues\""
set_key BUG_REPORT_URL "\"${REPO_URL}/issues\""

# Bug reports for NozaOS must not be routed to Fedora's trackers.
sed -i '/^REDHAT_BUGZILLA_/d; /^REDHAT_SUPPORT_/d' "${OS_RELEASE}"
