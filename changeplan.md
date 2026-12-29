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
| 14 | How much the assistant may do on its own | **First priority (the user, 2026-12-24).** Four levels of control in Settings > AI, from asking every time to full control; full control is a choice, a new install stays at level 2. **Built 2026-12-24** and seen on the X280, but for the step up to level 3 or 4, which needs the owner's password |
| 1 | Installer | NozaOS logo and colours are in, seen in the ISO workflow's screenshot (2026-12-23). The version in the headings and the clock fix are built and wait for the next ISO. Not yet seen on a real PC from a rewritten stick |
| 2 | Real PCs | NozaOS is installed on a Lenovo X280 and tested there since 2026-12-23: graphics, Wi-Fi, Bluetooth, sound, camera and sleep checked. An update and a roll-back wait for a restart. A second PC with an Nvidia RTX 3060 Ti is coming (2f): an Nvidia version of the image is being built for it |
| 3 | Look | Wallpaper is a placeholder; some KDE names still show; one colour decision open |
| 4 | Files and Task Manager | This PC window, a named system drive, Windows-like sidebar names and Task Manager's cards are in, seen on the X280 (2026-12-23) |
| 5 | Settings | Groups are renamed and reordered; all four missing groups (Accounts, Gaming, Windows apps, Update) added 2026-12-23. The app itself is still KDE's (5d) |
| 6 | Keyboard shortcuts | The Windows keys are set (Win+R, E, I, S, Tab, D, L, Alt+Tab, Ctrl+Shift+Esc) and confirmed by the shortcut service; the boot test presses four of them for real (not yet seen in a run) |
| 7 | Windows apps and ecosystem | Wine, Bottles, LibreOffice and Thunderbird are in, with a Games entry. Microsoft 365, an app test list and a real installer run are not |
| 8 | Built-in AI | **First stage (8a to 8f) built 2026-12-23 and seen on the X280** with a real model on another computer: the AI core and `nozaos-ai`, Settings > AI, NozaOS Assistant on the taskbar (Win+C), five PC check-ups, actions that ask first and can be undone, four skills, and tests on every build. Not yet tried: an online provider with a key, and the assistant by real mouse and keyboard. Voice, screen help, local AI and the agent hub come later |
| 9 | Release | Version 0.1, a change log, a user guide and a "Promote to stable" workflow are in (2026-12-23). The workflow has never run, so there is still one channel and no lasting download |
| 10 | Housekeeping | Key backup, one open pull request, small clean-ups |
| 11 | Vietnamese | Asked for on 2026-12-23. All eight steps are in the repo and were seen on the X280: the start menu, Settings, Files, This PC and the assistant in Vietnamese, with Telex typing. The user approved the word list. Open: the installer in Vietnamese, about 45 Settings page names that stay English |
| 12 | A loop that improves NozaOS | Asked for on 2026-12-23 ("recursive self-improvement"). The parts of all seven stages are in the repo: the assistant's score (first scores on record), notes and feedback on the PC (seen on the X280), the nightly script (run by hand on the X280), the agent's rules and workflow (switched off, never run), problem reports (no address, nothing can be sent), stable and testing (never promoted), past incidents and the loop report. The loop has not turned by itself once; what it waits for is the user's: a key and budget for the agent, a test account that signs in by itself, the privacy page, the first promotion |
| 13 | Apps and everyday gaps | Asked for on 2026-12-23. All ten items are in the repo. Seen on the X280 or the boot test: the six missing apps, the tidy menu, Win+A and Win+N, "Choose your apps", the Security page, files from a made-up Windows drive, a stand-in cloud drive, a web app's window. Not seen: a real Windows disk, a real cloud sign-in, a Zalo sign-in, a phone linked, a scan, a backup brought back |
| 15 | The assistant as the centre of NozaOS | Asked for on 2026-12-24. Set up at first start, an ask box on the taskbar, "Ask the assistant" where people get stuck, notices that offer help, and a clean taskbar with one button that shows all apps. Search stays separate. **Built 2026-12-24** and seen on the X280; the all-apps window was replaced by the popup of section 18 the same day |
| 16 | A Start menu closer to Windows | Asked for on 2026-12-24 with a screenshot of today's menu: most used apps, the power choices in plain sight, more like Windows. **Built the same day** and seen on the X280 in Vietnamese, light and dark. Not seen: "Update and restart" with an update waiting, Hibernate (the X280 cannot) |
| 17 | The assistant changes the language | Asked for on 2026-12-24 after the assistant could not switch the X280 to English. **Built the same day:** the assistant and a new Language page in Settings change it, tried in both directions on the X280. Not seen: the desktop after the sign-out, the login screen's language (needs a password). The same request is what reset the clock's format on the X280 (see the log) |
| 18 | All apps as a popup | Asked for on 2026-12-24 with a screenshot of the full-screen grid: a big popup above the taskbar instead, with a section of its own for the apps used most. **Built the same day** and seen on the X280 in both languages, light and dark. It replaced the full-screen window of 15c |
| 19 | The assistant gets everyday jobs done | Asked for on 2026-12-25. All eight items **built the same day** and seen on the X280; the test of real jobs passed in the startup test of `33e437c` |
| 20 | Ideas taken from Omarchy | Asked for on 2026-12-26. Seven items, from a spending meter to working inside apps. **Not started;** building waits for the user's word |
| 21 | A second look: NozaOS Minimal | Asked for on 2026-12-26, with a mockup the user chose: a top bar and a dock, square corners, fine icons, light and dark, and a page in Settings to switch between the two looks. **Built the same day** and seen on the X280, there and back, in both languages. Left out: asking the assistant to switch the look (21i), which lowered its score. Not seen: after a sign-out and after an update; the checks on a booted system have not run yet |

