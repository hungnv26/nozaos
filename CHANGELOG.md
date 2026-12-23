# Release notes

The NozaOS version is the number in `build_files/version`. It is raised by hand when a
set of changes is ready for people to install; every image built in between carries the
same number and its own build date, which Settings > Update shows.

## 0.1 (in progress)

The first numbered version. Not released yet: see `changeplan.md` for what is still open.

- A Windows-like desktop on Fedora Kinoite 45: taskbar with a centred start menu,
  NozaOS light and dark themes, icons, window buttons, boot and login screens.
- Files, Settings, Task Manager, Store and Terminal under those names, in the menu and
  in their own windows.
- This PC: the user's folders and the drives in one window.
- Task Manager opens on a page with CPU, memory and disk graphs above the running apps.
- Settings is grouped the way Windows users expect, with two pages of NozaOS's own:
  NozaOS Update (check, restart to finish, go back to the previous version) and
  Windows apps.
- Windows programs run through Wine; Bottles manages them. LibreOffice and Thunderbird
  are installed in the background on a new system. Games offers Steam.
- The usual Windows shortcuts: Win+E, Win+I, Win+R, Win+S, Win+D, Win+L, Win+V,
  Win+Tab, Win+Shift+S, Ctrl+Shift+Esc.
- Signed updates, fetched daily in the background and started at the next restart.
- An installer ISO with the NozaOS look.
