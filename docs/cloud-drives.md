# Cloud drives in Files

A person's OneDrive, Dropbox or Google Drive as a folder in the sidebar of Files. The
entry in the start menu is "Cloud drives" (`nozaos-cloud-drives`); the code is plain
Python in `system_files/usr/lib/nozaos-cloud/nozaos_cloud/`.

| Provider | How | Where it shows |
| --- | --- | --- |
| OneDrive (Microsoft) | rclone | `~/OneDrive` |
| Dropbox | rclone | `~/Dropbox` |
| Google Drive (Google) | KDE's Online Accounts page and KDE's Google Drive support | `gdrive:/` in Files |

The providers are named in plain text. No logo of theirs is used anywhere: the icon in the
menu and in the sidebar is Breeze's plain `folder-cloud`.

**Nothing here asks for, sees, stores or prints a password.** The person signs in on the
provider's own page.

## State of this, honestly

- Built and covered by unit tests with stand-ins for rclone and systemd.
- The unit and the whole path from "connect" to "disconnect" were run for real with rclone
  1.76.1, FUSE and a systemd user manager in a throwaway Fedora 45 container, against a
  local folder standing in for the cloud (`tests/cloud/try-local-mount.sh`, 35 checks).
- **Not done: a sign-in with a real account, for any of the three providers.** What
  rclone asks after the browser step is taken from rclone's source and from running its
  set-up up to the browser step; it has not been seen with a real OneDrive or Dropbox.
  The Google Drive route through KDE has not been tried at all on this image.
- Not seen yet on a NozaOS PC: the windows themselves, and how Files treats the folder
  (see "To look at on a real PC").

## How OneDrive and Dropbox work

