"""Coding agents (change plan 8j): programs of other makers that write and
change code from a terminal, with a model of their maker's behind them.

NozaOS ships none of them. For the ones listed here it can, when the person
asks: start the maker's own installer in a terminal (after showing what will
be run and from where), open the agent in a terminal, and connect NozaOS's
tools (tools_server.py) and guides to it, each in the way the maker
documents. An agent is the person's own program under their own account
with its maker: NozaOS gives it no rights and sees nothing of what it does.

How each maker wants it done was read from their documentation on
2026-12-24; the addresses are in docs/ai-interface.md.
"""

import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import threading

from .i18n import _

SERVER = ["nozaos-ai", "tools-server"]
# The name NozaOS's tools go by inside an agent.
NAME = "nozaos"
# NozaOS's guides, one folder each with a SKILL.md.
GUIDES = pathlib.Path("/usr/share/nozaos/skills")

AGENTS = {
    "claude": {
        "name": "Claude Code", "maker": "Anthropic", "program": "claude",
        "installer": "https://claude.ai/install.sh", "shell": "bash",
        "about": "https://claude.com/claude-code",
    },
    "codex": {
        "name": "Codex", "maker": "OpenAI", "program": "codex",
        "installer": "https://chatgpt.com/codex/install.sh", "shell": "sh",
        "about": "https://developers.openai.com/codex",
    },
}


class AgentError(Exception):
    """The step could not be done. The message is for the person."""


def home():
    return pathlib.Path(os.path.expanduser("~"))


def program(agent):
    """Where the agent's program is, or "". An installer puts it in the
    person's own programs folder, which a desktop app's PATH may not have."""
    name = AGENTS[agent]["program"]
    found = shutil.which(name)
    if found:
        return found
    for folder in (home() / ".local" / "bin", home() / "bin"):
        if os.access(folder / name, os.X_OK):
            return str(folder / name)
    return ""


# -- connected or not -------------------------------------------------------
def _codex_file():
    return home() / ".codex" / "config.toml"


CODEX_SECTION = "[mcp_servers.%s]" % NAME


def _codex_text():
    try:
        return _codex_file().read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


