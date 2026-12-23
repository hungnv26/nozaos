# Reports from your PC: what NozaOS asks, sends and keeps

> **DRAFT, awaiting the owner's decision.** Nothing described here is switched on.
> NozaOS ships with no address to send to, so today no PC sends anything, whatever is
> chosen on it. This page becomes the privacy page on the site only when the owner of the
> project has decided the points marked **[owner decides]** and said yes to a receiver.
> Written for change plan item 12e.

NozaOS can tell the project two things about a PC. Both are off until you say yes, and
you see what is sent, all of it, before it goes.

## The rules

- **Nothing leaves your PC unless you said so.**
- **You see exactly what is sent, every time, before it is sent.** What is on your screen
  is what goes: the same text, to the letter, with nothing added on the way.
- **No account, no number for your PC.** Nothing that is sent says who you are or tells
  your PC from another one.
- **You can always save a report instead of sending it**, read it in any text editor, and
  give it to whoever you choose.

## 1. Report a problem

*Start menu > Report a problem.* You write what went wrong. NozaOS puts a report together
and shows it to you whole, with the heading "This is everything that will be sent". Then
you choose: **Send**, **Save to a file**, or **Cancel**. Closing the window sends nothing.

### What is in a report

The exact list. There is nothing else.

| What | Example |
| --- | --- |
| What you wrote | "The screen stays black after sleep" |
| The NozaOS version, the day it was built, the name of the image, standard or Nvidia | NozaOS 0.1, 2026-12-23, nozaos:latest, standard |
| The maker and model of the PC | LENOVO 20KFS0PL00 (ThinkPad X280) |
| The processor and how much memory there is | Intel Core i5-8250U, 8 GB |
| The graphics driver in use | i915 |
| The language of the desktop | vi_VN.UTF-8 |
| The findings of the five PC check-ups (slow PC, Wi-Fi and network, disk space, crashed apps, updates). They can name a program that is keeping the PC busy or that crashed in the last week | "The disk is filling up: 18.2 GB free of 97.9 GB." |
| The names of services that failed | app-firefox@3f2a.service |
| Warnings and errors that programs wrote to the log since the PC was started: at most 200 lines from your session and 200 from the system | "kwin_wayland[1412]: kwin_core: Failed to open ~/[removed].pdf" |

A report is plain text of 200 kB at most.

### What is taken out before you see it

Log lines are written by programs, and programs mention names. Before the report is shown,
NozaOS takes out, and puts a word in square brackets in its place:

- your account name and your real name → `[user]`, `[name]`
- the name of your PC → `[pc]`
- the names of your Wi-Fi networks and of the networks nearby → `[network]`
- the name of the largest folder in your home, which the disk check-up mentions → `[folder]`
- e-mail addresses → `[email]`
- network addresses of devices (IPv4, IPv6, MAC) → `[ip]`, `[mac]`
- everything in your home folder: a path such as `/home/you/Documents/Tax 2025/form.pdf`
  becomes `~/[removed].pdf`. Only the ending of the file name stays. The same for USB
  sticks and other drives
- in web addresses, everything after `?` or `#`, and any name and password in front of `@`
- passwords, keys and tokens, and anything long enough to look like one → `[removed]`
- serial numbers, UUIDs and other long numbers that identify a device → `[id]`, `[removed]`

This is done by code that is tested against awkward cases (names with Vietnamese marks,
an account name that is also an everyday word, file names with spaces). **It cannot be
perfect**: a program can write something personal in a form nobody foresaw. That is the
reason the report is shown to you first. Read it. If something is in it that you do not
want to share, press Cancel.

What you write yourself is cleaned the same way and otherwise sent as you wrote it. Do not
write passwords or phone numbers into it.

### What is never collected

Not read at all, so it cannot be in a report by mistake:

- the machine id, the serial numbers of the PC, its mainboard and its disks, disk UUIDs
- your files, their names, or a list of what is in your home folder
- your settings files, including saved sign-ins for cloud drives, mail or Wi-Fi
- your browser history, the list of programs you have installed, the windows you have open
- log lines from before the PC was last started

Making a report opens no network connection. The Wi-Fi check-up in a report says what the
PC already knows about its connection; it does not go and test it.

## 2. The health note after an update

Off unless you switch it on. When it is on: the first time you sign in after NozaOS was
updated, or after it went back to the version before, you are shown a note of four lines
and asked **Send** or **Don't send**.

    NozaOS health note, format 1
    Version: 0.1 (2026-12-23)
    Variant: standard
    Result: updated

That is all of it: the version with the day it was built, standard or Nvidia, and
"updated" or "went back". No name, no number for your PC, no time. Two PCs on the same
version send the very same lines. The project adds one to a counter and keeps nothing
else. It is how the project notices that an update makes many PCs go back, without
knowing which PCs.

At most one note per version. If you say no, you are not asked again for that version.
Your PC remembers which version it last saw and last told
about, in a file in your home folder that is never sent.

*(Not built yet: the part that looks for a note when you sign in. Today only the command
`nozaos-report-problem --health-note` does.)*

## What the project keeps **[owner decides]**

Proposed. None of this is decided.

- **A report:** its text, as you sent it, and the day it arrived. Kept for **90 days**,
  then deleted. *(The owner decides the number of days.)*
- **A health note:** a count per version, variant and result. The note itself is not kept.
- **Who sent it:** not kept. The network address a report comes from is used for one
  thing, slowing down a flood from a single address, and only in memory, scrambled; it is
  written to no file and no log.
- **Your reference:** when a report is sent you get a short reference such as `K7QF-2M9X`.
  It is random. It is the only way to point at your report, so asking for a report to be
  deleted means giving that reference. *(The owner decides how such a request is made: an
  e-mail address or an issue.)*
- **Who reads reports:** the people who maintain NozaOS. A report is not published. If a
  report leads to a public issue, the issue describes the problem in the maintainer's own
  words. *(The owner decides whether an automatic helper may read reports too; change
  plan 12d.)*
- **Where:** on the project's own web server. *(The owner decides; nothing runs today.)*

## How to switch it off

- **Report a problem** sends only when you press Send, each time. There is nothing to
  switch off. With no receiver, as today, there is no Send button at all: only "Save to a
  file" and "Copy to clipboard".
- **The health note** is off unless you switched it on. To switch it off again, in a
  terminal:

      nozaos-report-problem --health-switch off

  *(A switch in Settings is not built yet.)*
- **To see what is set on your PC:**

      nozaos-report-problem --status
      nozaos-report-problem --health-note --dry-run

- **For a whole PC or an organisation:** an administrator can make sure nothing is ever
  sent by putting an empty `address =` line in `/etc/nozaos/report.conf`.

## Open points for the owner

1. How long reports are kept (proposed: 90 days).
2. Whether the health note is offered at all, and where its switch lives in Settings.
3. How someone asks for a report to be deleted.
4. Whether the maintenance agent (12d) may read reports, or only people.
5. The yes to the receiver on the web server (`server/report-receiver/README.md`), after
   this page is on the site.
