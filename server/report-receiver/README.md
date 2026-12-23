# Report receiver

**Not deployed.** Nothing here runs anywhere, and no NozaOS PC has an address to send
to: `/usr/share/nozaos/report.conf` ships with an empty `address`. This folder is the
receiver for change plan item 12e, written so that it can be read and judged before
anyone decides to run it.

Two things have to happen first, and both are the owner's:

1. **The privacy page.** `docs/privacy-reports.md` is a draft. The owner decides what is
   asked, what is kept and for how long, and the page goes on the site.
2. **A yes to the receiver** on the project's web server.

## What it is

`receiver.py`, one file of plain Python with nothing to install. It listens on
`127.0.0.1:8377` and takes two kinds of message:

| Address | What arrives | What is kept |
| --- | --- | --- |
| `POST /report` | A problem report, as plain text, exactly as the person saw it on their screen before pressing Send | The text, as `reports/<reference>.txt`. The reference is eight random characters (`K7QF-2M9X`) and is the answer the PC gets |
| `POST /health` | Four lines: a marker, the version, standard or Nvidia, updated or went back | One is added to a counter in `health.json`. Nothing else |

What it does not keep: who sent it. The sender's address is used only to stop a flood
(five reports an hour, ten health notes a day from one address), in memory, scrambled
with a key that is made when the program starts; it is in no file and in no log line.
Nothing can be read back over the web: every `GET` answers 404.

Limits: a report is at most 200 kB, at most 5000 reports are kept, and reports older
than 90 days are deleted (`NOZAOS_RECEIVER_KEEP_DAYS`; the number is the owner's to
set). The time a report arrived is the date of its file.

## How it would be put on the web server

Only after the two steps above. On the server that hosts nozaos.com:

1. Copy `receiver.py` to `/opt/nozaos-report-receiver/receiver.py`.
2. Copy `nozaos-report-receiver.service` to `/etc/systemd/system/`, then
   `systemctl daemon-reload` and `systemctl enable --now nozaos-report-receiver`.
   The service runs as an account of its own and can write to one folder,
   `/var/lib/nozaos-reports`.
3. Put the lines of `nozaos-reports.caddy` inside the site block of nozaos.com and
   reload Caddy. Check that no `log` line covers `/api`.
4. Try it from another computer (the second command must answer 404):

       printf 'NozaOS problem report, format 1\n\ntest\n' | curl -sS --data-binary @- -H 'Content-Type: text/plain' https://nozaos.com/api/report
       curl -sS -o /dev/null -w '%{http_code}\n' https://nozaos.com/api/report

5. Only then give PCs the address: `address = https://nozaos.com/api` in
   `system_files/usr/share/nozaos/report.conf`, which reaches PCs with the next image.

## What is not built

- **Turning reports into issues.** The change plan wants reports to become issues that
  the maintenance agent (12d) reads. Today they are files in a folder for a person to
  read. A report must not be posted to a public issue tracker as it is: the redaction on
  the PC is careful, but a public page needs a person's eyes first.
- **Reading the counters.** `health.json` is a file on the server; nothing shows it yet.

## Tests

`tests/report/test_receiver.py` starts the receiver on this computer and sends to it.
They run with the rest of the report tests:

    PYTHONPATH=system_files/usr/lib/nozaos-report:system_files/usr/lib/nozaos-ai python3 -m unittest discover -s tests/report
