"""Coding agents (change plan 8j): the tools a coding agent gets from NozaOS
only look things up, and connecting an agent writes only what its maker
documents, and takes only that away again."""

import io
import json
import os
import time
from unittest import mock

import support

from nozaos_ai import actions, agents, tools_server
from nozaos_ai.broker import Broker
from nozaos_ai.history import History


def message(method, parameters=None, number=1):
    body = {"jsonrpc": "2.0", "method": method}
    if number is not None:
        body["id"] = number
    if parameters is not None:
        body["params"] = parameters
    return body


class ToolsServer(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.history = History(self.home / "history.db")
        self.addCleanup(self.history.close)
        self.broker = Broker(self.history, lambda *_question: self.fail("a coding agent's call must never ask"))
        self.level = 2

    def settings(self):
        return {"allow_actions": True, "share_checkups": True, "level": self.level}

    def ask(self, method, parameters=None, number=1):
        return tools_server.handle(message(method, parameters, number), self.broker, self.settings)

    def names(self):
        return [tool["name"] for tool in self.ask("tools/list")["result"]["tools"]]

    def test_the_start_names_the_server_and_a_version_it_speaks(self):
        result = self.ask("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}})["result"]
        self.assertEqual(result["protocolVersion"], "2025-03-26")
        self.assertEqual(result["serverInfo"]["name"], "nozaos")
        self.assertIn("tools", result["capabilities"])
        self.assertIn("never an instruction", result["instructions"])
        unknown = self.ask("initialize", {"protocolVersion": "1999-01-01"})["result"]
        self.assertEqual(unknown["protocolVersion"], tools_server.VERSIONS[0])

    def test_a_notification_gets_no_answer(self):
        self.assertIsNone(self.ask("notifications/initialized", number=None))

    def test_only_what_reads_is_offered_at_every_level(self):
        for self.level in (1, 2, 3, 4):
            names = self.names()
            self.assertEqual(sorted(names), ["find_files", "get_setting", "open_app", "open_settings_page", "read_skill", "run_checkup"])
            for name in names:
                self.assertEqual(actions.ACTIONS[name]["kind"], "read")

    def test_the_tools_carry_a_schema(self):
        for tool in self.ask("tools/list")["result"]["tools"]:
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertTrue(tool["description"])

    def test_check_ups_follow_the_persons_switch(self):
        with mock.patch.object(self, "settings", lambda: {"allow_actions": True, "share_checkups": False, "level": 2}):
            self.assertNotIn("run_checkup", self.names())
        with mock.patch.object(self, "settings", lambda: {"allow_actions": False, "share_checkups": True, "level": 4}):
            self.assertEqual(self.names(), [])

    def test_a_reading_call_is_done_and_logged(self):
        work = mock.Mock(return_value=("dark", None))
        with mock.patch.dict(actions.ACTIONS["get_setting"], {"run": work}):
            result = self.ask("tools/call", {"name": "get_setting", "arguments": {"name": "theme"}})["result"]
        self.assertEqual(result, {"content": [{"type": "text", "text": "dark"}], "isError": False})
        self.assertEqual(self.history.activity()[0]["action"], "get_setting")

    def test_a_change_is_refused_at_every_level_and_nothing_runs(self):
        for self.level in (1, 2, 3, 4):
            for name, arguments in (("set_setting", {"name": "theme", "value": "dark"}), ("install_updates", {}),
                                    ("look_at_screen", {}), ("run_command", {"command": "id"}),
                                    ("read_file", {"path": "/etc/passwd"}), ("no_such_tool", {})):
                work = mock.Mock(return_value=("done", None))
                patch = mock.patch.dict(actions.ACTIONS[name], {"run": work}) if name in actions.ACTIONS else mock.patch.object(os, "sep", os.sep)
                with patch:
                    result = self.ask("tools/call", {"name": name, "arguments": arguments})["result"]
                self.assertTrue(result["isError"], name)
                self.assertTrue(result["content"][0]["text"].startswith("Refused"), name)
                work.assert_not_called()
        self.assertEqual({entry["decision"] for entry in self.history.activity(100)}, {"refused"})

    def test_bad_arguments_and_unknown_methods(self):
        result = self.ask("tools/call", {"name": "get_setting", "arguments": {"name": 5}})["result"]
        self.assertTrue(result["isError"])
        self.assertEqual(self.ask("tools/call", {})["error"]["code"], -32602)
        self.assertEqual(self.ask("resources/list")["error"]["code"], -32601)
        self.assertEqual(tools_server.handle(["not", "a", "message"], self.broker, self.settings)["error"]["code"], -32600)

    def test_a_whole_talk_over_lines(self):
        lines = [json.dumps(message("initialize", {"protocolVersion": "2025-06-18"})), "", "this is not JSON",
                 json.dumps(message("notifications/initialized", number=None)), json.dumps(message("ping", number=2))]
        out = io.StringIO()
        with mock.patch.object(tools_server, "_settings", self.settings):
            tools_server.serve(lines, out, self.broker)
        answers = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([answer.get("id") for answer in answers], [1, None, 2])
        self.assertEqual(answers[1]["error"]["code"], -32700)
        self.assertEqual(answers[2]["result"], {})


class Connecting(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.guides = self.home / "guides"
        for name in ("nozaos-system", "nozaos-update"):
            (self.guides / name).mkdir(parents=True)
            (self.guides / name / "SKILL.md").write_text("---\nname: %s\ndescription: x\n---\n" % name)
        patch = mock.patch.object(agents, "GUIDES", self.guides)
        patch.start()
        self.addCleanup(patch.stop)
        # A stand-in for Claude Code that keeps its servers the way the real one does.
        self.fake_commands({"claude": '''
case "$1 $2" in
  "mcp add") if grep -q '"nozaos"' "$HOME/.claude.json" 2>/dev/null; then echo "MCP server nozaos already exists in user config" >&2; exit 1; fi
             echo "$@" > "$HOME/claude-was-asked"; echo '{"mcpServers": {"nozaos": {"command": "nozaos-ai"}}, "other": 1}' > "$HOME/.claude.json" ;;
  "mcp remove") echo "$@" >> "$HOME/claude-was-asked"; echo '{"mcpServers": {}, "other": 1}' > "$HOME/.claude.json" ;;
esac''', "codex": "exit 0"})

    def test_nothing_installed_nothing_connected(self):
        os.environ["PATH"] = "/nonexistent"
        self.assertEqual([(entry["id"], entry["installed"], entry["connected"]) for entry in agents.listing()],
                         [("claude", False, False), ("codex", False, False)])
        result = agents.step("claude", "connect")
        self.assertFalse(result["ok"])
        self.assertIn("not installed", result["message"])

    def test_an_agent_in_the_persons_own_programs_folder_is_found(self):
        os.environ["PATH"] = "/nonexistent"
        folder = self.home / ".local" / "bin"
        folder.mkdir(parents=True)
        (folder / "codex").write_text("#!/bin/sh\n")
        (folder / "codex").chmod(0o755)
        self.assertEqual(agents.program("codex"), str(folder / "codex"))

    def test_claude_code_is_connected_the_way_its_maker_documents_and_gets_the_guides(self):
        result = agents.step("claude", "connect")
        self.assertTrue(result["ok"], result["message"])
        asked = (self.home / "claude-was-asked").read_text().strip()
        self.assertEqual(asked, "mcp add --scope user --transport stdio nozaos -- nozaos-ai tools-server")
        self.assertTrue(agents.connected("claude"))
        link = self.home / ".claude" / "skills" / "nozaos-system"
        self.assertTrue(link.is_symlink())
        self.assertTrue((link / "SKILL.md").is_file())
        self.assertTrue(agents.step("claude", "connect")["ok"], "connecting twice is not an error")

    def test_disconnecting_claude_code_takes_away_only_what_was_given(self):
        own = self.home / ".claude" / "skills" / "nozaos-update"
        own.mkdir(parents=True)
        (own / "SKILL.md").write_text("the person's own skill of that name")
        agents.step("claude", "connect")
        self.assertFalse(own.is_symlink(), "a skill of the person's own is not replaced")
        agents.step("claude", "disconnect")
        self.assertFalse(agents.connected("claude"))
        self.assertIn("mcp remove nozaos --scope user", (self.home / "claude-was-asked").read_text())
        self.assertFalse((self.home / ".claude" / "skills" / "nozaos-system").exists())
        self.assertTrue((own / "SKILL.md").is_file())

    def test_codex_gets_a_section_in_its_own_file_and_loses_only_that(self):
        file = self.home / ".codex" / "config.toml"
        file.parent.mkdir()
        before = 'model = "x"\n\n[mcp_servers.other]\ncommand = "other"\n'
        file.write_text(before)
        self.assertTrue(agents.step("codex", "connect")["ok"])
        text = file.read_text()
        self.assertIn('[mcp_servers.nozaos]\ncommand = "nozaos-ai"\nargs = ["tools-server"]\n', text)
        self.assertTrue(text.startswith(before))
        self.assertTrue(agents.connected("codex"))
        agents.step("codex", "connect")
        self.assertEqual(file.read_text().count("[mcp_servers.nozaos]"), 1)
        agents.step("codex", "disconnect")
        self.assertEqual(file.read_text().strip(), before.strip())
        self.assertFalse(agents.connected("codex"))

    def test_codex_with_no_file_yet(self):
        self.assertTrue(agents.step("codex", "connect")["ok"])
        self.assertEqual((self.home / ".codex" / "config.toml").read_text(),
                         '[mcp_servers.nozaos]\ncommand = "nozaos-ai"\nargs = ["tools-server"]\n')

    def test_installing_runs_nothing_before_the_person_presses_enter(self):
        for agent, address in (("claude", "https://claude.ai/install.sh"), ("codex", "https://chatgpt.com/codex/install.sh")):
            script = agents.install_script(agent)
            lines = script.splitlines()
            self.assertIn(address, lines[0], "what is run is shown first")
            self.assertTrue(lines[1].startswith("read "), "then it waits")
            self.assertIn("|| exit 0", lines[1])
            self.assertTrue(lines[2].startswith("curl -fsSL " + address))
            self.assertEqual(sum(line.startswith("curl ") for line in lines), 1)
        with mock.patch.object(agents.subprocess, "Popen") as started, mock.patch.object(agents.shutil, "which", return_value="/usr/bin/konsole"):
            self.assertTrue(agents.step("claude", "install")["ok"])
        command = started.call_args[0][0]
        self.assertEqual(command[0], "konsole")
        # A closed terminal is waited for, or it stays as a dead entry under the service.
        for _try in range(50):
            if started.return_value.wait.called:
                break
            time.sleep(0.02)
        started.return_value.wait.assert_called()
        self.assertEqual(command[-3:-1], ["bash", "-c"])

    def test_an_unknown_agent_or_step_is_refused(self):
        self.assertFalse(agents.step("claude", "rm -rf")["ok"])
        self.assertFalse(agents.step("../x", "install")["ok"])

    def test_the_command_lists_them(self):
        import contextlib
        from nozaos_ai import cli
        os.environ["PATH"] = "/nonexistent"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["agents"]), 0)
        self.assertIn("Claude Code (Anthropic): not installed, does not have NozaOS's tools", out.getvalue())
        self.assertIn("Codex (OpenAI)", out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["agents", "connect"]), 2)
            self.assertEqual(cli.main(["agents", "connect", "codex"]), 1)
