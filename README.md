# NozaOS

NozaOS is a desktop Linux distribution that aims to feel familiar to people coming from Windows: the same kind of taskbar, start menu, settings layout and keyboard shortcuts, with a compatibility layer for Windows apps and games.

It is an image-based system built on [Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/) (KDE Plasma) through [Universal Blue](https://universal-blue.org/). The whole OS is defined in this repo, built by GitHub Actions, and delivered as a container image that installed machines update from.

## Status

Early setup. The image is Kinoite with NozaOS branding: the name, the logo on the boot splash, the About page and the start button, and a NozaOS wallpaper on the login screen. The Windows-style desktop layout, theme, settings, and app compatibility layer are not built yet.

## How it is built

| Path | Purpose |
|---|---|
| `Containerfile` | Picks the base image (`kinoite-main`, pinned to a Fedora release) and runs the build script |
| `build_files/build.sh` | Every change made to the base image: files, identity, packages |
| `build_files/branding.sh` | Rewrites `os-release` so that the system presents itself as NozaOS |
| `system_files/` | Files copied to `/` in the image as is (for example `system_files/etc/...`) |
| `disk_config/iso.toml` | Installer ISO settings |
| `disk_config/boot-test.toml` | Disk settings for the boot screenshots workflow, including its throwaway test account |
| `image-template.env` | Image name and metadata read by the `Justfile` |
| `.github/workflows/build.yml` | Builds and publishes the image on every push to `main` and once a day |
| `.github/workflows/build-disk.yml` | Builds an installer ISO and a VM disk on demand |
| `.github/workflows/boot-test.yml` | Boots the published image in a virtual machine after each pushed build and saves screenshots of the boot splash, login screen and desktop |

A push to `main` builds the image and publishes it to `ghcr.io/hungnv26/nozaos`. The daily build picks up Fedora's security updates without any change here.

## Branding files

The logo lives in `system_files/usr/share/nozaos/logos/` as SVG: the mark alone, the stacked logo and the horizontal logo, each with a `-dark` version for dark backgrounds. Other places point at these files:

- `usr/share/pixmaps/nozaos-logo.svg` and the `nozaos-logo-icon` icon are links to the mark.
- The `nozaos-start-here` icon, used for the start button on the dark panel, is a link to the dark version of the mark.
- `usr/share/plymouth/themes/spinner/watermark.png` is the horizontal dark logo rendered at 64 px high, shown at the bottom of the boot splash.
- `usr/share/wallpapers/NozaOS/` is an interim wallpaper built from the mark, used on the login screen.

## Making changes

- **Add a package:** add its name to `PACKAGES` in `build_files/build.sh`.
- **Ship a config file:** put it under `system_files/` at the path it should have on the system.
- **Move to a new Fedora release:** change the tag on the `FROM` line in `Containerfile`.

Open a pull request to have the change built without publishing it.

## Trying it

Build an installer ISO by running the **Build disk images** workflow from the Actions tab, with platform `amd64`. The ISO is attached to the finished run as an artifact.

A machine that already runs a Fedora Atomic or Universal Blue system can switch to NozaOS without reinstalling:

```bash
sudo bootc switch ghcr.io/hungnv26/nozaos:latest
```

## Credits and licence

The build setup comes from Universal Blue's [image-template](https://github.com/ublue-os/image-template), licensed under Apache-2.0 (see `LICENSE`). NozaOS is not affiliated with Microsoft, the Fedora Project or Universal Blue.
