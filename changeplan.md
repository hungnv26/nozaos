# Change plan

Started 2026-12-23. This file lists everything on the NozaOS plan that is **not done yet**.
What is already built is described in `README.md`. Each item has an id (for example `1a`)
so it can be asked for by name.

Rules that apply to every item:

- **Legal line:** imitate the layout and behaviour of Windows only. Never ship Microsoft
  names, logos, wallpapers, icons or Segoe fonts.
- **Done means seen working:** a change counts as done when a check on a booted image
  shows it working, not when the config file is in place.
- **The signing key** (`cosign.key`) is never committed.

| # | Area | Where it stands |
| --- | --- | --- |
| 1 | Installer | Fedora's logo and wording still show. Seen on a real PC on 2026-12-23 |
| 2 | Real PCs | Started 2026-12-23: the USB stick boots a Lenovo X280 and reaches the installer. Nothing else checked yet |
| 3 | Look | Wallpaper is a placeholder; some KDE names still show; one colour decision open |
| 4 | Files and Task Manager | Only two defaults are set. The layouts in the mockups are not built |
| 5 | Settings | Groups are renamed and reordered. Four groups are missing and the app is still KDE's |
| 6 | Keyboard shortcuts | Only Ctrl+Shift+Esc is set by NozaOS and tested |
| 7 | Windows apps and ecosystem | Wine and Bottles are in. Office, games, mail, Microsoft 365 and an app test list are not |
| 8 | Built-in AI | Not started. The first decisions are open |
| 9 | Release | No lasting download, no version numbers, one update channel |
| 10 | Housekeeping | Key backup, one open pull request, small clean-ups |

Suggested order: 1 and 2 first, because a real PC is on the desk now; then 3, 4 and 6
(small, visible); then 7 and 9; then the two large ones, 5d and 8.

## 1. Installer

The installer is Fedora's (Anaconda). The ISO builder makes it from Fedora's own packages,
not from the NozaOS image, so nothing under `system_files/` reaches it. That is why the
installed system says NozaOS and the installer still says Fedora.

| Id | What | Notes |
| --- | --- | --- |
| 1a | Replace the Fedora logo and blue side panel with the NozaOS logo and colours | **Asked for by the user on 2026-12-23. Not started; waiting for a go-ahead.** Steps are below the table |
| 1b | Heading reads "NOZAOS 45 INSTALLATION" | 45 is Fedora's number. Drop it or show a NozaOS version (see 9b) |
| 1c | Tidy the summary screen | Time zone defaults to New York; "Kickstart insufficient" is shown where it only means "no disk chosen yet". Set better defaults in `disk_config/iso.toml`. Needs a decision on default time zone and language |
| 1d | Check the stick's boot menu and volume name | The volume is named `Container-Installer-x86_64`. Rename to NozaOS and check what the boot menu says |
| 1e | Check the progress and finish screens for Fedora wording | Not looked at yet |
| 1f | Test the ordinary install path in CI | Today's install test answers the questions itself in text mode. Add a run that drives the graphical installer and saves screenshots |

### 1a in steps

Seen on the X280: the Fedora logo at the top of a blue side panel on the installer's
summary screen.

1. **Find where the artwork comes from.** Look inside the built ISO for the installer's
   logo and side-panel images and for the file that names the product.
2. **Draw the replacements.** The NozaOS logo for the side panel, and the panel
   background in NozaOS colours, generated from the existing logo files in
   `system_files/usr/share/nozaos/logos/` so that they stay in step with the rest.
3. **Get them into the ISO.** Likely route: a `product.img` added to the ISO in
   `installer-iso.yml`; Anaconda lays such a file over itself when it starts. Not
   confirmed: the first trial build shows whether this ISO builder allows it. If not,
   the fallback is to unpack the installer's own image, swap the files and repack it.
4. **Check it.** A screenshot of the graphical installer in the install test (this needs
   part of 1f), then the same on the X280 from a rewritten USB stick.

Cost per try: about 32 minutes for the ISO workflow, plus about 20 minutes to rewrite
the stick for the check on the real PC. Items 1b, 1d and 1e touch the same files and are
cheapest done in the same pass.

