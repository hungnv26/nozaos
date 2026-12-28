# NozaOS user guide

NozaOS is a desktop system for PCs that looks and works much like Windows and runs many
Windows programs. This guide covers getting it onto a PC and the first steps after that.

NozaOS is at version 0.1 and still being tested. So far it has been installed on one
real PC, a Lenovo ThinkPad X280. Keep a backup of anything you cannot lose.

## What you need

- A PC with a 64-bit Intel or AMD processor. PCs with an Nvidia graphics card are not
  tested yet.
- At least 4 GB of memory and 40 GB of disk space; 8 GB of memory is more comfortable.
- A USB stick of 16 GB or more. Everything on it is erased.
- An internet connection during and after installing.

**Installing erases the disk you install to.** Running NozaOS beside Windows on the same
disk is not tested.

## 1. Get the installer

The installer is one file, `nozaos-x86_64.iso` (about 8.5 GB). Download it from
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

### Beside Windows, on the same disk

1. **In Windows:** save your files somewhere else, and your BitLocker recovery key if you use
   BitLocker. In Disk Management make at least 40 GB of **Unallocated** space: shrink a
   partition, or delete one you no longer need (never C:, EFI System or Recovery).
2. **In the installer:** under **Installation Destination** choose that disk, keep
   **Automatic**, leave **Free up space** unticked and press **Done**. If it says there is
   not enough space or offers to delete something, go back: nothing has been changed yet.
3. **Afterwards** the PC starts NozaOS. For Windows, open the PC's boot menu (step 3 above)
   and choose **Windows Boot Manager**. NozaOS is called **Fedora** in that menu.

This was tried on a virtual PC with a stand-in for Windows, whose partitions and files stayed
exactly as they were. It has not been tried with a real Windows yet.

## 5. First steps

- **Start menu:** the button in the middle of the taskbar, or the Windows key. It has your
  pinned apps, the apps you open most, and your recent files. The round button at the
  bottom right is for **Sleep, Restart and Shut down**; a click on your name is for
  **Lock, Sign out** and your account settings. Beside the round button are Documents,
  Downloads, Pictures and Settings. In **All apps ›** a letter key goes to the apps that
  start with it.
- **Right-click an app** in the start menu or in All apps to pin it to Start or to the
  taskbar, or to uninstall an app that came from the Store. To hide the apps you use most
  or choose the folders, right-click the start button.
- **All apps:** the button with nine dots on the taskbar, right after the start button, opens
  a popup with the apps you open most on top and every app below. Type a few letters of a
  name to narrow it down ("tep" finds "Tệp" too), then click the app or press Enter. Esc,
  or a click beside the popup, closes it.
- **The taskbar shows the apps that are open**, and no others to begin with. To keep an
  app there, right-click it in All apps and choose **Pin to taskbar**, or open it,
  right-click its icon on the taskbar and pin it.
- **Search:** type in the start menu, or press Win+S. If you want a search button on the
  taskbar too, switch it on in **Settings > Personalization > Taskbar**.
- **To give windows the whole height of the screen,** let the taskbar hide: on the same page,
  pick **When a window needs the room** or **Always**. It comes back when you push the
  mouse against the bottom edge.
- **Files:** Win+E. **Settings:** Win+I. **Task Manager:** Ctrl+Shift+Esc.
  **Run and search:** Win+R or Win+S. **All open windows:** Win+Tab.
- **The desktop is empty** to begin with. The **Recycle Bin**, **This PC** (your folders and
  drives) and **NozaOS Tips** (where things are) have a row of their own in the start menu,
  below the recent files. Right-click the Recycle Bin to empty it.
- **Store** installs apps. A few minutes after the first start NozaOS begins installing
  LibreOffice (Word, Excel and PowerPoint files), Thunderbird (mail) and Bottles
  (Windows apps) by itself, about 1.7 GB in all; they appear in the start menu when
  they are ready.

## Two looks: Standard and Minimal

NozaOS starts in the **Standard** look: a taskbar at the bottom with the start menu. The
**Minimal** look has a thin bar at the top, a dock at the bottom and square corners.

- **To change it:** Settings > Personalization > **Look**, then click one of the two pictures.
  It takes a few seconds; the bars go away and come back, and open windows stay open.
- **Your things stay.** Each look keeps its own pinned apps, for when you come back to it. A
  wallpaper you chose yourself stays in both.
- **On the same page:** light or dark, the accent color of the Minimal look (blue, graphite,
  pine or copper), and see-through bars. Switch those off if windows move slowly.
- **In the Minimal look:** the logo at the top left has About this PC, Settings, Store,
  Sleep, Restart, Shut down, Lock and Sign out. Beside it are the menus of the app you are
  using; Firefox, LibreOffice and some others keep their menus in their own window. The dock
  has all apps, Ask NozaOS, your apps and the Recycle Bin. It slides away while a window is
  over its place; push the mouse against the middle of the bottom edge to see it, or keep it
  there for good in Settings > Personalization > Taskbar. The three squares at the top left
  of a window close it, minimize it and make it fill the screen.