def _claude_servers():
    """The tools servers Claude Code has for every folder (its file ~/.claude.json)."""
    try:
        data = json.loads((home() / ".claude.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    return servers if isinstance(servers, dict) else {}


def _skill_links():
    """NozaOS's guides as Claude Code wants its skills: folders in ~/.claude/skills."""
    return {name: home() / ".claude" / "skills" / name for name in _guides()}


def _guides():
    try:
        return {entry.name: entry for entry in sorted(GUIDES.iterdir()) if (entry / "SKILL.md").is_file()}
    except OSError:
        return {}


def connected(agent):
    if agent == "claude":
        return NAME in _claude_servers()
    return any(line.strip() == CODEX_SECTION for line in _codex_text().splitlines())


def listing():
    return [{"id": agent, "name": entry["name"], "maker": entry["maker"], "about": entry["about"],
             "installed": bool(program(agent)), "connected": connected(agent)}
            for agent, entry in AGENTS.items()]


# -- steps ------------------------------------------------------------------
def _terminal(title, script):
    """Runs a script in a terminal window the person can read and close."""
    if not shutil.which("konsole"):
        raise AgentError(_("This PC has no terminal to run it in."))
    try:
        window = subprocess.Popen(["konsole", "--workdir", str(home()), "-p", "tabtitle=" + title, "-e", "bash", "-c", script],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  start_new_session=True)
    except OSError as error:
        raise AgentError(_("The terminal could not be started.")) from error
    # Waited for, so that a closed terminal does not stay behind as a dead
    # entry under the service for as long as the service runs.
    threading.Thread(target=window.wait, daemon=True).start()


def install_script(agent):
    """What the terminal runs for "Install": the maker's installer, after
    saying what it is and waiting for Enter."""
    entry = AGENTS[agent]
    said = [
        _("{name} is a program by {maker}. NozaOS did not make it and has not checked it.").format(**entry),
        _("This fetches and runs {maker}'s own installer:").format(**entry),
        "    curl -fsSL %s | %s" % (entry["installer"], entry["shell"]),
        _("It is installed for you alone, in your home folder. To use it you need an account with {maker}.").format(**entry),
        "",
    ]
    lines = ["printf '%s\\n' " + " ".join(shlex.quote(line) for line in said),
             "read -r -p %s _ || exit 0" % shlex.quote(_("Press Enter to install, or close this window to leave it. ")),
             "curl -fsSL %s | %s" % (shlex.quote(entry["installer"]), entry["shell"]),
             "echo",
             "read -r -p %s _" % shlex.quote(_("Done. Press Enter to close this window. "))]
    return "\n".join(lines)


def install(agent):
    _terminal(AGENTS[agent]["name"], install_script(agent))
    return _("A terminal has opened. The installer starts when you press Enter there.")


def open_agent(agent):
    path = program(agent)
    if not path:
        raise AgentError(_("{name} is not installed yet.").format(name=AGENTS[agent]["name"]))
    _terminal(AGENTS[agent]["name"], "exec " + shlex.quote(path))
    return _("Opened {name}").format(name=AGENTS[agent]["name"])


def _run(command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=60, check=False, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise AgentError(_("{name} did not answer.").format(name=command[0])) from error


def connect(agent):
    """Gives the agent NozaOS's tools, and Claude Code NozaOS's guides too."""
    path = program(agent)
    if not path:
        raise AgentError(_("{name} is not installed yet.").format(name=AGENTS[agent]["name"]))
    if agent == "claude":
        if not connected(agent):
            done = _run([path, "mcp", "add", "--scope", "user", "--transport", "stdio", NAME, "--", *SERVER])
            if done.returncode != 0 and "already exists" not in (done.stdout + done.stderr):
                raise AgentError((done.stderr or done.stdout).strip()[:300] or _("{name} did not answer.").format(name="claude"))
        for name, link in _skill_links().items():
            # Only where nothing is: a skill of the person's own with that name stays.
            if not link.exists() and not link.is_symlink():
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(_guides()[name])
    elif not connected(agent):
        # The section the maker documents for a tools server, in its own file.
        text = _codex_text()
        section = '%s\ncommand = "%s"\nargs = ["%s"]\n' % (CODEX_SECTION, SERVER[0], SERVER[1])
        _codex_file().parent.mkdir(parents=True, exist_ok=True)
        _codex_file().write_text(text + ("" if not text or text.endswith("\n") else "\n") + ("\n" if text else "") + section,
                                 encoding="utf-8")
    return _("{name} now has NozaOS's tools. It takes effect the next time it is opened.").format(name=AGENTS[agent]["name"])


def disconnect(agent):
    if agent == "claude":
        path = program(agent)
        if connected(agent) and path:
            _run([path, "mcp", "remove", NAME, "--scope", "user"])
        for name, link in _skill_links().items():
            # Only the links made here: they point into NozaOS's own folder.
            if link.is_symlink() and os.readlink(link) == str(_guides()[name]):
                link.unlink()
    else:
        # Takes out the section written above and nothing else: from its
        # heading up to the next heading.
        text = _codex_text()
        kept = re.sub(r"(?ms)^\[mcp_servers\.%s\][ \t]*\n(?:(?!\[).*\n?)*" % re.escape(NAME), "", text)
        if kept != text:
            _codex_file().write_text(re.sub(r"\n{3,}", "\n\n", kept), encoding="utf-8")
    return _("{name} no longer has NozaOS's tools.").format(name=AGENTS[agent]["name"])


STEPS = {"install": install, "open": open_agent, "connect": connect, "disconnect": disconnect}


def step(agent, what):
    """One step for one agent. Returns {"ok", "message", "agents"}."""
    if agent not in AGENTS or what not in STEPS:
        return {"ok": False, "message": _("That is not something NozaOS can do with a coding agent."), "agents": listing()}
    try:
        message = STEPS[what](agent)
    except AgentError as error:
        return {"ok": False, "message": str(error), "agents": listing()}
    return {"ok": True, "message": message, "agents": listing()}
