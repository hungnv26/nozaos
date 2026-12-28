# NozaOS is built twice from this file. The standard image starts from
# kinoite-main; the one for PCs with an Nvidia graphics card starts from
# kinoite-nvidia, the same system with Nvidia's driver built in (a system
# whose files are a read-only image cannot have a driver added afterwards).
# The build workflow passes the second one in; see .github/workflows/build.yml.
ARG BASE_IMAGE=ghcr.io/ublue-os/kinoite-main

# Allow build scripts to be referenced without being copied into the final image
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files
COPY translations /translations

# What NozaOS compiles itself: the pages it adds to the Settings app
# (settings_pages/) and the program that shows a web site as an app
# (webapp/). They are compiled here, in a copy of the base image so that they
# match its libraries. Only the built files, under /pages, reach the image;
# the compiler does not. Keep the tag the same as the base image's below.
FROM ghcr.io/ublue-os/kinoite-main:45 AS pages
COPY settings_pages /src
COPY webapp /src-webapp
COPY settings_app /src-settings
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=tmpfs,dst=/tmp \
    dnf5 install -y --setopt=install_weak_deps=False \
        cmake gcc-c++ ninja-build extra-cmake-modules \
        kf6-kcmutils-devel kf6-kcoreaddons-devel qt6-qtdeclarative-devel \
        qt6-qtwebengine-devel kf6-ki18n-devel libpsl-devel \
        kf6-kdbusaddons-devel kf6-kwindowsystem-devel kf6-kconfig-devel qt6-qtbase-devel && \
    cmake -S /src -B /tmp/build -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF && \
    cmake --build /tmp/build && \
    DESTDIR=/pages cmake --install /tmp/build && \
    cmake -S /src-webapp -B /tmp/build-webapp -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF && \
    cmake --build /tmp/build-webapp && \
    DESTDIR=/pages cmake --install /tmp/build-webapp && \
    cmake -S /src-settings -B /tmp/build-settings -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF && \
    cmake --build /tmp/build-settings && \
    DESTDIR=/pages cmake --install /tmp/build-settings

# The style apps are drawn in with the NozaOS Minimal look: KDE's own, with
# square corners (app_style/build.sh). In a stage of its own, so that it is made
# at the same time as the pages, and again only when it changed.
FROM ghcr.io/ublue-os/kinoite-main:45 AS style
COPY app_style /src
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=tmpfs,dst=/tmp \
    /src/build.sh /style

# The program that runs an AI model on the PC itself, for "This PC" in
# Settings > AI (change plan 8i). Fedora has Ollama 0.24, and the model that
# does the assistant's work best needs 0.30 or newer, so it is the makers' own
# release, taken by its checksum. The parts for one maker's cards only (2.5 GB)
# are left out: what is left (100 MB) uses Nvidia's and AMD's cards alike, and
# was measured to be as fast. To move to another version, change both lines and
# run the assistant's exam again (docs/assistant-eval.md).
FROM ghcr.io/ublue-os/kinoite-main:45 AS ollama
ARG OLLAMA_VERSION=0.40.26
ARG OLLAMA_SHA256=af4d3fd9162092b20626fcf1c28903d45fffe4b32a58a10343121467122a802d
COPY build_files/get-ollama.sh /get-ollama.sh
RUN --mount=type=tmpfs,dst=/tmp \
    /get-ollama.sh "${OLLAMA_VERSION}" "${OLLAMA_SHA256}" /ollama

# Talking to the assistant (change plan 8g): the program that turns speech into
# words and the one that reads answers aloud, from their makers' releases, by
# checksum. Only in the version for Nvidia cards: in the other one this stage
# leaves an empty folder.
FROM ghcr.io/ublue-os/kinoite-main:45 AS speech
ARG BASE_IMAGE
ARG WHISPER_VERSION=1.9.6
ARG WHISPER_SHA256=7ab15dc88022d2425ad94dcffd8abbf1b6d7018089b4e48d6b40780738e0b445
ARG PIPER_WHEEL=https://files.pythonhosted.org/packages/3d/45/fc821cfc3d380a754f7056aebbaf89d3b836130466842d29870e347c8dd3/piper_tts-1.9.2-cp39-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.manylinux_2_28_x86_64.whl
ARG PIPER_SHA256=d6a62533362dc536efba5a71723a53c12676466904bea0ffe0d9e731b2e212a5
COPY build_files/build-speech.sh /build-speech.sh
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=tmpfs,dst=/tmp \
    /build-speech.sh "${BASE_IMAGE}" /speech \
        "${WHISPER_VERSION}" "${WHISPER_SHA256}" "${PIPER_WHEEL}" "${PIPER_SHA256}"

# Base image: Universal Blue Kinoite (Fedora Atomic with KDE Plasma).
# The tag is the Fedora release. Move to the next release on purpose, after
# testing, by changing the number here and in the four stages above.
FROM ${BASE_IMAGE}:45
# Repeated so that build.sh can read it: it is how the script knows which of
# the two versions it is building.
ARG BASE_IMAGE

### MODIFICATIONS
## All changes to the image happen in build_files/build.sh.

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=bind,from=pages,source=/pages,target=/pages \
    --mount=type=bind,from=style,source=/style,target=/style \
    --mount=type=bind,from=ollama,source=/ollama,target=/ollama \
    --mount=type=bind,from=speech,source=/speech,target=/speech \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build.sh

### LINTING
## Verify final image and contents are correct.
RUN bootc container lint
