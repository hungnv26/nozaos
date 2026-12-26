#!/usr/bin/bash
# Makes "NozaOSSquare", the style apps are drawn in with the NozaOS Minimal
# look: KDE's own style (Breeze) with square buttons, fields and lists. KDE has
# no setting for the corners, so this takes Fedora's source of the very version
# the image has, changes the two numbers and the name, and compiles it.
#
#   build.sh FOLDER     puts the finished file into FOLDER/usr/lib64/...
#
# Run by the Containerfile's "style" stage, in a copy of the base image.
# Everything it installs stays behind there.
#
# When it cannot be made (KDE changed that part, the source is not to be had),
# it says so and ends well all the same: apps then have round corners in the
# Minimal look, and that must not keep an update with security fixes from
# people. The check on the booted image finds the style missing.

set -euo pipefail

target="$1"
work="$(mktemp -d)"
cd "${work}"
mkdir -p "${target}"

given_up() {
    echo "WARNING: the square app style was not made: $*"
    exit 0
}

version="$(rpm -q --qf '%{VERSION}-%{RELEASE}' plasma-breeze)" || given_up "plasma-breeze is not in the image"
dnf5 install -y -q --setopt=install_weak_deps=False \
    cmake gcc-c++ ninja-build extra-cmake-modules gettext cpio xz \
    'cmake(KDecoration3)' 'cmake(KF6ColorScheme)' 'cmake(KF6Config)' 'cmake(KF6CoreAddons)' \
    'cmake(KF6FrameworkIntegration)' 'cmake(KF6GuiAddons)' 'cmake(KF6I18n)' 'cmake(KF6KCMUtils)' \
    'cmake(KF6KirigamiPlatform)' 'cmake(KF6WindowSystem)' 'cmake(Qt6Quick)' 'cmake(Qt6Svg)' ||
    given_up "what is needed to compile it could not be installed"
dnf5 download --source --enable-repo='*-source' "plasma-breeze-${version}" ||
    given_up "Fedora has no source of plasma-breeze ${version}"
rpm2cpio plasma-breeze-*.src.rpm | cpio -id --quiet
tar -xf breeze-*.tar.xz
cd breeze-*/
for patch in ../*.patch; do
    [[ -e "${patch}" ]] || continue
    patch -p1 < "${patch}" || given_up "Fedora's ${patch##*/} does not fit"
done

# change FILE OLD NEW: exactly one place must hold the old text.
change() {
    [[ "$(grep -cF -- "$2" "$1")" == 1 ]] || given_up "KDE changed $1, \"$2\" is not there once"
    python3 -c 'import sys; f, a, b = sys.argv[1:]; s = open(f).read(); open(f, "w").write(s.replace(a, b))' "$1" "$2" "$3"
}
change kstyle/breezemetrics.h 'Frame_FrameRadius = 5;' 'Frame_FrameRadius = 0;'
change kstyle/breezemetrics.h 'CheckBox_Radius = Frame_FrameRadius - 1;' 'CheckBox_Radius = 0;'
change kstyle/breeze.json '"Breeze"' '"NozaOSSquare"'
change kstyle/breezestyleplugin.cpp 'QLatin1String("breeze"), Qt' 'QLatin1String("nozaossquare"), Qt'

cmake -S . -B "${work}/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr \
    -DBUILD_QT6=ON -DBUILD_QT5=OFF -DBUILD_TESTING=OFF || given_up "it could not be set up"
ninja -C "${work}/build" breeze6 || given_up "it did not compile"
install -Dm755 "${work}/build/bin/breeze6.so" "${target}/usr/lib64/qt6/plugins/styles/nozaos-square6.so"
# The source is KDE's; its licence asks for the text to come along.
install -d "${target}/usr/share/licenses/nozaos-square-style"
cp LICENSES/*.txt "${target}/usr/share/licenses/nozaos-square-style/"
echo "The square app style is made from plasma-breeze ${version}"