[rclone](https://rclone.org) is a free program (MIT licence) that speaks to cloud storage.
Three things exist on the PC for each connected drive, all named after it (`onedrive`,
`dropbox`, `onedrive-2` for a second account):

1. **A section in rclone's settings file**, `~/.config/nozaos-cloud/rclone.conf`, holding
   the token the provider gave. This program has a settings file of its own; an rclone
   set-up the person made themselves (`~/.config/rclone/rclone.conf`) is never read or
   changed.
2. **The unit `nozaos-cloud@NAME.service`** (a systemd user unit), which runs
   `rclone mount NAME: ~/Folder`. It is switched on with `systemctl --user enable --now`,
   so the drive comes back at every sign-in.
3. **An entry in the sidebar of Files** (`~/.local/share/user-places.xbel`) that points at
   the folder.

`~/.config/nozaos-cloud/drives.json` lists the drives and their folders (no secrets), and
`~/.config/nozaos-cloud/NAME.env` tells the unit which folder.

### Signing in

"Connect" runs `rclone config create NAME onedrive --non-interactive` and then answers
rclone's questions one at a time (`rclone config update NAME --continue --state … --result
…`), the way rclone provides for programs that set it up:

| rclone asks | Answer |
| --- | --- |
| `config_is_local`: use this PC's browser? | yes. rclone opens the provider's sign-in page in the default browser and waits for the browser to come back to it on `127.0.0.1:53682` |
| `config_type` (OneDrive): which kind of place? | `onedrive`: a person's own drive, personal or from work |
| `config_driveid` (OneDrive): which drive? | the only one; with several, the person is asked |
| `config_drive_ok` (OneDrive): is this it? | yes |
| `config_refresh_token` (connecting again): replace the token? | yes |
| anything else | rclone's own default; a question that wants a secret typed in stops the set-up |

A small window waits meanwhile; closing it stops the waiting and removes the half-made
entry. A sign-in nobody finishes is given up after 15 minutes.

**Work or school accounts (OneDrive).** The same sign-in page takes them. Two things
differ. The organisation decides whether "rclone" may be used: where it has not allowed
it, Microsoft's page says an administrator has to approve, and the drive cannot be
connected until one does; nothing on the PC can change that. And such an account can have
several drives (its own, marked "business", and shared document libraries): the person
is asked which one, with their own drive offered first. SharePoint sites are not offered.

### What the unit does

```
rclone mount NAME: ~/Folder --config ~/.config/nozaos-cloud/rclone.conf
    --cache-dir ~/.cache/nozaos-cloud/NAME
    --vfs-cache-mode full --vfs-cache-max-size 2G --vfs-cache-max-age 72h
    --vfs-cache-min-free-space 1G --dir-cache-time 30m --poll-interval 1m --umask 077
```

- A file is fetched when it is opened and kept for three days, in at most 2 GB. A changed
  file is sent up a few seconds after it is closed.
- Before starting it waits up to half a minute for the network (`nm-online`). If rclone
  fails all the same (no network, the provider is down), systemd starts it again: after
  10 seconds at first, then less often, at most every 5 minutes, without giving up.
- Stopping unmounts with `fusermount3 -u`. Whatever happened to rclone, the unit then
  leaves an ordinary, empty folder behind **that cannot be written to** (mode 0500).
  Without that, a file saved in the folder while the drive is off would stay on the PC
  only, and the drive could not come back over it.

### How a drive is doing

`nozaos-cloud-drives --list` and the first window say it in plain words, from the unit's
state and its last log lines: on, starting, turned off, no connection to the internet
("comes back by itself"), sign-in expired ("Connect again"), the folder holds files that
are only on this PC, the provider is slowing the connection down.

## How Google Drive works, and why not through rclone

rclone 1.76 says, when asked to set up Google Drive with its built-in registration:
"rclone's shared Google Drive client_id is being retired and will stop working during
2026." The only way around that is for each person to register an application of their
own with Google, which is nothing to ask of someone who wants their files. So Google
Drive is not offered through rclone.

NozaOS already has KDE's Online Accounts page (with Google on it) and KDE's Google Drive
support for Files. "Connect Google Drive" therefore opens that page (`kcmshell6
kcm_kaccounts`) and puts "Google Drive" in the sidebar, pointing at `gdrive:/`. The
sign-in is Google's own, in a window KDE opens, and KDE keeps the account. This program
only counts whether a Google account is there (to say "not added yet"); it reads no
names.

Differences the person will notice: Google Drive is not a folder under the home folder,
so programs that are not KDE's reach its files less directly, and there is nothing to
turn on or off.

## Limits, as the first window says them

- Files are fetched when opened and need a connection. This is not a full copy to use
  offline, and not a sync client: a file never opened is not on the PC.
- The connection runs under rclone's own registration with Microsoft and Dropbox, shared
  by everyone who uses rclone. The providers sometimes slow it down.
- Files On-Demand marks, sharing links, version history and the providers' own apps are
  not there. Photos, documents and folders are.
- Each drive is for the person who connected it; other accounts on the PC cannot see it.

## Where the secret is

| File | What | Who can read it |
| --- | --- | --- |
| `~/.config/nozaos-cloud/rclone.conf` | **the tokens**: whoever has this file can read and change the person's cloud files | the person only: mode 0600, folder 0700, set again after every rclone command |
| `~/.config/nozaos-cloud/drives.json`, `NAME.env` | names and folders | the person |
| `~/.cache/nozaos-cloud/NAME/` | copies of files that were opened, and files on their way up | the person |

The program never prints or logs what is in `rclone.conf`, and never puts what rclone
prints during sign-in (a one-time web address) anywhere. The unit's log lines go to the
journal: they name files and folders of the drive when something fails, but hold no
token. **The problem-report tool must leave out `~/.config/nozaos-cloud/` entirely**, and
should treat the journal lines of `nozaos-cloud@*.service` like other lines that name a
person's files.

## Removing everything

For one drive: "Disconnect" in its menu, or `nozaos-cloud-drives --disconnect NAME`. That
stops and switches off the unit, takes the entry out of the sidebar, deletes the drive's
section (the token) from `rclone.conf`, and removes the fetched files and the empty
folder. **Nothing in the cloud is deleted**; the only rclone commands this program ever
runs are `config create`, `config update`, `config delete`, `listremotes` and, in the
unit, `mount`. If files changed on the PC have not reached the cloud yet, it says which
and asks first.

Disconnecting removes the token from the PC. To withdraw rclone's permission at the
provider as well, the person does that in their account on the provider's website (apps
with access). For Google Drive, the account is removed in Settings, under Online
Accounts.

By hand, for everything at once:

```sh
systemctl --user disable --now 'nozaos-cloud@*.service'
rm -r ~/.config/nozaos-cloud ~/.cache/nozaos-cloud
rmdir ~/OneDrive ~/Dropbox          # only removes them if they are empty
```

and remove the entries from the sidebar of Files with a right-click.

## The command

```
nozaos-cloud-drives                        the windows
nozaos-cloud-drives --list                 the connected drives, as JSON
nozaos-cloud-drives --connect onedrive     also: dropbox, google
nozaos-cloud-drives --reconnect NAME       sign in again
nozaos-cloud-drives --mount NAME           turn a drive on (and at every sign-in)
nozaos-cloud-drives --unmount NAME         turn it off; it stays connected
nozaos-cloud-drives --disconnect NAME      take it off this PC (--force: even with files not uploaded)
nozaos-cloud-drives --open NAME            show it in Files
… --dry-run                                print the commands, run none
```

Exit codes: 0 done, 1 a problem (said in one sentence), 2 wrong options, 3 stopped.

## Tests

```sh
PYTHONPATH=system_files/usr/lib/nozaos-cloud python3 -m unittest discover -s tests/cloud
tests/cloud/try-local-mount.sh        # on a PC with rclone, fuse3 and a signed-in session
```

The unit tests put stand-ins for rclone, systemctl, journalctl, fusermount3 and kdialog
on `PATH`; they sign in nowhere and mount nothing. `try-local-mount.sh` does it for real
without an account: with `NOZAOS_CLOUD_STAND_IN` set to a folder, `--connect try` shows
that folder as a drive through rclone's "alias" kind, by the same steps as a real one.

## To look at on a real PC

- A real sign-in for OneDrive (personal, and work or school) and for Dropbox, end to end.
- Google Drive through Online Accounts: whether Google lets KDE's registration sign in,
  and whether `gdrive:/` then lists the files.
- Whether Files lists a connected drive twice. KDE finds some mounted drives by itself
  and may show the rclone folder under "Devices" or "Remote" as well as the entry made
  here.
- Whether Files makes previews of the files in the folder. Each preview fetches the whole
  file; if it does, previews for these folders should be switched off.
- Sleep and wake, and a network that changes: the drive should come back by itself.
