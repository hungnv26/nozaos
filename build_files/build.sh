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
    # Fonts with the same letter widths as Calibri and Cambria, the defaults in
    # Office files, so that such files keep their layout. (Arial, Times New
    # Roman and Courier New are covered by Liberation, which the base has.)
    google-carlito-fonts
    google-crosextra-caladea-fonts
    hunspell-vi        # Vietnamese spelling, for when the desktop is in Vietnamese
    # Vietnamese typing (Telex, VNI): the Fcitx 5 typing framework, Unikey for
    # it, and its page in Settings. Not running until an account's desktop is
    # in Vietnamese (see /usr/libexec/nozaos-user-updates).
    fcitx5
    fcitx5-unikey
    kcm-fcitx5
    # What someone coming from Windows looks for on the first day and did not
    # find (change plan 13a). Their menu names are set in tweaks.sh.
    vlc                # plays video and music files
    kolourpaint        # Paint
    skanpage           # scans documents
    krdc               # connects to another PC's desktop, a Windows PC included
    plasma-camera      # the webcam
    # Copies the person's own files to another drive on a schedule (13b). It
    # adds a Backups page to Settings and an icon in the taskbar's corner.
    kup-backup
    # Cloud drives in Files (change plan 13j): OneDrive and Dropbox as
    # folders. fuse3 brings fusermount3, which rclone needs to show a drive
    # as a folder and which its package does not ask for.
    rclone
    fuse3
)

# Before any package work: note what the base image's makers changed in
# packaged files, so that it can be put back after the upgrade below.
/ctx/keep-base-changes.sh record /tmp/base-changes

dnf5 install -y "${PACKAGES[@]}"

# One level for everything but the kernel and the Nvidia driver.
#
# The base image is a few days behind Fedora's updates, the Nvidia one more
# so. Installing a package then pulls in the newest version of some of the
# libraries it needs and leaves their neighbours as they were. On
# 2026-12-23 that gave the Nvidia version KDE's file library at 6.33 beside
# its core library at 6.31: the login screen's program could not load, and
# the installed system showed a black screen with a mouse pointer. The
# kernel and the boot loader stay as the base has them: the Nvidia driver
# in the base is built for exactly that kernel, and the driver's own parts
# stay with it.
dnf5 upgrade -y --exclude='kernel*' --exclude='*nvidia*' --exclude='akmod*' --exclude='kmod-*' \
    --exclude='grub2*' --exclude='shim*'

# The security policy's package is one of those upgraded, and it needs a
# hand. This kind of system builds its policy from the modules under
# /etc/selinux/targeted/active (store-root in /etc/selinux/semanage.conf),
# while the package unpacks its modules under /var/lib/selinux, where nothing
# reads them. On 2026-12-23 the Nvidia version therefore ran the upgraded
# systemd and login screen on the policy of the older base: on a system
# installed from its ISO the first sign-in could not set the wallet up.
# Put the package's modules where the policy is built from and build it.
policy_unpacked=/var/lib/selinux/targeted/active/modules/100
policy_store=/etc/selinux/targeted/active
if [[ -d "${policy_unpacked}" ]]; then
    if [[ ! -d "${policy_store}/modules/100" ]] || ! grep -q '^store-root *= */etc/selinux' /etc/selinux/semanage.conf; then
        echo "The security policy is not kept where this script expects it:" >&2
        ls -d /etc/selinux/targeted/active /var/lib/selinux/targeted/active >&2 || true
        exit 1
    fi
    rm -rf "${policy_store}/modules/100"
    mv "${policy_unpacked}" "${policy_store}/modules/100"
    rm -rf /var/lib/selinux/targeted
    semodule -s targeted -n -B
    echo "Security policy rebuilt from selinux-policy-targeted $(rpm -q --qf '%{VERSION}' selinux-policy-targeted)."
fi

