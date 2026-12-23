# The nightly run on real PCs

The boot test on GitHub runs NozaOS in a virtual machine. A virtual machine has no
real graphics card, no Wi-Fi, no sound card, no lid and no sleep. `tools/nightly.sh`
runs the same checks, and the ones a virtual machine cannot do, on PCs with NozaOS
installed (change plan 12c).

## What it does

It is started on the Mac and drives each PC over SSH. No key of the project sits on a
test PC.

    tools/nightly.sh user@pc [user@pc ...]

| Option | What it adds |
| --- | --- |
| `--update` | fetches the newest NozaOS on the PC and restarts into it first |
| `--go-back` | after the checks, goes back to the previous version, sees that it starts, and returns |
| `--sleep` | puts the PC to sleep for half a minute and wakes it |
| `--force` | sleeps even when somebody used the PC in the last seconds |
| `--accept-errors` | adds tonight's log errors to the PC's list of known ones |
| `--issue` | opens an issue in the repo when a check fails |

Without `--update` nothing on the PC is changed or restarted.

On the PC it runs every check of the boot test (`.github/scripts/vm-checks.sh installed
pc`, in English whatever the account's language) and then:

- somebody is signed in and the desktop runs
- the graphics driver is the real one, not the software fallback; on the Nvidia version
  it has to be Nvidia's, with `nvidia-smi` answering
- sound has a real output and a silent test sound plays
- the network is connected
- no service failed to start
- start-up took at most 90 seconds (`NOZAOS_NIGHTLY_START_LIMIT`)
- with `--sleep`: the PC sleeps, wakes, and the network and graphics are back
- the log's errors, with numbers and addresses taken out, compared with the list of
  errors this PC is known to have; a new kind of error fails the run

## Results

`output/nightly/<pc>/<date>/` holds the run's output and screenshots.
`output/nightly/<pc>/history.tsv` gets one line a run: date, version, passed, failed,
start-up seconds, new errors. `output/nightly/<pc>/known-errors.txt` is the PC's list
of known log errors. `output/` is not in the repository: results stay on the Mac. An
issue opened with `--issue` holds the names of the failed checks and their one-line
reasons, never the PC's log.

## What a PC needs

- NozaOS installed, and key login over SSH from the Mac (`tools/push-to-pc.sh` explains
  it).
- For `--update`, `--go-back` and `--sleep`: `sudo` without a password for the account.
- For `--update` and `--go-back`: an account that signs in by itself after a restart
  (Settings > Accounts on the PC). Without it the run reports "nobody is signed in"
  after its restart and stops there for that PC.
- The PC left on, on mains power and on the network at the time of the run.

A PC used for this is a test PC: an account that signs in by itself and `sudo` without
a password are not for a PC with anything private on it.

## Every night

On the Mac, as a launchd job or from `crontab -e`:

    30 2 * * * cd ~/Projects/nozaos && tools/nightly.sh --update --sleep --issue tester@192.168.1.50 >> output/nightly/cron.log 2>&1
    30 3 * * 0 cd ~/Projects/nozaos && tools/nightly.sh --go-back tester@192.168.1.50 >> output/nightly/cron.log 2>&1

The first line is the nightly run; the second rehearses "go back" once a week. The Mac
has to be awake at those times (System Settings > Energy, or `caffeinate`).

## State on 2026-12-23

Run twice by hand on the Lenovo X280 without `--update`: 83 checks passed, 6 failed.
The 6 are checks for things newer than the image installed there. Sleep and wake, the
network and graphics after waking, sound, and start-up time (31.9 s) passed.

Not yet tried: `--update` and `--go-back` (they restart the PC, and the X280's account
does not sign in by itself), `--issue`, a second PC, the Nvidia checks, and running by
schedule.
