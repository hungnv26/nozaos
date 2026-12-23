# nozaos-webapp: a web site as an app

Item 13d of `changeplan.md` (and the mechanism 7d needs). A web site opens in a
window of its own, with its own icon on the taskbar and its own sign-in, as if it
were an installed app. For sites that have no app for this system.

Two parts:

- **`nozaos-webapp`** (this folder): the window. C++, Qt 6 WebEngine Widgets.
- **`nozaos-add-web-app`** (`system_files/usr/bin/`): "Add a web app" in the start
  menu. Asks for an address and a name and writes the menu entry. Bash and kdialog.

No site is preset and no site's logo is in the repo: the person adds their own.

## Not wired into the build yet

Nothing below "What the build needs" has been applied. Until it is, the image has
the menu entry "Add a web app" but not the program it starts.

## Use

```
nozaos-webapp --id zalo --name "Zalo" --url https://chat.zalo.me
```

| Option | What it does |
| --- | --- |
| `--id` | Short name: small letters, digits, hyphens. One web app per id |
| `--name` | Shown at the end of the window title and on notifications |
| `--url` | The address it opens. `https://` only, unless `--allow-http` |
| `--icon` | An icon name or a picture file. Without it: the site's own icon |
| `--user-agent` | For a site that refuses the web engine's usual name |
| `--allow-http` | Accept an `http://` address |
| `--allow-location` | Let the site *ask* where the person is. Without it: refused |
| `--inside SITE` | Links to this other site stay in the window too. Repeatable |

## What it does

