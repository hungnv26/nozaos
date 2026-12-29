<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="website/site/img/logo-dark.svg">
    <img src="website/site/img/logo.svg" alt="NozaOS" width="260">
  </picture>
</p>

# NozaOS

**The AI-native Linux for people coming from Windows or a Mac.**

[nozaos.com](https://nozaos.com/en/) · [Download the ISO](https://nozaos.com/en/#try) · [User guide](docs/user-guide.md) · [Hướng dẫn tiếng Việt](docs/user-guide.vi.md) · [Change plan](changeplan.md)

![The NozaOS desktop in the Standard look: the start menu open above a centred taskbar with the Ask NozaOS box](website/site/img/w3-std-start-1100.webp)

NozaOS is a desktop Linux distribution with an AI assistant designed into the system. You tell the assistant what you want, and it sorts a folder, writes a document, installs an app or finds out why the PC is slow. How much it may do without asking is the owner's choice. The desktop comes in two looks, so that people coming from Windows or from a Mac find things where they expect them, and Windows programs run through a compatibility layer.

It is an image-based system built on [Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/) (KDE Plasma) through [Universal Blue](https://universal-blue.org/). The whole OS is defined in this repo, built and tested by GitHub Actions, and delivered as a signed container image that installed PCs update from.

## A short tour

Every picture and clip here was taken on a real PC that runs NozaOS: a Lenovo X280 laptop and a desktop PC with an Nvidia RTX 5060 Ti. The site, [nozaos.com](https://nozaos.com/en/), has more of them.

### Say it once, and the assistant does the whole job

![Screen recording: the assistant is asked to sort the Downloads folder by type, and moves 15 files into five folders](docs/media/assistant-sorts-downloads.gif)

At the level called Full control, one sentence is enough: "Sort my Downloads folder into folders by type." The assistant looks at the files, makes the folders and moves every file, and its answer lists the steps it took. In this clip the typing and some of the waiting are sped up.

![Screen recording: the assistant writes a packing list as a Word file and opens it in LibreOffice Writer](docs/media/assistant-writes-document.gif)

"Write a packing list for a 3 day trip to Da Lat as a Word file in Documents and open it." The same clips in full quality: [sort a folder](https://nozaos.com/video/full-control2-files-en.mp4), [write a document](https://nozaos.com/video/full-control-document-en.mp4), [install an app](https://nozaos.com/video/full-control2-app-en.mp4).

### On an Nvidia card, the model runs on the PC and you can talk to it

![Screen recording: with Win+H held, a question is spoken, the assistant answers, and a second spoken sentence switches the desktop to light mode](docs/media/assistant-talking-nvidia.gif)

New in the Nvidia version. In Settings > AI, **This PC** downloads a model (Qwen3.5 9B, 6.6 GB) that runs on the graphics card through Ollama. After that the assistant needs no online service and no key, and what is asked stays on the PC. On the same PC a person can hold **Win+H**, say what they want in English or Vietnamese and let go. Speech is turned into words on the PC by whisper.cpp, and no recording is kept. **Not what I said** under a spoken sentence brings the words back, and puts back what they changed where that can be done.

The clip is not sped up: each answer came within four seconds of letting go of the key. It has no sound; the label at the bottom left marks when the key is held. The sentences were read by a computer voice and played to the PC. Both features have been seen on one PC so far. [The clip in full quality](https://nozaos.com/video/nv-talk-en.mp4).

<img src="website/site/img/nv-this-pc-en.webp" alt="Settings > AI with This PC chosen: the model is on the PC, and the Privacy line says that what you ask stays on this PC" width="760">

### The owner decides how far it goes

![Settings > AI: four levels, from Ask every time to Full control](website/site/img/w3-std-ai-levels.webp)

There are four levels, from **Ask every time** to **Full control**. A new PC starts at **Balanced**, which makes small changes such as the theme and asks before anything bigger. Going up to the two highest levels asks for the owner's password. At every level the assistant's actions are logged, a changed setting can be undone, and a file it deletes the proper way goes to the Recycle Bin. Even at Full control the system keeps it from wiping a disk, from changing which updates the PC trusts and from opening the PC's password store.

### Two looks: Standard and Minimal

| Standard, for people coming from Windows | Minimal, for people coming from a Mac |
| --- | --- |
| ![Standard look, dark: a taskbar at the bottom and round corners](website/site/img/w3-std-desktop-dark-1100.webp) | ![Minimal look, light: a bar at the top, a dock at the bottom and square corners](website/site/img/w3-min-files-1100.webp) |

Standard has a taskbar, a start menu and round corners. Minimal has a slim bar at the top with the open app's menus, a dock, square corners and four accent colours. Both come in light and dark, both run the same programs, and one page in Settings switches between them in a few seconds.

### In Vietnamese too

![The start menu in Vietnamese](website/site/img/w3-std-start-vi-1100.webp)

The desktop, NozaOS's own apps and the assistant are translated into Vietnamese, with Telex typing set up. The assistant answers in the language it is asked in.

## What has been built

For developers who want to know what is in the repo. Each line names where the work lives.

| Part | What it is | Where |
| --- | --- | --- |
| The image | Fedora Kinoite 45 with NozaOS's files, packages and identity laid over it. Two versions are built: one for most PCs, one with Nvidia's driver | `Containerfile`, `build_files/`, `system_files/` |
| The assistant's core | A per-user service in plain Python that every screen talks to over D-Bus, and the `nozaos-ai` command. It holds the conversation, the actions and their four levels, the undo list, the activity log, five PC check-ups that need no model, the guides the model reads and the notes it keeps about the PC | `system_files/usr/lib/nozaos-ai/`, [docs/ai-interface.md](docs/ai-interface.md) |
| Where answers come from | An online service the owner chooses (with their own key), another computer on the network, or a model on the PC's own graphics card through Ollama | `provider.py`, `local.py` in the core |
| Talking | Push-to-talk with Win+H, speech to words with whisper.cpp on the PC, answers read aloud with Piper. In the Nvidia version only | `speech.py`, `talk_key.py`, `build_files/build-speech.sh` |
| The desktop | Seven Plasma widgets written in QML: the start menu, All apps, the assistant's panel, the search, the logo's menu, This PC and the Recycle Bin. Two looks with their themes, icons, window frames and wallpapers, most of them drawn by scripts | `system_files/usr/share/plasma/`, `tools/make-*.py`, `app_style/` |
| Settings pages | Nine pages of NozaOS's own in C++ and QML: AI, Look, Language, Taskbar, Security, Update, Windows apps, Accounts and Gaming. A Settings app of its own is built and not switched on yet | `settings_pages/`, `settings_app/` |
| Windows apps | Wine in the image, Bottles from the Store, and the SELinux rules they need | `build_files/build.sh`, `system_files/usr/share/nozaos/selinux/` |
| Vietnamese | NozaOS's own text, the parts of KDE's programs that KDE has not translated, and a word list | `translations/` |
| The installer | Fedora's installer with NozaOS's look, built into an ISO on demand | `disk_config/`, `installer/` |
| Tests | More than 1,300 unit tests. An exam that puts fixed questions to a real model and scores what the assistant did. Close to 200 checks run inside a virtual machine that starts every published image, and again on a system installed from the ISO, also beside a stand-in for Windows | `tests/`, `tools/assistant-eval.py`, [docs/assistant-eval.md](docs/assistant-eval.md), `.github/scripts/vm-checks.sh` |
| The site | nozaos.com in English and Vietnamese, as plain HTML | `website/` |

## Status

Early, but installable: version 0.1 is in progress, and there is one update channel. What exists has been seen working on two real PCs, a Lenovo X280 laptop and a desktop PC with an Nvidia RTX 5060 Ti that runs NozaOS beside Windows with Secure Boot on. Still to come: final wallpapers, a stable channel, the Settings app of NozaOS's own, and testing on more PCs and with more people. The model on the PC and talking are new and have been tried on one PC.

[changeplan.md](changeplan.md) lists what is not done yet, with a dated log of what was tried and what was found. [CHANGELOG.md](CHANGELOG.md) says what each version holds.

## How it is built

| Path | Purpose |
|---|---|
| `Containerfile` | Picks the base image (`kinoite-main`, pinned to a Fedora release), compiles the Settings pages and runs the build script |
| `settings_pages/` | The pages NozaOS adds to the Settings app: **NozaOS Update** (version in use, check for updates, restart to finish, go back to the previous version), **Windows apps** (whether Wine and Bottles are in place, run an installer, default apps), **Accounts** (who is signed in, with the way to KDE's pages for users, the sign-in screen and locking) and **Gaming** (Steam, controllers). Each page is a QML file plus a few lines of C++ that register it; the only compiled code in the repo |
| `build_files/build.sh` | Every change made to the base image: files, identity, packages |
| `build_files/branding.sh` | Rewrites `os-release` so that the system presents itself as NozaOS |
| `build_files/version` | The NozaOS version people see ("NozaOS 0.1"). Raised by hand; `CHANGELOG.md` says what each version holds |
| `system_files/` | Files copied to `/` in the image as is (for example `system_files/etc/...`) |
| `disk_config/iso.toml` | Installer ISO settings |
| `disk_config/iso-test.toml` | The same, plus the installer's answers, for the ISO that CI installs by itself in a virtual machine. Never boot that ISO on a real computer: it erases the first disk |
| `disk_config/boot-test.toml` | Disk settings for the boot test, including its throwaway test account |
| `image-template.env` | Image name and metadata read by the `Justfile` |
| `.github/workflows/build.yml` | Builds and publishes the image on every push to `main` and once a day, in two versions: `latest` for most PCs and `nvidia` with Nvidia's driver |
| `.github/workflows/installer-iso.yml` | Builds the installer ISO on demand, and installs a copy of it in a virtual machine to prove that installing works |
| `.github/workflows/installer-walkthrough.yml` | Starts an ISO that an earlier Installer ISO run built and saves screenshots of the installer's screens, in a few minutes and without building anything |
| `.github/workflows/boot-test.yml` | Boots the published image in a virtual machine after each pushed build, runs checks inside it and saves screenshots of the boot splash, login screen and desktop |
| `.github/workflows/lint.yml`, `tools/lint.sh` | Static checks on every push: scripts, config files, QML and the generated artwork |

A push to `main` builds the image and publishes it to `ghcr.io/hungnv26/nozaos` (tags `latest` and `nvidia`). The daily build picks up Fedora's security updates without any change here.

## Branding files

The logo lives in `system_files/usr/share/nozaos/logos/` as SVG: the mark alone, the stacked logo and the horizontal logo, each with a `-dark` version for dark backgrounds. Other places point at these files:

- `usr/share/pixmaps/nozaos-logo.svg` and the `nozaos-logo-icon` icon are links to the mark.
- The `nozaos-start-here` icon is the start button. It is a link to `nozaos-start.svg`, the mark in blues that stand out on both a light and a dark taskbar.
- `usr/share/plymouth/themes/spinner/watermark.png` is the horizontal dark logo rendered at 64 px high, shown at the bottom of the boot splash.
- `usr/share/wallpapers/NozaOS/` is an interim wallpaper built from the mark, with a light version (`contents/images/`) and a dark one (`contents/images_dark/`). It is used on the desktop, the login screen and the lock screen.

## Theme files

All paths are under `system_files/`.

| Path | What it is |
| --- | --- |
| `usr/share/color-schemes/NozaOSLight.colors`, `NozaOSDark.colors` | The colours of windows, buttons, selections and title bars |
| `usr/share/plasma/look-and-feel/org.nozaos.light.desktop/`, `org.nozaos.dark.desktop/` | The two global themes, listed in System Settings as NozaOS Light and NozaOS Dark. Each names its colours, icons, wallpaper and window style in `contents/defaults`. The light one also holds the screen shown while the session starts (`contents/splash/`) `contents/previews/` holds the pictures shown in the theme chooser: screenshots from a boot test |
| `usr/share/plasma/desktoptheme/NozaOS/` | The shape of the taskbar and its popups: rounder corners than Plasma's default. Generated by `tools/make-plasma-style.py`; change a radius there and run it again |
| `usr/share/plasma/layout-templates/org.nozaos.desktop.taskbar/` | The taskbar a new user gets: which widgets, in which order, and the pinned apps |
| `usr/share/icons/NozaOS/`, `NozaOS-dark/` | Icon themes: the NozaOS icons for folders, devices, common apps and file types, and the logo for the About page. Generated by `tools/make-icons.py`, which says at its top how to add one. Every other icon comes from Breeze |
| `etc/xdg/kdeglobals` | System-wide defaults: the default theme and the font. The build appends the light colours to it |
| `usr/share/aurorae/themes/NozaOS/`, `NozaOS-dark/` | Window frames: the title bar, its buttons and the window shadow, one set per theme. Generated by `tools/make-window-decoration.py`; sizes and colours are at the top of that script |
| `etc/xdg/kwinrc` | Which window frame is the default, the order of the title bar buttons, and the Alt+Tab switcher |

A user who picks other settings in System Settings overrides all of these for their own account. The taskbar layout applies when an account is first set up; later changes to it do not reach existing accounts.

### A second look: Minimal

In the image and the ISOs since 27 December 2026, and seen working on two PCs in English and Vietnamese; what was seen and what was not is in section 21 of `changeplan.md`.

Today's look, called Standard, stays the default: a taskbar at the bottom with the start menu, and round corners. Minimal is a choice a person makes for their own account:

- a slim bar at the top with the logo's menu (About this PC, Settings, Store, Task Manager, sleep, restart, shut down, lock, sign out), the open app's menus, the system tray, search and the clock;
- a dock at the bottom with All apps, the Ask NozaOS box, pinned and open apps and the Recycle Bin;
- a search in the middle of the screen, opened with the Windows key, in place of the start menu;
- square corners, window buttons as three small squares on the left, fine-line icons and a wallpaper of misty hills;
- light and dark, and four accent colours: blue, graphite, pine and copper.

The switch is the Look page in Settings > Personalization, or `nozaos-look set minimal dark` (`nozaos-look get` prints what is set). A switch takes a few seconds and open windows stay open. Each look keeps its own bars and pinned apps, a wallpaper the person chose is never replaced, and the keyboard shortcuts are the same in both. The menus, the search and the assistant are the same programs in both looks.

What does not change: apps from other makers keep their own icons; Settings, Firefox and LibreOffice keep their menus in their own window; the login screen is the same in both looks. The assistant changes light and dark inside the look a person has and can open the Look page; at Full control it can switch the look itself too. Not tried yet: signing out and in, and after an update.

The layout may resemble other desktops with a top bar and a dock; no other maker's name, logo, icons, wallpapers or fonts are used. The font is Inter.

The files: two more global themes (`org.nozaos.minimal.light.desktop`, `org.nozaos.minimal.dark.desktop`), the colour schemes `NozaOSMinimal*.colors`, the icon themes `NozaOS-minimal` and `NozaOS-minimal-dark`, window frames of the same names, the wallpaper `NozaOS-minimal`, the bars' template `org.nozaos.desktop.minimal`, the command `usr/bin/nozaos-look`, and `app_style/`, a widget style that makes buttons and fields inside apps square.

## Desktop files

All paths are under `system_files/`.

| Path | What it is |
| --- | --- |
| `usr/share/plasma/plasmoids/org.nozaos.startmenu/` | The start menu: pinned apps, recent files, all apps, search and power. The default pinned apps are in `contents/config/main.xml` |
| `usr/share/systemsettings/categories/` | The groups of the Settings app, renamed and reordered (System, Bluetooth & devices, Network & internet, Personalization and so on). The pages themselves are KDE's |
| `etc/skel/Desktop/` | The icons on a new user's desktop: This PC, Home, Recycle Bin and NozaOS Tips |
| `etc/xdg/dolphinrc`, `etc/xdg/systemmonitorrc` | Defaults for Files and Task Manager |
| `usr/share/plasma-systemmonitor/nozaos-apps.page` | Task Manager's first page: CPU, Memory and Disk cards with live graphs above the list of running apps |
| `usr/share/locale/en@nozaos/`, `etc/xdg/plasma-localerc` | The NozaOS names inside KDE's own windows: "Files" and "Task Manager" in title bars, "This PC" and "Recycle Bin" in the Files sidebar, "Welcome to NozaOS" in the first-boot wizard. Generated by `tools/make-app-names.py`, which explains how it works. Someone who picks another language in Settings gets KDE's names in that language |
| `etc/locale.conf` | The system language (US English) when the installer has not set one |
| `etc/skel/.config/kglobalshortcutsrc` | Win+Tab shows all open windows, for new accounts |
| `usr/libexec/nozaos-user-updates`, `etc/xdg/autostart/nozaos-user-updates.desktop` | Gives existing accounts the defaults NozaOS changed after they were made (files under `etc/skel` only reach new accounts). Runs at login; each step runs once per account and leaves alone what the user has changed. The script says how to add a step |
| `etc/skel/.local/share/user-places.xbel` | Hides one misleading entry in the Files sidebar, for new accounts; the file says which |
| `usr/share/plasma/plasmoids/org.nozaos.thispc/`, `usr/bin/nozaos-this-pc` | This PC: a window with the user's folders and the drives, each drive with a bar for used space. Opened by the desktop icon and from the start menu |
| `usr/libexec/nozaos-drive-name`, `nozaos-drive-name.service` | Names the system disk "NozaOS" at start-up when it has no name |
| `usr/share/plasma/plasma-welcome/` | NozaOS text and a "Where things are" page for the Tips app (KDE's Welcome Center) |

`build_files/tweaks.sh`, which the build runs, gives KDE's apps plain names in the menu (Files, Settings, Store, Task Manager, Terminal) and sets the shortcuts that open an app: Ctrl+Shift+Esc for Task Manager, Win+R and Win+S for the run and search box. Win+E, Win+I, Win+D, Win+L, Win+V, Win+arrows and Alt+Tab are Plasma's own and work unchanged.

## Windows apps and the Store

| Path | What it is |
| --- | --- |
| `PACKAGES` in `build_files/build.sh` | Wine is part of the image, so `.exe` and `.msi` files open without any setup |
| `etc/xdg/mimeapps.list` | Makes Wine the default for Windows programs and installers |
| `usr/share/nozaos/selinux/nozaos-wine.cil` | SELinux rules without which Wine cannot start 32-bit Windows programs on this kind of system. The file explains why; the build loads it |
| `usr/share/flatpak/preinstall.d/nozaos.preinstall` | Apps installed from Flathub in the background on a new system. Today that is Bottles, which manages Windows apps |
| `usr/lib/systemd/system/nozaos-flatpak-preinstall.*`, `usr/libexec/nozaos-flatpak-preinstall` | The timer and script that do that installing |
| `usr/bin/nozaos-windows-apps`, `usr/share/applications/nozaos-windows-apps.desktop` | "Windows apps" in the start menu: opens Bottles, or offers to install it |
| `usr/bin/nozaos-games`, `usr/share/applications/nozaos-games.desktop` | "Games" in the start menu: opens Steam, or offers to get it from the Store. Steam is not preinstalled |

The Store (KDE Discover) installs apps from Flathub, which the build adds as a system-wide source.

## Channels

`ghcr.io/hungnv26/nozaos:latest` is the testing channel: every push to `main` and every daily build lands there. The **Promote to stable** workflow, started by hand, gives the newest build the tag `stable` too, after checking its signature, and starts an ISO build for it. Until the first promotion there is no `stable` tag and installed systems follow `latest`.

## Signed updates

Every published image is signed with cosign. The image carries the public key (`etc/pki/containers/nozaos.pub`, a copy of `cosign.pub`) and a policy that accepts a NozaOS image only with a valid signature; the build script writes that policy. A system installed from the ISO checks it on every update.

## Checks

- **Unit tests:** `tests/` holds more than 1,300 tests of the assistant's core, the looks, the menus, the translations and the installer's settings. The Lint workflow runs them on every push; they need no desktop.
- **The assistant's exam:** `tools/assistant-eval.py` puts a fixed set of questions to a real model and scores what the assistant then did, at each level of control and in both languages. A change to the assistant's rules must not lower the score; [docs/assistant-eval.md](docs/assistant-eval.md) has the method and the scores.
- **Lint:** `tools/lint.sh` runs shellcheck, yamllint, qmllint and desktop-file-validate, parses every JSON, TOML, XML and SVG file, and confirms that the generated artwork matches its generators. It needs a Fedora system or container with those tools; the Lint workflow runs it on every push.
- **Boot test:** after each pushed build, the image is booted in a virtual machine and `.github/scripts/vm-checks.sh` runs inside it: theme, start menu, apps, Wine, the Store's app source and the signature policy. The run fails if a check fails. Its screenshots and logs are in the run's `boot-screenshots` artifact.
- **Install test:** the Installer ISO workflow installs from an ISO onto an empty virtual disk, boots the result and runs the same checks there. It also starts the ISO that people download and saves screenshots of the installer's first screen (the `installer-screens` artifact).
- **On a real PC:** `bash .github/scripts/vm-checks.sh installed pc`, run in a terminal on the PC's desktop, runs the same checks there.

## Making changes

- **Add a package:** add its name to `PACKAGES` in `build_files/build.sh`.
- **Ship a config file:** put it under `system_files/` at the path it should have on the system.
- **Move to a new Fedora release:** change the tag on the `FROM` line in `Containerfile`.

Open a pull request to have the change built without publishing it.

### Trying a change on a test PC without a build

`tools/push-to-pc.sh user@pc` copies everything under `system_files/` onto an installed NozaOS PC over SSH and restarts its desktop. It is for looking at a theme, icon, start menu or config change in seconds; the change still has to be committed and built to reach anyone else.

- **Once, on the PC:** `sudo systemctl enable --now sshd`. Run the script in a terminal, because the PC asks for its account password.
- **Files under `/usr`** last until the PC restarts; a restart brings back the installed image.
- **Files under `/etc`** stay, and the PC then keeps its own copy of them through later updates. `tools/push-to-pc.sh --reset user@pc` puts the image's copies back.
- **Settings pages:** `tools/push-pages-to-pc.sh user@pc` compiles `settings_pages/` on the PC, in a container, and installs the result. The first run takes a few minutes, later ones seconds.
- **Also run on the PC:** `build_files/tweaks.sh` (app names and shortcuts). Changed shortcuts work after logging out and in again.
- **Not covered:** the rest of `build_files/build.sh` (packages, SELinux rules, the boot splash), and the installer. Files under `etc/skel` and the taskbar layout only reach accounts created afterwards.

## The installer

The installer on the ISO is Fedora's (Anaconda). The ISO builder makes it from Fedora's packages, not from the NozaOS image, so it is set up separately:

- `disk_config/iso.toml` holds what the installer asks and what it does after copying the files: it points the new system at the signed image for updates, switches time sync on and has the PC's clock read as UTC.
- `tools/write-usb.sh` writes the ISO to a USB stick from a Mac and checks the copy.
- `translations/` holds the interface in other languages (Vietnamese so far): NozaOS's own text, the parts of KDE's programs that KDE has not translated, and the NozaOS names. `build_files/translations.py` builds them into the image; `tools/translations.py` checks them and keeps them in step with the programs. `translations/vi/WORDS.md` is the word list.
- `installer/product/` is the installer's NozaOS look. `.github/scripts/add-installer-branding.sh` packs it and the logo into `images/product.img` on the ISO, which the installer lays over itself when it starts.

## Trying it

People who only want to install NozaOS should read [docs/user-guide.md](docs/user-guide.md). The same guide in Vietnamese: [docs/user-guide.vi.md](docs/user-guide.vi.md).

The ISOs that were last tested are on [nozaos.com](https://nozaos.com/en/#try), one for most PCs and one with Nvidia's driver, each with its checksum.

To build an installer ISO yourself, run the **Installer ISO** workflow from the Actions tab. The ISO and its checksum are attached to the finished run as the `nozaos-installer-iso` artifact. Write the ISO to a USB stick of 16 GB or more, with [Fedora Media Writer](https://fedoraproject.org/workstation/download) or balenaEtcher, and boot a 64-bit Intel or AMD PC from it. Installing erases the disk you choose.

A machine that already runs a Fedora Atomic or Universal Blue system can switch to NozaOS without reinstalling:

```bash
sudo bootc switch ghcr.io/hungnv26/nozaos:latest
```

Use the tag `nvidia` in place of `latest` on a PC with an Nvidia graphics card.

## Credits and licence

The build setup comes from Universal Blue's [image-template](https://github.com/ublue-os/image-template), licensed under Apache-2.0 (see `LICENSE`). The model on the PC runs through [Ollama](https://ollama.com/), and speech uses [whisper.cpp](https://github.com/ggml-org/whisper.cpp) and [Piper](https://github.com/OHF-Voice/piper1-gpl).

NozaOS is not affiliated with Microsoft, Apple, Nvidia, the Fedora Project or Universal Blue. Windows is a trademark of Microsoft, and Mac is a trademark of Apple.
