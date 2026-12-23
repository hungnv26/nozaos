# nozaos-settings: the Settings app

Item 5d of `changeplan.md`. A Settings window in the layout of the mockup: the
groups down the left, with a search box above them, and on the right the cards of
the group chosen. A click on a card opens that settings page inside the same
window, with a way back.

The pages themselves are not written here. They are the settings pages KDE
provides, and the ones NozaOS adds in `settings_pages/`; this program only
arranges them and shows them. A page behaves as it does in KDE's own Settings,
because it is the same page.

Three parts:

- **`nozaos-settings`** (this folder): the program. C++, Qt 6 Widgets, KDE
  Frameworks 6.
- **`groups.json`** (`system_files/usr/share/nozaos/settings/`): which groups
  there are and which cards each has. Changing the arrangement means changing
  that file, not the program.
- **`nozaos-settings.desktop`** (`system_files/usr/share/applications/`): its
  menu entry, hidden for now.

## Not wired into the build yet, and not the default

Nothing below "What the build needs" has been applied: until it is, the image
has the list of cards and the hidden menu entry, but not the program.

And when it is built, nothing starts it by itself. The menu entry has
`NoDisplay=true`; "Settings" in the start menu, Win+I and every "open Settings"
button still open KDE's Settings. Making this one the default is a later
decision ("What it does not do yet" is the list to read first).

## Use

```
nozaos-settings                  the window
nozaos-settings kcm_kscreen      the window, with the Display page open
nozaos-settings kscreen          the same: "kcm_" may be left out
nozaos-settings --list           the groups and cards, as text
nozaos-settings --check          is groups.json sound for this PC?
```

| Option | What it does |
| --- | --- |
| `[page]` | A page to open at once, by its id (the name of its plugin file) |
| `--args "a b"` | Words handed to that page, for pages that open at a sub-page |
| `--list` | Prints each group (`id`, tab, name) and under it its cards (`page`, tab, name, tab, description). Needs no screen |
| `--check` | Reads `groups.json` and compares it with the pages installed. Ends with `OK` and exit code 0, or says what is wrong and exits 1. Needs no screen |

`--list` and `--check` print in the language of the session; run them with
`LANGUAGE=en` for English.

## What it does

- **One window for each account.** Started again, the window that is open comes
  forward, and opens the page named if one was. (The program is known on the
  session's message bus as `org.nozaos.nozaos-settings`; KDBusService does the
  rest.)
- **Groups and cards** come from `groups.json`. A card whose page is not
  installed, or is not for this kind of PC, is left out without a word, and a
  group left with no cards is left out too. So one list serves every edition.
- **Nothing is lost.** The last group, "More settings", takes every page that
  KDE's own Settings would list and that no card shows. It is filled by the
  program when it starts, with the same rules KDE's Settings uses to decide what
  to list, so a page a later KDE adds appears there without any change here.
- **A page opens inside the window**: a back button, the group and the page's
  name at the top, and at the bottom the buttons the page asks for (Defaults,
  Reset, Apply), each greyed out while it has nothing to do. Leaving a page with
  changes that are not applied asks first: Apply, Discard or Cancel. So does
  closing the window.
- **Search** looks through all groups: the card's name and description (in the
  session's language and in English), the page's own name and keywords, and the
  page id. Letters match without their marks, so "man hinh" finds "Màn hình".
  The word still being typed with Telex counts, so the cards follow each key.
- **Colours** are the desktop's (light and dark, and the accent colour); icons
  are the icon theme's. Nothing is blurred and nothing is see-through.
- **Keys.** Up and Down in the sidebar and among the cards, Right or Enter from
  the sidebar to the cards, Left back; Home and End among the cards. Enter opens
  a card. Esc or Alt+Left leaves a page; Esc also ends a search. Ctrl+F goes to
  the search box, Down from there to the first card found. Ctrl+Q closes.

## groups.json

```json
{
  "groups": [
    {
      "id": "system",
      "name": "System",
      "icon": "preferences-system",
      "cards": [
        {
          "page": "kcm_kscreen",
          "name": "Display",
          "description": "Resolution, scale, arrangement of screens",
          "icon": "video-display"
        }
      ]
    },
    { "id": "more", "name": "More settings", "icon": "preferences-desktop", "rest": true }
  ]
}
```

- `page` is the page's id: the name of its file under
  `/usr/lib64/qt6/plugins/plasma/kcms/` (or `…/kcms/systemsettings/`,
  `…/kcms/systemsettings_qwidgets/`) without `.so`. `kcmshell6 --list` prints
  them all.
