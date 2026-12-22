# NozaOS

NozaOS is a desktop Linux distribution that aims to feel familiar to people coming from Windows: the same kind of taskbar, start menu, settings layout and keyboard shortcuts, with a compatibility layer for Windows apps and games.

It is an image-based system built on [Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/) (KDE Plasma) through [Universal Blue](https://universal-blue.org/). The whole OS is defined in this repo, built by GitHub Actions, and delivered as a container image that installed machines update from.

## Status

Early. The image is Kinoite with NozaOS branding and the first version of the NozaOS theme: light and dark colours, a centred floating taskbar, the Inter font and a matching wallpaper. The start menu, icons, settings layout and app compatibility layer are not built yet.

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
- The `nozaos-start-here` icon is the start button. It falls back to the dark version of the mark; the NozaOS icon themes (below) pick the version that suits the theme.
- `usr/share/plymouth/themes/spinner/watermark.png` is the horizontal dark logo rendered at 64 px high, shown at the bottom of the boot splash.
- `usr/share/wallpapers/NozaOS/` is an interim wallpaper built from the mark, with a light version (`contents/images/`) and a dark one (`contents/images_dark/`). It is used on the desktop, the login screen and the lock screen.

## Theme files

All paths are under `system_files/`.

| Path | What it is |
| --- | --- |
| `usr/share/color-schemes/NozaOSLight.colors`, `NozaOSDark.colors` | The colours of windows, buttons, selections and title bars |
| `usr/share/plasma/look-and-feel/org.nozaos.light.desktop/`, `org.nozaos.dark.desktop/` | The two global themes, listed in System Settings as NozaOS Light and NozaOS Dark. Each names its colours, icons, wallpaper and window style in `contents/defaults`. The light one also holds the screen shown while the session starts (`contents/splash/`) |
| `usr/share/plasma/layout-templates/org.nozaos.desktop.taskbar/` | The taskbar a new user gets: which widgets, in which order, and the pinned apps |
| `usr/share/icons/NozaOS/`, `NozaOS-dark/` | Icon themes. They hold the NozaOS logo icons and take every other icon from Breeze. Redrawn icons will go here |
| `etc/xdg/kdeglobals` | System-wide defaults: the default theme and the font. The build appends the light colours to it |
| `etc/xdg/breezerc`, `etc/xdg/kwinrc` | Title bar layout and the Alt+Tab switcher |

A user who picks other settings in System Settings overrides all of these for their own account. The taskbar layout applies when an account is first set up; later changes to it do not reach existing accounts.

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
