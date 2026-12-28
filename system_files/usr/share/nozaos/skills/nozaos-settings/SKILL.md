---
name: nozaos-settings
description: Where each setting is in the Settings app, the page ids that open a page directly, and commands that read or change common per-user settings; read before telling someone where a setting is or changing one.
---
# Settings in NozaOS

Settings opens with Win+I, from the start menu, or from the All apps button on the taskbar. For an everyday user, give the path (Settings > group > page). The commands further down are for an agent that can run them, or for someone at ease in Terminal.

The groups are named and ordered by NozaOS. The pages inside them are KDE's and keep KDE's names, written here as the screen shows them in English. In another language the names are in that language.

## Opening a page directly

- `systemsettings PAGE_ID` opens Settings at that page, for example `systemsettings kcm_nozaos_update`.
- `kcmshell6 PAGE_ID` opens the page alone in a window of its own.
- `kcmshell6 --list` prints every page id on the PC.

## Groups and their pages

In the order of the sidebar. A name followed by a colon is a sub-group.

| Group | Pages (page id) |
| --- | --- |
| System | About this System (`kcm_about-distro`). Display: Display Configuration (`kcm_kscreen`; resolution, scale, several screens), Night Light (`kcm_nightlight`), Screen Edges (`kcm_kwinscreenedges`). Power Management (`kcm_powerdevilprofilesconfig`; when the screen turns off and the PC sleeps). Software Update (`kcm_updates`; KDE's page, not NozaOS Update). Users (`kcm_users`). Autostart (`kcm_autostart`; apps that start at sign-in). Session: Desktop Session (`kcm_smserver`), Locations (`kcm_desktoppaths`) |
| Bluetooth & devices | Mouse & touchpad: Mouse (`kcm_mouse`), Touchpad (`kcm_touchpad`). Bluetooth (`kcm_bluetooth`). Keyboard: Keyboard (`kcm_keyboard`; layouts), Shortcuts (`kcm_keys`). Touchscreen (`kcm_touchscreen`). Disks & Cameras: Device Auto-Mount (`kcm_device_automounter`), Device Actions (`kcm_solid_actions`). Thunderbolt (`kcm_bolt`). Printers (`kcm_printer_manager`). Color Management (`kcm_colord`) |
| Sound & input | Sound (`kcm_pulseaudio`; speakers, microphone, volume). Game Controller (`kcm_gamecontroller`). Accessibility (`kcm_access`). Drawing Tablet (`kcm_tablet`) |
| Network & internet | Wi-Fi & Internet: Wi-Fi & Networking (`kcm_networkmanagement`; saved networks and their passwords), Proxy (`kcm_proxy`). Online Accounts (`kcm_kaccounts`) |
| Personalization | Wallpaper (`kcm_wallpaper`). Look (`kcm_nozaos_look`): Standard (a taskbar, as on Windows) or Minimal (a bar at the top, a dock below, square corners); light or dark; the accent colour of Minimal; see-through bars. Taskbar (`kcm_nozaos_taskbar`): when the taskbar (in Minimal, the dock) hides: never, when a window needs the room, or always until the mouse is at the bottom edge; show or hide the search button, hidden to begin with. Colors & Themes: Colors (`kcm_colors`), Application Style (`kcm_style`), Desktop Style (`kcm_desktoptheme`), Window Decorations (`kcm_kwindecoration`), Icons (`kcm_icons`), Pointers (`kcm_cursortheme`), System Sounds (`kcm_soundtheme`), Splash Screen (`kcm_splashscreen`). Text & Fonts: Fonts (`kcm_fonts`), Font Management (`kcm_fontinst`). Animations (`kcm_animations`) |
| Desktop & windows | General Behavior (`kcm_workspace`). Search: File Search (`kcm_baloofile`), Search (`kcm_plasmasearch`). Window management: Window Behavior (`kcm_kwinoptions`), Task Switcher (`kcm_kwintabbox`; Alt+Tab), Desktop Effects (`kcm_kwin_effects`), Window Rules (`kcm_kwinrules`), Virtual Desktops (`kcm_kwin_virtualdesktops`) |
| Apps | Default Applications: Default Applications (`kcm_componentchooser`; browser, mail and so on), File Associations (`kcm_filetypes`; which app opens which kind of file). Notifications (`kcm_notifications`). Activities (`kcm_activities`) |
| Windows apps | Windows apps (`kcm_nozaos_windowsapps`): says whether Wine and Bottles are in place, opens Bottles, runs a chosen `.exe` or `.msi`, leads to Default Applications |
| AI | AI (`kcm_nozaos_ai`): where the assistant's answers come from (off, an online service, or another computer on the network), the key, the Test button, the two privacy switches, the list of what the assistant did, and "Undo last change" |
| Accounts | Accounts (`kcm_nozaos_accounts`): who is signed in, with buttons to Users, Login Screen, Screen Locking and Online Accounts |
| Gaming | Gaming (`kcm_nozaos_gaming`): Steam (open it, or get it from the Store), Game Controller, and the way to Windows apps |
| Time & language | Language (`kcm_nozaos_language`): English or Vietnamese, whether dates and numbers follow the language, and the login screen's language. Region & Language (`kcm_regionandlang`): each format by itself. Spell Check (`kcm_spellchecking`). Date & Time (`kcm_clock`). Day-Night Cycle (`kcm_nighttime`) |
| Privacy & security | Login Screen (`kcm_plasmalogin`). Screen Locking (`kcm_screenlocker`). Application Permissions (`kcm_app-permissions`). Saved Passwords (`kcm_kwallet`; where saved passwords and keys are kept). Remote Desktop (`kcm_krdpserver`). Recent Files (`kcm_recentFiles`). User Feedback (`kcm_feedback`) |
| Update | NozaOS Update (`kcm_nozaos_update`): the version in use, Check for updates, Restart now, Go back. See the nozaos-update guide |

Users, Login Screen, Screen Locking and Online Accounts are listed in their own groups (System, Privacy & security, Network & internet) and are also reached from Accounts.

## Common questions

| The user wants to | Path |
| --- | --- |
| Switch between light and dark, or between the Standard and the Minimal look | Settings > Personalization > Look. The assistant can do it directly (see the commands below) |
| Change the wallpaper | Settings > Personalization > Wallpaper |
| Change resolution or the size of text and icons (scale) | Settings > System > Display > Display Configuration |
| Warmer screen colours in the evening | Settings > System > Display > Night Light |
| Change when the PC sleeps or the screen turns off | Settings > System > Power Management |
| Join a Wi-Fi network | The network icon at the right end of the taskbar. Saved networks: Settings > Network & internet > Wi-Fi & Internet |
| Pair a Bluetooth device | Settings > Bluetooth & devices > Bluetooth |
| Add a printer | Settings > Bluetooth & devices > Printers |
| Choose speakers or microphone | Settings > Sound & input > Sound |
| Change a keyboard shortcut | Settings > Bluetooth & devices > Keyboard > Shortcuts |
| Add a keyboard layout or language | Settings > Bluetooth & devices > Keyboard > Keyboard |
| Change the language or date format | Settings > Time & language > Language. The assistant can do it directly with `set_setting`. It shows after signing out and in again |
| Fix a wrong clock | Settings > Time & language > Date & Time, and switch on setting the date and time automatically |
| Choose the default browser or mail app | Settings > Apps > Default Applications |
| Stop an app starting at sign-in | Settings > System > Autostart |
| Change password or picture, add a person | Settings > Accounts, then "Your info and other people" |
| Change when the screen locks | Settings > Privacy & security > Screen Locking |
| Update NozaOS or go back a version | Settings > NozaOS Update |
| Set up the assistant | Settings > AI |

## What NozaOS sets to begin with

- Look: NozaOS Light. NozaOS Dark is the other choice.
- Font: Inter, 10 points. The taskbar clock uses Inter at 8 points.
- Files and folders open with a double-click.
- Window buttons are on the right: minimize, maximize, close.
- Alt+Tab shows a grid of window pictures.

The defaults are in `/etc/xdg` (`kdeglobals`, `kwinrc`, `dolphinrc`, `systemmonitorrc`). What a person changes in Settings is saved in their own `~/.config` and wins over the defaults, for their account only.

## Commands for per-user settings

Run them as the signed-in user, inside the desktop session, without `sudo`. They act on that user's account only.

| Setting | Read | Change |
| --- | --- | --- |
| Look, light or dark, accent colour | `nozaos-look get` prints all three, such as `nozaos light blue` | `nozaos-look set WORDS`, with any of: `nozaos` (the Standard look, with a taskbar) or `minimal`; `light` or `dark`; and for Minimal an accent: `blue`, `graphite`, `pine` (green), `copper`. Example: `nozaos-look set minimal light pine`. The bars are away for a few seconds |
| Colours only | `plasma-apply-colorscheme --list-schemes` (marks the one in use) | `plasma-apply-colorscheme NozaOSDark` or `NozaOSLight` |
| Wallpaper | | `plasma-apply-wallpaperimage /path/to/picture.jpg` |
| Night Light | `kreadconfig6 --file kwinrc --group NightColor --key Active` (`true` is on; `false` or nothing is off) | `kwriteconfig6 --file kwinrc --group NightColor --key Active true` (or `false`), then `busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure` |
| Volume | `wpctl get-volume @DEFAULT_AUDIO_SINK@` (`Volume: 0.40` is 40%; `[MUTED]` is added when muted) | `wpctl set-volume @DEFAULT_AUDIO_SINK@ 50%` |
| Mute | as volume | `wpctl set-mute @DEFAULT_AUDIO_SINK@ 1`, `0` or `toggle` |
| Microphone | `wpctl get-volume @DEFAULT_AUDIO_SOURCE@` | the same commands with `@DEFAULT_AUDIO_SOURCE@` |
| Sound devices | `wpctl status` | `wpctl set-default ID` |
| Screens | `kscreen-doctor -o` (name, resolution, scale and brightness of each screen) | `kscreen-doctor output.NAME.scale.1.25`, `output.NAME.mode.1920x1080@60`, `output.NAME.brightness.60` (0 to 100) |
| Wi-Fi | `nmcli radio wifi`, `nmcli device wifi list --rescan no`, `nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device` | `nmcli radio wifi on` or `off` |
| Bluetooth | `bluetoothctl show` (the line `Powered:`) | `bluetoothctl power on` or `off` |
| Date, time, time zone | `timedatectl` | In Settings |
| Language | `localectl status` | `set_setting`, not a command |
| Default browser | `xdg-settings get default-web-browser` | In Settings |
| Screen locks by itself | `kreadconfig6 --file kscreenlockerrc --group Daemon --key Autolock` | In Settings |

Any other setting of the desktop is a key in a file in `~/.config`:

- Read: `kreadconfig6 --file FILE --group GROUP --key KEY`. The answer is the user's value, or else the default from `/etc/xdg`. It is empty when neither sets the key.
- Write: `kwriteconfig6 --file FILE --group GROUP --key KEY VALUE`.
- Back to the default: `kwriteconfig6 --file FILE --group GROUP --key KEY --delete` removes the user's value.
- Keyboard shortcuts are in `~/.config/kglobalshortcutsrc`.

`busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure` makes the window manager read its settings again while it keeps running. Do not restart the desktop or the window manager to apply a setting.

## The built-in assistant

NozaOS Assistant cannot run commands. It has these tools:

- `get_setting` reads `theme`, `night_light`, `volume`, `mute` and `language`.
- `set_setting` changes them: `theme` (light, dark), `night_light` (on, off), `volume` (0 to 100), `mute` (on, off), `language` (en, vi: the desktop and its apps) and `formats` (en, vi: dates, times and numbers). The last two show after signing out and in again. NozaOS asks the user first, and the change can be undone from Settings > AI.
- `open_settings_page` opens one of: about, accounts, ai, bluetooth, colors, date_and_time, default_apps, display, fonts, gaming, keyboard, language_and_region, mouse, network, night_light, notifications, power, printers, screen_lock, shortcuts, sound, startup_apps, themes (the Look page), touchpad, update, users, wallpaper, wifi, windows_apps.

For every other setting, tell the user the path and open the nearest page.