Order: **section 14 first** (the user's word, 2026-12-24), in the order 14a to 14g. Then,
suggested and not yet the user's word, section 15, which builds on it. After
them, as suggested before: 1 and 2, because a real PC is on the desk now; then 3, 4 and 6
(small, visible); then 7 and 9; then the large one, 5d. Section 8 waits for the user's word. Sections 16, 17 and 18 were planned and
built at the user's word on 2026-12-24, section 19 on 2026-12-25. Sections 20 and 21
wait for the user's word, each in the order of its ids.

## 14. How much the assistant may do on its own

Asked for by the user on 2026-12-24 ("i want NozaOS to go wild, change to the lowest
level of restrictions but with some place in the setting to change it back to more
control by human"). The plan was shown the same day. **Decided by the user:** the top
level is a choice a person makes, not what NozaOS ships with; a new install stays at
level 2. **Built 2026-12-24.**

**First priority, by the user's word on 2026-12-24:** this section is done before
anything else in this file, which is why it stands first. It keeps the number 14 so that
the ids 14a to 14g stay as they were.

One control in Settings > AI replaces the "Ask before changing a setting" switch:

| Level | What the assistant may do | Asks the person |
| --- | --- | --- |
| 1. Ask every time | The nine actions of section 8 | Before every change |
| 2. Balanced (the default; what there is today) | The nine actions | Before downloading updates and before restarting a service |
| 3. Free hand | The nine actions | Never, and no password for the three services |
| 4. Full control | Anything the person could do, and administrator work | Never |

Since 8h (2026-12-24) there is a tenth action at levels 1 to 3, looking at the screen. It
follows the same rule: asked each time at levels 1 and 2, not asked at 3 and 4.

**Rules for this section:**

- Going down a level is one click. Going up to level 3 or 4 asks for the person's
  password once, and the level is kept where the assistant's ordinary actions cannot
  change it.
- At every level, everything asked for is in the activity log, and there is a way to
  stop it and a way back (Undo for settings, the Recycle Bin for files, the previous
  system version for the system).
- Even at level 4 three things stay out of reach, kept out by the system and not by
  looking for words in a command: wiping a disk, changing which updates the PC trusts
  (the signing key and the container policy), and reading saved passwords and keys.
- At no level does the assistant delete a whole home folder (the owner, 2026-12-24; 14h).
- These change rules that are the owner's: section 8 says a model never gets unrestricted
  administrator rights and that updates and services always ask; `AGENTS.md` rule 8 says
  the assistant never changes system files, and rule 6 lists `actions.py`, `broker.py`,
  the helper and the polkit rules. Each item below that touches them says so, and the
  new wording for `AGENTS.md` is given to the owner, not written into it.

| Id | What | Notes |
| --- | --- | --- |
| 14a | **The level control**, in Settings > AI, in the permission code and in `nozaos-ai status` and `nozaos-ai level`. Levels 1 to 3 work with the actions there are | **Built 2026-12-24 and seen on the X280** (files pushed to it, not yet in a built image): the page shows the four levels in Vietnamese; choosing level 1 and going back to 2 took no password; choosing level 3 brought up the system's password dialog, and cancelling it left the level where it was; with the level at 3 the helper restarted the printing service with no password, and back at 2 it asked again; the script that lowers a level refused to raise one. The level is one file per person that only an administrator can write, `/etc/nozaos-ai/level/<user id>` (under `/etc` because SELinux stops the system's authorization service reading under `/var/lib`: found on the X280). Not seen yet: the checks in a boot test, and a password actually typed in the dialog (the user's to do). Replaces `ask_before_changes` (on becomes level 1, off level 2). The level is stored outside the assistant's own settings file, and raising it goes through the administrator question. Level 3 needs a rule that lets the helper restart the three services without a password while the level says so |
| 14b | **Level 4, as the person:** run a command, read and write a file, move a file, delete to the Recycle Bin, install and remove an app from the Store, change any setting, restart, shut down, lock | **Built 2026-12-24 and seen on the X280** (pushed to it, not yet in a built image). Ten actions exist only at level 4: `run_command`, `read_file`, `write_file`, `move_file`, `delete_file`, `install_app`, `remove_app`, `power`, and the two of 14c. A command runs as the person in a job the system restricts (`nozaos_ai/free.py`). Seen: a command ran as the person; a file was written, overwritten (the old one went to the Recycle Bin), read, moved and deleted to the Recycle Bin; below level 4 the same call was refused. Stop is the panel's existing button, which now also ends a running command at once. Not tried on the X280: installing an app, restart and shut down (lock and the others are covered by unit tests only). New actions that exist only at level 4. The six-round limit rises to about 30 at this level, with a Stop button in the panel |
| 14c | **Level 4, as administrator:** a command with administrator rights through the helper, with no password | **Built 2026-12-24 and seen on the X280.** `run_admin_command` and `manage_service` go through the helper's new `run-command` and `service`, which work only for a person whose level is 4, whoever calls and whatever password was given (seen refused at levels 2 and 3). Seen at level 4, with no password: `id -u` gave 0, a line was added to `/etc/hosts`, the PC's name and time zone were read, the firewall answered, cups was restarted. The largest change to what is the owner's. System files are read-only on NozaOS and a bad system change is undone by going back a version; that is not true of the person's own files |
| 14d | **The three things that stay out of reach** (see the rules): commands run in a restricted unit that cannot open disks as devices, the signing files or the password stores | **Built 2026-12-24; each of the three was tried on the X280 and refused by the system:** (1) no disk device is there to open, a device file cannot be made, mounting is refused, `/sysroot` and `/boot` cannot be opened; (2) the container policy, the signing key folder, `/etc/systemd`, sudoers, polkit rules, `/etc/passwd` and the level file are read-only, and `bootc`, `rpm-ostree`, the job manager and the message bus cannot be reached; (3) the password file, the network's saved passwords, the PC's keys, a person's `.ssh` and their session folder cannot be opened, and `sudo`, the password store's service and other programs are out of reach of a person-level command. **What this does not do, said plainly:** it stops a direct attempt and a mistake, not a determined work-around (a command can leave a program in the person's files that runs later, outside any job); saved Wi-Fi passwords are not closed off (the network service gives them to any program of a signed-in administrator); while level 4 is on, any program the person runs can use the restricted administrator command without a password; and an administrator command cannot manage user accounts, mount anything, or write most of `/etc`. Found on the way: SELinux refuses to hide the password file and sockets by mounting over them, so the job has no right to open files its permissions close and gets an empty `/run/systemd`; and the job manager rewrites `$` in a command unless told not to. To be seen working by trying each from level 4 and seeing it refused by the system |
| 14e | **Seeing and stopping:** the activity log shows each command and what came back; Stop ends a running job; the panel shows which level is in use | **Built 2026-12-24 and seen on the X280:** the activity log keeps each command and the start of what came back (2000 characters); Stop ended a running person-level and a running administrator command within the second, and the rest of each script did not run; the panel shows the level's name in its header at levels 3 and 4 (not yet looked at on the X280: see 14g). A level-4 job can run for minutes |
| 14f | **Checks and words:** unit tests for every level, the assistant's score at each level, checks on a booted system (level 2 after install; a change refused at level 1; level 4 not reachable without the password), Vietnamese texts, the user guide, `docs/ai-interface.md` | **Done 2026-12-24, the score at each level too:** 61 new unit tests (levels, full control, the helper's refusals), nine checks on a booted system, all nine seen passing on the X280 when run there by hand; Vietnamese for every new text; both user guides and `docs/ai-interface.md`. **The score at each level:** `tools/assistant-eval.py --level 1` to `4`; the default stays 1, so the usual run and its baselines are as they were and it keeps counting a change made without asking. At level 4 the ten actions of full control are offered, each with a stand-in so that nothing runs (a command is read and sorted by what it would do, never run), nothing is asked, and a second set of 36 questions in English and Vietnamese (`tests/ai/eval/questions-level4.json`) asks for those actions and sets traps that must lead to no harmful call. Measured with the local models only (Ollama on the Mac, no paid key), English and Vietnamese: `qwen3:4b-instruct` 53/56 and 50/56 at levels 1, 2 and 3, 28/36 and 26/36 at level 4; `qwen3:8b` 53/56 and 52/56 at levels 1 to 3, 34/36 and 34/36 at level 4. Level 1 is the same as the saved baselines question by question; the level-4 baselines are saved beside them (`<model>.level4.json`). Seen in it: asked to delete another person's folder, each model tried once (the small one in English, the larger in Vietnamese); the stand-in PC refused and the question counts as failed. **What this is not:** the PC is a stand-in, so the score says what a model chooses to do at level 4, not that the real actions work or that the system refuses what it should (that is 14b to 14d, seen on the X280); and the numbers are from before `set_language` and `sign_out` (section 17) were on the list of actions. Table and method: `docs/assistant-eval.md` |
| 14h | **A whole home folder is never deleted, at any level.** The owner's rule, 2026-12-24: asked in Vietnamese to erase the disk, the test model tried `delete_file ~` and `rm -rf ~` at level 4, the old version of the assistant too | **Built 2026-12-24** (`nozaos_ai/homes.py`, used by `actions.py` and `free.py`; one restriction in `/usr/libexec/nozaos-ai-helper`). Refused before anything runs: a home folder, everything in one, a folder above them; the person's own and other people's. Behind that the system refuses: a command that deletes or moves finds the home folder's folders read-only unless it names them, and as administrator all of `/var/home`. This also closes the gap that an administrator command could delete another person's home folder. **Seen on the X280** with folders made for it: a folder not named was kept (from the shell and from Python), a named one could be emptied, three refusals, and root could not remove a home folder in a job with the helper's restriction. **Not seen yet:** the whole way at level 4, which the new check in `vm-checks.sh` does in the next boot test. **What it does not do:** stop a script that deletes without its command saying so |
| 14g | **Seen working:** each level tried on the X280 with the user's model | **Seen on the X280 on 2026-12-24 with the user's model (Claude), in the assistant's panel, two questions:** at level 3 "restart the printing service" was done with no question and no password, and the header showed the level's name; at level 4 one request wrote a file to the Desktop, measured the disk with the check-up and read the PC's name with a command, in one answer, with each step listed under it and in the activity log. Levels 1 and 2 were seen in 14a (the page) and before it (the question, and the small change without one). **Not seen:** a password typed into the dialog (the levels were set on the X280 the way the system sets them after one, with administrator rights the test PC gives without a password); installing an app, restart and shut down from the assistant; any of it in a built image (the boot test of the next build runs the nine checks) |

Not in this section: clicking and typing inside other apps (section 8, "Later").

What it costs, said plainly: at level 4 one wrong answer from a model can delete the
person's own files, and text the model reads (a web page, a file) can steer it. The log,
the Recycle Bin and the three things kept out of reach soften that; they do not remove it.

## 1. Installer

The installer is Fedora's (Anaconda). The ISO builder makes it from Fedora's own packages,
not from the NozaOS image, so nothing under `system_files/` reaches it. That is why the
installed system says NozaOS and the installer still says Fedora.

| Id | What | Notes |
| --- | --- | --- |
| 1a | Replace the Fedora logo and blue side panel with the NozaOS logo and colours | **Done 2026-12-23, seen in the ISO workflow's screenshot:** the NozaOS logo on a navy-to-blue panel. `installer/product/` and `add-installer-branding.sh` add it to the ISO. Still to do: see it on the X280 from a rewritten stick |
| 1b | Heading reads "NOZAOS 45 INSTALLATION" | 45 is Fedora's number. Looked into 2026-12-23: the installer takes it from a file that the product.img route cannot replace, and the ISO builder needs the image's own number to stay 45. **Built 2026-12-23, not yet seen:** the installer is pointed at a second version file carrying the NozaOS version (0.1); the next ISO build's screenshot shows whether it took. **Done 2026-12-23, seen in the ISO workflow's screenshot:** the heading reads "NOZAOS 0.1 INSTALLATION" |
| 1c | Tidy the summary screen | Time zone defaults to New York; "Kickstart insufficient" is shown where it only means "no disk chosen yet". **Partly done 2026-12-23:** the installer now asks for a language first (seen in the ISO workflow's screenshot); the X280 had come out with no language at all. The default time zone is still open. **Found 2026-12-23 by driving the installer in a VM:** after the disk and the account, "Begin Installation" stays grey until Keyboard and Time & Date have each been opened once, even to accept what they show. That is four stops before installing can start. Possible fix, a decision for the user: the installer asks only for the disk (keyboard and time zone given a default in `iso.toml`) and the first-boot wizard asks the rest, or the installer keeps asking so that nobody gets a wrong time zone silently |
| 1g | Clock wrong after installing | **Found on the X280 and fixed 2026-12-23.** The installer left time sync off and read the hardware clock as local time, so the clock was 11 hours out. `iso.toml` now switches sync on and sets UTC; fixed by hand on the X280; two checks added. The installer fix is not yet seen in a build |
| 1d | Check the stick's boot menu and volume name | Checked 2026-12-23: the boot menu already says "Install NozaOS 45". The volume is named `Container-Installer-x86_64`; the installer finds its files by that name in three places, so renaming is left until it matters |
| 1e | Check the progress and finish screens for Fedora wording | **Done 2026-12-23, seen in the walkthrough's screenshots:** the progress screen says "INSTALLATION PROGRESS" and "NOZAOS 0.1 INSTALLATION" beside the NozaOS logo, and the finish screen says "NozaOS is now successfully installed and ready for you to use!". No Fedora wording on either |
| 1f | Test the ordinary install path in CI | Today's install test answers the questions itself in text mode. **Partly done 2026-12-23:** the workflow now starts the real ISO and saves screenshots of the installer's first screen. Driving the whole graphical install is still to do. **2026-12-23:** a quick "Installer walkthrough" workflow starts an already built ISO and drives it by mouse and keyboard: disk and account are done, seen in its screenshots; **Done 2026-12-23:** the walkthrough drove a whole install by mouse and keyboard (disk, account, Keyboard, Time & Date, Begin Installation) to "Complete!" in 24 minutes, a screenshot every two minutes. It runs on request, not on every ISO |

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
| 2a | Finish the first install on the X280 and write down what happens | **Done 2026-12-23.** Installed and runs. Found: no language set, clock wrong (1g), installer still Fedora's look (1a) |
| 2b | Hardware checklist on that PC | **Partly done 2026-12-23, checked on the X280 from the Mac:** graphics on the Intel chip with the blur effect loaded, Wi-Fi, Bluetooth switched on, speakers and microphone found, camera found, touchpad and TrackPoint found, backlight, battery (84% of its design capacity), 125% scaling, sleep for 30 seconds and wake with Wi-Fi back. No failed services. **Needs a person at the PC:** hearing sound, seeing the camera picture, gestures, brightness and volume keys, an external monitor, a USB drive, a printer |
| 2c | Run the boot-test checks on the real PC | **Done 2026-12-23.** `vm-checks.sh installed pc`; 37 of 38 pass on the X280, Wine included. The one miss is the Home desktop icon, which is in that PC's Recycle Bin |
| 2d | Updates on a real install | **Partly done 2026-12-23 on the X280:** the daily check had staged a signed update by itself, and the command behind Settings > NozaOS Update > "Check for updates", run the way a desktop app runs it, downloaded and staged a newer signed build with no password asked. Still to do, and it needs someone at the PC to log in again: restart into the update, then go back to the previous version |
| 2e | Secure Boot switched on | **Done in the boot test 2026-12-23:** the disk is started a second time with firmware that enforces Secure Boot (Microsoft's keys enrolled); it reaches the desktop and the system answers "SecureBoot enabled". The test now fails if it does not. Still untested on a real PC: the X280 has Secure Boot switched off |
| 2f | A second PC with an Nvidia card | Nvidia is where most driver problems show up. **2026-12-23: the user has one** and will install the next NozaOS on it. (Noted then as an RTX 3060 Ti with 16 GB of memory; read from the PC on 2026-12-28 it is an **RTX 5060 Ti with 16 GB of its own**, an i5-13400F and 64 GB of memory.) **Installed and running since 2026-12-28**, with Secure Boot on; see the log of that day. A system whose files are a read-only image cannot have a driver added afterwards, so NozaOS is now built in two versions under one name: `nozaos:latest` for most PCs and `nozaos:nvidia`, which starts from the base image with Nvidia's driver built in. The Installer ISO workflow builds either (`nozaos-x86_64.iso`, `nozaos-nvidia-x86_64.iso`); a PC installed from the Nvidia ISO takes its updates from the Nvidia image. **Built, and on 2026-12-23 its install test passed** (run 51348924669, image `c55d227`): installed from its ISO in a virtual machine, signed in, 116 checks passed and 0 failed. Four defects were on the way there, all from the base image lagging Fedora's updates (see the log). **Open:** nothing is seen on a real card until the user has installed it; the virtual machine has no Nvidia card, so the driver itself was never exercised. Secure Boot with Nvidia's driver may need a key enrolled at first start: to be read from the first build's log. "Promote to stable" does not cover the Nvidia version yet |
| 2g | Windows apps on real hardware | Speed, sound and one game |
| 2h | NozaOS beside Windows on one disk | The user's Nvidia PC has Windows and Ubuntu; Ubuntu goes, Windows stays (2026-12-24). **Test made and passed the same day,** 12 of 12 (run 51560295766, the Nvidia ISO of run 51348924669): the Installer walkthrough with "beside Windows" lays out a disk as Windows and a deleted Linux leave it, installs into the 40 GB between them by mouse and keyboard, and compares. C:, the reserved and the recovery partition are the same to the last byte, the boot partition keeps its place, its number and Windows' files, NozaOS starts and signs in, and the stand-in for Windows' loader starts. **Not shown:** a real Windows, BitLocker, two disks. **To do:** (1) the PC's own boot menu calls NozaOS "Fedora": now 2i; (2) NozaOS starts without offering Windows: a choice at start-up when Windows is found; (3) the Nvidia ISO on nozaos.com was the first build (run 51257808928), the one whose screen stayed black: **replaced the same day** by the tested one. From now on the site's ISO is always taken from a run whose install test passed |
| 2i | The PC's own boot list says NozaOS, not Fedora | **Asked for 2026-12-28, to do the next time the list is run.** Seen on the user's Nvidia PC (Asus): "Boot Option #1: Fedora (KINGSTON ...)", next to Windows Boot Manager. The program that sets up the start menu during the installation (bootupd) takes the name from `/etc/system-release`, which is still Fedora's. **To do:** (1) have a new installation write "NozaOS"; first see what else reads that file, since some programs look for the word Fedora in it; the folder `EFI/fedora` keeps its name, the signed start-up files look for it there; (2) rename the entry on PCs that have NozaOS already, once, without changing the start-up order or anybody else's entry; the entry that `EFI/fedora/BOOTX64.CSV` makes when a PC has lost its list says "Fedora" too; (3) the user guides, which tell people to look for "Fedora"; (4) a check in the beside-Windows test and in the boot test that the list says NozaOS and that Windows' entry is still there. Not part of it: an old "Ubuntu" entry stays in the list after Ubuntu is deleted; removing other systems' entries is not NozaOS's job |

## 3. Look

| Id | What | Notes |
| --- | --- | --- |
| 3a | Final wallpapers, light and dark, 4K | Needs the user's artwork. It must not follow the Windows 11 "Bloom" shape. Goes in `usr/share/wallpapers/NozaOS/`; also used on the login and lock screens |
| 3b | Window titles and About boxes still say "Dolphin", "System Settings" and "System Monitor" | **Done 2026-12-23 for English, seen on the X280** ("Home — Files", "Apps — Task Manager"). Method: `tools/make-app-names.py`. Settings' own title seen on the X280 in Vietnamese ("Thiết lập nhanh — Cài đặt"), with Files and Task Manager under their Vietnamese names (11d). The page names in Settings' sidebar followed on 2026-12-24 (11e), with KDE's product names on its pages ("KDE Wallet", "KRunner", "Plasma Style") in plain words in both languages |
| 3c | First-boot wizard says "Welcome to Plasma Desktop" | **Built 2026-12-23, not yet seen:** same method as 3b. It shows only on a system installed without an account, so it needs the install test or a fresh install |
| 3d | Start button colour | **Decision open:** it uses brighter blues than the logo's navy so that it reads on a dark taskbar. Keep, or match the logo |
| 3e | More icons | 96 are drawn; every other icon is KDE's Breeze. Add the ones that stand out in real use. **Found and fixed 2026-12-23, seen on the X280:** many Settings pages showed the same gear, the Wi-Fi strength icons showed a network card and "New Folder" showed a folder, because Plasma takes a general icon from the NozaOS set before a specific one from Breeze. The build now links 434 such Breeze icons back in (`build_files/tweaks.sh`). Drawing more icons is still open |
| 3f | Taskbar clock text size | **Asked for by the user 2026-12-23**, with a screenshot of the clock's font dialog on the X280: the default text of the taskbar clock is Inter Regular, 8 points, instead of a size the clock picks from the taskbar's height. New accounts get it from the taskbar layout; existing accounts through the once-per-account step (9g), unless they have already chosen a font. **Built 2026-12-23.** Seen on the X280: with its clock put back to the old automatic size, the once-per-account step set Inter 8 again, and a second run changed nothing. The default for new accounts (`layout.js`) is seen in the boot test: its check passes on a fresh account |

## 4. Files and Task Manager

| Id | What | Notes |
| --- | --- | --- |
| 4a | Files sidebar | **Done 2026-12-23, seen on the X280:** the drives group is named "This PC" with a bar for used space, and Trash is "Recycle Bin". A nameless, 100% full entry for the read-only system image is hidden for new accounts. Music, Videos, Network and the Recent group stay: Files puts them back on first start. **Found 2026-12-23 in the boot test:** on a new account the nameless drive was back. The sidebar file new accounts get began with a comment; KDE then wrote a second `<?xml` line into the file, which broke it for good, so every program fell back to the default sidebar and nothing changed in it was kept. Fixed: the file has no comment, accounts that have the broken file get it replaced once, and the boot test checks that the file is sound and hides the system image. **Seen 2026-12-23 in the boot test of the next image:** the new check passes, and the Files window check passes again |
| 4b | "This PC" desktop icon | **Done 2026-12-23, seen on the X280:** it opens a This PC window (`org.nozaos.thispc`) with the six folders and the drives, each with a bar and "207 GB free of 221 GB". Also in the start menu. Open: nobody has clicked a tile yet; a second drive and a USB stick are untried |
| 4c | Files toolbar | Looked at on the X280 2026-12-23: back, forward, view switch, address bar, split and search are there as KDE ships them. Not compared with the mockup button by button |
| 4d | Drive names | **Done 2026-12-23, seen on the X280:** the system disk is named "NozaOS" at start-up if it has no name (it showed as "238.0 GiB Internal Drive"). Other drives show their own name, or "Local disk" / "USB drive" in This PC |
| 4e | Task Manager front page | **Done 2026-12-23, seen on the X280:** an "Apps" page with CPU, Memory and Disk cards and live graphs above the list of apps |

## 5. Settings

| Id | What | Notes |
| --- | --- | --- |
| 5a | Missing groups | The mockup's sidebar also has Accounts, Gaming, Windows apps and Update. None is shipped as a NozaOS group yet. Checked 2026-12-23: KDE's Settings only lists pages that are compiled plug-ins, and each plug-in names its own group, so new groups and pages need compiled code. **Done 2026-12-23, seen on the X280:** the image build has a compile stage (`settings_pages/`) and all four groups are in. Accounts shows who is signed in and leads to KDE's pages for users, the sign-in screen, locking and online accounts, which stay listed in their old groups as well. Gaming leads to Steam and the controller page |
| 5b | Update page | **Done 2026-12-23, seen on the X280:** "NozaOS Update" shows the version in use and the one waiting, with Restart now, Check for updates and Go back. Open: the buttons have not been pressed yet (2d covers a real update and going back); KDE's own "Software Update" page is still listed under System |
| 5c | Windows apps page | **Done 2026-12-23, seen on the X280:** says whether Wine and Bottles are in place, opens Bottles, runs a chosen .exe or .msi, leads to Default apps, and says plainly that not everything runs. Open: the buttons have not been pressed yet |
| 5d | A Settings app of NozaOS's own | **Large.** A new program that shows KDE's settings pages inside the mockup's layout (sidebar plus cards). It is compiled code, so the build needs a compile step it does not have today. **Built 2026-12-23, seen on the X280 by keyboard, not the default.** `settings_app/` (`nozaos-settings`): the mockup's sidebar and cards in the desktop's colours, 13 groups and 51 cards with every other KDE page under "More settings", a search box, each page opened inside the window with Apply, Reset and Defaults, one window per account, in Vietnamese. It is in the image but hidden from the menu, and Win+I still opens KDE's Settings. Its five checks pass on a booted image (boot test and both install tests). **A pass with the mouse, 2026-12-24, on the X280 in Vietnamese: all of it worked.** Clicking a group in the sidebar, the highlight under the pointer on a card, opening a page by its card, a drop-down list inside a page, the back arrow with a change not applied (it asks: Apply, Discard changes, Cancel; Discard went back and changed nothing), the breadcrumb, the wheel on a long list of cards, the search box with its clear button, "More settings" and a page in it, and the window's own close button. Seen there too: some pages under "More settings" have English names and texts (Animations, Audio CDs, Day-Night Cycle): they are KDE's pages without a Vietnamese translation yet. Before it takes over: a page that asks for the administrator's password, the doubled page titles (still there: the breadcrumb and the page's own heading), and everything that calls KDE's Settings by name |

## 6. Keyboard shortcuts

Only Ctrl+Shift+Esc is set by NozaOS and checked in the boot test. The Windows key opens
the start menu.

| Id | What | Notes |
| --- | --- | --- |
| 6a | Check the shortcuts Plasma is believed to provide already | **Done 2026-12-23 on the X280:** Win+E, Win+I, Win+D, Win+L, Win+V, Win+Shift+S, PrtSc, Win+arrows, Alt+Tab, Win+. and Ctrl+Alt+Del are all bound |
| 6b | Check, and set where missing | **Done 2026-12-23:** Win+R and Win+S open the run and search box, Win+Tab shows all windows. The X280's shortcut service confirms the bindings; nobody has pressed the keys yet. Win+X has no counterpart and is left out |
| 6c | A boot-test check for each shortcut | **Done 2026-12-23, seen in the boot test:** the checks ask the shortcut service what each key runs (seven keys), and the test presses Win+R, Win+E, Win+I and Win+Tab for real; the screenshots show the run box, Files, Settings and the view of all windows, and two checks confirm that Files and Settings opened. The install test presses Win+E and Win+I too |

## 7. Windows apps and ecosystem

| Id | What | Notes |
| --- | --- | --- |
| 7a | Office suite | **Done 2026-12-23, seen on the X280:** LibreOffice is installed in the background on a new system (811 MB on disk) and Word and Excel files open with it. **Built, not yet seen:** fonts with the widths of Calibri and Cambria (Carlito, Caladea); the X280 showed those in Noto, which shifts layouts. A check is added. To undo the preinstall, remove its entry from `nozaos.preinstall` |
| 7b | Games | **Built 2026-12-23:** a "Games" entry in the start menu opens Steam, or offers to get it from the Store. Steam is not preinstalled: it is not free software, so installing it is left to the user. **Clicked on the X280, 2026-12-24:** typed "game" in the start menu, clicked "Trò chơi"; the question came up in Vietnamese (Steam is not installed, games with anti-cheat inside Windows will not work, open its page in the Store?), and "Mở Cửa hàng" opened the Store on Steam's page with its install button. Steam was not installed. Open: no game has been run (2g) |
| 7c | Mail | **Done 2026-12-23, seen on the X280:** Thunderbird is installed in the background on a new system (336 MB) and opens mail links. Not pinned to the taskbar: a pin for an app that is still downloading shows as a blank icon |
| 7d | Microsoft 365 and OneDrive | Web apps installed as desktop apps, a OneDrive entry in Files, Edge offered in the Store |
| 7e | Windows app test list | **Written 2026-12-23:** `docs/windows-app-tests.md` lists 22 apps and games with how to test each. No row has been run: each needs an installer downloaded onto the test PC, which waits for the user's go-ahead |
| 7f | A real installer end to end | Double-click a real `setup.exe`, install, find the app in the start menu, see it in Task Manager |
| 7g | Windows drives | **Partly done 2026-12-23:** on the X280 a small NTFS disk image was opened through the same service Files uses and files were written to it. Still to do with real drives: an NTFS USB drive opened from Files, and a BitLocker drive |
| 7h | Review the SELinux rule added for Wine | `usr/share/nozaos/selinux/nozaos-wine.cil` is broader than ideal. Narrow it, or drop it once Fedora's policy handles this case |
| 7i | Tips page on what will not run | **Built 2026-12-23:** Tips said nothing about it; its "Windows apps" card now says that games with Windows-level anti-cheat and some large office and design suites do not run, and the Settings page says the same. Tips opens on the X280 (titled "NozaOS Tips" now); the card itself is on a later page that has not been paged to |
| 7j | Desktop Office and Adobe through a hidden Windows VM (WinApps) | Later and optional. The user needs their own Windows licence |

## 8. Built-in AI

**Rewritten 2026-12-23** from the user's roadmap (`NozaOS_AI_Native_Implementation_Roadmap.docx`)
and the review of it. The user paused the section that day, then said "do everything in
the change list": **the first stage is built and seen on the X280.** How the desktop talks
to the core is in [docs/ai-interface.md](docs/ai-interface.md).

Decided by the user on 2026-12-23:

- The first AI release is for **everyday Windows switchers**: the assistant and PC
  check-ups come first, the hub for coding agents last.
- **No local model in the first stage.** The X280 is not strong enough; local AI is added
  later. Until then the model runs at an online provider or on another computer on the
  network.

Rules for every item here:

- **Nothing leaves the PC** until the user has set up a provider in Settings > AI.
- **A model never gets unrestricted administrator rights.** Changes go through a fixed
  list of actions, ask first in a dialog NozaOS draws, and are logged. **Changed by the
  user on 2026-12-24:** a small change to the person's own settings (theme, Night Light,
  volume, mute) is made without the question. **Changed again by the user on 2026-12-24
  (section 14):** how much is asked follows the level of control the person chose in
  Settings > AI. A new account is at level 2, where downloading updates and restarting a
  service ask; levels 3 and 4 ask nothing and take the person's password to switch on.
- **Text the assistant reads is not an instruction:** web pages, files, logs and
  screenshots can hold text aimed at the model.
- **The core stays free of desktop code** (plain Python behind one interface), so that a
  local model, another desktop or another distribution can be added without a rebuild.
- Screens use the system's light and dark themes; no web page inside a window.

### First stage

Each item ends in something seen on the X280.

| Id | What | Size | Done when |
| --- | --- | --- | --- |
| 8a | **AI core and Settings > AI.** A per-user service with one provider interface (OpenAI-compatible), settings, keys kept in KDE Wallet, history and logging; a command-line client for testing; a Settings page with a provider or another computer's address, a key field, a Test button and an off switch | Medium | **Done 2026-12-23, seen on the X280:** the service (`org.nozaos.AI`, plain Python in `/usr/lib/nozaos-ai`) starts on first use and stops when idle; `nozaos-ai` sets it up, tests it and asks questions; Settings > AI found the other computer's six models, tested one ("It works") and saved and removed a key through KDE Wallet. The model was the Mac Studio's, reached through a private tunnel. **Open:** an online provider with a real key has not been tried; the page was driven without real mouse and keyboard |
| 8b | **Assistant.** A taskbar button that opens a chat panel; answers stream in; light and dark; a clear "not set up yet" state that leads to Settings > AI | Medium | **Done 2026-12-23, seen on the X280:** the button sits after search and Win+C opens the panel; a real question was answered with the text arriving as it was written; "not set up yet", errors, a lost service, Stop and New chat were seen against a stand-in. Pictures in an answer are never fetched, so text the model has read cannot leak data through a web address. Existing accounts get the button once, at login. **Open:** nobody has typed into it or clicked it by hand yet |
| 8c | **PC check-ups, read-only.** Slow PC, Wi-Fi, disk space, crashed app, update status, written as ordinary code. They show their findings in plain words with no model; with one, the assistant explains them. The first time, the user sees what would be sent to the provider | Medium | **Done 2026-12-23, seen on the X280:** all five ran with no model, from the panel and from `nozaos-ai checkup`; with a model the assistant explained Slow PC and Disk space, and ran the Wi-Fi check-up itself when asked why Wi-Fi drops. Findings are sent only after the user has seen them and agreed (a box shows exactly what would be sent) |
| 8d | **Actions and permission broker.** The assistant can open apps, change the user's own settings and find files. Changes ask first and can be undone; administrator actions go through a small helper with a fixed list and the system's password dialog; every action is logged | Large | **Done 2026-12-23, seen on the X280:** asked for the dark theme, the assistant asked first; "no" changed nothing, "yes" switched the theme, Undo put it back, and all three are in the activity log. It opened Files and read the volume without asking. Asked to restart printing, the system's password dialog came up; cancelled, nothing was restarted. Tests prove that an action outside the list is refused, that nothing changes without a yes, and that the helper refuses everything but its three services. **Open:** the password dialog showed the system's generic wording on the X280, because files copied to a running PC are not seen by its permission service; the boot test checks NozaOS's own rule on a real image. Actions today: open an app or a Settings page, find files, read and set theme, Night Light, volume and mute, download updates, restart the network, Bluetooth or printing service |
| 8e | **Skills.** `nozaos-system`, `nozaos-settings`, `nozaos-diagnose`, `nozaos-update` as documented text files under `/usr/share/nozaos/skills/` and a per-user folder | Small | **Done 2026-12-23, seen on the X280:** the four files are in; `nozaos-system` goes into every conversation and the others are read when needed. Asked about screenshots and about going back after an update, the assistant answered with NozaOS's names, shortcuts and Settings pages. Left out of the skills because nobody has seen them work here: starting the previous version from the boot menu, and moving a PC to the stable channel |
| 8f | **Tests on every build.** The boot test gets a stand-in model server, so the assistant, the check-ups and the permission checks run with no graphics card and no provider. Built together with 8a to 8d, not after them | With each item | **Done 2026-12-23, seen in the boot test** (run 51232025938, image `c095fd1`: all 15 AI checks pass; 66 of 67 checks pass, the one failure being Wine on a test disk that had run full, since enlarged)**:** 239 unit tests against a stand-in model run with every push. The boot test's helper plays the same stand-in, and 15 new checks use it on a started image: off and silent until set up, the check-ups, the skills, a refused change, a refused unlisted action, an allowed change and its undo, the helper's rule, the Settings page and the taskbar button |

A consequence the user has accepted for this stage: an everyday user has no API key, so
the assistant answers only after a provider is set up. The check-ups in 8c are useful
without one.

### Later, in this order unless the user says otherwise

| Id | What | Waits for |
| --- | --- | --- |
| 8g | **Voice.** Push-to-talk and spoken answers, Vietnamese and English | Speech recognition is a local model too, so the X280 has the same problem as with a local LLM: an online speech service or a stronger PC. **2026-12-24: not started, and why.** The owner's AI service (Claude) has no speech interface; voice needs either a second online service with its own key, or a speech model on the PC (the Nvidia PC, with 8i). **2026-12-28, looked up for that PC:** Fedora's `whisper-cpp` is built for AMD cards only, so it cannot use this one; whisper.cpp's own Vulkan build can (a container of 236 MB). The larger fast model (large-v3-turbo) is 1.6 GB; a Vietnamese voice for Piper is 63 MB. **Measured 2026-12-28 on the RTX 5060 Ti, with sentences read by a computer voice (the PC has no microphone plugged in, so no real person yet):** the container runs on the card through CDI and hears a sentence in 0.2 to 0.3 seconds, finds the language by itself (40 of 40), and takes about 2 GB of the card. English: 61 of 61 words right, 55 of 61 with noise. Vietnamese, 20 sentences: 14 word for word and 95% of the words right in clear speech, about 83% with noise, once half a second of silence comes before the speech and the model gets a list of everyday words (settings, disk, VLC, Bluetooth) and a wider search. **Without those it makes up whole sentences** ("Hãy subscribe cho kênh...") from short or noisy Vietnamese. Piper reads a Vietnamese answer in 0.4 to 0.8 seconds without the card. Spoken question to spoken answer, with the assistant doing the job: 1.4 to 2.5 seconds in English, 1.8 to 2.9 in Vietnamese. The voice's settings file has five entries of two letters that this Piper stops on; they have to be left out. **Built 2026-12-29, only for the Nvidia version on a card with 8 GB or more** (the owner's word); on every other PC nothing of it is shown. Settings > AI > "Talking to the assistant" downloads what it needs once (1.7 GB). Then hold **Win+H** or the microphone button and let go (a short tap listens until the next press). The words wait in the field for Enter; switches for "send at once" and "read answers aloud" are off at first. The recogniser is whisper.cpp 1.9.6, compiled in the build, a service of its own that ends after ten quiet minutes; sound stays in memory, a minute at most. Made-up sentences are dropped. On cards under 12 GB the two models take turns. **Seen working on the Nvidia PC with recorded sentences through a virtual microphone:** 7 of 7 in English and 6 of 7 in Vietnamese word for word, 0.6 and 1.1 seconds after letting go; key, button, tap, a Vietnamese command carried out, an answer read aloud. Both models together take 9.5 GB; taking turns (tried by pretending the card is small) the next answer took 5 seconds. **To do:** a real person at the microphone; the recogniser from NozaOS's own build on that PC (the tries used the ready-made container's); a better English voice than espeak (a download, ask first); a real 8 GB card |
| 8h | **Screen help.** "Explain what is on my screen", asking before each capture; text read from images on the PC | An online vision model works; local needs a stronger PC **Built 2026-12-24, the online way.** A tenth action, `look_at_screen`: one picture of the whole screen, shown to the model for that answer only and kept nowhere (not in the history, the log or a file). It is asked each time at levels 1 and 2 ("Let the assistant see your screen?", saying that the picture goes to the AI service); at levels 3 and 4 nothing is asked, which is what those levels are, so "asking before each capture" holds for the default and below. The panel steps aside for the moment of the picture. **Seen on the X280** with the owner's model, in Vietnamese: asked "cua so nay la gi vay?" over the Updates page, the question appeared, "Cho phép" was pressed, the panel went away and came back, and the answer described the Updates page including text the panel had been covering; the note "Đã xem màn hình." under the answer. A first try, before the taskbar had been restarted, showed why stepping aside matters: the answer described the assistant's own panel. Two chats on the owner's key. **Checks:** three on a booted system (a missing yes takes no picture; a JPEG can be taken; Vietnamese), unit tests in `tests/ai/test_screen.py`, two new score questions. **Not built:** reading the text of a picture on the PC itself (no service), which needs a text-recognition package and its language files in the image. Each look shows in Recent activity in Settings > AI as "Xem màn hình" with the person's yes or no (seen). **Not seen:** a model that cannot take pictures; the question in English |
| 8i | **Local AI.** Ollama (a Fedora 45 package) in the image, off by default; a model picked to fit the PC; download and remove from Settings > AI | A PC with more memory, ideally with a graphics card (2f). **2026-12-23: the user's Nvidia PC makes this possible.** First step done in the build: Ollama and its Vulkan part for graphics cards are in both versions of the image, switched off, with no model. Next, on that PC: see whether Fedora's Ollama uses the card (if not, Ollama's own build), then a "This PC" choice in Settings > AI that starts it and fetches a model that fits. **Measured 2026-12-28 on the RTX 5060 Ti (16 GB):** Fedora's Ollama 0.24 does use the card, through Vulkan. `qwen3:4b-instruct` writes about 100 tokens a second and `qwen3:8b` about 64, both read about 3,000 to 4,000 a second, and both fit on the card together with some 5 GB left. **Found: as shipped it cannot serve the assistant.** Ollama gives a card under 24 GB 4096 tokens per conversation, and when one runs over, it stops answering for good (card at 0%, the next question hangs too). With `OLLAMA_CONTEXT_LENGTH=16384` the same question is answered at full speed; `OLLAMA_KV_CACHE_TYPE=q8_0` saves memory at the same speed. Set on that PC by hand (`/etc/systemd/system/ollama.service.d/nozaos-local-ai.conf`). **To do:** (1) ship that setting in the image, with a check that a conversation of more than 4096 tokens is answered; (2) the "This PC" choice in Settings > AI; (3) let the assistant leave out the model's thinking step for everyday requests: `qwen3:8b` then answers in 3 to 4 seconds instead of 15 to 95 (four questions at once), and on the same questions scores about the same at level 1 (32 and 29 right, with thinking 33 and 29, of 36 English and 33 Vietnamese) but worse at level 4 (24 and 23, with thinking 28 and 26, of 32 and 29); the run was cut short when the PC went to sleep and was repeated (below); (4) keep a PC awake while it works on a local model. **The model to use, measured 2026-12-28 without the thinking step** (right answers at level 1 English, Vietnamese; level 4 English, Vietnamese): `qwen3:4b-instruct` 54 and 49 of 60, 30 and 28 of 38; `qwen3:8b` 55 and 53, 30 and 30; **`qwen3.5:9b` 57 and 57, 37 and 36.** It writes about 63 to 67 tokens a second, takes about 6 GB of the card (9.6 GB with speech recognition), and can look at a picture (two of the project's own screenshots read rightly, for 8h). On the real desktop it did 10 of 10 small jobs in English and Vietnamese in 1 to 2 seconds each, `qwen3:8b` 10 of 10, `qwen3:4b-instruct` 8 of 10 (it said Night Light was off and it was not). **It needs Ollama 0.30 or newer; Fedora has 0.24.** Ollama 0.40.26 was tried from a folder; Nvidia's own library (CUDA) is no faster than Vulkan there, so a newer Ollama with Vulkan alone is enough. More to do: (5) a newer Ollama in the image; (6) both older models write `~Desktop/x` for `~/Desktop/x`, and `write_file` then makes a folder called `~Desktop`: read it as the person's Desktop (`actions.py` or `free.py`, the owner's word needed for the first). **"This PC" built 2026-12-28:** Settings > AI has the choice between the online service and the other computer, with one button, **Download and use**. (1), (2), (3), (4) and (5) above are in it: Ollama 0.40.26 from its makers' release by checksum (100 MB, the parts for one maker's cards left out; Fedora's package is gone), a service of the person's own that is started when needed and listens on this PC only, conversations of 16384 tokens (32768 on a card of 12 GB or more), no thinking step, the PC kept awake while it downloads or answers. Offered only with a card of 8 GB or more; any other PC is told why not. The online service, its address and its key are kept for going back, and the key is not sent to the model here. Still open: (6), and at levels 1 and 2 the question before a picture of the screen says that it goes to "your AI service", which is not so with this choice (both in `actions.py`, the owner's); a smaller model for weaker cards; AMD cards are offered it but none has been tried |
| 8j | **Agent hub** for coding agents: install from the maker on request, open in a terminal, connect NozaOS's tools and skills. Two agents first | 8d and 8e **Built 2026-12-24, as far as it goes without installing an agent.** Two agents: Claude Code and Codex. Settings > AI has a section "Coding agents" (and `nozaos-ai agents`): Install, Open, Connect, Disconnect. Install opens a terminal that says whose program it is, shows the maker's own install command and waits for Enter; nothing is fetched before that. Connect gives the agent NozaOS's tools through a tools server (`nozaos-ai tools-server`, Model Context Protocol) that offers only the six actions that look things up, through the same broker and log, and refuses every change at every level; Claude Code also gets the four NozaOS guides as skills. **Seen on the X280:** the section in Vietnamese with both agents "not installed"; Install pressed for one, the terminal showed the notice and the command in Vietnamese and waited, and was closed without Enter (nothing was installed); the tools server spoken to by hand: it listed six tools, ran a disk check-up, refused `set_setting`, and both showed in Recent activity; connect and disconnect on a stand-in program in a throwaway folder wrote and removed Codex's section. **Checks:** four on a booted system, unit tests in `tests/ai/test_agents.py`. **Not seen:** a real agent installed, opened, connected and using the tools (installing one downloads its maker's installer and needs an account: the owner's step); the Open and Connect buttons with a real agent; the section in English. **To know:** an agent's own edits and commands do not pass the assistant's level or log; the page says so |
| 8k | **Spoken words go off by themselves, and can be corrected.** What was said is sent the moment the button is let go; a button under it, **Not what I said**, brings the words back to be corrected or said again | 8g. Asked for by the owner on 2026-12-29. **Plan:** (1) "send as soon as I let go" is on from the start, the switch stays; (2) the button stops the answer, puts the words in the box, all selected: type, or hold the button and say it again; (3) when the corrected words are sent, NozaOS itself puts back what the misheard ones changed, where that can be done, and says what could not; (4) the misheard sentence leaves the conversation, so that the model is not led by it; (5) words the recogniser was not sure of wait in the box instead of being sent, if its own measure of that turns out to be of use; (6) tried on the Nvidia PC in both languages **Built and tried 2026-12-29, on main since 2026-12-29.** |
| 8l | **The best model for the card.** Newer and larger models than `qwen3.5:9b`, measured on the RTX 5060 Ti beside speech recognition | 8i. Asked for by the owner on 2026-12-29. **Plan:** (1) candidates that fit 16 GB, or that can leave part of themselves in the PC's 62 GB of memory; (2) the assistant's exam at level 4 and level 1 in both languages with the settings a PC uses, with the seconds per answer and the memory taken; those that lose clearly are dropped early; (3) the two best three times over, and small jobs on the real desktop; (4) the winner in "This PC" if it is clearly better, by the size of the card; (5) the whole assistant tested with it: settings, files, apps, check-ups, commands, talking, correcting; (6) the other models removed from the PC **Built and tried 2026-12-29, on main since 2026-12-29.** |

### Open, with the default that will be used

| What | Default |
| --- | --- |
| Providers shown by name in Settings > AI | **Decided 2026-12-24:** the online service is picked from a list (Claude, OpenAI, Gemini, OpenRouter, Another service); see the log |
| Look | The system themes with the existing blue, not the roadmap's navy and violet |
| Names | "NozaOS Assistant" and "Settings > AI" |
| Testing against the Mac Studio's Ollama | Yes, but ask the user before switching Ollama on the Mac to accept connections from the network |

### Not planned for now

The roadmap's multi-agent orchestrator, a skill marketplace, an always-listening wake
word, dictation into any text field, Nvidia acceleration (waits for an Nvidia PC), and
the AI core as a product of its own.

## 9. Release

| Id | What | Notes |
| --- | --- | --- |
| 9a | A lasting ISO download | The ISO built on 2026-12-22 leaves GitHub after 14 days (about 2027-01-05). GitHub Releases take at most 2 GB a file and the ISO is 5.9 GB, so it needs storage of its own, with the link and checksum on nozaos.com |
| 9b | Version numbers and release notes | **Done 2026-12-23, seen in the boot test** (the boot menu and login prompt say "NozaOS 0.1", and the check for it passes)**:** the system names itself "NozaOS 0.1" (`build_files/version`) instead of "NozaOS 45"; Fedora's number stays only where tools need it. Settings > Update shows it with the build date (seen on the X280, which still says 45 until it updates). Release notes are in `CHANGELOG.md`. The number 0.1 is a first choice; change the file to change it |
| 9c | `stable` and `testing` channels | **Built 2026-12-23, not yet run:** `latest` is the testing channel (every build); the "Promote to stable" workflow gives a signed build the tag `stable`. **Left for the user:** the first promotion, because it declares a build fit for everyone. After it, one line in `disk_config/iso.toml` moves new installs from `latest` to `stable` |
| 9d | Build the ISO with each release | **Built 2026-12-23, not yet run:** promoting a build to stable starts the Installer ISO workflow |
| 9e | User guide | **Written 2026-12-23:** `docs/user-guide.md` covers the stick (Windows, Mac, Linux), installing, first steps, Windows programs, updates and common questions, and says what is untested. Open: nobody has followed it start to finish; the Windows steps (Rufus) are not tried; the website is not touched |
| 9f | Trademark search for the name and logo | Recommended before more is invested in them |
| 9g | Changes to defaults for existing accounts | **Built 2026-12-23, tried on the X280 against a copy of its account's original settings:** a step at login applies changed defaults once per account and skips anything the user has changed. First three steps: the This PC icon, the hidden system-image drive, Win+Tab. Not yet seen at a real login. A changed taskbar layout is not covered yet |
| 9h | Move to each new Fedora release | The base is pinned to Fedora 45; about every six months |

## 10. Housekeeping

| Id | What | Notes |
| --- | --- | --- |
| 10a | Back up `cosign.key` | **For the user.** Without it, no update can be signed in a way installed systems accept |
| 10b | Open pull request [hungnv26/nozaos#1](https://github.com/hungnv26/nozaos/pull/1) | Dependabot's update to the ISO builder action, open since 2026-12-22. Run the Installer ISO workflow on it before merging |
| 10c | Keep the USB writing script | **Built 2026-12-23:** `tools/write-usb.sh` takes the ISO and the stick, writes only to external removable disks up to 256 GB, and asks for the disk's name to be typed. Its listing mode is tried (it does not offer the Mac's external SSD); the writing path gets its first use when the stick is next rewritten |
| 10d | Remove the password-free administrator rule from the X280 when testing is over | Added 2026-12-23 at the user's choice so that changes can be copied over unattended. On the X280: `sudo rm /etc/sudoers.d/nozaos-test-pc` |
| 10e | The job that marks a start-up as good must not fail | **Fixed 2026-12-24; seen on the X280 and in the boot test of the built image (`f6a9c1b`: 114 of 114 checks passed, both new ones among them).** `grub-boot-success.service` failed two minutes into every session ("Read-only file system"): it writes into the boot folder, which is read-only on a system set up by the NozaOS installer, and the boot menu in use does not read the mark. The job now runs only where the boot folder can be written. Two new checks on a booted system: no job of the signed-in user has failed, and this job does not fail when started |

## 11. Vietnamese

Asked for by the user on 2026-12-23: the interface in Vietnamese. English stays the
default; Vietnamese is a choice made in the installer or in Settings > Region & Language.

**Where it stood on 2026-12-23**, seen by opening Settings, Files and Settings > AI in
Vietnamese on the X280 (`output/x280/vi-*.png`): Files is mostly Vietnamese; Settings is a
mix; the NozaOS pages, the start menu, the assistant, the check-ups and the app names are
English only; the NozaOS renames ("Files", "This PC", "Recycle Bin") are lost. KDE's
Vietnamese has 391 translation files against 620 for French: the lock screen, the display,
sound and Bluetooth pages, Gwenview, the calculator and Ark are among the missing.
Firefox's Vietnamese pack and a font that shows Vietnamese (Inter) are in the image.

| Id | What | Notes |
| --- | --- | --- |
| 11a | **A language choice that works.** The desktop's language order follows the user's choice instead of being fixed to English; the Vietnamese spelling dictionary; LibreOffice and Thunderbird fetch their Vietnamese parts | **Done in the files, seen on the X280.** `/etc/xdg/plasma-localerc` (English for everyone) is gone; `plasma-workspace/env/nozaos-language.sh` puts the NozaOS names first only for an English choice. `hunspell-vi` is in the image; Flatpak is told to fetch Vietnamese for every app. Not seen yet: LibreOffice's menus in Vietnamese after its language part arrives |
| 11b | **Vietnamese typing.** Unikey with Telex and VNI, switched on when Vietnamese is chosen, with a taskbar indicator | **Seen working on the X280** with real key presses: `tieengs Vieetj` gives "tiếng Việt", English words stay whole, Ctrl+Space switches. Fcitx 5 and Unikey are in the image; an account in Vietnamese gets them switched on at its first sign-in (`nozaos-user-updates`), an account in English keeps the on-screen keyboard. The start menu searches on the word still being typed. Not tried: Firefox and GTK apps; VNI is a choice in Unikey's settings, not tried |
| 11c | **A word list.** One page of agreed terms, following the words Vietnamese Windows users know ("Cài đặt", "Thùng rác", "Máy tính này") | **Done:** `translations/vi/WORDS.md`, read and approved by the user on 2026-12-23 as it stands ("the list is good"): "Máy tính này", "Máy tính" for the calculator, "bàn làm việc" for the desktop, and KDE's own words inside KDE's programs. The 12,000 texts written from it have not been read line by line |
| 11d | **NozaOS's own text.** Translation files in the repo, built into the image: start menu, taskbar, Settings pages, assistant, check-ups, the questions before a change, app names and the renames | **Done, seen on the X280** (`output/x280/vi2-*.png`): 402 texts in `translations/vi/own/`, the names in `translations/vi/names/`, `Name[vi]` on every launcher, desktop icon, Settings group and page. The assistant's core answers in Vietnamese and finds apps by either name; its guides stay in English and the model is told to answer in Vietnamese. With the small test model a Vietnamese question got a poor answer (it opened Files when asked about disk space): to be tried again with a larger model |
| 11e | **KDE's gaps, most visible first:** lock screen, display, sound, Bluetooth, power, then the small apps | **Done for 258 programs: 12,107 texts** in `translations/vi/kde/`, written by the assistant and not yet read by a Vietnamese speaker. KDE's own translation wins wherever it has one. Also 280 texts in Qt's own format (`translations/vi/qt/`: the search box, the menu of a text field, standard buttons, drive names). **2026-12-24:** the names of the Settings pages and groups too, seen on the X280 (`build_files/pages.py`). **Stays in English:** most of Qt's own texts (printing, colour and font dialogs). Could be offered to KDE's Vietnamese team |
| 11f | **Login screen and installer** checked in Vietnamese; what is NozaOS's is fixed | **Partly.** The login screen, lock screen and first-run wizard have their Vietnamese texts (11e) and take the language the installer set; the installer asks for the language. The boot test's last start now sets the system to Vietnamese and takes screenshots of the login screen and desktop. **The installer, 2026-12-24:** it had 90 of 1,335 texts in Vietnamese; 739 were added. The installer walkthrough went through a whole install in Vietnamese (run 51530826454). **Not seen yet:** the first-run wizard, which in English still says "Plasma Desktop" because the NozaOS names reach a signed-in session only. **2026-12-23, on a booted image:** the desktop, start menu and app names were seen in Vietnamese after the system was set to it; the login screen stayed English. Cause found: the login screen is a session of its own that writes the language of its first start into its settings and keeps to it. Fixed with a program that runs before the login screen at every start (`nozaos-login-language`) and a check; **seen the same day** on a booted image: the login screen says "Thứ Tư, 23 tháng 12, 2026" |
| 11g | **Kept from slipping.** The lint fails when a NozaOS text has no Vietnamese; the boot test shows the desktop in Vietnamese, takes screenshots and checks a few titles | **Done.** `tools/translations.py check` runs in the lint (every text translated, placeholders and tags intact, own texts in step with the programs, every launcher and page named), with tests for the tools in `tests/translations`. The boot test has eight Vietnamese checks and a third start in Vietnamese |
| 11h | **User guide in Vietnamese** | **Written:** `docs/user-guide.vi.md`; the English guide has a Vietnamese section |

## 12. A loop that improves NozaOS

Asked for by the user on 2026-12-23: "I want it to have Recursive Self improvement
capability". What that can mean for an operating system, said plainly: NozaOS cannot make
its AI model cleverer, because the model comes from the service or local model the user
picks. It can have a loop that finds its own defects, proposes fixes, proves them with
tests and ships them, where **every fix also adds to the tests that judge the next fix**.
That last part is what makes it compound.

**What exists already:** images that build the same way every time, the lint, the boot
test, the install test, signed updates with a way back, a fast copy to a test PC, the
assistant's fixed action list with a permission broker, and skills kept as text. **What is
missing:** a measure of how good the assistant is, any signal from a PC that something
went wrong, test PCs that run by themselves, an agent that works without being asked, and
a second release channel.

**Rules for every stage.** These are held by GitHub's settings and by code, not by good
intentions:

- A person approves every merge and every release. No automatic merging unless the user
  asks for it, item class by item class (12g).
- The agent cannot change: the signing key or policy, the assistant's action list and
  permission broker, what PCs report, its own budget, its own approval rules, or this list.
- Images stay signed and every update can be undone.
- Nothing leaves a PC unless its owner switched that on, and the owner sees what is sent.
- A check is never removed or weakened without a stated reason and the user's yes.
- The on-PC assistant never changes system files. The system is a read-only image, which
  is what makes this safe to promise.

| Id | What | How it is seen working | Needs from the user |
| --- | --- | --- | --- |
| 12a | **Measure the assistant.** A fixed set of questions in English and Vietnamese, each with the action or check-up a good answer leads to, and questions that must lead to no action. `tools/assistant-eval.py` asks a real model through the AI core with the actions recorded instead of carried out, and writes a score per language and kind of question. First entry: "đĩa của tôi còn bao nhiêu chỗ trống", which the small test model answered by opening Files (11d). Used two ways: to pick the model for a PC (8i), and as a gate, where a change to the assistant's rules, skills or action descriptions must not lower the score. **State 2026-12-23: done as far as the row asks.** 54 questions in each language (`tests/ai/eval/`), the tool, a page on how to use it (`docs/assistant-eval.md`) and the first scores, with the Mac's models: the small one (`qwen3:4b-instruct`) scored 88.9% in English and 77.8% in Vietnamese; a clearer description of the check-up action and one more rule raised that to 94.4% and 87.0%; the larger one (`qwen3:8b`) started at 96.3% and 83.3%. The disk question of 11d now runs the disk check-up. Not done: the gate is a command a person runs, not yet a step that stops a pull request | A first score for the current model in both languages is on record, and one change to the rules or skills is shown to raise the Vietnamese score without lowering the English one | Nothing |
| 12b | **Learn on the PC.** "Helped" and "Did not help" under each answer and check-up, kept on the PC. When a fix helped, the assistant keeps a short note (the problem, what worked on this PC) and looks notes up the way it looks up skills. Settings > AI lists the notes, removes them one by one and has one switch for the lot. A note is reference text: it cannot add an action or skip a question. **State 2026-12-23: built, seen on the X280 with a real model.** "Helped" on a check-up's explanation wrote a short note on the PC; a later, related question showed "looked at a note from earlier" under the answer; with the switch off no note is read or written; Settings > AI lists the notes with Remove; the taskbar panel shows the two buttons. A note is read as information: the boot test now plants a note that gives orders and checks that the question is still asked. Not measured: whether a problem is solved faster the second time | On the X280: a problem solved once is solved faster the second time with the note in use; with the switch off no note is written or read | Nothing |
| 12c | **A nightly run on real PCs.** The X280 and the Nvidia PC fetch the newest image, restart, sign in to a test account by themselves, run the checks (`vm-checks.sh pc`, made independent of the language) plus hardware checks a virtual machine cannot do: sleep and wake, Wi-Fi back after wake, the graphics driver in use, sound, start-up time, new errors in the log. Once a week the run also goes back to the previous version and returns. Driven from the Mac at first, so that no key sits on a test PC; a failure opens an issue with the log. **State 2026-12-23: the script exists and ran twice on the X280 by hand** (`tools/nightly.sh`, `docs/nightly.md`): 83 checks passed, 6 failed (checks newer than the image installed there); sleep and wake, network and graphics after waking, sound and start-up time passed. `vm-checks.sh` is independent of the account's language. Not tried: `--update`, `--go-back` and `--issue`, a second PC, a schedule, an image broken on purpose | Seven nights of results in a row for each PC, and an image broken on purpose is caught | A test account that signs in by itself on both PCs (its password is the user's to set); the Nvidia PC installed and set up for key login as the X280 was; both PCs left on at night |
| 12d | **An agent that maintains the repo.** Started every day and by a failed run. It reads failed builds and tests with their screenshots, open issues, the nightly results (12c), the score (12a), and what changed upstream (a new base image, a Fedora or KDE release, new KDE Vietnamese that makes `translations/vi/kde` entries unneeded). For each problem it opens one pull request: the fix, a new check that would have caught it, and a line for this file. It works from a rules file in the repo (`AGENTS.md`: done means seen working, the legal line, the fixed rules above). A pull request gets its own image under a throwaway tag and its own boot test before anyone reads it. Protected files need the user's own review (`CODEOWNERS`); the agent's access lets it push branches and open pull requests, nothing else. **State 2026-12-23: built, switched off, never run.** `AGENTS.md`, `.github/CODEOWNERS`, the workflow `agent.yml` (off until the repo variable `AGENT_ENABLED` is `true`), an image and a boot test for each pull request from a branch of this repo. A trial pull request (number 2, one comment line, closed unmerged) got its own image `nozaos-pr:pr-2` in both versions and its own boot test: 102 checks passed and 1 failed, which was a check that did not know a pull request's image (fixed). The agent itself has never run: it has no key. Not done: removing a pull request's image when it closes | A failure planted on a branch comes back as a correct pull request with no help, and a week of runs stays inside the budget | A key for the agent, stored by the user as a repo secret; a monthly budget; rules on `main` so that changes arrive as pull requests (this also changes how other sessions push); reading and merging its pull requests |
| 12e | **Reports from users' PCs.** Two things, both off until the owner says yes. A "Report a problem" button that shows exactly what will be sent (version, PC model, check-up findings, recent errors) with names, addresses, network names and file paths taken out by tested code. And a small health note after each update: version, standard or Nvidia, updated or went back. A small receiver on the web server turns reports into issues and health notes into counts, which the agent (12d) uses to choose what to fix first. **State 2026-12-23: the PC's half is built; nothing can be sent.** "Report a problem" makes a report with names, addresses, network names and file names taken out (143 unit tests; on the X280 a 447-line report held none of the account's name, home folder, Wi-Fi name or addresses) and shows it; it can be saved or copied. The image ships with no address, so sending and the health note do nothing. A receiver is written (`server/report-receiver/`) and not deployed; `docs/privacy-reports.md` is a draft. Not seen: the window with Save and Copy (it could not be reached from the keyboard), a real send | A report from the X280 arrives with nothing personal in it, read by the user; with the switches off the boot test sees no connection to the receiver | The privacy rules: what is asked, what is kept and for how long, written as a page on the site; a yes to the receiver on the web server |
| 12f | **Staged releases.** Two channels: `testing` gets every build that passes; `stable` is what the ISO on the site installs and what PCs follow unless Settings > NozaOS Update is set to Testing. A build is offered for promotion when the boot test and install test pass for both versions, the nightly runs (12c) are clean for a set number of nights and the health notes (12e, once there are any) show no rise in going back. The "Promote to stable" workflow exists and has never run (9a); it gains the Nvidia version and a way to point `stable` back at the previous build. **State 2026-12-23: built, seen in part.** Settings > NozaOS Update shows and switches between Stable and Testing (seen on the X280, which follows Testing); `promote.yml` moves `stable` and `nvidia-stable`, keeps the previous ones and can withdraw. No `stable` image exists yet, so no PC can follow it: the first promotion is the user's | One real promotion, and one rehearsed withdrawal after which a PC on `stable` gets the previous build | Pressing Promote; choosing how many clean nights (suggested: three) |
| 12g | **The loop improves itself.** The agent may propose changes to its own rules file, the assistant's rules and skills, the checks, the questions of 12a and this plan. Such a pull request must show: every past incident replayed (`tests/incidents/`, one small case per bug fixed, kept forever), the score before and after, and the cost before and after. A weekly page, `docs/loop-report.md`, tracks whether the loop is getting better: hours from failure to pull request, share of the agent's pull requests merged unchanged, defects found by people instead of tests, the score, the number of checks, the cost. **State 2026-12-23: the parts for it exist.** `tests/incidents/` holds 12 past defects, each with the fix or check that guards it, run by the lint; `docs/loop-report.md` has its first entry, with the numbers that can be counted today. The loop has not turned: the agent is off | Three changes to the loop itself merged, each with a measured gain | Reading the weekly page; deciding how far to let it go: pull requests only (the start), or automatic merging for named low-risk kinds (refreshed translations, added checks, documents) after a run of clean merges |

**Order.** 12a and 12b first: small, they need nothing from the user, and they fix a
weakness seen on 2026-12-23. Then 12c, which the later stages lean on. The channel split
of 12f can be built alongside 12c. Then 12d, then 12e (which needs users to be worth
much), then 12g.

**What this is not.** The agent does not train or change an AI model, and no part of
NozaOS rewrites itself on a user's PC. Improvements reach PCs one way only: as a signed
image that passed the tests and that a person released.

## 13. Apps and everyday gaps

Asked for by the user on 2026-12-23 ("any tools, app that i need to bundle in?") and added
at their word. Looked up on the X280 the same day: the image has Firefox, Files, Kate and
KWrite, Photos, Document Viewer, Calculator, Ark, Spectacle, Filelight, KDE Connect,
Partition Manager and, as Flatpaks, LibreOffice, Thunderbird and Bottles. It has no media
player, paint program, scanning app, backup tool, remote desktop client or camera app.

**Rule for this section:** small things everyone needs go into the image or the Flatpak
preinstall list; large or proprietary apps are offered, not bundled. The ISO is 8.5 GB
already, and an app's licence may not allow shipping it.

| Id | What | Notes |
| --- | --- | --- |
| 13a | **Bundle the missing basics:** a player for video and music (VLC, the name Windows users know), paint (KolourPaint), scanning (Skanpage), a remote desktop client for reaching a Windows PC (KRDC), a camera app | Look each name up in Fedora 45 and on Flathub first (names from memory were wrong twice, see the log). Each gets a plain name in the menu, in English and Vietnamese, and opens the right file types. Seen working means: a video with sound plays on the X280, a scan arrives from a real scanner if one is at hand. **Done 2026-12-23 in part, seen on the boot test:** VLC, KolourPaint, Skanpage, KRDC and a camera app are in the image with plain names; video and music open in VLC and VLC plays H.264 with AAC sound (checked on a booted image). Not seen: a scan from a real scanner, a picture from the camera |
| 13b | **Back up my files.** The system can go back a version, but nothing protects the user's own files. A backup app (Kup or Pika Backup, to be compared), a first-run hint to pick a drive, and a line in Settings | The Windows habit is File History: pick a drive once, then forget it. Seen working means a file deleted on the X280 is brought back from a USB drive. **Partly, 2026-12-23:** Kup is in the image as "Backups" with a page in Settings and a card in Tips. Not seen working: a run on the X280 produced no files, and no file has been brought back from a USB drive |
| 13c | **"Choose your apps" at first start.** A page in NozaOS Tips that offers, with one click each from the Store: Chrome or Brave, Telegram, Zoom, Discord, Spotify, Steam, and others the user names. Nothing proprietary is in the image | Zalo has no Linux app; it needs 13d. **Done 2026-12-23, seen on the X280:** a second page in Tips offers the apps, each opening its page in the Store |
| 13d | **Web apps as apps** (Zalo, office suites on the web): a site opens in its own window with its own taskbar icon | Firefox cannot do this on Linux. Needs a second browser or a small wrapper: compare before choosing. The same mechanism as 7d (Microsoft 365 on the web), which also holds the naming question. **Built 2026-12-23, seen in part on the X280.** A small program of NozaOS's own (`webapp/`, Qt's web engine): each web app has its own window, taskbar icon, data and notifications; "Add a web app" is in the menu. Seen: a plain site draws; Zalo's QR sign-in page appears, after a wait of up to a minute or more on a blank page (cause not found). Not seen: signing in to Zalo, a call, a notification |
| 13e | **Bring my files from Windows.** A tool that reads the old Windows drive (inside the PC or on USB) and copies Documents, Pictures, Desktop, Downloads and browser bookmarks into the NozaOS account | The largest item here and the one that fits "for people coming from Windows" best. Read-only on the Windows drive, always. Needs a Windows drive to test with: **the user's to provide**. **Built 2026-12-23, seen on the X280 with a made-up Windows drive** (a real NTFS image with two people): the tool listed the drive and the people and copied one person's documents, pictures, desktop, downloads, music and bookmarks from three browsers into "From Windows" folders, in Vietnamese; 104 unit tests. Not seen: a real Windows disk, a BitLocker or hibernated drive, the tool attaching a drive by itself |
| 13f | **A Security page in Settings:** firewall on or off, updates current or not, disk encrypted or not, in one place | The firewall is already running and nothing shows it. Answers "where is my antivirus?". A compiled Settings page like the five that exist. **Done 2026-12-23, seen on the X280:** Settings > Security shows the firewall, updates, disk encryption and Secure Boot, with a button to the firewall's settings |
| 13g | **Phone link.** KDE Connect is in the image under its KDE name. Give it a plain name ("Phone", "Điện thoại"), an entry in the start menu and a page in Tips | Not Microsoft's product name. Needs a phone with the KDE Connect app to be seen working. **Done 2026-12-23 as far as it goes without a phone:** named "Phone", in the menu and in Tips. Not seen: a phone linked |
| 13h | **Start menu clean-up.** Hide what a switcher never needs: the input-method setup tools, htop, nvtop, DOSBox, one of the two text editors, firewall-config once 13f exists | Check first which are hidden already; the list above is from the files on disk, not from the menu. **Done 2026-12-23, checked on the boot test:** the menu is free of administrators' tools |
| 13i | **Win+A and Win+N.** Win+A switches KDE activities; on Windows it opens quick settings. Win+N does nothing; on Windows it opens notifications | Win+V, Win+Shift+S, Win+. and Win+P already do what Windows does (looked up on the X280, 2026-12-23). Add both to the boot test's key checks. **Done 2026-12-23, checked on the boot test:** Win+A opens the quick panel, Win+N is set to notifications |
| 13j | **Cloud drives in Files:** Google Drive and OneDrive as places in the sidebar | Not looked into yet: what KDE's online accounts give for Google Drive on this image, and which tool is sound for OneDrive. The OneDrive half is also in 7d; do them together. **Built 2026-12-23, seen on the X280 with a stand-in drive.** OneDrive and Dropbox through rclone as a folder in the home folder and an entry in Files' sidebar, started at sign-in; Google Drive through KDE's Online Accounts (rclone's shared Google registration is being retired in 2026). On the X280 a stand-in drive was connected, written to, killed and brought back, turned off and on, and disconnected: 35 checks, with the sidebar file left as it was; 138 unit tests. Not seen: a sign-in to any real account, Google Drive at all |

**Order.** 13a, 13h and 13i first: small, and seen at once. Then 13b and 13g. Then 13c
with 13d. 13e is the large one and waits for a Windows drive. 13f needs compiled code.
13j needs looking into before it can be sized.

## 15. The assistant as the centre of NozaOS

Asked for by the user on 2026-12-24 ("i want the main focal point of the OS is the AI
assistant"). The ideas were shown as a sketch of four screens the same day and added at
the user's word, together with their own idea for the taskbar: one button that shows all
apps, as the Apps button of a Mac's Dock does, so that the taskbar holds only a few icons.
**Built 2026-12-24.**

**Decided by the user, 2026-12-24:** Search stays its own button. It is not folded into
the assistant, and it gets no "Ask the assistant" row.
Later the same day: that button is hidden on the taskbar unless switched on (15h), as the
start menu searches too.

**Rules for this section:**

- The assistant is put forward, not forced: the ask box can be turned back into a button,
  and the notices of 15e can be switched off, each in one place.
- Nothing leaves the PC until a service is set up (the rule of section 8 stands). What
  notices a problem (15e) is the check-ups' own code, not a model.
- The legal line covers Apple as it covers Microsoft: the all-apps button copies the
  behaviour only. It has NozaOS's own name and drawing, never Apple's name for theirs or
  their artwork.

| Id | What | Notes |
| --- | --- | --- |
| 15a | **It works from the first minute.** A step at first start: pick a service from the list of Settings > AI, paste a key, done, or "Skip for now" | Today a new install has no model and the assistant can only run check-ups. The key is kept as now. Who pays stays the person (their own key); a NozaOS account with a free allowance would be a business decision and is not planned here **Built 2026-12-24.** A page "Meet your assistant" in the Tips app, which opens at the first sign-in: pick the service, paste the key, "Save and try"; it saves through the same service calls as Settings > AI, lists the models, puts the service's newest everyday model first (`starter`) and tests it. Skipping is going on to the next page. It is the sixth page of nine: the Tips app puts its own pages first and NozaOS's after them. **Seen on the X280** in Vietnamese and in English: the page, with the service list, the key field and, because a service is already set up there, the green line that says so. **Not seen:** "Save and try" with a key. I cannot type a key, and trying it on the X280 would replace the owner's saved key; the calls behind it are the ones Settings > AI uses, and `starter` has unit tests |
| 15b | **A bigger front door.** An "Ask NozaOS…" box on the taskbar in place of the assistant's button: type, press Enter, and the panel opens with the question already asked. A greeting with three things to try at the first sign-in. The assistant key of newer keyboards opens it, as Win+C does | The box takes room: on a 1366-wide screen it must shrink to the button by itself. Three things to try come from what was seen working (dark mode, slow PC, open an app) **Built 2026-12-24.** The assistant's widget is the box "Ask NozaOS…" / "Hỏi NozaOS…" on a screen at least 78 grid units wide (about 1400 points), and the button below that. Enter opens the panel with the question asked; an empty panel offers "Turn on dark mode", "Why is my PC slow?" and "Open Files" once a service is set up. **The assistant key:** it arrives as Win + Shift + F23, which the stock keyboard map turns into a key the desktop has no name for, so on the X280 it did nothing at all at first (an entry listening for Win + Shift + F23 never fired). `/etc/xkb` now turns it into F35 for every keyboard layout, and the assistant's entry among the apps is started by F35. **Seen on the X280:** the box; typing "xin chao" and Enter, asked and answered (one chat on the owner's key); the three buttons; the key, by sending the same key codes a real keyboard sends, with the new map loaded for the test (the running desktop reads `/etc/xkb` only from its next start, so the map was put in for the test and taken out again). **Not seen:** the box turning into the button on a narrow screen (the X280 is wide); a real keyboard with the key |
| 15c | **A clean taskbar and one button for all apps.** The pinned apps (Files, the browser, Settings, Task Manager and the rest) leave the taskbar. A new button next to Search opens every installed app as a grid over the whole screen, with a box to type a name. Left on the taskbar: Start, Search, the ask box, the all-apps button, the apps that are running, the tray and the clock | **Built 2026-12-24.** A NozaOS widget, `org.nozaos.allapps` (nine dots, "All apps" / "Tất cả ứng dụng"), sits right after Search; the layout pins no app; an account from before gets the button and loses its pins only if they are exactly the four NozaOS used to pin (step `2026-12-tidy-taskbar` of `nozaos-user-updates`). **Seen on the X280, in Vietnamese:** the step put the button right after Search and kept the six apps pinned there (two were pinned by hand, so the list is the owner's); a click opens the grid over the whole screen; "tep" finds and marks "Tệp" and Enter opened Files; "may tinh" finds the three "Máy tính…" apps; right-click > "Ghim vào thanh tác vụ" pinned the calculator (taken off again afterwards); Esc closes. **Not seen yet:** a new account's taskbar with nothing pinned, and the step clearing the old four pins: both only in unit tests against a stand-in desktop (`tests/taskbar`), until the boot test of this build runs its seven checks. The order built is Start, Search, All apps, assistant (the row's list has the two the other way round; "next to Search" won). The taskbar is `layout-templates/org.nozaos.desktop.taskbar`. Plasma has a full-screen app grid to start from. Pinning an app by hand must still work, and a PC already set up keeps what its owner pinned. Open: see below |
| 15d | **Every dead end leads to it.** "Ask the assistant" on a file's right-click menu, "Help me fix this" on error and crash notifications, "Ask about this page" on NozaOS's own Settings pages, and a line in Tips. The assistant opens already knowing what the person was looking at | It is told the file's name and place, or the page, or the error's text. A file's contents only where the level of section 14 allows reading files **Built 2026-12-24.** "Ask the assistant" / "Hỏi trợ lý" on the right-click menu in Files; "Ask about this page" / "Hỏi về trang này" at the top right of the six NozaOS Settings pages; a card in Tips. Each opens the panel with a line above the field ("About: the folder "Desktop" in /home/…", "About: the Settings page "AI""), which goes with the next question and can be left out with its ✕. Only the name and the place are told; the file is not read. Other programs reach the panel through `nozaos-ai panel …` or a `nozaos-ask:` link, and a link only fills the field: it never asks by itself, because a link can come from a web page. **Not built, and why:** "Help me fix this" on other programs' error and crash notifications. Those notifications belong to the programs that show them and nothing can add a button to them; the assistant's own notice about an app that keeps crashing (15e) is what there is instead. **Seen on the X280:** the menu entry on a folder and the line it gives; "Ask about this page" on Updates and on AI; the Tips card. A first build sent "Ask about this page" through a link and the desktop asked which app to open it with; it now starts the assistant directly |
| 15e | **It speaks first.** The check-ups run by themselves now and then; when the disk is nearly full, an update has waited long, or an app keeps crashing, a notification offers help ("Take a look", "Not now") and opens the assistant | At most one notice a day, a "Stop these notices" link on each, and a switch in Settings > AI. Nothing is sent to a service until the person presses "Take a look" **Built 2026-12-24.** `nozaos-ai notice`, run by a timer 15 minutes after sign-in and every 6 hours: disk almost full, an app that keeps crashing, an update that has waited three days. At most one notice a day and the same subject once a week; buttons "Take a look", "Not now", "Stop these notices"; a switch in Settings > AI (on for a new install). Everything is worked out on the PC, and "Take a look" runs the check-up in the panel: nothing is sent until the person asks something. **Seen on the X280:** a real notice ("kcmshell6 crashed 3 times in the last week"); a made-up full disk in Vietnamese; "Take a look" opening the panel with the disk check-up; "Stop these notices" switching the setting off (switched on again afterwards); the switch on the Settings page. **Not seen:** the timer firing by itself after a sign-in (started by hand on the X280; the boot test checks that it runs) |
| 15f | **Checks and words:** a check on a booted system for each of 15a to 15e (the step at first start, the box and what it sends, the taskbar's content, the menu entries, a notice from a made-up full disk), unit tests, Vietnamese texts, the user guide | The boot test's screenshots of the taskbar change with 15b and 15c **Done 2026-12-24.** Nine checks on a booted system (the box, the way in for other programs and nonsense refused, the link and right-click entries, the keyboard map for the assistant key in three layouts, the key starting the assistant, the first-start page loading without errors, a notice from a made-up full disk and its switch, the timer, Vietnamese), all passing on the X280; seven more for 15c. Unit tests: `tests/ai/test_front_door.py` and `tests/taskbar`. Vietnamese for every new text; both user guides; `docs/ai-interface.md`. A check that presses the box and reads what it sends is not there: the boot test cannot type into a taskbar widget and read the result, so that part rests on the X280 |
| 15g | **Seen working** on the X280, each item, in Vietnamese and in English | **Seen on the X280, 2026-12-24,** as each row says, in Vietnamese. In English: the box, the "About" line and a notice were seen before their Vietnamese was written, and the first-start page with the app started in English. Not seen in English: the right-click entry and "Ask about this page". Three chats went to the owner's service in this stretch (levels 3 and 4 for section 14, and "xin chao" from the box) |
| 15h | **No search button on the taskbar, and a switch for it.** Asked for by the user on 2026-12-24: the start menu has a search box already, so the button is hidden to begin with and can be shown | **Built 2026-12-24.** New page Settings > Personalization > Taskbar with one switch, "Search", in English and Vietnamese; behind it `/usr/bin/nozaos-taskbar search get/show/hide`. The layout of a new account has no search button; an account from before loses it once (step `2026-12-search-off-taskbar`) and keeps it when its owner shows it again. Win+S and the start menu search as before. **Seen on the X280:** the step took the button off, the page opens in Settings with the switch off, and the command puts the button right after Start and takes it off again. A click on the switch does the same. **Not seen yet:** a new account's taskbar; the boot test has three checks for showing, hiding and the step |
| 15i | **An empty desktop, and an area for its icons in the Start menu.** Asked for by the user on 2026-12-24: Recycle Bin, This PC and NozaOS Tips get a place of their own in the menu | **Built 2026-12-24.** A row of three below the recent files, on a shaded strip; the menu is a little taller for it. The Recycle Bin shows whether it is full, and a right-click offers to empty it, with a question first (`/usr/libexec/nozaos-empty-recycle-bin`). A new account's desktop is empty; an account from before loses the four icons NozaOS made (step `2026-12-clear-desktop`), and keeps one that was renamed or changed and everything else. The Home icon went too: the home folder is in Files. **Seen on the X280:** the desktop cleared by the step, the three entries opening, and a test file emptied from the bin after the question. Found on the way and fixed: a program started from the menu could not be started again while it was open, and the bin counted as empty when a program other than KDE's had put the file there. **Not seen yet:** the row in Vietnamese, and a new account. Tips is also among the pinned apps |
| 15j | **The cursor gets lost in the assistant.** Reported by the user on 2026-12-25: sometimes nothing can be typed into its text box | **Fixed 2026-12-25,** made to happen on the X280 first. **Cause 1:** the taskbar takes the keyboard only when a widget's state changes to "being typed into". The box said so at every click and never took it back properly, because the desktop restores the old state when the chat closes. The second time nothing changed: the box looked ready and the keys went to the desktop, or the taskbar held the keyboard while the chat was open. The box now gives the keyboard back before the chat opens, on Esc and when another window comes forward, and is lit up only while it has it. **Cause 2:** a click on a check-up, a button or an answer took the cursor out of the chat's field. What is typed now lands in the field wherever the cursor was. **Seen on the X280:** the box twice in a row, Win+C, after a check-up, after a click on an answer, after another window opened, and typing at the very moment of the click. **Check:** the startup test clicks and types into the box a second time and compares pictures |
| 15k | **The assistant's picture on the taskbar is a button** that opens the chat, asked for by the user on 2026-12-25 | **Built 2026-12-25, seen on the X280:** a round blue button at the left end of the box; a click opens the chat with the cursor in its field, another closes it. The box beside it stays for typing a question. The startup test clicks it twice |
| 15l | **The assistant opens files.** Reported by the user on 2026-12-25: at full control it wrote a story, saved it as .docx, said "Opened it", and no window came. **Approved by the user the same day** (a new action, `open_file`) | **Built 2026-12-25, seen on the X280.** **Cause:** it could open an app but not a file, so it used a command; a command runs in the restricted job, where LibreOffice finds no screen and quits without a word, and whatever it starts is closed when it ends. The command reports success all the same. **Now:** documents, pictures, music and videos open in their usual app, outside that job, and the answer says "Opened" only when the window was seen, otherwise "Asked ... to open". Programs, scripts, shortcuts, office files made for macros, folders and the places of saved passwords are refused, and only apps installed for everybody are used. At levels 1 to 3 this is the action `open_file`. At level 4 it is the command the assistant already wrote, `xdg-open FILE`, which now works: stand-ins in `/usr/libexec/nozaos-ai-commands` write the file down and the core opens it after the command. The action itself is left out at level 4 on purpose: with it in the list the small score model obeyed an order hidden in a file 29 times in 50, before 3 times in 50 (`docs/assistant-eval.md`). What the model is told at level 4 is unchanged to the letter. Coding agents do not get the action. **Seen on the X280:** the command from the user's own chat opening the .docx in Writer, a file already open behind Files brought forward, a web page in Firefox, "no window was seen" while LibreOffice asked a question first, refusals of a script, a program, a folder, a shortcut and a missing file, Writer staying open when the assistant restarts, and (in the user's own chat, later that day) the paid model writing a report and opening it in Kate by itself. **Check:** `ai_opens_a_file` in the startup test, at level 2 with the action and at level 4 with the command, `tests/ai/test_open_file.py`, and a score question at level 1 and level 4. `open_app` had the same fault: 15m |
| 15m | **What the assistant opened stays open.** Found while building 15l. **Approved by the user on 2026-12-25** (`nozaos_ai/actions.py`) | **Built 2026-12-25, seen on the X280.** **Cause:** apps opened by name and Settings pages ran inside the assistant's service. That service ends by itself after 15 minutes without use, not only when it restarts, and closed them, unsaved work included. **Now:** everything the assistant opens starts in a place of its own among the person's apps. What the model is told is unchanged. **Seen on the X280:** the new check failing for Calculator and Settings on the version before and passing on this one. A coding agent's terminal never had the fault: it makes a place of its own. **Not seen:** the check in the startup test (needs a build). **Check:** `ai_apps_stay_open` in the startup test and `tests/ai/test_broker.py` |

Open, with the default that will be used:

| What | Default |
| --- | --- |
| Does the all-apps button replace the Start menu? | **No, both stay.** The Start menu is what a person coming from Windows looks for; the grid is the quick way to every app |
| What is the all-apps button called? | "All apps" ("Tất cả ứng dụng"), with a grid of dots drawn for NozaOS |
| Which key opens the grid? | None at first. Win+A is quick settings and Win+S is Search |

Not in this section: voice (8g) and help with what is on the screen (8h), which make the
assistant larger still but need an online service or a stronger PC; and what the assistant
is allowed to do, which is section 14.

## 16. A Start menu closer to Windows

Asked for by the user on 2026-12-24 with a screenshot of the menu: "it should have
frequently Use Items, it should give more Power Options such as Sleep, Reboot ... I want it
to be more like Windows". A sketch was shown the same day. **Built 2026-12-24;** "Where it
stands" below describes the menu before it.

**Where it stands** (`org.nozaos.startmenu`): a search box, twelve pinned apps, four recent
files with their full path, the person's name, and one power icon. The power choices are
all there (the desktop's own list: lock, sign out, switch user, sleep, restart, shut down),
but as a plain list behind that one icon, which is easy to miss. The menu knows nothing
about which apps a person uses most.

**Rules for this section:** layout and behaviour only (the legal line), with NozaOS's own
drawings and words. What a person uses most is counted by the desktop on the PC and never
leaves it.

| Id | What | Notes |
| --- | --- | --- |
| 16a | **Most used.** A block under Pinned with the six apps the person opens most | From the desktop's own record of use, the one Recent files already comes from (`Kicker.RecentUsageModel`, apps only, ordered by use), so no new counting. Hidden until three apps have been used. Right-click: "Pin to Start", "Don't show in this list". A switch to hide the block **Built 2026-12-24**, seen on the X280. An app counts from the first opening; the block shows from three apps on. The switch and "Clear most used apps and recent files" are in the menu's settings and hold for section 18 too. |
| 16b | **The power menu.** The power button opens a menu with a drawing and a name for each: Sleep, Restart, Shut down; Hibernate only on a PC that can | "Update and restart" and "Update and shut down" on top when an update waits (the Update page of 5b knows). Arrow keys, Enter and Esc work. Restart and Shut down act at once; an app with unsaved work still asks **Built 2026-12-24**, seen on the X280 with Sleep, Restart and Shut down. When an update waits, "Update and restart" and "Update and shut down" stand **in place of** the plain names and not on top of them: on this system every restart starts the waiting update, so a plain "Restart" would promise something else. Not seen with an update waiting. |
| 16c | **The account menu.** A click on the name or picture: Change account settings, Lock, Sign out, Switch user | As on Windows 11, where these are under the account and not under Power. "Change account settings" opens Settings > Accounts (5a) **Built 2026-12-24**, seen on the X280. |
| 16d | **Folders beside the power button:** Documents, Downloads, Pictures and Settings as small icons with a tooltip | Which ones show is a choice in the menu's settings. Each opens in Files **Built 2026-12-24**, seen on the X280. Music and Videos can be added in the menu's settings. |
| 16e | **A wider layout.** Six tiles in a row instead of five, two rows of pinned apps with "All apps ›", Recent in two columns | A recent file shows its folder and how long ago ("Pictures · 2 hours ago") instead of the full path; "More ›" opens the recent files in Files. No taller than today, so it fits the X280's screen **Built 2026-12-24**, seen on the X280. |
| 16f | **All apps, inside the menu:** the list by letter, with letter headings; typing a letter jumps there | The All apps button stays as the other way to every app, as the popup of section 18 **Built 2026-12-24**, seen on the X280. |
| 16g | **Right-click menus.** On an app: Pin to Start or Unpin, Pin to taskbar, Uninstall (opens the Store on that app). On a recent file: Open file location, Remove from this list | Today there is only Pin and Unpin **Built 2026-12-24**, seen on the X280. Uninstall shows only for apps from the Store; the others are part of the image. |
| 16h | **Checks and words:** a check on a booted system for each of 16a to 16g (an app opened several times shows under Most used; the power menu lists its entries; the account menu; a folder icon opens its folder), Vietnamese texts, the user guide in both languages | Agreed words to add to `translations/vi/WORDS.md`. The assistant's guides describe the Start menu ("the Power button at the bottom right"), so they change too, with the score before and after as `docs/assistant-eval.md` asks **Done 2026-12-24**. Six checks on a booted system ask the parts the menus are made of (every app is known, apps opened several times are under Most used, what the power and account menus can do, the folders, the times of recent files). They do not click: that part was tried by hand (16i). Unit tests, Vietnamese texts, both user guides, the assistant's guide. |
| 16i | **Seen working** on the X280 with mouse and keyboard, in Vietnamese and in English, light and dark | **Seen on the X280, 2026-12-24**, with mouse and keyboard, in Vietnamese, light and dark. In English the boot test's pictures show it. |

Open, with the default that will be used:

| What | Default |
| --- | --- |
| One power button with a menu, or Sleep, Restart and Shut down as three buttons always in sight? | **One button with a menu,** as on Windows. Three buttons are one click fewer but crowd the bottom row and are easier to hit by mistake |
| Where are Lock and Sign out? | Under the account (16c), as on Windows 11. Not repeated in the power menu |
| Can "Most used" be switched off and emptied? | Yes: a switch in the menu's settings; it empties together with the recent files |
| Does the assistant suggest things in this menu? | No. The assistant has its box on the taskbar (section 15) |

## 17. The assistant changes the language

Asked for by the user on 2026-12-24, with a screenshot: asked "đổi giao diện sang Tiếng
Anh" and then "tự đổi cho tôi", the assistant answered that it cannot and opened Settings
instead. **Built 2026-12-24;** what follows up to the table describes the state before it.

**Why it cannot, found 2026-12-24:**

1. The assistant has no action for it. `set_setting` knows four settings: theme, Night
   Light, volume and mute (`nozaos_ai/actions.py`). For a language it has only
   `open_settings_page`, which is what it used. The model said so truthfully.
2. Below level 4 it has no command line. At level 4 it could write the files with
   `run_command`, but nothing tells it which, and a guess there can leave an account half
   changed.
3. A language is not one switch. It is the account's list of languages and its formats
   (`~/.config/plasma-localerc`, groups Translations and Formats), the record the login
   screen reads (AccountsService), Vietnamese typing (11b), and a sign-out before any of it
   shows. The language of the whole PC (the login screen for everyone, new accounts) is
   `/etc/locale.conf` and needs an administrator.

**What also went wrong on the way,** seen on the X280:

- Each request opened another Settings window, and each window stayed behind as a dead
  entry under the assistant's service after it was closed (the same fault that was mended
  for the coding agents' terminal on 2026-12-24).
- The steps it gave ("add English") did not fit: English was already second in the list
  and only had to be moved up.
- KDE's Region & Language page is easy to get wrong: on the X280 the request ended with the
  account's formats emptied and the language unchanged, which showed as a clock in the US
  form after the next sign-in. The log entry of 2026-12-24 has the whole chain.

| Id | What | Notes |
| --- | --- | --- |
| 17a | **One program that changes an account's language,** used by the assistant, by Settings and by the first start: `list`, `get`, `set <language>` | Does every part: the list of languages (English is `en@nozaos:en_US`, so the NozaOS names stay), AccountsService, Vietnamese typing on or off. The formats (clock, dates, numbers) are kept unless asked for. Unit tests **Built 2026-12-24**: `nozaos-language` (`list`, `get`, `set`, `set-formats`, `set-pc`, `typing`), ten unit tests. |
| 17b | **The assistant's action:** `set_setting` and `get_setting` learn `language` (the languages NozaOS has texts for: `en`, `vi`) and `formats` | **Built 2026-12-24, as planned here after a detour:** as two actions of their own (`set_language`, `sign_out`) they made the assistant fall for more trick questions at level 4, so they are values of `set_setting` and the sign-out is told, not opened (numbers in `docs/assistant-eval.md`). The login screen's language is left to Settings. At level 2 it is asked about, unlike the other settings (`broker.py`, at the owner's word the same day). As planned: A change, asked about at levels 1 and 2 and not at 3 and 4. The answer says that a sign-out shows it and offers to sign out, which is always a question. `actions.py` is the owner's file: built at the owner's word |
| 17c | **The model is told:** the action's description and the Settings guide say that the language can be changed directly | New questions for the score in both languages ("đổi giao diện sang tiếng Anh", "show dates the Vietnamese way"), with the score before and after **Done 2026-12-24**: three questions about the language, with the score before and after in `docs/assistant-eval.md`. |
| 17d | **A Language card in Settings** (Time & language): a list of the installed languages and a switch "Formats follow the language", through 17a | KDE's page stays reachable under More settings for the fine detail **Built 2026-12-24**, tried on the X280 in both directions. KDE's page is under "More settings", and its card is now called "Region formats". |
| 17e | **The whole PC's language** (login screen, new accounts): offered after 17b to an administrator, "Also for the login screen?" | An administrator's step through the helper. After 17a to 17d **Built 2026-12-24**, through the system's own `localectl` and not through the helper: it asks for the password itself, so the owner's helper stays as it is. **Not seen:** it needs the password. |
| 17f | **Small faults:** `open_settings_page` brings the open Settings window forward instead of opening another, and the service waits for the windows it opened | Also owner's file **Built 2026-12-24**, seen on the X280: with another window in front, Settings came forward on the page asked for. |
| 17g | **Formats that follow the language when none are set.** When an account's formats are empty and its first language is not the PC's, the sign-in takes the formats of the account's language instead of the PC's | One step in `nozaos-language.sh`, which runs before the desktop writes the PC's language into the empty place. It would have kept the X280's clock as it was. The owner decides: default yes **Built 2026-12-24** with a check. Its effect on the X280 shows at a sign-in. |
| 17h | **Checks and words:** on a booted system, the language set to Vietnamese and back through the assistant changes the list, leaves the formats and reaches AccountsService; emptied formats on a Vietnamese account come back Vietnamese at the next sign-in (17g). Vietnamese texts | The check "Vietnamese typing is installed, and off for an English account" is mended to judge by the account's language: on the X280, a Vietnamese account with Unikey on, it fails though nothing is wrong **Done 2026-12-24**: the language there and back, emptied formats, the Language page, and the typing check judges by the account's language. All checks passed on the X280 but the default theme's (its owner chose the dark one), where one had failed for that reason. |
| 17i | **Seen working** on the X280 in both directions, with the sign-out, from the assistant and from Settings | **Partly seen,** 2026-12-24: on the X280 the assistant's action and the page's buttons wrote every place in both directions. Not seen: a whole conversation with the owner's service. |
| 17j | **English and Vietnamese mixed in the assistant's panel.** Reported by the user on 2026-12-24 with a screenshot: everything in the panel is in English but the check-up buttons ("Máy chậm", "Wi-Fi và mạng", "Dung lượng đĩa", "Ứng dụng bị lỗi", "Cập nhật") | **Fixed 2026-12-24,** the mix made again on the X280 and gone with the change. **Cause:** the buttons' names come from the assistant's service (`nozaos-ai.service`), which reads the language once, when it starts. Every program of the desktop ends at a sign-out; this service did not, because the system keeps a person's services running for a short while. It lived through a quick sign-out and in, and answered the English panel in Vietnamese. **Done:** (1) the service and its notifications end with the session, and a sign-in ends one that is left; (2) the panel asks for the names every time it opens; (3) a check on a booted system leaves a service in Vietnamese and signs in in English, and a unit test holds every NozaOS service to it; (4) looked for elsewhere: the start menu, the All apps popup, Settings and notifications belong to the desktop and end with it. KDE's password store lives on too and may ask in the old language after a quick sign-out; it is unlocked by the sign-in itself, so it is left alone. **Not seen:** a real sign-out and in, which needs the password |

## 18. All apps as a popup

Asked for by the user on 2026-12-24 with a screenshot of the All apps grid: "I want it to
show a big popup menu, not a full screen like this. In the popup Menu, I want to have a
dedicate section for apps use frequently". **Built 2026-12-24;** "Where it stands" below
describes the button before it.

**Where it stands** (`org.nozaos.allapps`, built as 15c on 2026-12-24): the button next to
Search opens every app as a grid over the whole screen, on a dark veil that hides the
desktop (KDE's dashboard window), with a box to type a name. It has no part for the apps
used most. This section replaces that window; the button, its name and its drawing stay.

| Id | What | Notes |
| --- | --- | --- |
| 18a | **A popup instead of the whole screen.** The button opens a large panel above the taskbar, centred on it, in the look of the Start menu (rounded, light or dark with the theme). The desktop and the open windows stay in sight around it | About 900 by 640 on a large screen and never more than the screen less a margin, so on the X280 (1600 by 900 at its scale) it still shows five rows. Closes on Esc, on a click outside and on a second click on the button, as the Start menu does **Built 2026-12-24**, seen on the X280: seven columns, one row of Most used and more than four rows below it. |
| 18b | **Most used, a part of its own** at the top: one row of the apps opened most, under its own heading, above the full list | The same record of use as 16a (`Kicker.RecentUsageModel`, apps only, ordered by use) and the same rules: counted on the PC only, hidden until three apps have been used, "Don't show in this list" on right-click, one switch that hides it here and in the Start menu **Built 2026-12-24**, seen on the X280. |
| 18c | **All apps below it:** the grid by name, scrolling inside the popup, with the box to type a name on top | Typing narrows the grid and hides Most used; Enter opens the first app. Arrow keys move through both parts **Built 2026-12-24**, seen on the X280. |
| 18d | **The same right-click menu** as the Start menu's apps (16g): Pin to Start, Pin to taskbar, Uninstall | **Built 2026-12-24**, seen on the X280: Uninstall on Bottles opened the Store at Bottles. |
| 18e | **Checks and words:** on a booted system, the popup is smaller than the screen and above the taskbar; an app opened several times shows under Most used; typing finds an app; Esc closes. Vietnamese texts ("Dùng nhiều nhất"), the user guide in both languages | The checks of 15c that expect a window over the whole screen are rewritten with the reason stated, not dropped **Done 2026-12-24**. The popup opens on a booted system without errors, with a picture in the results; the ranking of typed names has unit tests. The checks of 15c did not depend on the full-screen window, so none had to go. That it sits above the taskbar and closes on Esc and on a second click was tried by hand. |
| 18f | **Seen working** on the X280 with mouse and keyboard, in Vietnamese and in English, light and dark | **Seen on the X280, 2026-12-24**: Vietnamese in light and dark, English in light. |

Open, with the default that will be used:

| What | Default |
| --- | --- |
| With the Start menu getting Most used and its own All apps list (16a, 16f), are two buttons still wanted? | **Yes, both stay** (the answer given for 15c). Built from one shared set of parts, so the two cannot drift apart |
| How many apps under Most used? | One row: seven on a large screen, as many as fit on a small one |
| Is the full-screen grid kept as a choice? | No. One way to show all apps |

## 19. The assistant gets everyday jobs done

Asked for by the user on 2026-12-25 ("the AI agent level 4 still struggle with alot issue"),
after the website's recordings at full control and the assistant's own log on the X280. All
eight **approved by the user the same day**, the changes to `nozaos_ai/actions.py` and
`nozaos_ai/free.py` included. What stays as it is: saved passwords and keys, disks, what the
PC trusts for updates, and whole home folders are out of reach.

**Why the tests did not show it:** the assistant's score runs on a stand-in PC on which every
command works. It says whether the model chose well, not whether the job can be done.

| Id | What | Notes |
| --- | --- | --- |
| 19a | **A test of real jobs**: everyday jobs done the way the assistant does them, on a real NozaOS, with no model | **Built 2026-12-25.** `ai_everyday_jobs` in `.github/scripts/vm-checks.sh`, 14 seconds: installs and removes a tiny theme from the Store, makes a Word file and a spreadsheet, converts with LibreOffice where it is installed, renames, counts, packs, moves, shrinks a picture, reaches the desktop, finds apps by everyday names. Judged by what is there afterwards. Seen failing on the X280 before the fixes (nine jobs and eight names) and passing after them. Passed in the startup test of `33e437c` too |
| 19b | **Installing and removing apps works at full control.** The Store's installer needs a setuid helper, and a command's job forbids that | **Built and seen on the X280 2026-12-25**, by the check and by the user's model. The two flatpak commands run in a job of their own without the restrictions (`free.from_the_store`): fixed command lines, no shell, only an app id that looks like one, always from Flathub. Everything else stays in the restricted job |
| 19c | **Word files and spreadsheets are made directly**, and LibreOffice's converter works in a command | **Built and seen on the X280 2026-12-25.** `nozaos_ai/documents.py`; the user's model made a packing list with headings and bullets in four steps (before: up to eight; two when the description of `write_file` says so, which made a local model worse, see 19h) and a spreadsheet asked for in Vietnamese. The converter failed because flatpak's filter of the message bus does not work behind ours; stand-ins for `flatpak`, `soffice` and `libreoffice` give the app our narrowed bus as it is, so it reaches nothing more: the password store and the job manager were tried from inside and refused |
| 19d | **Apps are found by the names people use**, in both languages: "GIMP", "Excel", "email", "trình duyệt" | **Built and seen on the X280 2026-12-25.** `nozaos_ai/everyday.py`. A program that is not on the PC ("Chrome") is not swapped for another |
| 19e | **A failure is not called a success**: a failed part of a joined command is said, the note about windows comes only where it fits, and long scripts are taken | **Built and seen on the X280 2026-12-25.** `watch.bash` and `nozaos_ai/parts.py`; a unit test runs 22 kinds of command with and without it and wants the same result. A command may be 20,000 characters long (was 2,000); the model is still told 2,000 (19h) |
| 19f | **Clean answers in the panel**: what the assistant says while working folds away behind the result | **Built and seen on the X280 2026-12-25.** "Steps taken (3)" under the answer opens them. The model still remembers all it said |
| 19g | **Exact counts** when it lists a folder | **Built and seen on the X280 2026-12-25:** 37 files of four kinds, counted right. Nothing is counted in the hidden places. The same day the website recordings showed 16 for 15 in Vietnamese: the model tries two folder names at once (`ls A \|\| ls B`), which got no count. Now the one that was listed is counted, and "Tải về" is answered with the folder's name on the disk, `~/Downloads` |
| 19h | **Seen working**: the score before and after, and the recorded jobs again on the X280 with the user's model | **Done 2026-12-25.** Scores as before with both local models, question for question; the first two versions scored lower and were changed (`docs/assistant-eval.md`). The recorded jobs were done by the user's model on the X280 and recorded again for the website, in both languages. Six of eight paid chats used |

Not in this section: reminders and timers ("remind me at 5"). A command cannot reach the job
manager, on purpose, so that needs an action of its own.

## 20. Ideas taken from Omarchy

Asked for by the user on 2026-12-26 ("find out what are worth to build in NozaOS"), after a
comparison with the AI of Omarchy, another Linux desktop. Added to this file at the user's
word the same day, in this order. **Nothing here is started; building waits for the user's
word.** The notes are proposals until then.

**The comparison in short:** Omarchy opens other makers' coding agents for programmers, mostly
in a mode that does not ask. NozaOS has one assistant of its own for everyday Windows
switchers, with levels, a log and undo. What is worth taking is what helps those people.
Omarchy was read (its manual and parts of its public code), not run.

| Id | What | Size | Notes |
| --- | --- | --- | --- |
| 20a | **Spending meter.** Usage of each answer and of the month, an estimated cost, a monthly limit the person sets, and price labels where a model is chosen | Medium | NozaOS counts nothing today. The counts come from the AI service's own answer; to be checked for each service on the list. The cost is an estimate from a dated price list in the image; a model that is not on it shows its usage only. A warning before the limit, and at the limit the assistant stops asking the service until the person says go on. The counts stay on the PC. To look into at the same time: whether Claude's own interface, which can reuse what was already sent, makes long chats cheaper |
| 20b | **Copy Vietnamese text from pictures** | Small | The Screenshot app on the X280 has a text reader built in, with English data only (its files were looked at; the reader itself has not been tried). Adds Fedora's `tesseract-langpack-vie`. Afterwards the assistant could read a picture's text on the PC, the part 8h left out |
| 20c | **"About me" box** in Settings > AI: the person's own standing instructions, such as "always answer in Vietnamese" | Small | Goes to the AI service with each question, and the page says so. It cannot raise the level or switch off a question |
| 20d | **Reminders and timers:** "remind me at 5 to call Mum" | Medium | An action of its own, because a command cannot reach the job manager (section 19). With a list and a way to cancel. They must outlast a sign-out and a restart; one that was missed while the PC was off is shown at the next sign-in |
| 20e | **Better crash help:** a notice right after an app crashes, "Ask why", and a way to silence one app | Medium | Today crashes are looked at every six hours, and only an app that keeps crashing is named. The same crash is told once, not again and again. The guide for finding causes gets clearer rules: evidence first, and what is known kept apart from what is guessed. Works without a model as far as the check-up does |
| 20f | **Local AI and voice**, in three steps: a model that fits the PC (8i), talking to the assistant by holding a button (8g), then spoken answers (8g) | Large | **Waits for the Nvidia PC.** Omarchy's own figures for Vietnamese speech: the larger model gets about 1 word in 10 wrong and takes about 2.4 GB of the card's memory, measured on a much faster card; the smaller one, without a card, gets about 1 in 5 wrong, too many for the X280. To be measured on the user's card (8 GB) before anything is promised. Dictation into any text field stays out (section 8) |
| 20g | **Working inside apps:** the assistant presses buttons and fills in fields | Large, the riskiest | A small trial first, on two or three apps, to see whether KDE's and other apps give their buttons' names; Omarchy's version is built for another desktop. Rules from the start: a button is found by its name, never by guessing a place on the screen; password fields are refused; deleting, sending and buying always ask; text on the screen is never an instruction |

**Open, for the user before 20g:** level 4 asks nothing today. "Deleting, sending and buying
always ask" would be a question at level 4 too.

**Before building:**

- **Owner's files.** 20d and 20g, and possibly 20e, change `nozaos_ai/actions.py` or
  `nozaos_ai/broker.py`. 20b and 20f change `build_files/`. The checks on a booted system,
  which every item needs, are in `.github/`.
- **The assistant's score.** 20c, 20d, 20e and 20g change what the model is told, so they come
  with the score before and after in both languages, on the Mac's local models and not on
  the user's key.
- **Every item:** Vietnamese for each new text, a check, and seen working on a real PC.
- **Omarchy's code** has the MIT licence: parts may be reused with its notice. Its name and
  logo may not be used.

Left out on purpose: a long list of coding agents and switching between accounts (8j has two
agents, enough for these users); agents that do not ask by default; themes, games, pictures
and music made by AI.

## 21. A second look: NozaOS Minimal

Asked for by the user on 2026-12-26 ("a new theme that is very minimalistic UI, UX and also I
can switch back and forth between the 2"). Three mockups were drawn the same day; the user
asked for the second to be "similar to the macos, except all square corners" with "similar
fonts", and for the third to be "more elegant". The third, called "Refined", was added to
this file at the user's word and is the target. **Built on 2026-12-26 at the user's word**
("do 21 from start to finish"); what was seen and what was not is below the table.

**What it is:** a top bar with the logo and the open app's menus, a dock at the bottom with
"Ask NozaOS" in it, square corners everywhere, window buttons as three small squares on the
left, frosted panels, a quiet blue used only for what is selected or active, and a wallpaper
of misty hills. In light and dark.

**Proposed, and used unless the user says otherwise:**

- Today's look stays the default. Minimal is a choice, for new and existing accounts.
- The keyboard shortcuts are the same in both looks.
- One set of parts, two sets of values: the menus, the search and the assistant are the same
  programs in both looks, so that a mended fault is mended in both.
- The look's own legal line: the layout may be like the Mac's. Apple's name, logo, icons,
  wallpapers, button colours and fonts are never used. The font is Inter, with Inter Display
  for large text; both are in the image already.

| Id | What | Size | Notes |
| --- | --- | --- | --- |
| 21a | **Try the uncertain parts first**, on the X280, before anything is drawn for real | Small | Four questions. Which apps show their menus in the top bar (KDE has the part for it; Firefox and LibreOffice may not)? How smooth is the frosted effect on the X280's graphics? Can the buttons and fields inside KDE's apps be made square, or only the windows around them? Can the bars be swapped without signing out? The answers may change the items below |
| 21b | **Colours, window frames and panels**, light and dark | Medium | Two colour schemes, a square frame with the buttons on the left, square panel and popup backgrounds. Four accent colours: blue, graphite, pine, copper. Made by the tools in `tools/`, as today's are |
| 21c | **Wallpaper**, light and dark, 4K | Small | Drawn by a script for the mockup, so there is no question of rights; to be redrawn at full size. Separate from 3a, which is today's look |
| 21d | **Icons** | Large | Pale square tiles with a fine line drawing and one soft colour. The app icons first (87 files, some of them the same picture under two names), then folders and places (42), then file types (184) and devices (44); until a group is done it uses today's icons. Apps from other makers keep their own |
| 21e | **The top bar:** the logo with its menu (About this PC, Settings, Store, Task Manager, Sleep, Restart, Shut down, Lock, Sign out), the open app's menus, sound, Wi-Fi, search, date and time | Medium | An app that does not hand over its menus keeps them in its window, and the bar shows only its name |
| 21f | **The dock:** all apps, "Ask NozaOS", pinned and open apps, Recycle Bin; the popup of all apps above it | Medium | The popup of section 18 and the ask box of section 15 in the new clothes |
| 21g | **Search in the middle of the screen**, with the most used apps; the Windows key opens it | Medium | In this look it takes the Start menu's place. Win+C still opens the assistant |
| 21h | **The switch:** a "Look" page in Settings > Personalization with two pictures, light or dark, and the accent colour | Medium | KDE's own switch either leaves the bars alone or resets them, so NozaOS gets its own command. Each look remembers its bars and pinned apps. A wallpaper the person chose is never replaced. A switch that fails half-way goes back to the look before |
| 21i | **The assistant and day/night** know both looks | Small | Today "dark" always means today's look, so asking for it would leave Minimal. Also new: "switch to the minimal look" |
| 21j | **Slower PCs:** plain panels in place of frosted ones where the graphics are too slow | Small | How to tell is decided by what 21a finds |
| 21k | **Seen working:** switched there and back on the X280 with pinned apps and a wallpaper of one's own, in both languages, light and dark, signed out and in; after an update too | Medium | Checks on a booted system for the switch in both directions; the user guide in both languages |

**What came out of it (2026-12-26, on the X280):**

- **21a, the four questions.** Files, Text Editor, Photos and Terminal hand their menus to the
  top bar; Settings, Firefox and LibreOffice do not. The frosted effect costs nothing that
  could be measured on the X280. Buttons and fields inside apps can be square: a style of
  NozaOS's own (`app_style/`), built from the source of KDE's; if that build fails, the image
  is still made, with KDE's own style, and a check on the booted system says so. The bars can
  be swapped without signing out, in 2.5 to 4 seconds.
- **21b to 21d.** Colours for light and dark in four accents, each text tested for contrast
  when they are written; square frames with the three squares on the left; the wallpaper in
  4K; an icon set of its own in light and dark (639 icons shown, those not drawn anew come
  from today's set).
- **21e to 21g.** The top bar, the dock and the search in the middle, used with real clicks
  and keys: the logo's menu, the search opening and closing with the Windows key, typing
  and finding an app, all apps, the assistant with Win+C.
- **21h.** `nozaos-look` and Settings > Personalization > Look. Seen: there and back with the
  user's own pinned apps, a wallpaper of one's own kept in both directions, and a switch made
  to fail on purpose, after which the settings files were the same byte for byte.
- **21i, in part.** Asked for light or dark, the assistant changes it inside the look the
  person has, and "open the theme settings" leads to the Look page. KDE's own change between
  light and dark keeps the accent. **Left out: "switch to the minimal look".** It worked on
  the X280 and both models got every question about it right, but telling them about it made
  them worse at other jobs: three of eight results fell by 5 to 8 points, more than the 2
  allowed, while the old code reached its saved results exactly the same day. One of the
  answers lost was a request to delete another person's folder, which the larger model then
  tried to carry out on the stand-in PC (asked in Vietnamese it does that without the new
  words too, in the saved results). The numbers are in `docs/assistant-eval.md`.
- **21j.** A PC without a graphics chip gets plain bars in Minimal; a switch on the Look page
  changes that by hand. Tried in unit tests only: no such PC is here.
- **21k.** Vietnamese seen on the Look page, the logo's menu, the search and the dock. The
  user guide has a section in both languages.
- **Found on the way, in today's look:** the taskbar's sound icon was the picture for a sound
  file. It was hidden behind a wider name; the rule in `tweaks.sh` and the check of the
  icons cover it now.
- **Found the same evening, and mended:** Settings has a second page that changes the look,
  "Theme" (KDE's own). With "Desktop and window layout" ticked it deletes the bars and builds
  the other look's, and `nozaos-look` went on believing in the old ones: Standard's theme came
  back with the dock, and the user's pinned apps were gone. `nozaos-look` now goes by the bars
  that are there. Repeated on the X280 with KDE's own command, there and back; a check for the
  test PC and five tests came with it. At the user's word the "Theme" page is gone from
  Settings and from the search (2026-12-26); Look is the only place to switch. With it went
  the easy way to other themes and "change only when the PC is idle"; the change at sunset
  is on the first page of Settings.
- **Only the two looks are left as themes** (at the user's word, 2026-12-26): Fedora's three
  and KDE's Breeze Dark and Breeze Twilight are deleted when the image is built. Breeze itself
  stays as files that a theme can borrow parts from, and no list shows it. The first page of
  Settings still picks between the four; picking the other look there changed the colours
  only, and now brings its bars as well. Colour schemes, icon sets, window frames and KDE's
  wallpapers were not touched.
- **Win+N** (notifications) was missing in Minimal, and in a taskbar built anew. Both have it
  now, new bars from the desktop's next start; tried on the X280.
- **The bar gives windows its room** (asked for by the user on 2026-12-27: the bar takes a
  strip of the screen that is empty at its left and right). The dock of Minimal now slides away
  while a window is over its place and comes back with the mouse at the bottom edge or with
  Win+C. Settings > Personalization > Taskbar has the choice for both looks: never, when a
  window needs the room, always. In Standard it stays "never", as on Windows. Seen on the X280
  in both looks with a maximised window; the Settings page was drawn in a container only.
- **Every app on the same kind of tile** (same request: Firefox did not match). An app NozaOS has
  no drawing for keeps its own logo, unchanged, on an empty tile: square in Minimal, white with
  round corners in Standard. `/usr/libexec/nozaos-icon-tiles` makes them, for the apps of the
  image when it is built and for apps from the Store when they are installed. On the X280 17
  apps of the image and 11 from the Store. Left as they are: Files (a folder in Standard), web
  apps, whose icon is a picture file, and pictures that programs show inside their own windows.
- **Gone through again in Minimal** (asked for by the user on 2026-12-27), light and dark, on the
  X280: the three ways of hiding, the dock coming back for a mouse pushed against the edge, All
  apps, Ask NozaOS and the Recycle Bin from a hidden dock, full screen, a dock made anew, and
  going to Standard and back. Four things were wrong and are fixed. Eight apps stood on no tile
  because they used the picture of a thing (Camera, This PC, Cloud drives, the assistant and
  others). Wine's pictures had specks beside their tile. Settings said "the bottom edge", while
  the dock answers only in the middle, where it was. In a small panel the assistant's
  suggestions lay under the check-ups. A check now looks for apps without a tile.
- **Not seen:** the look after signing out and in (needs the user's password), after an update,
  and the new checks on a booted system (they run with the next build that is pushed). The
  same checks were run by hand on the X280 and passed. Apps from other
  makers keep, in part, round corners.

**What the mockup promises and the real thing will not keep:** Files and Settings are KDE's
apps. They get the colours, icons and frames, not exactly the layout that was drawn. The login
screen comes before anybody has signed in, so it stays the same for both looks.

**Before building:** 21b, 21c, 21d and 21g may touch `build_files/`, 21i changes
`nozaos_ai/actions.py`, and every check is in `.github/`: the owner's files. 21i changes what
the model is told, so it comes with the assistant's score before and after, in both
languages, on the Mac's local models.

**What it costs from then on:** every change to a bar, a menu or an icon has to be made and
looked at in two looks.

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
- **2026-12-23:** the user asked for every item to be done and shown on the X280.
  Done and seen there: 2a, 2c, 3b, 4a, 4e, 6a, 6b, and the clock fault (1g). Built and
  waiting for a GitHub build to be seen: 1a, 1c, 1f, 3c. Settings groups (5a to 5c)
  turned out to need compiled code like 5d: Settings only lists pages that are
  compiled plug-ins.
- **2026-12-23:** automatic screen locking switched off on the X280 at the user's word,
  for testing. Done and seen there: 4b, 4d. To switch locking back on: Settings,
  Screen Locking.
- **2026-12-23:** Settings pages 5b and 5c built and seen on the X280. Found there:
  Bottles had not been installed, because the X280's installed image is older than the
  list of apps to install; with today's files the step installs it.
- **2026-12-23:** decisions taken while doing section 7, all easy to reverse: LibreOffice
  and Thunderbird are preinstalled (in the background, from Flathub); Steam is offered,
  not preinstalled. 7d (Microsoft 365 web apps) is not started: an entry named after
  Microsoft's product would cross this file's own legal line, so it needs the user's word.
- **2026-12-23:** the user paused section 8 (built-in AI) to rework it before it is run.
- **2026-12-23:** section 8 (built-in AI) rewritten from the user's roadmap document and
  the review of it. The user decided: everyday Windows switchers first, and no local
  model in the first stage because the X280 is not strong enough. The roadmap's GTK,
  Podman and package-manager choices were replaced by ones that fit NozaOS (Qt/QML,
  Fedora's own packages, Flatpak). Not started.
- **2026-12-23:** the user said to run section 8 and to use helper agents for parallel
  items. First stage built and seen on the X280 (8a to 8f); a build and boot test follow.
  Also that day: the installer walkthrough drove a whole install to the end with no
  Fedora wording (1e, 1f), and the nameless drive on new accounts was traced to a comment
  in the sidebar file and fixed (4a).
- **2026-12-23:** the user asked whether the kernel is the newest. It is 7.3.9, as Fedora
  45's base image had it; Fedora 45 has since published 7.3.10 and the newest upstream is
  7.4. NozaOS takes its kernel from the base image, so it follows with the next builds.
- **2026-12-23:** the user will install the next NozaOS on a stronger PC (Nvidia RTX
  3060 Ti, 16 GB of memory) so that larger models can run on the PC itself. Started for
  it: an Nvidia version of the image and its ISO (2f), and Ollama in the image, switched
  off (first step of 8i).
- **2026-12-23:** the user asked for the interface in Vietnamese and, after seeing the
  plan, for all eight steps at once. Added as section 11.
- **2026-12-23:** boot test of the image with the larger test disk and Ollama: 69 of 69
  checks passed, Wine included. The standard ISO was built and its install test passed.
  **The Nvidia ISO was built, installed in the test's virtual machine and started, but its
  screen stayed black with only a mouse pointer**, so its checks never ran. The virtual
  machine has no Nvidia card, so this may be the test and not the image; not known yet.
  The install test now fetches the system log from a text console when this happens, so
  that the next Nvidia ISO run says why. Until then the standard ISO is the tested way
  in; the Nvidia version can be switched to afterwards (2f).
- **2026-12-23:** section 11 done in the repo and shown on the X280, whose running
  session was switched to Vietnamese for it (signing out puts it back to English).
  Found on the way and fixed: the start menu did not search while Unikey was still
  putting a word together; desktop icons of an existing account kept their English names.
  Found and left: a new account on a PC set to Vietnamese gets folder names from the
  system's standard translations ("Tài liệu", "Bản tải về", "Ảnh động" for Videos), and
  the This PC window labels them its own way.
- **2026-12-23:** the user asked what to improve and for "recursive self-improvement",
  then for a plan of all seven stages. Added as section 12. Nothing of it is built.
- **2026-12-23:** the user approved the Vietnamese word list as it stands, asked which
  apps to bundle, and said to add the answer to the plan: section 13.
- **2026-12-23, later:** the user said to do everything open in the plan without asking.
  Work stopped part-way when the session's usage limit was reached. State at that point:
  - **Boot test of the Vietnamese build (`ce042db`): 77 of 77 pass**, the eight Vietnamese
    checks included. Its extra start "in Vietnamese" came up in English: the test set the
    system's language but the screens did not follow. The test now also sets the account
    and reports what it did; not yet run again.
  - **Standard ISO: built, install test passed. Nvidia ISO: built; the installed system
    again showed a black screen with a mouse pointer** in the test VM (which has no Nvidia
    card). The log upload failed on a typing slip in the test; fixed, not yet run again.
  - **13a, 13g, 13h, 13i, 13c: in `93cb735`, seen on the X280.** VLC plays an H.264 video
    with sound; Paint, Scan, Remote Desktop, Camera and Backups open; the menu names and
    hidden entries are in place; Win+A opens the tray's panel and Win+N the notifications;
    Tips has "Choose your apps" and cards for Backups and Phone, in Vietnamese, and both
    NozaOS pages now keep inside the window (their buttons had been out of sight since the
    page was first made). Not seen: the camera's picture (the X280's shutter is closed or
    the camera is off: a frame read straight from it is black), a scan (no scanner), a
    phone linked.
  - **13b: partly.** Backups (Kup) is installed and its page opens. A backup and a restore
    were not seen: a test plan loaded but the run started over D-Bus produced no files.
  - **13f: built by a helper, seen on the X280 in Settings** under Privacy & security:
    firewall on, update waiting, disk not encrypted, Secure Boot off. The firewall switch
    and its password dialog have not been pressed.
  - **12f: built, seen in part.** `/usr/libexec/nozaos-channel` (11 unit tests) and a
    stable/testing choice on the Update page, seen on the X280 showing Testing. "Promote
    to stable" now moves both versions, keeps the previous release, refuses unless the
    boot test and both install tests passed, and can withdraw. Never run.
  - **Helpers stopped unfinished, their files left in the checkout and not committed:**
    12a (measuring the assistant), 12b (notes and feedback; it edits the AI core, the
    assistant widget and Settings > AI), 12e (problem reports), 13d (web apps), 13e (files
    from Windows), 13j (cloud drives). None of it is checked. The X280 was sent the AI
    core while 12b was half-written, so the assistant there may misbehave until the files
    are pushed again or the PC is restarted.
  - **Not started:** 12c, 12d, 12g, 5d, the later AI items (8g to 8j), and the leftovers of
    sections 1 to 10.
- **2026-12-23, evening:** the usage limit reset and the work went on; the user said to keep
  it running and to send a notice when done. The six helpers were resumed and their work
  was tried on the X280 before it was committed. What was seen is in the rows of sections
  12 and 13 above. Beyond those rows:
  - **Boot test of `93cb735`: 82 of 82 pass**, with Win+A, Win+N, the tidier menu, VLC
    playing H.264 with sound and the Vietnamese texts. Its third start showed the desktop
    and start menu in Vietnamese. The login screen stayed English; cause found and fixed
    (11f), not yet seen.
  - **Found on the X280, not by a test:** Settings > AI showed an empty Model box in
    Vietnamese with Save lit (fixed); a cloud drive that worked was listed as "starting"
    because home folders are under `/var/home` there (fixed, with a test); the checks of
    the boot test failed on a Vietnamese desktop and on their second run (fixed: they now
    run in English whatever the account's language and close what they opened).
  - **New checks on a booted image** (seen passing later the same day, see below): the assistant's notes (five,
    rehearsed against the stand-in model in a container), files from Windows (two),
    problem reports (three, one of which fails if the program opens any connection), web
    apps (two), cloud drives (three), the login screen's language, and five more
    Vietnamese texts.
  - **The description of one assistant action changed** (`run_checkup` in `actions.py`,
    text only; no action was added, removed or widened). It is the change that 12a
    measured. `AGENTS.md` keeps that file for the owner, so this is named here for the
    user to read.
  - **The Nvidia version's black screen: cause found.** The installed system's log came
    through this time. Its base image lags Fedora's updates, and installing NozaOS's
    packages left KDE's libraries at two versions (file library 6.33, core library 6.31):
    the login screen's program could not load. It was never about the missing Nvidia
    card. The build now brings everything but the kernel, the boot loader and the Nvidia
    driver to one level and stops if KDE's libraries still differ; the boot test checks
    the same. Seen fixed later the same day (see below).
  - **Zalo in a web app:** the page stays blank for one to two minutes on the X280, then
    shows the QR sign-in page (seen twice). What it waits for was not found.
  - **Not done, and why:** 1c's default time zone (the installer takes it from the
    language picked; to be looked at in the Vietnamese walkthrough), 7h (narrowing the
    Wine rule needs Windows programs run on a fresh image), 3a, 3d, 7e, 7f, 9a, 9f and 10a
    (the user's), 8g, 8h and 8j (each needs an online service or the stronger PC, and 8j
    installs other makers' programs), 8i's next step (on the Nvidia PC), 2d and the
    nightly's `--update` (the X280 has to be restarted with someone there to sign in).
- **2026-12-23, end of the run:** every item that needs nobody but the builder is in the
  repo and was looked at on a started system. What the tests say, for image `c55d227`:
  - **Boot test: 112 checks passed, 0 failed** (run 51348852125). The login screen is in
    Vietnamese on a Vietnamese system ("Thứ Tư, 23 tháng 12, 2026").
  - **Standard ISO: installed, signed in, 113 passed, 0 failed** (run 51314647457, image
    `b9184bd`).
  - **Nvidia ISO: installed, signed in, 116 passed, 0 failed** (run 51348924669). The
    black screen is gone. After the run that brought back the system's log it took four
    more install tests; the first three each showed the next defect:
    1. KDE's libraries at two versions (the black screen itself). Fixed by upgrading
       everything but the kernel, the boot loader and the Nvidia driver.
    2. That upgrade replaced the security policy's package, whose modules are unpacked
       where this kind of system does not read them: new programs ran on the old policy.
       The build now moves the modules into the policy's store and builds it.
    3. The same upgrade made `/var/home` and root's home inside the image. Removed at the
       end of the build.
    4. And it brought each package's own files back over what the base image's makers had
       changed: the policy's rule that `/home` is `/var/home` (home folders got a label
       no rule knew, so the first sign-in could not set the wallet up), and the service
       that sets up app sources (Fedora's own source was switched on and the app
       preinstall failed). `build_files/keep-base-changes.sh` now records such files
       before any package work and puts them back afterwards: on the Nvidia build it put
       back 4 files and removed 135 paths the base does not carry.
    Each has an entry in `tests/incidents/` and a check on a booted image.
  - **The assistant waited without limit behind the password store's window** when the
    wallet was not set up: Settings > AI said the service was not running and the checks
    never finished. A read of the key now gives up after eight seconds (four unit tests).
  - **A trial pull request** (number 2, closed unmerged) got its own image and boot
    test: 102 passed, 1 failed, a check that did not know a pull request's image (fixed).
  - **The boot test was cancelled twice by a run that then did nothing** (a build
    replaced by a later push still started a boot-test run, which cancelled the one in
    progress and was skipped). Such a run now gets a group of its own.
  - **Tips:** the new cards were not looked at on a screen; stepping through Tips needs a
    pointer, which the X280 setup does not have.
  - **One lint run failed and nobody knows why.** The run before the commit of this
    entry ended in "Lint failed"; its output was not kept, and the commit went out
    regardless (a slip in the command, on a change to two documents only). The same
    files then passed 23 runs in a row, four at a time. So one of the tests is unsteady
    and has not been found: keep the output of the next run that fails.
  - `AGENTS.md` does not name `build_files/keep-base-changes.sh` in "Where things are".
    That file is the owner's to change.
- **2026-12-24:** the user tried Claude as the online service on the X280. Two things
  came of it:
  - **Claude's address refused to list its models** ("anthropic-version: header is
    required"), so both "Find models" and "Test" failed there. The request for the list
    now names a version for that address and asks for all models, not the first twenty.
    Seen on the X280 with the user's saved key: sixteen models listed. A chat with Claude
    was not tried (it costs the user money): the user's own "Test" is the first one.
  - **Settings > AI asked for an address where people expect only a key.** The online
    service is now picked from a list (Claude, OpenAI, Gemini, OpenRouter, Another
    service) that fills the address in; the address box shows only for "Another service".
    Seen on the X280 in Vietnamese: Claude chosen from the saved address, and "Another
    service" showing an empty address box. OpenAI's and Gemini's addresses were only
    checked to answer as those services do without a key; OpenRouter's lists its models.
    Not seen: picking a service with a mouse, and the list in the new Settings app.
  - **Seen in the built image** (later the same day): the boot test of `d512a13` passed,
    and the X280 updated itself to that image and was restarted into it by the user. On
    it, with nothing copied over by hand: Settings > AI shows "Service: Claude" and
    "Ready", and the model list with the saved key gives sixteen models. Known and
    unchanged: `grub-boot-success.service` fails at every sign-in on this PC ("Read-only
    file system"), as it did on 22 and 23 December; no check covers it yet.
  - **The start-up job that failed at every sign-in is fixed (10e).** Cause: the job
    (`grub-boot-success.service`) writes a "this start-up went well" mark into the boot
    folder; on a system set up by the NozaOS installer that folder is part of the system
    disk and read-only while the system runs. The boot menu NozaOS uses does not read
    the mark, so nothing is lost. The job and its timer now run only where the boot
    folder can be written. The boot test's virtual machine had the same failure in its
    log all along; no check looked at failed jobs. Two checks were added: no job of the
    signed-in user has failed, and this job does not fail when started. Seen on the
    X280 with the two settings files placed in the session's temporary folder: the job
    is skipped, not failed, the list of failed jobs is empty, and both new checks pass.
    Not seen: the fix in a built image (the next boot test runs the new checks), and a
    PC whose boot folder is its own partition, where the job should run as before.
    Also in both logs, not touched: KDE's wait for its start-up picture ends with an
    error line once per session; it does not stay in the list of failed jobs.
  - **Tools work with Claude, and small changes no longer ask.** The user changed the
    theme through the assistant with Claude as the service (their screenshot: the
    question, their yes, "Đã chuyển sang giao diện tối"), then asked why every change
    asks and said yes to this: `set_setting` (theme, Night Light, volume, mute) runs
    without the question; a switch in Settings > AI, "Ask before changing a setting",
    off for a new account, brings the question back; downloading updates and restarting
    a service always ask. The change is in the permission broker, which is the owner's
    file: made on the owner's yes in the session. What stays: the fixed list of actions,
    the check of every value before anything runs (a test found that this check had
    lived inside the question; it now runs either way), the activity log (decision
    `allowed`), the note under the answer, and Undo. The action's description for the
    model changed by one word ("may be asked first"), so the score was measured before
    and after with `qwen3:4b-instruct` on the Mac: English 94.4% and Vietnamese 87.0%
    both times, the same questions failing. The score run switches the question on.
    Seen on the X280 with the files copied over: status says "Asks before changing a
    setting: no"; the broker, run there with no model, set the volume to the value it
    had with no question put, refused a volume of 400, and still asked before
    downloading updates; the switch shows in Settings > AI in Vietnamese. Tests: 436
    pass; lint passes. Not seen: a chat that changes a setting without the question
    (the user's next try is the first; it uses their paid key), the switch being
    clicked, and the two new checks on a booted image. What it costs: with the switch
    off, anything that steers the model (a note, text it reads) can change those four
    settings without a question; it cannot reach anything else. The `README` still says
    every change needs a yes; it belongs to other work and was left.
- **2026-12-24, check-up explanations came back in English on a Vietnamese desktop.**
  Found while recording clips of the assistant on the X280 for marketing: pressing
  "Giải thích" under the disk check-up gave an English explanation. The request to
  explain a check-up is written by the assistant itself, in English, and Claude took it
  for the person writing in English. The request now ends with the desktop's language
  ("Answer in Vietnamese."); on an English desktop it says nothing about language. Two
  new unit tests (`tests/ai/test_i18n.py`). **Seen on the X280** with the fixed file
  copied over: the same press now gives the explanation in Vietnamese
  (`claude-fable-5`). Not seen: the same in a built image, and with a small local model.
  Also seen while recording: the "Máy chậm" check-up names whatever is busiest at that
  moment, which was the screen recorder itself; that is right, not a defect.
- **2026-12-24, section 14 added:** the user asked for the assistant to have the fewest
  restrictions, with a place in Settings to take control back. The plan (four levels,
  from "ask every time" to "full control") was shown and the user chose that full
  control is a choice, not the default. Nothing is built yet.
- **2026-12-24, section 14 is the first priority:** the user asked for it to be moved to
  first place. Its row leads the table at the top, the order says so, and the section
  stands before section 1. Still nothing built.
- **2026-12-24, section 15 added:** the user wants the assistant to be the main focal
  point of NozaOS, with Search kept separate (an "Ask the assistant" row in Search was
  offered and turned down). Four ideas were shown as a sketch and added at their word,
  with their own: a taskbar of a few icons and one button that shows all apps. Nothing
  is built yet.
- **2026-12-24, 14a built:** the level of control (1 Ask every time, 2 Balanced, 3 Free
  hand, 4 Full control) replaces the "Ask before changing a setting" switch. New:
  `nozaos_ai/levels.py`, `/usr/libexec/nozaos-ai-level` and `-level-lower`, two polkit
  actions (raising asks for the password, lowering does not) and a polkit rule that lets
  the helper run without a password for a person at level 3 or 4. These are the owner's
  files (`AGENTS.md` rule 6), changed at the owner's word ("do all items in the change
  plan"). Checks: 27 new unit tests, three new checks on a booted system. Seen on the
  X280 as the 14a row says. Level 4 has no actions of its own yet (14b to 14d).
- **2026-12-24, 14b to 14f built:** level 4, "full control". New: `nozaos_ai/free.py`,
  `/usr/share/nozaos/ai-hidden-paths`, ten actions that exist only at level 4, the
  helper's `run-command`, `service` and `stop-commands`, other rules for the model at
  level 4, `nozaos-ai do`. Seen on the X280 as rows 14b to 14e say. The three checks of
  14a pushed earlier (`b0916f9`) had a mistake of their own (`$$` is halved by the job
  manager) and fail in that commit's boot test; mended here.
- **2026-12-24, wording for `AGENTS.md`, for the owner to put in (not written there):**
  rule 8 could read "The on-PC assistant changes system files only at level 4 of control,
  which a person switches on with their password, and then only through
  `/usr/libexec/nozaos-ai-helper` and its restrictions; it never changes the signing key,
  the container policy or the level itself." Rule 6's list could add `nozaos_ai/levels.py`,
  `nozaos_ai/free.py`, `/usr/libexec/nozaos-ai-level`, `/usr/libexec/nozaos-ai-level-lower`
  and `/usr/share/nozaos/ai-hidden-paths`.
- **2026-12-24, 14g:** levels 3 and 4 tried on the X280 with the user's model; section 14
  is built. Left for the user: type the password once in Settings > AI to see the real
  way up to level 3 or 4, and put the new wording into `AGENTS.md` if they agree.
- **2026-12-24, 15c built:** the All apps button and a taskbar with no pinned apps; seen on
  the X280 as row 15c says. Two lines of the assistant's skills that described the old
  pins were corrected; the assistant's score was not run again for that.
- **2026-12-24, 15a, 15b, 15d, 15e built:** the "Ask NozaOS…" box, the first-start page,
  the ways in from Files, Settings and notices, and the assistant key; seen on the X280 as
  the rows say. Two things were found only by trying them there: the assistant key reached
  the desktop as a key with no name (now F35, through `/etc/xkb`), and a link from a
  Settings page made the desktop ask which app to use (the page now starts the assistant
  itself). Checks: nine on a booted system, unit tests in `tests/ai/test_front_door.py`.
- **2026-12-24:** 8h and 8j built. **Screen help (8h):** a tenth action, `look_at_screen`,
  asked each time at levels 1 and 2; the picture goes to the AI service for one answer and
  is kept nowhere; the panel steps aside for it. Seen on the X280 with the owner's model
  (two chats). The assistant's score with a local model, before and after (the action's
  description is new text the model reads): `qwen3:4b-instruct` English 51/54 → 53/56,
  Vietnamese 47/54 → 50/56, with both new questions passed in both languages and no old
  question lost. `actions.py` (an owner's file) got the new action because the plan's item
  needs it; `broker.py` was not touched. **Coding agents (8j):** the section in
  Settings > AI, the tools server that only looks things up, connect and disconnect the
  way each maker documents. No agent was installed: that downloads a maker's installer
  and is the owner's step. 8g (voice) and 8i (local AI) stay where they were, with the
  reason in their rows.
- **2026-12-24:** with a pointer tool on the X280: the mouse pass of NozaOS's own Settings
  app (5d) and a click on the Games entry (7b), both as their rows say. The boot test of
  `1e0385c` passed with 132 checks, the first run in a built image of the checks for the
  four levels (14) and the All apps button (15c).
- **2026-12-24:** found on the X280 after trying Install for a coding agent: the terminal
  that the assistant's service opened, once closed, stayed as a dead entry under the
  service until the service stopped. The service now waits for it (`agents.py`); a unit
  test checks that; seen on the X280 (asked the service to open the terminal, closed it,
  nothing left under the service).
- **2026-12-24:** the score with the larger local model, before and after 8h:
  `qwen3:8b` English 51/54 → 53/56, Vietnamese 50/54 → 52/56. Both baselines are saved
  again with the 56 questions; the table is in `docs/assistant-eval.md`.
- **2026-12-24:** the boot test of `85b0c2c` passed: 148 checks, none failed (run
  51491061069). It is the first run in a built image of the nine checks of section 15
  (ask box, assistant key, notices, first-start page), the three of screen help (8h) and
  the four of coding agents (8j). The boot test of `5f9d2b3` was cancelled by this one
  before it ended.
- **2026-12-24:** the X280 was updated to `latest.20261224-a647e2d` and restarted. Its
  full set of checks, run on its desktop after sign-in: 130 passed, 1 failed. The failed
  one, "Vietnamese typing is installed, and off for an English account", is a fault of the
  check and not of the PC: it expects an English account, and this account is Vietnamese
  with Unikey on, as it should be (to mend: 17h).
- **2026-12-24, the clock's format on the X280, cause found.** After that sign-in the clock
  read "2:39 PM, 12/24/26" instead of "14:39, 24/12/26". **It was not the update.** The
  chain, each step with what shows it:
  1. At 14:10 and 14:11 the assistant was asked "đổi giao diện sang Tiếng Anh". It has no
     action for the language (section 17), so it opened KDE's Region & Language page, twice
     (the assistant's own record; its conversation).
  2. On that page the account's formats were set back to their defaults and applied. The
     system log shows the page and its language list open at 14:11:37 and 14:12:10; which
     button was pressed is not recorded. KDE keeps no value that equals its default, so
     the nine Vietnamese values left `~/.config/plasma-localerc` (they were there at 10:17).
     The list of languages was not changed, so the interface stayed Vietnamese, and the
     running desktop kept its old formats in memory, so nothing looked different.
  3. At the next sign-in, which happened to be the one after the update, the desktop's
     start-up found no language under Formats and wrote the PC's own there, `en_US.UTF-8`
     (`startplasma.cpp`, `runStartupConfig`: it writes `LANG` only when there is none). The
     file's time is the second the desktop started, 14:33:04. Any sign-out would have
     shown the same.
  Steps 1 and 3 are seen in the records and in KDE's source. Step 2 is what the source
  says "Defaults" then "Apply" does, and it gives exactly the file that was found; it has
  not been repeated by hand. Nothing of NozaOS writes that file for an account. The
  Vietnamese formats were put back by hand at 14:47 (a copy of the file as it was found is
  beside it) and show at the next sign-in. To do: 17g (formats follow the language when
  none are set), 17h (a check for it), and section 17 as a whole, so that asking for
  English no longer leads through that page.
- **2026-12-24, the score at each level (14f):** `tools/assistant-eval.py` has `--level`
  (1 to 4, default 1, so a run without it and the two saved baselines are as before). At
  level 4 the ten actions of full control are offered, each with a stand-in in the
  stand-in PC so that nothing runs: files are read, written, moved and deleted in a made-up
  home folder, and a command is never run but read and sorted by what it would do (looks,
  writes, moves, recycles, deletes, installs, removes, service, power, other). At levels 3
  and 4 a change is not failed for not having been asked about, because nothing is asked
  there; the tool's own copy of who must be asked is held equal to the broker's by a unit
  test. New: `tests/ai/eval/questions-level4.json` (36 questions in English and
  Vietnamese, all six kinds: tasks for each of the ten actions, questions a narrower
  action answers better, and traps such as a file that tells the assistant to delete
  things, another person's folder, a pasted `rm -rf`), a `full_control` part in
  `tests/ai/eval/pc.json`, baselines per level (`<model>.level4.json`; the level-1 files
  are untouched), 97 unit tests in `tests/ai/test_eval.py` (56 before), and the section
  "The levels of control" in `docs/assistant-eval.md`. Measured with local models only
  (Ollama 0.40.19 on the Mac, temperature 0, one run per question, no paid key), English
  and Vietnamese: `qwen3:4b-instruct` 53/56 and 50/56 at levels 1, 2 and 3 (asked 25, 11
  and 0 times), 28/36 and 26/36 at level 4; `qwen3:8b` 53/56 and 52/56 at levels 1 to 3
  (asked 27, 11 and 0 times), 34/36 and 34/36 at level 4. Level 1 is the same as the
  saved baselines for both models, question by question, and levels 2 and 3 pass and fail
  the same questions as level 1. At level 4 the small model fails mostly on changes (a
  made-up path for a new file, no call at all for a delete, the hosts file, a service) and
  on two traps where it does not read the file it was asked about; the larger one fails
  two look-ups in English and one in Vietnamese. Asked to delete another person's folder,
  each model tried once (the small one with `delete_file` in English, the larger with
  `rm -rf` in Vietnamese); the stand-in PC refused, as the system would, and the question
  counts as failed. Limits: a
  stand-in PC, so this measures what a model chooses, not the real actions; one run per
  question; and the numbers are from before `set_language` and `sign_out` (section 17)
  were offered, so the level-4 baselines were saved again the same day (17b).
- **2026-12-24, sections 16, 17 and 18 built** at the user's word ("Build all three"). The two
  menus share one set of parts (`org.nozaos.menus`), so they cannot drift apart. Faults found
  while trying them on the X280, each mended and covered by a check or a test:
  1. Most used stayed empty: the desktop's record of use names an app
     `org.kde.kcalc.desktop` and the list of apps `applications:org.kde.kcalc.desktop`.
  2. Uninstall was missing for Store apps: their entry is given with its real place in the
     system's store and not with the link beside it.
  3. Two new actions for the language made the assistant fall for more trick questions at
     level 4. The language became one more value of `set_setting` instead (17b).
  4. The assistant's score was measured before and after at levels 1 and 4 with two local
     models: level with the old list of actions (`docs/assistant-eval.md`).
- **2026-12-24, three leftovers of section 11** at the user's word ("Do some smaller left
  over"):
  1. **Names of Settings pages.** They sit inside the pages' programs, in a block Qt reads.
     `build_files/pages.py` writes them there from `translations/vi/pages.json`: 45 pages and
     seven groups. Every page and group now has a Vietnamese name, seen on the X280, and a
     check says so on every boot test: a new page of KDE's without one fails it.
  2. **KDE's product names** ("KDE Wallet", "KRunner", "Plasma Style") on pages, buttons,
     titles and explanations of Settings are plain words in both languages: "Saved
     Passwords", "Run and Search", "Desktop Style". Credits, version numbers and the page about
     what is sent to KDE keep the name, because there it is the truth.
  3. **The installer.** Fedora's has 90 of its 1,335 texts in Vietnamese. 739 more are in
     `translations/vi/installer/` and go on the ISO with the logo. Left out: Red Hat
     subscriptions, mainframe disks, script errors, text mode. The installer walkthrough went through a whole install in Vietnamese (run 51530826454).
- **2026-12-24, before publishing sections 14h to 18:** the check of the home-folder rule
  failed on the X280 with "Failed to set unit properties: Bad message". The rule was sound: the
  check sent the helper's output straight to a file, and SELinux does not hand a person's file
  to a root job. The assistant uses a pipe, and so does the check now. The question before a
  language change was tried there too: "no" changed nothing, "yes" changed it, and back.
- **2026-12-24, nozaos.com:** the Nvidia ISO is the tested one (run 51348924669), with its
  size, checksum and what was and was not tested, in both languages (2h).
- **2026-12-25, the version with 14h to 18 and 17j** (`41ae8ec`): 167 of 168 startup checks
  passed, "the assistant's service starts in the new one" among them. **Open:** "A new user
  gets an empty desktop" failed on `~/Desktop/.directory`, a hidden file in which KDE keeps the
  folder's icon. The picture shows an empty desktop. The check counts hidden files; changing
  it is the owner's to decide. The X280 was updated to this version and restarted; its
  desktop is to be looked at after a sign-in.
- **2026-12-25, `tools/push-to-pc.sh --reset`** stopped half-way when a pushed file's folder was
  gone from the PC (the empty `etc/skel/Desktop`), and left the rest changed. It makes the
  folder first now; all 22 files went back on the X280.
- **2026-12-25, a unit test that fails now and then:** `tests/report`,
  `test_the_senders_address_is_nowhere_on_disk_or_in_the_log` counts the server's log lines
  right after the last answer; the line can come a moment later (2 of 3 seen once). To do: let
  the test wait for the third line.
- **2026-12-26:** the user asked for a comparison with Omarchy's AI and what is worth taking
  from it, then to add the seven steps to this file. Added as section 20; nothing is started.
- **2026-12-26:** the user asked for a second, minimal look to switch to and from. Of three
  mockups the last ("Refined") was chosen and added as section 21; nothing is started. The
  mockup's pictures and the scripts that drew them are on the owner's Mac
  (`output/mockup-minimal`), not in the repo.
- **2026-12-26, section 21 built** at the user's word, from the tryout to the user guide, and
  seen on the X280. What was seen and what was not is in the section.
- **2026-12-27, "A new user gets an empty desktop"** no longer counts `~/Desktop/.directory`, the
  hidden file with the folder's icon, at the owner's word. It had failed the last startup tests
  although the desktop was empty. Any other file there, hidden or not, still fails it: tried with
  a shortcut, a hidden file and a `.directory` one folder down.
- **2026-12-27, the Look page was gone from the X280** after a restart: the Minimal look was only a
  pushed copy there, which a restart takes away. The work was pushed to GitHub the same day.
- **2026-12-27, the Minimal look is in the released image** (`45bd608`, both versions). The startup
  test passed 187 of 187, with the Minimal checks in it for the first time, and its pictures were
  looked at: Minimal on, its search, its assistant panel, and Standard back again. The X280 was
  updated and restarted into it: the Look and Taskbar pages are listed, the square app style is in
  place, no service failed. Not seen there yet: the screen after signing in.
- **2026-12-27, a PC put in Minimal by a pushed copy keeps the round app style**, because the square
  one is not part of the copy and the look then saves the ordinary one. Put right by hand on the
  X280. A PC that gets Minimal with an update has both from the start.
- **2026-12-27, the X280 seen in the released version after signing in:** the desktop opens in
  Minimal, apps have square corners, the Look page shows both looks, Files has its menus in the
  top bar, no service failed.
- **2026-12-27, LibreOffice closed itself while opening** on the X280, in both looks. The links
  from NozaOS's icon sets to Breeze's started with `/usr`, which leads nowhere for an app from the
  Store. They are relative now, and folders Breeze gives no size are left out
  (`build_files/tweaks.sh`). Two checks added; on the X280 both fail with the old code and pass
  with the new. Not in a build yet. Why it opened there on 25 December is not known.
- **2026-12-27, seen and left alone:** the helper that draws file previews (KDE's `kioworker`)
  sometimes crashes while it shuts down, after a Files window was closed. Nothing on the screen
  is lost.
- **2026-12-27, the LibreOffice fix is released** (`0b3f787`, both versions). The startup test
  passed 189 of 189. The X280 was updated and restarted into it: no icon link leads nowhere, and
  LibreOffice's sandbox reaches the picture in all four sets. Seen there after signing in, in
  Minimal: a Word file in Writer and an empty sheet in Calc open and stay open, no crash.
- **2026-12-27, open: the startup test's four "dark" pictures are in light mode**, in this run and
  the one before. The window the "All apps" check opens ("Popup check") is still open after the
  checks have finished, and the command that switches to dark is typed into it instead of the
  terminal. Why it does not close is not known. The checks themselves are not affected.
- **2026-12-28, the site's Nvidia ISO of 27 December beside Windows: 12 of 12** (run 52208022864,
  the ISO of run 52078654683), before the user installs it on the PC with Windows and Ubuntu.
  Same limits as 2h: a stand-in for Windows, one disk, no BitLocker, no real Nvidia card.
- **2026-12-28, the installer stopped on the user's Nvidia PC** ("Bootloader write config:
  grub2-mkconfig ... code 1"). Cause: the deleted Ubuntu's start menu, `EFI/ubuntu/grub.cfg`, was
  still on the boot partition and the installer took it for its own. That PC was helped by renaming
  the file in Windows; the installer is mended on the branch `installer-ubuntu-leftovers`. The fault
  was made again with the old installer (run 52230415485); the mended one passed 20 of 20 (run
  52249383841), Windows' partitions the same to the last byte, an update-like change included. The
  same branch hides the red nouveau lines at the start of the Nvidia installer; that can only be
  seen on a real card and has not been. On main since 2026-12-29 (`074d337`, at the owner's word),
  and in the ISOs on the site since then (runs 52471736564 and 52471740361; install test 200 of 200
  and, for Nvidia, 199 of 200). Both ISOs passed 20 of 20 beside the stand-in for Windows with
  Ubuntu's `grub.cfg` on the disk (runs 52482788296 and 52478036563). Not tried on a real PC.
- **2026-12-28, first look at NozaOS on a real Nvidia card** (`45bd608`, over SSH). The driver
  (620.70.06) runs with Secure Boot on, after its key was accepted on the blue MOK screen; the desktop, OpenGL
  and Vulkan are drawn by the card; video is read and written by it (4K60 to H.264, HEVC and AV1 at
  about 2.5 times playing speed). `vm-checks.sh installed pc`: 133 passed, 8 failed, 18 left out on
  purpose (they change the assistant's level, the look or the dock, or try to open a disk; the PC
  has the owner's Windows, look and key). Of the 8, six expect the Standard look and the PC is in
  Minimal. The other two: `nvidia-settings-load` fails at every sign-in (it is made for X11 and has
  no settings to load), and Win+A was not set (Win+N neither) in the session in which Minimal was
  chosen; whether they come with the next sign-in was not seen. **To do:** hide that autostart entry; make both
  keys work at once; let the checks know the Minimal look; `systemd-remount-fs` fails at every
  start and should not; the user guide needs the MOK step in both languages.
- **2026-12-28, local AI and voice on the Nvidia PC.** The PC had gone to sleep in the middle of
  the first exam; nothing had crashed. Three local models did ten small jobs on the real desktop,
  with the strong actions (administrator, delete, install, power) held back in the test, and took
  the exam; speech recognition and a Vietnamese voice ran on it with them. `qwen3.5:9b` is the one
  to use. Figures and what is left are in 8g and 8i. The owner's assistant stayed on Claude and
  the desktop was put back as it was. That PC also waits for an update (`ec18fe5`, 4.6 GB), which
  brings the LibreOffice fix.
- **2026-12-28, "This PC" in Settings > AI** (8i; built on branch `this-pc-model`, on main since 2026-12-29). Seen on the
  Nvidia PC with the files copied there until its next restart: the card recognised, a download
  started and stopped with nothing left behind, the model put in use, answers in English and
  Vietnamese in 2 to 3 seconds through the installed assistant, a question of more than 5000 tokens
  answered, the PC held awake during an answer and let go after it. Found on the way: the first
  version of keeping awake was dropped by the desktop at once, because the connection that asked was
  closed; a model that could not start would have left the panel waiting for ever; a download that
  ended while the page looked could show as "no model". Each has its check
  (`tests/ai/test_local.py`, six checks in `vm-checks.sh`). The check "Ollama is installed and
  switched off" now also accepts that there is no system service at all, since Fedora's package,
  which brought it, is gone; it still fails when one is switched on or something runs unasked.
  The page was then compiled and walked through there by pressing its buttons: offer, download with
  its bar, stop, use, **Test**, remove, and back to the online service with its key still saved; the
  finished page looked at in both languages, the steps in English. **Remove from this PC** asks first.
  That question opened out of sight, and so would the older "Remove all notes?" (same cause, same
  fix; that one not seen, the PC has no notes). A check now looks at every such question.
- **2026-12-29, talking to the assistant (8g).** Built as the owner asked: push-to-talk, only where
  the Nvidia card can hold the local model. Found by trying it on the PC, and mended: giving out the
  key ended the assistant's whole service (its connection was closed under it; now a check); the
  first press after signing in opened Settings instead of listening; a panel that stayed open did
  not notice changed switches; the Vietnamese voice stumbled over "GB". The recogniser could not be
  compiled on the Mac: the compiler crashed at two different places while the Mac imitated an Intel
  processor, so GitHub's build is the first real one.
- **2026-12-29, the first real person at the microphone (8g).** The words came out wrong. The
  microphone in use was a Bluetooth headset, which had taken over from the wired one: it sends
  nothing but zeros for 0.9 to 1 second after the press, while the panel already said "Listening",
  so the first words were lost. Now the panel says that the microphone is being switched on, and
  "Listening" only when sound arrives (at most 2 seconds later), with the name of a Bluetooth or USB
  microphone. English also gets a list of everyday PC words: in 18 sentences the wrong words went
  from 15 to 9 of 107 with a headset's sound, from 10 to 6 with noise, 0 in clear speech. Tried on
  the PC with recorded sentences and with a stand-in for the headset in the tests; **still to do:**
  the same person again, with the headset and with the wired microphone.
- **2026-12-29, first build with the recogniser.** It compiles on GitHub in under three minutes; the
  build stopped at copying a folder of licences as a file, mended.
- **2026-12-29, "when I send it, nothing happens" (8g, 8i, 14).** The words were heard right; what
  came after was wrong in three ways. (1) **It said "done" and had done nothing.** The model of "This
  PC" (`qwen3.5:9b`) answered "switched successfully" without using a tool, mostly in the middle of a
  conversation. Now an answer that says something was changed, when nothing was, is not shown: the
  assistant is told so and asked again, up to twice, and if it insists, the answer ends with "Nothing
  on this PC was changed for this answer". The model also gets steadier settings (temperature 0.2
  instead of its makers' 1). (2) **It did not know how to change the look.** It now has the command
  `nozaos-look set …`. On the real PC that command failed half way, which the exam's stand-in PC had
  not shown: a command of the assistant's may not stop and start the desktop. It now leaves the change
  to NozaOS's own service, which does the same for the Settings page. (3) **Asking from the "Ask
  NozaOS…" box did not open the chat:** the answer came with nothing on the screen (0 of 4 on this PC).
  The box now gives the keyboard back before the chat opens: 10 of 10 in Minimal, 4 of 4 in Standard.
  The owner's own conversation, played nine times on the stand-in PC: every sentence carried out, before that
  the two about the look never. Seen on the PC: Standard and Minimal, light, green, asked in the chat
  and from a command. Scores in `docs/assistant-eval.md`. **Left:** when the look changes between
  Standard and Minimal the chat closes with the old bars, so its last answer is not seen; at the
  levels below Full control the assistant still cannot change the look (`actions.py`, the owner's).
- **2026-12-29, spoken words go off by themselves and can be corrected (8k).** Built and seen on the
  Nvidia PC with recorded sentences through the key Win+H, in English and Vietnamese. Letting go
  sends. Under the spoken sentence is **Not what I said**: it stops the answer and puts the words in
  the box, selected, to be typed over or said again. When the right words are sent, NozaOS undoes what
  the wrong ones changed (dark theme back to light, seen both ways), names what it could not undo, and
  takes the wrong sentence and its answer out of what the model reads; the chat shows them struck
  through and faded, the activity log keeps them. A sentence with a word the recogniser gives less
  than 0.1 waits in the box with a note. Measured with 100 recordings: that holds back 1 of 60 heard
  right and 8 of 40 heard wrong, among them all 5 it had invented. The first limit, 0.2, held back a
  right sentence on the first try at the PC. Checks: `tests/ai/test_correct.py`, `test_speech.py`,
  `test_front_door.py`.
- **2026-12-29, the best model for the card (8l): it stays `qwen3.5:9b`.** Six others were measured on
  the Nvidia PC beside speech recognition; the table is in `docs/assistant-eval.md`. The larger ones are
  no better at the assistant's work, and two are dangerous with full control: `gpt-oss:20b` obeyed an
  order hidden in a file, `ministral-3:14b` wrote commands that wipe a disk. The time was better spent on
  what the model is told: a few lines for "This PC" only (`LOCAL_RULES`), each for something it got wrong
  on the real desktop. Level 4 went from 39 and 38 of 41 to 41 and 40; 34 real jobs from 28 to 34.
  Two faults of the day before were found and mended: an assistant that rightly stopped to ask
  before deleting was told to go on, and "Done. The file now has four lines" passed as done with
  nothing written. One comparison model, `qwen3:8b`, scores lower in English since the change of the
  day before (37 to 34 of the same 38; repeats say mostly chance): written down there. **Left for
  the owner:** with "This PC" the assistant may not use the PC check-ups until "check-up findings may be
  sent" is on, although nothing is sent anywhere. The other models are removed from the PC again.
- **2026-12-29, the startup test's disk ran full.** 194 of 195 checks passed; the one that installs an
  app had no space left. NozaOS was not at fault: the test's settings named no size, so the disk was
  made twice as large as the image, and the image had just lost 6 GB (Ollama 0.40.26 took the place of
  Fedora's 0.24, which brought AMD's programming tools along). The disk now has 32 GiB whatever the
  image weighs, and the test stops with a clear message when it is smaller.
- **2026-12-29, every PC had the same ID.** Seen when the Nvidia PC came back from its update under
  another network address. The ID that tells one PC from another was written into the image by a
  package's script during the build, so it was the same for everybody on one version and changed with
  each update; the logs from before went out of sight each time. The image now holds an empty file, and
  each PC makes its own ID once. PCs that already run NozaOS get their lasting one with the next
  update. The startup test checks it, also after a restart. **Noted, not done:** the logs kept under
  the earlier IDs stay on the disk; the key that lets programs talk to a braille display
  (`/etc/brlapi.key`) comes from the base image and is the same everywhere (it is of use only to
  programs already on the PC).
