#!/usr/bin/env bash
# Builds the Settings pages (settings_pages/) on a test PC and installs them
# there, without a GitHub build. The PC compiles them in a Fedora container,
# so nothing is added to the PC itself but the finished pages.
#
#   tools/push-pages-to-pc.sh user@pc
#
# The first run downloads the compiler (a few minutes); later runs take
# seconds. Like tools/push-to-pc.sh, the result lasts until the PC restarts.
# The PC needs podman, which NozaOS has.

set -euo pipefail

pc="${1:-${NOZAOS_PC:-}}"
if [[ -z "${pc}" || "${pc}" == -* ]]; then
    sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
fi

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "== Copying the source to ${pc}"
ssh "${pc}" 'rm -rf .cache/nozaos-pages/src && mkdir -p .cache/nozaos-pages'
scp -q -r "${here}/settings_pages" "${pc}:.cache/nozaos-pages/src"

echo "== Building on the PC"
ssh "${pc}" 'bash -s' << 'REMOTE'
set -euo pipefail
cd ~/.cache/nozaos-pages
if ! podman image exists nozaos-pages-builder; then
    echo "Getting the compiler; this takes a few minutes the first time."
    release="$(. /etc/os-release && echo "${VERSION_ID}")"
    podman build --quiet --tag nozaos-pages-builder --file - . << CONTAINERFILE
FROM registry.fedoraproject.org/fedora:${release}
RUN dnf install -y --setopt=install_weak_deps=False cmake gcc-c++ ninja-build extra-cmake-modules kf6-kcmutils-devel kf6-kcoreaddons-devel qt6-qtdeclarative-devel && dnf clean all
CONTAINERFILE
fi
rm -rf out && mkdir out
podman run --rm --volume "${PWD}/src":/src:ro,Z --volume "${PWD}/out":/out:Z nozaos-pages-builder bash -c '
    set -e
    cmake -S /src -B /tmp/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF > /tmp/cmake.log 2>&1 || { tail -30 /tmp/cmake.log; exit 1; }
    cmake --build /tmp/build | grep -E "rror|arning|Linking" || true
    DESTDIR=/out cmake --install /tmp/build > /dev/null'
REMOTE

echo "== Installing (asks for the PC's password if it needs one)"
ssh -t "${pc}" 'set -e
    findmnt --noheadings --output FSTYPE --target /usr | grep -qx overlay || sudo bootc usr-overlay
    sudo cp -r .cache/nozaos-pages/out/usr/. /usr/
    sudo restorecon -R /usr/lib64/qt6/plugins/plasma/kcms /usr/share/applications'

echo "== Done. Close Settings on the PC and open it again."
