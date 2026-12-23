---
name: nozaos-diagnose
description: How to find out what is wrong with a NozaOS PC (slow, no network, full disk, crashing app, a program that will not start), which commands read what, and what looks like a fault but is normal; read before diagnosing any problem.
---
# Finding out what is wrong

1. Ask what the user sees and since when. If it began after an update, read the nozaos-update guide.
2. Run the check-up that fits. It gives findings in plain words.
3. Only then read logs.

Every command in this guide only reads. Change nothing as a test without the user's yes.

## Built-in check-ups

`nozaos-ai checkup NAME` runs one and prints each finding as OK, Note or Problem, with advice. `nozaos-ai checkups` lists them. They need no model and no internet service, and they change nothing. NozaOS Assistant runs them with its `run_checkup` tool, which it only has when the user has allowed check-up findings to be sent (Settings > AI).

| Name | What it reads | What it reports |
| --- | --- | --- |
| `slow_pc` | Memory, swap, processor load, the five busiest programs, days since the last restart | Problem: under 10% of memory free. Notes: under 25% free; over half of swap in use; a program at 80% of a processor or more; more work than the processor can do for 15 minutes; more than 14 days without a restart |
| `wifi` | Network adapters, the Wi-Fi switch, the connection, signal strength, whether the router answers, whether names resolve | Problem: no adapter; Wi-Fi switched off; not connected; router does not answer; internet not reachable. Notes: the network wants a sign-in on a web page; signal under 35% |
| `disk` | Free space on the disk that holds the home folder, the largest folders in it, the size of the Recycle Bin | Problem: under 10% free. Notes: under 20% free; Recycle Bin over 1 GB; a folder over 5 GB |
| `crashes` | Programs that crashed in the last 7 days | Problem: the same program 3 times or more. Note: fewer |
| `updates` | The version in use, a version waiting for a restart, whether a previous version is kept, whether automatic updates are on | Notes: an update waits for a restart; automatic updates are off; the status could not be read |

## Commands that read

An administrator account reads the system log without a password.

