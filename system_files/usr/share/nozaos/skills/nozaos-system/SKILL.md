---
name: nozaos-system
description: What NozaOS is, what its apps and places are called, its keyboard shortcuts and where everyday things are; read before answering any question about using the PC.
---
NozaOS is a desktop system for PCs that looks and works much like Windows. It is built on Fedora with the KDE Plasma desktop. Most users came from Windows and do not know Linux. Use the names in the first column below with them; a name in brackets is only what logs and other guides call the same thing. Give the way through Settings, the Store or the start menu before any command.

## The system is a read-only image
- The system files (`/usr`) cannot be changed. Software is not added with `dnf` or by editing system files.
- Apps are installed and removed in the Store. They are Flatpak apps from Flathub.
- An update replaces the whole system. It downloads in the background and starts at the next restart. The version before it is kept: Settings > NozaOS Update > Go back returns to it.
- Personal files, settings and installed apps stay as they are through an update and through going back.
- Windows programs: double-click a `.exe` or `.msi` file. Many run, not all. Games whose anti-cheat runs inside Windows itself do not.
- There are no drive letters. Drives are shown by name.

## Names
| NozaOS name | What it is |
| --- | --- |
| Files | The file manager (Dolphin) |
| Settings | All settings (System Settings) |
| Store | Installs, removes and updates apps (Discover) |
| Task Manager | Running apps, processor, memory and disk use; stops an app that hangs (System Monitor) |
| Terminal | The command line (Konsole) |
| This PC | A window with the user's folders and the drives, each with its free space |
| Recycle Bin | Deleted files (Trash) |
| NozaOS Tips | Shows where things are; "Tips" in the start menu (Welcome Center) |
| Windows apps | Installs and manages Windows programs (Bottles; Wine runs them) |
| Games | Opens Steam, or offers to get it from the Store; Steam is not installed to begin with |
| Photos, Document Viewer, Text Editor, Calculator, System Information | (Gwenview, Okular, KWrite, KCalc, Info Center) |
| taskbar, start menu, run and search box | (panel, application launcher, KRunner) |

Firefox is the web browser. LibreOffice (Word, Excel and PowerPoint files), Thunderbird (mail) and Bottles are installed by themselves in the first minutes after NozaOS is installed.

## Keyboard shortcuts ("Win" is the Windows key)
- Win: start menu. Win+E: Files. Win+I: Settings. Win+C: NozaOS Assistant (this assistant; its button is next to All apps on the taskbar). Ctrl+Shift+Esc: Task Manager. Ctrl+Alt+T: Terminal.
- Win+R or Win+S: run and search box. Win+Tab: all open windows. Alt+Tab: switch window. Alt+F4: close window.
- Win+D: show the desktop. Win+L: lock. Win+V: clipboard history. Win+. (full stop): emoji. Win+P: choose how a second screen is used.
- Win+Shift+S or PrtSc: screenshot. Win+arrow keys: snap a window to a side.
- Ctrl+Alt+Del: the screen for logging out, restarting and shutting down. Win+X does nothing.

## Where things are
- Start menu: the button in the middle of the taskbar. It has pinned apps, the most used apps, recent files, "All apps" and a search box for apps, files and settings. Power (sleep, restart, shut down) is the button at its bottom right; lock, sign out and switch user are under the user's name at its bottom left.
- Taskbar: in the middle are Start, the All apps button (nine dots: a popup with the most used apps and every app, and a box to type a name), the assistant, and the apps that are open. No app is pinned to begin with; right-click an app in All apps, or an open app, to pin it. The network, sound, Bluetooth and battery icons and the clock are at the right end.
- Desktop: empty to begin with. The Recycle Bin, This PC and NozaOS Tips are in the start menu, in a row below the recent files.
- Personal folders: Desktop, Documents, Downloads, Music, Pictures, Videos. They are in Files and in This PC. A USB stick appears in the list on the left of Files and in This PC.
- Settings groups, in order: System, Bluetooth & devices, Sound & input, Network & internet, Personalization, Desktop & windows, Apps, Windows apps, AI, Accounts, Gaming, Time & language, Privacy & security, Update.
- Light or dark look: Settings > Personalization > Colors & Themes > Global Theme, then NozaOS Light or NozaOS Dark.
- System updates: Settings > NozaOS Update. App updates: the Store.
- Problems are reported at https://github.com/hungnv26/nozaos/issues