## 2. Real PCs

Until 2026-12-23 everything was tested in virtual machines, which have no real graphics,
Wi-Fi, sound or sleep.

| Id | What | Notes |
| --- | --- | --- |
| 2a | Finish the first install on the X280 and write down what happens | In progress |
| 2b | Hardware checklist on that PC | Graphics and the see-through taskbar with real blur (never seen yet), Wi-Fi, Bluetooth, sound, microphone, camera, touchpad gestures, brightness and volume keys, sleep and wake, battery, external monitor, scaling, USB drives, a printer |
| 2c | Run the boot-test checks on the real PC | `.github/scripts/vm-checks.sh` needs a small change to run outside the test VM |
| 2d | Updates on a real install | Receive a signed update, restart into it, then roll back to the previous version at boot |
| 2e | Secure Boot switched on | Untested |
| 2f | A second PC with an Nvidia card | Nvidia is where most driver problems show up |
| 2g | Windows apps on real hardware | Speed, sound and one game |

## 3. Look

| Id | What | Notes |
| --- | --- | --- |
| 3a | Final wallpapers, light and dark, 4K | Needs the user's artwork. It must not follow the Windows 11 "Bloom" shape. Goes in `usr/share/wallpapers/NozaOS/`; also used on the login and lock screens |
| 3b | Window titles and About boxes still say "Dolphin", "System Settings" and "System Monitor" | Menu names are already Files, Settings and Task Manager. The method for titles is still to be found; it may need patched packages |
| 3c | First-boot wizard says "Welcome to Plasma Desktop" | Reword to NozaOS |
| 3d | Start button colour | **Decision open:** it uses brighter blues than the logo's navy so that it reads on a dark taskbar. Keep, or match the logo |
| 3e | More icons | 96 are drawn; every other icon is KDE's Breeze. Add the ones that stand out in real use |

## 4. Files and Task Manager

| Id | What | Notes |
| --- | --- | --- |
| 4a | Files sidebar | Home, Desktop, Documents, Downloads, Pictures, then a "This PC" group listing drives with a bar for used space |
| 4b | "This PC" desktop icon | It opens the root folder `/` today. It should open the list of drives |
| 4c | Files toolbar | Back, forward, an address bar and search, as in the mockup |
| 4d | Drive names | Plain names ("System disk", "Data"), no drive letters |
| 4e | Task Manager front page | CPU, Memory and Disk cards with small graphs above the list of apps. Today it only opens on KDE's Applications page |

## 5. Settings

| Id | What | Notes |
| --- | --- | --- |
| 5a | Missing groups | The mockup's sidebar also has Accounts, Gaming, Windows apps and Update. None is shipped as a NozaOS group yet |
| 5b | Update page | A plain page: what version is installed, check for updates, restart to finish, go back to the previous version |
| 5c | Windows apps page | Where Wine and Bottles settings are reached from Settings |
| 5d | A Settings app of NozaOS's own | **Large.** A new program that shows KDE's settings pages inside the mockup's layout (sidebar plus cards). It is compiled code, so the build needs a compile step it does not have today |

## 6. Keyboard shortcuts

Only Ctrl+Shift+Esc is set by NozaOS and checked in the boot test. The Windows key opens
the start menu.

| Id | What | Notes |
| --- | --- | --- |
| 6a | Check the shortcuts Plasma is believed to provide already | Win+E files, Win+D desktop, Win+L lock, Win+V clipboard, Win+Shift+S screenshot, Win+arrows snap, Alt+Tab |
| 6b | Check, and set where missing | Win+I Settings, Win+R Run, Win+Tab task view, Win+X, Win+. emoji, PrtSc, Ctrl+Alt+Del |
| 6c | A boot-test check for each shortcut | Press the keys in the VM and confirm that the right thing opens |

## 7. Windows apps and ecosystem

