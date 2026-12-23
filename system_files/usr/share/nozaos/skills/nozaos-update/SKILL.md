---
name: nozaos-update
description: How NozaOS updates itself and its apps, how to check, install and undo an update, and what to do when an update causes trouble; read before answering any question about updates or versions.
---
# Updates on NozaOS

There are two kinds, and they are separate:

- **System updates** replace NozaOS itself. They are in Settings > NozaOS Update.
- **App updates** are for apps from the Store.

## How a system update works

- NozaOS is one image, published at `ghcr.io/hungnv26/nozaos`. A new one is built whenever NozaOS changes and once a day, which brings in Fedora's security fixes.
- **Signed.** Every image is signed. The PC holds the public key (`/etc/pki/containers/nozaos.pub`), and `/etc/containers/policy.json` accepts a NozaOS image only with a valid signature. `rpm-ostree status` shows the source as `ostree-image-signed:docker://ghcr.io/hungnv26/nozaos:TAG`. An image without a valid signature is refused.
- **Checked daily.** `rpm-ostreed-automatic.timer` looks once a day. A PC that was switched off then catches up after it starts. `/etc/rpm-ostreed.conf` says `AutomaticUpdatePolicy=stage`: the new version is downloaded without asking.
- **Staged.** The new version is put beside the running one. The running system is not touched and work is not interrupted.
- **Starts at the next restart.** Until then the PC keeps running the old version.
- **The old version is kept** as the previous version, so the update can be undone.
- Personal files, settings and installed apps are not in the image. They stay as they are through an update and through going back.

A version is named like `latest.20261222-96dfc66`: channel, build date, build id. Settings shows it as "built 22 December 2026 (96dfc66)". The NozaOS number (such as 0.1) stays the same over many builds; the build date tells them apart.

## Settings > NozaOS Update

Open it with `systemsettings kcm_nozaos_update`. It is the page in the Update group of Settings.

| On the page | What it does |
| --- | --- |
| "In use: NozaOS 0.1, built …" | The version that is running |
| "Ready to start: the version built …" | A version is downloaded and waits for a restart |
| Check for updates | Looks now and downloads what it finds. Ends with "NozaOS is up to date." or "A new version is ready. Restart to start using it." |
| Restart now | Shown when a version waits. Opens the system's restart question |
| Go back | Makes the previous version the one that starts at the next restart. Greyed out while no previous version is kept; one is kept after the first update |

Settings > System also lists a page called Software Update. That is KDE's page and not this one.

## Commands

| Command | What it does |
| --- | --- |
| `rpm-ostree status` | Lists the versions on the PC. `●` marks the one in use. One above it starts at the next restart: a new version, or the previous one after Go back. One below it is the previous version. The first lines say `State: idle` or what it is busy with, and when the daily check last ran |
| `rpm-ostree status --json` | The same for a program to read: each entry of `deployments` has `booted`, `staged` and `version` |
| `rpm-ostree upgrade --check` | Only says whether a newer version exists |
| `rpm-ostree upgrade` | Downloads and stages the newest version now. Prints "No upgrade available." when there is none. This is what Check for updates runs |
| `rpm-ostree rollback` | Makes the previous version the one that starts next. This is what Go back runs |
| `rpm-ostree cancel` | Stops a download that is running |
| `rpm-ostree cleanup -p` | Removes a version that is waiting for a restart |
| `systemctl reboot` | Restarts the PC |
| `journalctl -u rpm-ostreed-automatic.service` | What the daily check did |

Who may run them: `rpm-ostree upgrade` needs no password from a user signed in at the PC. `rollback`, `cancel` and `cleanup` need no password from an administrator account signed in at the PC. `sudo` is not needed.

NozaOS Assistant has one tool here, `install_updates`. After the user's yes it starts `rpm-ostree upgrade` in the background. It cannot restart the PC and cannot go back; for those, send the user to Settings > NozaOS Update.

## Channels

- `latest` is the testing channel. Every build lands there.
- `stable` holds builds that were promoted by hand after their signature was checked.
- Until the first build is promoted there is no `stable`, and installed PCs follow `latest`.

The tag at the end of the source line in `rpm-ostree status` says which one a PC follows.

## App updates

- Apps from the Store are Flatpak apps from Flathub. They update apart from the system.
- `flatpak-system-update.timer` updates them once a day and shortly after start-up. It skips the run on a metered connection.
- By hand: the Store, or `flatpak update` in Terminal. `flatpak history` shows what was installed or updated and when.
- The Store handles apps only. It does not install system updates.
- Firefox, Photos, Document Viewer, Calculator and Wine are part of the system image. They update with the system, not in the Store.
- Going back to the previous system version does not undo app updates.

## When an update causes trouble

1. **Find out which kind.** `rpm-ostree status` shows the build date of the version in use; if the trouble began at the restart into it, it is the system. `flatpak history` shows app updates.
2. **System update: go back.** Settings > NozaOS Update > Go back, then restart. From Terminal: `rpm-ostree rollback`, then `systemctl reboot`. Files and apps stay as they are.
3. **Look at what broke**, so it can be reported: `nozaos-ai checkup updates`, `systemctl --failed`, `journalctl -b -p err`. After a restart, `journalctl -b -1 -p err` reads the errors of the start before.
4. **The update does not download.** Check the network (`nozaos-ai checkup wifi`), then `rpm-ostree status` for its state and `journalctl -u rpm-ostreed -b` for the error. If the error is about the signature, stop: do not work around it, report it.
5. **A waiting update is not wanted yet.** It does nothing until the PC restarts. `rpm-ostree cleanup -p` removes it.
6. **One app broke after its own update.** Going back does not help. See the nozaos-diagnose guide for reading what the app prints.
7. **Report it** at https://github.com/hungnv26/nozaos/issues with the output of `rpm-ostree status`.

## Do not

- Do not point the PC at another image (`rpm-ostree rebase`, `bootc switch`).
- Do not change `/etc/containers/policy.json` or remove the key. They are what stops a forged update.
- Do not try to repair an update by editing files under `/usr`. It is read-only.