- **The keys are the same in both looks.** Only the Windows key opens something else: in the
  Minimal look, a search box in the middle of the screen.
- The sign-in screen is the same for both.

## Windows programs

Double-click a `.exe` or `.msi` file to run it. **Windows apps** in the start menu
(Bottles) installs and manages them; **Settings > Windows apps** shows whether
everything is in place.

Not every Windows program works. Many apps and games do. Games whose anti-cheat runs
inside Windows itself do not, and neither do some recent versions of large office and
design suites. **Games** in the start menu offers Steam, which runs a large part of its
Windows catalogue.

## Coming from Windows

- **Bring files from Windows** (start menu) copies your documents, pictures, music,
  videos, desktop files and browser bookmarks from a Windows drive: the old PC's disk
  in a USB case, or Windows on another disk of this PC. You pick the person and what to
  copy. The copies go into folders named "From Windows"; the Windows drive is only read.
  A drive locked with BitLocker has to be unlocked first (open Files, click the drive
  and type its password or recovery key), and Windows has to have been shut down fully,
  not hibernated.
- **Cloud drives** (start menu) shows OneDrive, Dropbox or Google Drive as a folder in
  Files. You sign in on the provider's own page. Files are fetched when opened, so the
  drive needs the internet; it is not a second copy for use offline.
- **Add a web app** (start menu) turns a web site into an app with its own window,
  taskbar icon and notifications, for a chat or mail service that has no app here.
- **Settings > Security** shows on one page whether the firewall is on, whether an
  update is waiting, and whether the disk is encrypted and Secure Boot is on.
- **Backups**, **Phone** (KDE Connect), a scanner app, a camera app and VLC for video
  and music are installed. Nothing is backed up until you set a backup up.

## NozaOS Assistant

The box **Ask NozaOS…** on the taskbar is **NozaOS Assistant**. Click it, type a question
in your own words ("turn on dark mode", "why is my PC slow?") and press Enter: the panel
opens with the question already asked. **Win+C** opens the panel too, and so does the
assistant key that newer keyboards have. The speech bubble at the left end of the box is a
button: click it to open the chat, and once more to close it. On a narrow screen the box is a speech-bubble
button instead.

You do not have to go to the taskbar to reach it:

- **In Files**, right-click a file or folder and choose **Ask the assistant**. The panel
  opens knowing which file you mean (its name and folder; the file itself is not read
  unless you ask for that and your level allows it).
- **In Settings**, the NozaOS pages have **Ask about this page** at the top right.
- **A notification may offer help** when the disk is almost full, an app keeps crashing,
  or an update has waited days for a restart. **Take a look** opens the assistant with
  that check-up; **Not now** closes it. There is at most one such notice a day.
  **Stop these notices** ends them, and the switch for them is in **Settings > AI**.
  To find these things the assistant looks at this PC only; nothing is sent anywhere.

**It can look at your screen when you ask.** "What is this window?" or "what does this
error mean?": the assistant asks **Let the assistant see your screen?**, and with your yes
it takes one picture of the whole screen, sends it to your AI service for that answer and
keeps it nowhere. Its own panel steps aside for the moment so that it is not in the
picture. Close anything you would not want in a picture first; it needs a model that
can take pictures.

**Coding agents, if you write code.** NozaOS does not include a coding agent, but
**Settings > AI > Coding agents** helps with two of them, Claude Code and Codex. **Install**
opens a terminal that shows whose program it is and the exact command, and waits for you to
press Enter before anything is fetched; you need your own account with the maker.
**Connect** gives an installed agent NozaOS's tools that only look things up (PC check-ups,
the NozaOS guides, finding files), so that it knows how this system works; **Disconnect**
takes them away again. An agent is your own program: what it does in your folders is
between you and its maker, and it is not held by the assistant's level of control.

**PC check-ups work at once, with nothing set up.** The buttons at the bottom of the
panel (Slow PC, Wi-Fi and network, Disk space, Crashed apps, Updates) look at the PC and
say what they found in plain words. Nothing is sent anywhere.

**To ask questions, the assistant needs an AI service, or a model on your own PC.** NozaOS
does not come with either. With a service you use an account of your own, and the service charges you for what you use. The quick
way is the page **Meet your assistant** in the **NozaOS Tips** app, which opens at your
first sign-in: pick the service, paste the key from your account, and press **Save and
try**. Everything else is in **Settings > AI**, where you choose where the answers come
from:

- **An online service:** pick it from the list (or "Another service" and its address), then the key
  and the model.
- **This PC:** for a PC with a strong graphics card (8 GB of its own memory or more). Press
  **Download and use** once; it is 6.6 GB, and you can go on working meanwhile. After that the
  assistant works without the internet and costs nothing, and what you ask stays on the PC. The
  first answer after a pause takes some seconds longer. **Remove from this PC** gives the room
  back. If the PC cannot do it, the page says why.
- **Another computer on my network:** the address of a computer at home or at work that
  runs AI models (for example `192.168.1.20:11434`), and a model that it has.