| Question | Command |
| --- | --- |
| Did a service fail? | `systemctl --failed` and `systemctl --user --failed`. A healthy PC lists 0 units in both |
| Errors since the PC started | `journalctl -b -p err` (system) and `journalctl --user -b -p err` (the user's session). `-b -1` reads the start before this one |
| One service | `systemctl status NAME` and `journalctl -u NAME -b` |
| Hardware and driver messages | `journalctl -k -b`. `dmesg` is refused without administrator rights |
| Crashed programs | `coredumpctl list --since -7d`, then `coredumpctl info PID` for one of them |
| Memory | `free -h`. The column `available` is what apps can still use |
| Busiest programs | `ps -eo pcpu,pmem,comm --sort=-pcpu` lists them busiest first. By memory: `--sort=-pmem` |
| Disk space | `df -h /var/home` is the real free space. `du -xh -d 1 ~` sizes the folders in the home folder. `lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS` lists the drives |
| Network | `nmcli general status` (connectivity `full` is good), `nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device`, `nmcli radio wifi`, `nmcli device wifi list --rescan no`, `ip route show default` (the router's address), `ping -c 3 ADDRESS` |
| System version and updates | `rpm-ostree status` and `cat /etc/os-release` |
| Installed apps | `flatpak list --app`. Running: `flatpak ps`. What was installed or updated and when: `flatpak history`. One app: `flatpak info APP_ID` |
| An app will not start | Start it from Terminal and read what it prints: `flatpak run APP_ID` |
| The apps NozaOS installs by itself | `systemctl status nozaos-flatpak-preinstall.service` and `journalctl -u nozaos-flatpak-preinstall.service` |
| Windows programs | `wine --version`; `flatpak info com.usebottles.bottles`; Settings > Windows apps says whether both are in place |
| Sound | `wpctl status` lists speakers and microphones; `wpctl get-volume @DEFAULT_AUDIO_SINK@` |
| Bluetooth | `bluetoothctl show` |
| Battery | `upower -e` lists the power devices; `upower -i DEVICE` on the one with `BAT` in its name. `capacity` is how much of its original charge the battery still holds |
| Clock | `timedatectl`. Good is `System clock synchronized: yes` and `NTP service: active` |
| Screens | `kscreen-doctor -o` |
| Devices | `lspci` and `lsusb` |

## Program names in logs

Logs and process lists use the programs' own names, not the NozaOS names.

| In the log | NozaOS name |
| --- | --- |
| `dolphin` | Files |
| `systemsettings`, `kcmshell6` | Settings |
| `plasma-discover` | Store |
| `plasma-systemmonitor` | Task Manager |
| `konsole` | Terminal |
| `plasma-welcome` | NozaOS Tips |
| `gwenview`, `okular`, `kwrite`, `kcalc`, `kinfocenter` | Photos, Document Viewer, Text Editor, Calculator, System Information |
| `plasmashell` | The desktop: taskbar, start menu, desktop icons |
| `kwin_wayland` | The window manager |
| `krunner` | The run and search box |
| `wine`, `com.usebottles.bottles` | Windows programs, Windows apps |
| `rpm-ostree`, `rpm-ostreed` | System updates |

Use the NozaOS name when talking to the user.

## Normal on NozaOS, not a fault

- **`/` is 100% full.** `df` shows `/` as `composefs`, a few tens of megabytes, 100% used. That is the read-only system image; it is always full. The free space of the PC is what `df -h /var/home` shows.
- **`/usr` cannot be written.** It is the image. An error about a read-only file system there is by design.
- **`dnf` does not add software.** Apps come from the Store.
- **Folders are links.** `/home` is `/var/home`; `/mnt`, `/opt`, `/root` and `/srv` are in `/var`; `/media` is `/run/media`.
- **`rpm-ostree status` lists two or three versions.** The one marked `●` is in use. One above it waits for a restart. One below it is the previous version, kept for going back.
- **An update waiting for a restart.** It starts when the user next restarts. Nothing is wrong.
- **Swap is `zram0`.** It is compressed memory, not a part of the disk. Some swap in use is normal.
- **LibreOffice, Thunderbird and Bottles are missing right after installing.** NozaOS installs them in the background, starting 3 minutes after start-up and trying again every 6 hours. It needs the internet and downloads about 1.7 GB.
- **Steam is not installed.** Games in the start menu offers to get it from the Store.
- **Some Windows programs do not run.** Games whose anti-cheat runs inside Windows itself, and some recent versions of large office and design suites.
- **There are no drive letters.**
- **`getenforce` says `Enforcing`.** SELinux is on. Do not switch it off.
- **The desktop runs on Wayland.**
- **KDE's names show in another language.** Files, Task Manager and the other NozaOS names are set for English. With another language chosen in Settings, the apps' windows show KDE's names in that language.

## Known answers

| What the user sees | What to do |
| --- | --- |
| The clock is hours out | Settings > Time & language > Date & Time, switch on setting the date and time automatically |
| A Windows program does not start on a double-click | Open it from Windows apps in the start menu instead, which can give each program its own settings. Some programs do not run at all |
| An app hangs | Task Manager (Ctrl+Shift+Esc) can stop it |
| The PC is slow after many days | Restart. That also starts a waiting update |
| Disk nearly full | Empty the Recycle Bin, then look at the largest folders the `disk` check-up names |
| No internet though Wi-Fi is connected | Run the `wifi` check-up. If the router does not answer, switch Wi-Fi off and on, then restart the router |
| Something broke after an update | The nozaos-update guide: Settings > NozaOS Update > Go back |

## Limits

- Do not restart the desktop (`plasmashell`), the window manager (`kwin_wayland`) or the sign-in screen as a test. The user can lose open work.
- NozaOS Assistant can restart three services, with the user's yes and their password: `NetworkManager`, `bluetooth` and `cups` (printing). Nothing else.
- Do not edit files under `/usr`, and do not switch SELinux off.
- When the cause is not found, say so. The user can report it at https://github.com/hungnv26/nozaos/issues with the output of the check-up and of `rpm-ostree status`.