# An upgraded package brings its own copy of every file back, also of those
# the base image's makers had changed or removed. Put those back as they
# were (see keep-base-changes.sh for what went wrong without this).
/ctx/keep-base-changes.sh restore /tmp/base-changes
# The one that matters most: without the rule that /home is /var/home, the
# home folders of an installed system get a label that no rule knows.
if ! grep -q -E '^/home +/var/home$' /etc/selinux/targeted/contexts/files/file_contexts.subs_dist; then
    echo "The security policy has lost the rule that /home is /var/home:" >&2
    grep -n home /etc/selinux/targeted/contexts/files/file_contexts.subs_dist >&2 || true
    exit 1
fi

# And the build stops if KDE's libraries are still at more than one version.
kde_versions="$(rpm -q --qf '%{VERSION}\n' kf6-kcoreaddons kf6-kconfig kf6-ki18n kf6-kio-core kf6-kio-widgets-libs \
    kf6-kwidgetsaddons kf6-kxmlgui kf6-kirigami kf6-kcmutils | sort -u)"
if [[ "$(wc -l <<< "${kde_versions}")" -ne 1 ]]; then
    echo "KDE's libraries are at more than one version:" >&2
    rpm -qa 'kf6-*' | sort >&2
    exit 1
fi

### System files
# Everything under system_files/ in the git repo is copied to / as is.
cp -avf "/ctx/system_files"/. /
# The Settings pages and the web app program, compiled in the
# Containerfile's "pages" stage.
cp -avf /pages/. /
# The square app style of the Minimal look, from the "style" stage.
cp -avf /style/. /
# Ollama, which runs an AI model on the PC itself (the "ollama" stage). It
# holds no model, and nothing starts it until the person has chosen "This PC"
# in Settings > AI (nozaos-local-ai.service, in the person's own account).
cp -avf /ollama/. /
/usr/bin/ollama --version

# NozaOS's own programs are Python (the AI core, the file import, the
# problem report, ...), one folder each. /usr cannot be written on an
# installed system, so Python could never keep the compiled form of these
# files: compile them now.
for folder in /usr/lib/nozaos-*/; do
    python3 -m compileall -q "${folder}"
done

### Identity
# Rename the system in os-release. ID and ID_LIKE are left as the base image
# sets them ("fedora-remix" and "fedora") so that tools which pick their
# behaviour from them (the ISO builder, package tooling) keep working.
/ctx/branding.sh "$(realpath /usr/lib/os-release)" "${REPO_URL}" "$(cat /ctx/version)"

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

### App names and shortcuts
# Edits to files that come from packages. They are in a script of their own
# so that tools/push-to-pc.sh can run the same steps on a test PC.
/ctx/tweaks.sh

### Translations
# NozaOS in other languages (translations/ in the repo): its own programs,
# the NozaOS names of KDE's things, and the text KDE has not translated yet.
python3 /ctx/translations.py install /ctx/translations /usr/share/locale
# The names of KDE's Settings pages, which are inside the pages' programs. A
# page that cannot be named keeps its English name; that must not stop an
# update, and the check on the booted image names it.
python3 /ctx/pages.py install /ctx/translations /usr/lib64/qt6/plugins/plasma/kcms /usr/share ||
    echo "WARNING: some Settings pages keep their old names, see above"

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

### Drive name
# Names the system disk "NozaOS" at start-up if it has no name; see
# /usr/libexec/nozaos-drive-name.
systemctl enable nozaos-drive-name.service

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