- `name` and `description` are English and are ours: plain words for people who
  do not know Linux, the Windows term where there is one (`AGENTS.md`).
- `icon` is an icon name of the icon theme. One that does not exist is replaced
  by the general settings icon.
- Exactly one group has `"rest": true` and no cards: the one for all other pages.
  Cards there carry the page's own name, description and icon, as KDE's Settings
  shows them.
- A page appears on one card only.

The program refuses a file with a fault in it (a key it does not know, a page
on two cards, a missing name…) and then shows every page in one group, so a
slip in the file never leaves the person without settings. `--check` says what
the fault is, and `tests/settings/` catches most of them before a build.

## Translation

Domain `nozaos-settings`; Vietnamese in
`translations/vi/own/nozaos-settings.po`.

The names and descriptions in `groups.json` are translated through the same
domain: the program looks each English text up when it reads the file. The
translation tool only finds texts in source files, so every text of the data
file is repeated in `texts.cpp`, in a function nobody calls. **After changing a
name or a description in `groups.json`, make the same change in `texts.cpp`**,
then run `tools/translations.py update` and fill in the new text. The test
`tests/settings/test_groups.py` fails when the two disagree, or when a text has
no Vietnamese.

Cards in "More settings" are not ours to translate: they show the page's own
name in the session's language, where KDE has one.

## What the build needs

Not applied. The lines to add:

1. **`Containerfile`**, the `pages` stage. One more `COPY`, four more packages
   for the `dnf5 install` line (the first two are new; the last two come in
   anyway as dependencies, named so the build says what it uses), and one more
   build:

   ```
   COPY settings_app /src-settings
   ```
   ```
   kf6-kdbusaddons-devel kf6-kwindowsystem-devel kf6-kconfig-devel qt6-qtbase-devel
   ```
   ```
   cmake -S /src-settings -B /tmp/build-settings -G Ninja -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF && \
   cmake --build /tmp/build-settings && \
   DESTDIR=/pages cmake --install /tmp/build-settings
   ```

   That puts `/usr/bin/nozaos-settings` into `/pages`, which the image already
   copies whole. What it needs when it runs (kf6-kcmutils, kf6-kdbusaddons,
   kf6-kwindowsystem, kf6-ki18n, qt6-qtbase) is in the base image: KDE's own
   Settings uses the same.

2. **`tools/translations.py`**, in the `OWN` map, so that `update` and `check`
   know where the texts of this domain are:

   ```python
   "nozaos-settings": [ROOT / "settings_app"],
   ```

3. **`.github/scripts/vm-checks.sh`**: see the checks proposed in the report of
   this item; in short, `nozaos-settings --check` must end with `OK`.

## What it does not do yet

Each of these KDE's Settings does, and this program does not:

- **No lock on Apply** for pages that need the administrator's password. The
  password is still asked for (the page does that itself when it saves); it is
  only not announced on the button.
- **No Help button**, and no "highlight changed settings".
- **Pages that do not apply to this PC are still listed** when the page itself,
  and not its description, knows that (a touchpad page on a PC without one).
  They open and say so.
- **A page's own title shows under ours.** Most pages draw a header with their
  name; with the name at the top of the window it is there twice.
- **Esc and Alt+Left leave the whole page**, also from a sub-page inside it.
  The page's own back button is the way out of a sub-page.
- **The window does not remember its size.**
- **Every page starts its own QML engine**, where KDE's Settings shares one, so
  opening a page takes a little longer.
- **No storage bar, no "recommended" cards, no home page**: the mockup's
  window opens on System, and so does this.

## Trying it on the test PC

There is no script for this yet (`tools/push-pages-to-pc.sh` builds the
settings pages only). By hand, in a Fedora container with the packages named
above:

```
cmake -S settings_app -B build -G Ninja -DCMAKE_INSTALL_PREFIX=/usr && cmake --build build
sudo cp build/bin/nozaos-settings /usr/bin/
sudo mkdir -p /usr/share/nozaos/settings
sudo cp system_files/usr/share/nozaos/settings/groups.json /usr/share/nozaos/settings/
```

and the `.mo` file made from the `.po` goes to
`/usr/share/locale/vi/LC_MESSAGES/nozaos-settings.mo`. On an image-based system
`/usr` must first be made writable (`sudo bootc usr-overlay`); what is copied
there is gone at the next restart.
