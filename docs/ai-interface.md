# NozaOS AI: how the desktop talks to the core

The AI core is a per-user service written in plain Python
(`system_files/usr/lib/nozaos-ai/nozaos_ai/`). The desktop's own screens (the assistant on
the taskbar, Settings > AI) and the `nozaos-ai` command reach it over the session D-Bus.
Nothing else in NozaOS talks to a model.

| | |
| --- | --- |
| Bus name | `org.nozaos.AI` (started on first use) |
| Object path | `/org/nozaos/AI` |
| Interface | `org.nozaos.AI1` |

**Every argument and every return value is one string.** Structured data is JSON text in
that string. This keeps the interface the same for QML, Python and the shell.

## Settings

| Method | Takes | Returns |
| --- | --- | --- |
| `GetSettings()` | | `{"kind", "url", "model", "share_checkups", "allow_actions", "has_key", "configured"}` |
| `SetSettings(json)` | any of `kind`, `url`, `model`, `share_checkups`, `allow_actions` | `{"ok", "message", "settings": {…as GetSettings}}` |
| `SetKey(key)` | the API key; empty removes it | `{"ok", "message"}` |
| `Test()` | | `{"ok", "message"}` |
| `Models()` | | `{"ok", "models": [names], "message"}` |

`kind` is `"off"` (no model; the default), `"online"` (a service on the internet; the
address must start with `https://`) or `"network"` (another computer on the user's own
network). `url` is the address of an OpenAI-compatible service; `192.168.1.20:11434` is
accepted and read as `http://192.168.1.20:11434/v1`. `configured` is true when kind is not
off and both address and model are set. The key is kept in KDE Wallet, never in a file,
and is never returned: `has_key` only says whether there is one.

`message` is always a sentence that can be shown to the user as it is. Every call answers
within about 20 seconds, because D-Bus callers give up after 25; a `Test` that is still
waiting by then says so and can be tried again.

## Conversations

| Method | Takes | Returns |
| --- | --- | --- |
| `NewConversation()` | | a conversation id (a plain string, not JSON) |
| `Ask(conversation, text)` | | `{"request": id}` or `{"error": message}` |
| `Poll(request)` | | see below |
| `Cancel(request)` | | `{"ok": true}` |
| `Messages(conversation)` | | `[{"role": "user" or "assistant", "content"}]` |
| `ClearHistory()` | | `{"ok": true}` |

An answer arrives over time. Call `Poll` a few times a second until `done` is true:

```json
{
  "text": "the whole answer so far, not just the new part",
  "done": false,
  "ok": true,
  "error": "",
  "notes": ["Switched to the dark theme"],
  "confirm": null
}
```

- `notes` lists what the assistant did while answering, in plain words.
- `confirm` is `null`, or a question that has to be answered before the answer goes on:
  `{"id", "title", "detail", "kind"}` where kind is `"change"` or `"admin"`. Show `title`
  and `detail` exactly as given, with a yes and a no, and send the choice with
  `Answer(id, "yes")` or `Answer(id, "no")`. Unanswered questions count as no after two
  minutes. The text of the question is written by NozaOS's own code from the action
  about to happen, never by the model.
- When `done` is true and `ok` is false, `error` says why, in a sentence for the user.
- `Cancel` ends the answer at once: the next `Poll` has `done` true and no `confirm`. An
  open question counts as not answered.
- **Treat `text` as untrusted.** It is Markdown written by a model that may have read text
  from anywhere. Do not let it load pictures or other remote content, and open only
  http and https links, on the user's click.

## PC check-ups

| Method | Takes | Returns |
| --- | --- | --- |
| `Checkups()` | | `[{"name", "title", "about"}]` |
| `RunCheckup(name)` | | `{"name", "title", "findings": [{"level", "text", "advice"}], "facts": {…}}` |
| `ExplainCheckup(conversation, name)` | | as `Ask`; `{"error", "needs_consent": true}` when sharing is off |

`ExplainCheckup` runs the check-up again and sends that run's facts, so they can differ a
little from what a `RunCheckup` a moment earlier showed. An unknown name gives a normal
result with one note saying so.

Check-ups need no model. `level` is `"ok"`, `"note"` or `"problem"`. `facts` is what would
be sent to the provider if the user asks for an explanation; show it to them before the
first time, and turn `share_checkups` on only after they agree.

## Actions

The model can ask for these; every one goes through the broker in `broker.py`.

| Action | Kind | What it does |
| --- | --- | --- |
| `run_checkup(name)` | read | Runs a check-up (only when `share_checkups` is on) |
| `read_skill(name)` | read | Reads one of the guides in `/usr/share/nozaos/skills` |
| `find_files(query)` | read | Looks for files by name in the home folder |
| `get_setting(name)` | read | Reads one of the settings below |
| `open_app(name)` | read | Starts an installed app, with no arguments |
| `open_settings_page(page)` | read | Opens Settings at a page |
| `set_setting(name, value)` | change | `theme` (light, dark), `night_light` (on, off), `volume` (0 to 100), `mute` (on, off) |
| `install_updates()` | change | Downloads waiting system updates; they start at the next restart |
| `restart_service(name)` | admin | `NetworkManager`, `bluetooth` or `cups`, through the system's password dialog |

Read actions run at once. Change and admin actions wait for the user's yes (see
`confirm` above). An action that is not in this table is refused. Everything, allowed
or not, is written to the activity log.

| Method | Takes | Returns |
| --- | --- | --- |
| `Activity(limit)` | a number as text | `[{"id", "time", "action", "arguments", "kind", "decision", "result", "can_undo"}]`, newest first |
| `Undo()` | | `{"ok", "message"}`; puts back the last change that can be undone |

In an activity entry `time` is seconds since 1970, `arguments` is the action's own
arguments as an object of strings (`{"name": "theme", "value": "dark"}`), and `decision`
is one of `allowed` (a read action, no question needed), `yes`, `no`, `timeout` (nobody
answered), `refused` (not on the list, or bad arguments) and `undo`. `yes` says what the
user answered; `result` says whether the action then worked.

There is one key, used for whichever kind is chosen. `SetKey` does not return the new
state: call `GetSettings` again for `has_key`. `Test` and `Models` use the saved
settings, so save before calling them.

## Languages

Every text the core returns for a person to read is in the desktop's language: `message`
and `error`, the `title` and `about` of a check-up, the `text` and `advice` of a finding,
the `title` and `detail` of a question, `notes`, and `result` in the activity log. Show
them as they are; there is nothing to translate on the caller's side. An activity entry
keeps the language it was written in.

Names that code compares stay the same in every language: check-up names (`slow_pc`),
`level`, `kind`, `decision`, the names of actions and settings and their values (`dark`,
`on`), and the names inside `facts`.

The core reads the language once, when it starts, from `LANGUAGE`, `LC_ALL`,
`LC_MESSAGES` and `LANG`, the way gettext does. Its translations are
`translations/<language>/own/nozaos-ai.po` in the repo, installed as
`/usr/share/locale/<language>/LC_MESSAGES/nozaos-ai.mo`; a text with no translation, or a
language with no file, comes out in English. `nozaos_ai/i18n.py` says how to mark a text
in the code.

What the model is told (its rules, the descriptions of actions, the skills) is English
in every language. On a desktop that is not in English the model is also told which
language that is and to answer in it, unless the person writes in another one.

## The command

`nozaos-ai` does the same from a terminal: `status`, `set`, `set-key`, `test`, `models`,
`ask "…"`, `checkups`, `checkup NAME`, `explain NAME`, `activity`, `undo`, `skills`. `nozaos-ai --direct …` runs the
core inside the command itself, without the service.