### Nvidia graphics cards
# Only in the version built on kinoite-nvidia, which has Nvidia's driver (the
# Containerfile says which base image this build started from).
# /usr/share/nozaos/variant says which version an installed system is.
mkdir -p /usr/share/nozaos
if [[ "${BASE_IMAGE:-}" == *nvidia* ]]; then
    echo nvidia > /usr/share/nozaos/variant
    KERNEL_VERSION="$(rpm -q --queryformat='%{VERSION}-%{RELEASE}.%{ARCH}' kernel-core)"
    # Without the driver this version would be the standard one under
    # another name, so stop the build here if it is missing.
    modinfo -k "${KERNEL_VERSION}" nvidia > /dev/null
    # Printed into the build log, for whoever needs to know what the base
    # image brought: the driver, its kernel settings and its signing key.
    rpm -qa > /tmp/packages.txt
    grep -i nvidia /tmp/packages.txt | sort || true
    ls -la /usr/lib/bootc/kargs.d/ /etc/pki/akmods/certs/ 2> /dev/null || true
    cat /usr/lib/bootc/kargs.d/*.toml 2> /dev/null || true
    # Fedora's free driver for Nvidia cards (nouveau) must stay out of the way
    # of Nvidia's own. These kernel settings are applied when NozaOS is
    # installed and on every update. Skipped if the base image has them.
    if ! grep -q -s nouveau /usr/lib/bootc/kargs.d/*.toml; then
        mkdir -p /usr/lib/bootc/kargs.d
        cat > /usr/lib/bootc/kargs.d/10-nozaos-nvidia.toml << 'KARGS'
# Keep the free Nvidia driver (nouveau) from loading, so that Nvidia's own
# driver, which this version of NozaOS has built in, gets the card.
kargs = ["rd.driver.blacklist=nouveau", "modprobe.blacklist=nouveau", "nvidia-drm.modeset=1"]
match-architectures = ["x86_64"]
KARGS
    fi
    # Talking to the assistant (the "speech" stage; change plan 8g). Piper
    # needs onnxruntime for Python.
    dnf5 install -y --setopt=install_weak_deps=False python3-onnxruntime
    cp -avf /speech/. /
    ldd /usr/libexec/nozaos-speech/whisper-server | tee /tmp/speech-parts.txt
    if grep -q 'not found' /tmp/speech-parts.txt; then exit 1; fi
    PYTHONPATH=/usr/lib/nozaos-speech python3 -c 'import piper_tts'
else
    echo standard > /usr/share/nozaos/variant
fi

# Nothing above may have left policy modules where the system does not read
# them (see the upgrade step).
if [[ -d /var/lib/selinux/targeted/active/modules ]]; then
    echo "The security policy's modules were unpacked outside its store again." >&2
    exit 1
fi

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

### Nothing of the build stays behind /home, /root, /mnt, /srv and /opt
# On this kind of system these are links into /var, and a new system makes
# the folders behind them at its first start, with the labels the security
# policy gives them. The upgrade step lets Fedora's `filesystem` package
# make them inside the image instead, and leaves the build's own files in
# root's home. An installed system then starts with those folders: on the
# Nvidia version (2026-12-23) the login screen's helper was refused the new
# account's home folder at the first sign-in. The standard image never
# carried them; neither does this one now.
rm -rf /var/roothome
for folder in /var/home /var/mnt /var/srv /var/opt /var/usrlocal; do
    [[ -d "${folder}" ]] || continue
    find "${folder}" -depth -type d -empty -delete
    if [[ -e "${folder}" ]]; then
        echo "Left under ${folder} by the build, which an installed system would start with:" >&2
        find "${folder}" | head -n 20 >&2
        exit 1
    fi
done

### Every PC makes an ID of its own
# /etc/machine-id tells one PC from another: the name its logs are kept
# under, and what its Wi-Fi address is worked out from. The upgrade step
# brings a new systemd, whose package script writes an ID on the spot, into
# the image. Until 2026-12-29 every PC on one version of NozaOS therefore had
# the same ID, and another one after each update: the test PC came back from
# an update under a new network address and without its earlier logs. An
# empty file is what systemd asks of an image: the PC fills it in at its
# first start and keeps it through updates. (Not a missing file: that would
# start systemd's own first-start questions.)
: > /etc/machine-id
chmod 0444 /etc/machine-id