- **One window**, no tabs, no address bar. The title is the page's title, then
  " — ", then the name (Qt adds that part from the application's display name).
  While the page shown is on another site (signing in through one, say), the title
  starts with that site's host name, since there is no address bar to show it.
- **Taskbar.** The window's name to the desktop is `nozaos-webapp-<id>`, the same
  as its menu entry, so the taskbar groups it under that entry and a pin works.
- **Its own profile** per id, in `~/.local/share/nozaos-webapps/<id>/`
  (`profile/` cookies and storage, `window.ini` size and zoom, `icon.png` the
  site's icon); what can be fetched again is in `~/.cache/nozaos-webapps/<id>/`.
  Cookies are kept across restarts, and two web apps share nothing.
- **Links.** A click on a link to another site opens in the default browser.
  "Site" means the registrable domain, from the system's public suffix list:
  `chat.zalo.me` and `id.zalo.me` are one site, `a.com.vn` and `b.com.vn` are two.
  Links within the site stay. So do the hops a site makes by itself (signing in
  through another site and coming back), and links on such a page to its own site.
  A link that asks for a new window: same site, it opens in this window; another
  site, in the browser; opened by a script without a click, nowhere.
  Right-click a link for "Open link in this window" when the rule guessed wrong.
- **Permissions.** Notifications, microphone, camera, screen sharing, reading the
  clipboard and holding the mouse pointer are asked about, per site, in a plain
  box. The web engine keeps the answers in `profile/` (the ones it can keep:
  not screen sharing, which is asked every time). "Ask about permissions again"
  in the right-click menu forgets them all. Location is refused without
  `--allow-location`. The list of installed fonts is always refused.
- **Notifications** go to the desktop's notification service
  (`org.freedesktop.Notifications`), under the web app's name. A click brings the
  window to the front and tells the site. Text from the site is shown as written,
  never read as HTML.
- **Downloads** go to the Downloads folder, never over an existing file, with a
  "Saved to Downloads" notification; a click on it shows the file in Files.
- **Uploads**, sign-in boxes and the page's own message boxes use Qt's and KDE's
  normal windows.
- **Runs once per id.** Started again, the first one comes to the front (a socket
  in `$XDG_RUNTIME_DIR`), carrying the desktop's activation token so that Wayland
  lets it.
- **Keys.** Ctrl+R and F5 reload; Alt+Left and Alt+Right back and forward;
  Alt+Home the start page; Ctrl+plus, Ctrl+minus, Ctrl+0 zoom (kept);
  F11 full screen; Ctrl+W and Ctrl+Q close.
- **Right-click menu.** Back, Forward, Reload, Start page, Copy link, Open link in
  the browser, Open this page in the browser, copy and paste, copy or save an image.
- **Light and dark** follow the desktop: the web engine tells pages what the
  desktop's colour scheme is.
- **Language.** Sites are told the desktop's languages. The program's own text is
  translated through ki18n, domain `nozaos-webapp`
  (`translations/vi/own/nozaos-webapp.po`).
- **The site's icon in the start menu.** The first time a web app runs, the site's
  icon is saved as `icon.png` and the menu entry's `Icon=` line is pointed at it,
  if the entry has the line `X-NozaOS-WebApp-Icon=auto` (the add tool writes it)
  and the icon is at least 32 pixels. Once only, because chat sites change their
  icon to show unread messages. Delete `icon.png` to take a new one.

## Safety

- Web security, certificate checks and the sandbox are never switched off. A page
  with a bad certificate shows the web engine's error page and nothing else.
- The web engine reads the program's command line and has switches of its own
  there (no sandbox, a debugging port). It is given the program's name only; an
  option this program does not know is an error.
- `QTWEBENGINE_REMOTE_DEBUGGING` and `QTWEBENGINE_DISABLE_SANDBOX` are removed
  from the environment at start. Of `QTWEBENGINE_CHROMIUM_FLAGS` only a short list
  of graphics switches is kept (`--disable-gpu` and the like, see `main.cpp`).
- `https://` only by default. The address may hold no user name or password.
- Only `http`, `https`, `mailto` and `tel` addresses are handed to other programs.
- The profile folder is readable by its owner only.

## Why Widgets and not Quick

Qt WebEngine has both. Widgets gives file-upload, sign-in and message boxes, the
right-click menu and shortcuts as ordinary C++ with ki18n texts, in four source
files and no QML files to install; the image has no `qml` runtime program, so a
compiled program was needed either way.

## What the build needs

Three packages at build time that the "pages" stage does not have:
`qt6-qtwebengine-devel`, `kf6-ki18n-devel`, `libpsl-devel`. (It has cmake,
gcc-c++, ninja-build, extra-cmake-modules and qt6-qtbase-devel already, the last
through qt6-qtdeclarative-devel. `pkgconf-pkg-config` comes with libpsl-devel.)

### Containerfile, the "pages" stage

```dockerfile
FROM ghcr.io/ublue-os/kinoite-main:45 AS pages
COPY settings_pages /src
COPY webapp /src-webapp
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=tmpfs,dst=/tmp \
    dnf5 install -y --setopt=install_weak_deps=False \
        cmake gcc-c++ ninja-build extra-cmake-modules \
        kf6-kcmutils-devel kf6-kcoreaddons-devel qt6-qtdeclarative-devel \
        qt6-qtwebengine-devel kf6-ki18n-devel libpsl-devel && \
    cmake -S /src -B /tmp/build -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF && \
    cmake --build /tmp/build && \
    DESTDIR=/pages cmake --install /tmp/build && \
    cmake -S /src-webapp -B /tmp/build-webapp -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF && \
    cmake --build /tmp/build-webapp && \
    DESTDIR=/pages cmake --install /tmp/build-webapp
```

The install step writes one file, `/pages/usr/bin/nozaos-webapp`.

### build_files/build.sh

Nothing to add: `cp -avf /pages/. /` already copies `/pages/usr/bin/nozaos-webapp`
into the image, and the translations step installs every `own/*.po`. Only the
comment above that line ("The Settings pages compiled…") is no longer the whole
truth.

### Run time

All in the image already, looked up on the X280 on 2026-12-23: `qt6-qtwebengine`
(6.140.1), `kf6-ki18n`, `libpsl` with `publicsuffix-list-dafsa`, `kdialog`,
`gettext`, `pgrep`, `setsid`. Screen sharing on Wayland goes through
`xdg-desktop-portal-kde`. Nothing to add to the package list.

### tools/translations.py, the OWN map

```python
    "nozaos-webapp": [ROOT / "webapp"],
```

With that line `tools/translations.py check` reports 0 problems (run on
2026-12-23 with the line added in memory). The add tool's texts are in
`translations/vi/own/nozaos.po` already, found through the existing `nozaos` line.

### tools/lint.sh

Nothing to add. It finds `nozaos-add-web-app` (shellcheck) and
`nozaos-add-web-app.desktop` (desktop-file-validate) by itself; both pass.

### tools/push-pages-to-pc.sh

To build on a test PC as well: add the three packages to the builder's package
list (an existing `nozaos-pages-builder` image must be rebuilt, or the script
will keep using the old one), copy `webapp` next to `settings_pages`, mount it at
`/src-webapp`, run the second set of cmake lines above with `DESTDIR=/out`, and
add `/usr/bin/nozaos-webapp` to the `restorecon` line.

### .github/scripts/vm-checks.sh

```bash
# The program that shows a web site as an app: there, with its libraries,
# and able to start. 124 is "still running when stopped", which is the pass.
webapp_runs() {
    local status=0
    nozaos-webapp --version | grep -q '^nozaos-webapp ' || return 1
    if ldd /usr/bin/nozaos-webapp | grep 'not found'; then return 1; fi
    QT_QPA_PLATFORM=offscreen XDG_DATA_HOME="${WORK}/webapp-data" XDG_CACHE_HOME="${WORK}/webapp-cache" \
        timeout 15 nozaos-webapp --id boot-test --name "Boot test" --url https://example.invalid || status=$?
    [[ "${status}" -eq 124 && -d "${WORK}/webapp-data/nozaos-webapps/boot-test/profile" ]]
}
check "The web app program starts" webapp_runs
check "Add a web app is in the menu" test -x /usr/bin/nozaos-add-web-app -a -f /usr/share/applications/nozaos-add-web-app.desktop
```

(Tried in the builder container on 2026-12-23: passes, and shellcheck is clean.
The address is one that cannot exist, so the check needs no network.)
And in `vietnamese_texts`:

```bash
        says nozaos-webapp "Don't allow" "Không cho phép" && says nozaos "Add a web app" "Thêm ứng dụng web" &&
```

## Build by hand

```
cmake -S webapp -B /tmp/build-webapp -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr
cmake --build /tmp/build-webapp
/tmp/build-webapp/bin/nozaos-webapp --help
```

On the X280 there is a podman image with everything needed,
`nozaos-webapp-builder` (`nozaos-pages-builder` plus the three packages); the
sources were compiled there in `~/.cache/nozaos-helper-webapp`.

## What has been checked, and what has not

Checked on 2026-12-23, on the X280, without a screen:

- compiles with no warnings against Qt 6.12.1, WebEngine 6.140.1, KF 6.33;
- `--help`, `--version` and wrong command lines, on the PC itself;
- in the builder container with Qt's `offscreen` platform: starts with the
  sandbox on, loads a page, runs its scripts, asks for its icon; two web apps
  keep separate folders; a second start of the same id hands over and leaves;
- the same-site rule, against the system's public suffix list;
- the add tool, against a stand-in for kdialog: adding, awkward names and
  addresses (quotes, `$`, `%`, backslashes survive the Exec line), http, replacing,
  removing with and without the saved data.

**Not seen on a screen, by anyone.** To try first:

1. Does the site accept the web engine? Zalo's site, and sign-in pages of large
   providers, sometimes refuse anything that is not a well-known browser. If so:
   `--user-agent` with a browser's string, added to the entry's `Exec=` line.
2. The taskbar: one icon per web app, grouped with its entry, and a pin that
   starts it. Whether the taskbar shows the site's icon on the first run, before
   the entry has it, depends on KWin and the task manager taking the window's
   own icon.
3. Starting it a second time: does the window come to the front?
4. A notification: shown under the web app's name, and does a click raise the
   window?
5. A call: the microphone and camera questions, then screen sharing, where the
   desktop's own chooser should follow ours.
6. The rest: a download, an upload, right-click, zoom kept after a restart,
   F11, dark mode, sign-in still there after a restart.
