# Allow build scripts to be referenced without being copied into the final image
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files

# Base image: Universal Blue Kinoite (Fedora Atomic with KDE Plasma).
# The tag is the Fedora release. Move to the next release on purpose, after
# testing, by changing the number here.
FROM ghcr.io/ublue-os/kinoite-main:45

### MODIFICATIONS
## All changes to the image happen in build_files/build.sh.

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build.sh

### LINTING
## Verify final image and contents are correct.
RUN bootc container lint