| Id | What | Notes |
| --- | --- | --- |
| 7a | Office suite | LibreOffice is in the Store but not preinstalled. Preinstalling adds a large download on first start. Also check that Office files open with it and that fonts matching Microsoft's sizes are present |
| 7b | Games | Steam with Proton is not preinstalled. Decide how to ship it and add a Games entry to the start menu |
| 7c | Mail | The mockup pins a Mail app; none is chosen yet |
| 7d | Microsoft 365 and OneDrive | Web apps installed as desktop apps, a OneDrive entry in Files, Edge offered in the Store |
| 7e | Windows app test list | 20 to 30 popular apps and games checked on every release. Today's test runs one Windows command only |
| 7f | A real installer end to end | Double-click a real `setup.exe`, install, find the app in the start menu, see it in Task Manager |
| 7g | Windows drives | NTFS read and write, and unlocking a BitLocker drive, are untested |
| 7h | Review the SELinux rule added for Wine | `usr/share/nozaos/selinux/nozaos-wine.cil` is broader than ideal. Narrow it, or drop it once Fedora's policy handles this case |
| 7i | Tips page on what will not run | Check that Tips says plainly that some apps and anti-cheat games do not work |
| 7j | Desktop Office and Adobe through a hidden Windows VM (WinApps) | Later and optional. The user needs their own Windows licence |

## 8. Built-in AI

Nothing is built. The README and the website present it as planned.

| Id | What | Notes |
| --- | --- | --- |
| 8a | **Decisions first** | Which program runs the models, which models, the least hardware supported, and whether models ship in the image or download on first use (they are several GB each) |
| 8b | Where the assistant lives | A taskbar button, the start menu's search box, or both |
| 8c | Actions | Open apps, change settings, find files. Decide which actions ask for a yes first |
| 8d | Voice | Speech to text for commands; spoken replies |
| 8e | Privacy default | Requests stay on the PC unless the user turns on an online service |
| 8f | Tests | Checks that run without a graphics card in CI, plus a list to run on real PCs |

## 9. Release

| Id | What | Notes |
| --- | --- | --- |
| 9a | A lasting ISO download | The ISO built on 2026-12-22 leaves GitHub after 14 days (about 2027-01-05). GitHub Releases take at most 2 GB a file and the ISO is 5.9 GB, so it needs storage of its own, with the link and checksum on nozaos.com |
| 9b | Version numbers and release notes | Images carry dates only |
| 9c | `stable` and `testing` channels | One `latest` channel today. A change should sit in `testing` for a while before reaching everyone |
| 9d | Build the ISO with each release | Started by hand today |
| 9e | User guide | Writing the USB stick from Windows, installing, first steps, common questions. Keep the website's status in step |
| 9f | Trademark search for the name and logo | Recommended before more is invested in them |
| 9g | Changes to defaults for existing accounts | A new taskbar layout reaches only new accounts today |
| 9h | Move to each new Fedora release | The base is pinned to Fedora 45; about every six months |

## 10. Housekeeping

| Id | What | Notes |
| --- | --- | --- |
| 10a | Back up `cosign.key` | **For the user.** Without it, no update can be signed in a way installed systems accept |
| 10b | Open pull request [hungnv26/nozaos#1](https://github.com/hungnv26/nozaos/pull/1) | Dependabot's update to the ISO builder action, open since 2026-12-22. Run the Installer ISO workflow on it before merging |
| 10c | Keep the USB writing script | The one used on 2026-12-23 is in the ignored `output/` folder and names one stick. A general version belongs in `tools/` |

## Not planned

- **"NozaOS | Settings" title bars** as drawn in the mockups: apps get a normal title bar with icon and name.
- **Drive letters** (`C:`, `D:`): Linux has none.
- **Games with kernel-level anti-cheat:** they cannot run.

## Log

- **2026-12-23:** file created. The installer ISO was written to a USB stick and checked
  against the ISO. First boot on a real PC (Lenovo X280) reached the installer, which
  showed Fedora's logo (item 1a).
- **2026-12-23:** NozaOS installed on the X280. `tools/push-to-pc.sh` written and run
  against it: files copied and the desktop restarted. The user asked for the installer's
  Fedora logo to be replaced (1a); planned, not started.
