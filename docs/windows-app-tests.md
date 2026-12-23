# Windows app test list

Run on a real PC before each release (`changeplan.md`, item 7e). The boot test in CI
only proves that Wine starts; this list is what shows whether real programs work.

**Status: the list is written; no row has been run yet.**

## How to test a row

1. Download the program from its maker's own site, in Windows.
2. Double-click the installer in Files. It should open with Wine without a question.
3. Install with the defaults.
4. Find the program in the start menu and start it from there.
5. Do the one thing in the "Try" column.
6. Look for it in Task Manager, close it, and remove it again from Windows apps (Bottles)
   or with its own uninstaller.

Write the result as **works**, **works with a flaw** (say which) or **fails** (say at
which step), with the date and the NozaOS version from Settings > NozaOS Update.

## Apps

| # | Program | Kind | Try | Result |
| --- | --- | --- | --- | --- |
| 1 | 7-Zip | Small installer (.exe) | Pack a folder, unpack it again | not run |
| 2 | Notepad++ | Small installer | Open, edit and save a text file in Documents | not run |
| 3 | IrfanView | Small installer | Open a photo from Pictures, save a copy | not run |
| 4 | SumatraPDF | Small installer | Open a PDF | not run |
| 5 | PuTTY | .msi installer | The window opens; connect to a server if one is at hand | not run |
| 6 | WinSCP | Installer | The login window opens | not run |
| 7 | FileZilla | Installer | The main window opens | not run |
| 8 | foobar2000 | Installer, sound | Play a music file: sound comes out | not run |
| 9 | VLC (Windows build) | Installer, video | Play a video with sound | not run |
| 10 | Audacity (Windows build) | Installer, microphone | Record five seconds, play them back | not run |
| 11 | Paint.NET | Needs .NET | Open and save a picture | not run |
| 12 | Greenshot | Tray program | It appears in the tray | not run |
| 13 | KeePass | Needs .NET | Make a new database and save it | not run |
| 14 | Calibre (Windows build) | Large installer | Add a book | not run |
| 15 | A portable program without an installer | .exe run in place | Double-click runs it | not run |
| 16 | A program that updates itself | Updater | It starts again after its update | not run |

## Games

Through Steam (Games in the start menu) unless noted.

| # | Game | Kind | Try | Result |
| --- | --- | --- | --- | --- |
| 17 | A free 2D game from Steam | Light | Reach the menu, play one minute, sound works | not run |
| 18 | A free 3D game from Steam | Uses the graphics card | Same; note the frame rate | not run |
| 19 | A game with a launcher of its own | Launcher inside Steam | The launcher shows and starts the game | not run |
| 20 | A game with a controller | Controller | The controller works without set-up | not run |
| 21 | A Windows game from outside Steam, through Bottles | Stand-alone installer | Install and reach the menu | not run |
| 22 | A game with kernel-level anti-cheat | **Expected to fail** | Confirm that it fails the way Tips says it does | not run |

## Things to watch in every row

- Text is sharp at the screen's scaling (125% on the test laptop).
- The program's windows have NozaOS window buttons and can be snapped with Win+arrows.
- Files it saves land in the user's Documents, not somewhere hidden.
- Copy and paste works between it and a NozaOS app.