**Test** says whether it answers. Until this is done, the assistant is off.

With one of these set up, the assistant can answer questions about NozaOS, explain a
check-up, open apps, documents and Settings pages, find files by name, and change a few settings
(light or dark theme, Night Light, volume, language). It makes a small change such as the theme straight away
and says under its answer what it changed. **It asks before it changes the
language, downloads updates or restarts a system service**, and the question shows exactly what will happen; restarting
a service also asks for your password.

How much the assistant does without asking is yours to choose, under **How much the
assistant does on its own** in **Settings > AI**:

- **Ask every time:** it asks before every change, small ones too.
- **Balanced** (how NozaOS starts): as described above.
- **Free hand:** it does everything on its list without asking, and restarts the
  network, Bluetooth and printing services without your password.
- **Full control:** it can do anything you could do on this PC, and administrator work,
  without asking.

Choosing **Free hand** or **Full control** asks for your password. Going back to a lower
level never does.

**Full control** is for people who want the assistant to really work on the PC: it can
run commands, read and write your files, install and remove apps, restart or shut down
the PC, and do administrator work, all without asking. It can make Word files and
spreadsheets too: "write a packing list as a Word file and open it". What it did on the way
is behind **Steps taken** under its answer. Know what you are choosing:

- A wrong answer from the model can change or delete your files. Deleting goes to the
  Recycle Bin when the assistant does it the proper way, but a command can delete for good.
- While Full control is on, any program you run can do administrator work without your
  password.
- Some things stay out of the assistant's reach even then, kept out by the system:
  wiping a disk, changing which updates the PC trusts, and opening the places where
  saved passwords and keys are kept. (Saved Wi-Fi passwords are an exception: the
  network service shows them to any program of an administrator.)
- The assistant never deletes a whole home folder, yours or anyone else's, whatever it is
  asked. Single files and folders it can delete.
- **Stop** in the assistant's panel ends what it is doing at once, and everything it
  ran is listed in **Settings > AI** with what came back.

**Settings > AI** lists what it did and has **Undo last change**.

**Talking to it** works on PCs with the Nvidia version of NozaOS and a graphics card with 8 GB of
its own memory or more. Press **Download** under **Talking to the assistant** in **Settings > AI**
once (1.7 GB). Then hold **Win+H**, or the microphone button in the assistant, say what you want in
English or Vietnamese, and let go. What you said is sent at
once. If it was heard wrong, press **Not what I said** under it: the words come back into the box,
where you correct them and press **Enter**, or hold the button and say it again. What the wrong
words changed is put back where that can be done. When the PC is not sure it heard you right, the
words wait in the box for your **Enter**. One switch in Settings makes them always wait, another
reads the answers aloud. The PC listens only while you hold the button, works out the words by itself and
keeps no recording. On other PCs none of this is shown.

What is sent to the service you chose (with **This PC**, nothing leaves it): what you type, and what the assistant looks up to
answer it. A check-up's findings are sent only after you have seen them and agreed. The
two switches in **Settings > AI** turn off explaining check-ups and turn off actions.

## Vietnamese (Tiếng Việt)

This guide in Vietnamese: [user-guide.vi.md](user-guide.vi.md).

- **The whole PC in Vietnamese:** choose Tiếng Việt at the installer's first step. The
  login screen, the desktop and NozaOS's own apps then start in Vietnamese.
- **One account in Vietnamese, later:** Settings > Time & language > Language,
  choose Tiếng Việt, then sign out and in. Or ask the assistant: "change the language to
  Vietnamese". The login screen has a button of its own on that page.
- **Typing:** an account in Vietnamese gets Telex typing (Unikey) switched on at its
  first sign-in: `tieengs Vieetj` gives "tiếng Việt". **Ctrl+Space** switches between
  Vietnamese and plain typing. VNI and other choices are in Settings > Time & language >
  Input Method, in Unikey's settings. On an account in English, switch it on yourself in
  Settings > Keyboard > Virtual Keyboard: choose Fcitx 5.
- **Still in English:** parts of apps that their makers have not translated. Folder names in your home folder follow the language the
  account was created in.

## Updates

NozaOS looks for updates every day and downloads them in the background. An update
starts the next time you restart. **Settings > NozaOS Update** shows the version in use,
checks at once, and can go back to the previous version if an update causes trouble.
Your files and apps stay as they are either way. The same page chooses between the
**stable** versions, which have been in use for some days, and **testing**, which gets
every new build first.

## Common questions

**Can I try it without installing?** Not yet: the stick only installs.

**The clock is wrong.** Open Settings > Time & language > Date & Time and switch on
setting the date and time automatically.

**A Windows program does not start.** Open it from Windows apps (Bottles) instead of
double-clicking; Bottles can give each program its own settings. Some programs do not
run at all.

**Where do I report a problem?** Open **Report a problem** from the start menu. It puts
together a report about the PC with names, addresses and file names taken out and shows
you all of it; save or copy it and add it to an issue at
<https://github.com/hungnv26/nozaos/issues>. NozaOS itself sends nothing.
