# NozaOS user guide

NozaOS is a desktop system for PCs that looks and works much like Windows and runs many
Windows programs. This guide covers getting it onto a PC and the first steps after that.

NozaOS is at version 0.1 and still being tested. So far it has been installed on one
real PC, a Lenovo ThinkPad X280. Keep a backup of anything you cannot lose.

## What you need

- A PC with a 64-bit Intel or AMD processor. PCs with an Nvidia graphics card are not
  tested yet.
- At least 4 GB of memory and 40 GB of disk space; 8 GB of memory is more comfortable.
- A USB stick of 8 GB or more. Everything on it is erased.
- An internet connection during and after installing.

**Installing erases the disk you install to.** Running NozaOS beside Windows on the same
disk is not tested.

## 1. Get the installer

The installer is one file, `nozaos-x86_64.iso` (about 5.9 GB). Download it from
[nozaos.com](https://nozaos.com/en/#try). The page shows the file's SHA-256 checksum, and
a checksum file sits beside the ISO at the same address with `.sha256` added.

A newer build than the one on the site can come straight from GitHub: open the newest
successful run of the
[Installer ISO workflow](https://github.com/hungnv26/nozaos/actions/workflows/installer-iso.yml)
and download `nozaos-installer-iso` (a GitHub account is needed, and GitHub removes the
file after 14 days).

## 2. Write it to the USB stick

Copying the file onto the stick does not work; it has to be written with a tool.

- **Windows:** use [Rufus](https://rufus.ie). Choose the stick and the ISO, press Start,
  and when it asks, choose **DD Image mode**.
  [Fedora Media Writer](https://fedoraproject.org/workstation/download) with "Select
  .iso file" works too.
- **Mac:** in a terminal, from this repo: `sudo tools/write-usb.sh nozaos-x86_64.iso`
  lists the sticks, and `sudo tools/write-usb.sh nozaos-x86_64.iso disk5` writes to the
  one you name and checks the copy.
- **Linux:** `sudo dd if=nozaos-x86_64.iso of=/dev/sdX bs=4M status=progress conv=fsync`,
  where `/dev/sdX` is the stick. Check the name twice: `dd` overwrites whatever it is
  pointed at.

## 3. Start the PC from the stick

Plug the stick in, switch the PC on and press the key that opens its boot menu, usually
F12 (Lenovo, Dell), F9 or Esc (HP), F8 or Esc (Asus), F2 or F12 (Acer). Choose the USB
stick, then **Install NozaOS**.

If the stick is not offered or does not start, switch off Secure Boot in the PC's setup
screen and try again. NozaOS with Secure Boot switched on is not tested yet.

## 4. Install

1. Choose your language.
2. On the summary screen, open **Installation Destination**, choose the disk, and
   confirm. This is the step that erases the disk.
3. Open **User Creation** and enter your name and a password. Set the time zone if it
   is wrong.
4. Press **Begin Installation** and wait. Restart when it says so and take the stick
   out.

If you skip the account, NozaOS asks for it at the first start.

## 5. First steps

- **Start menu:** the button in the middle of the taskbar, or the Windows key.
- **Files:** Win+E. **Settings:** Win+I. **Task Manager:** Ctrl+Shift+Esc.
  **Run and search:** Win+R or Win+S. **All open windows:** Win+Tab.
- **This PC** on the desktop shows your folders and drives.
- **NozaOS Tips** on the desktop shows where things are.
- **Store** installs apps. A few minutes after the first start NozaOS begins installing
  LibreOffice (Word, Excel and PowerPoint files), Thunderbird (mail) and Bottles
  (Windows apps) by itself, about 1.7 GB in all; they appear in the start menu when
  they are ready.

## Windows programs

Double-click a `.exe` or `.msi` file to run it. **Windows apps** in the start menu
(Bottles) installs and manages them; **Settings > Windows apps** shows whether
everything is in place.

Not every Windows program works. Many apps and games do. Games whose anti-cheat runs
inside Windows itself do not, and neither do some recent versions of large office and
design suites. **Games** in the start menu offers Steam, which runs a large part of its
Windows catalogue.

## Updates

NozaOS looks for updates every day and downloads them in the background. An update
starts the next time you restart. **Settings > NozaOS Update** shows the version in use,
checks at once, and can go back to the previous version if an update causes trouble.
Your files and apps stay as they are either way.

## Common questions

**Can I try it without installing?** Not yet: the stick only installs.

**The clock is wrong.** Open Settings > Time & language > Date & Time and switch on
setting the date and time automatically.

**A Windows program does not start.** Open it from Windows apps (Bottles) instead of
double-clicking; Bottles can give each program its own settings. Some programs do not
run at all.

**Where do I report a problem?** <https://github.com/hungnv26/nozaos/issues>
