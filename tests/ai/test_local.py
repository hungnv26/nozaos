"""Tests for the model on this PC (local.py), against a stand-in Ollama.

No graphics card, no download: the stand-in answers /api/version and
/api/pull the way Ollama does, and hands questions to standin.py's model.
"""

import http.server
import json
import os
import threading
import time
import unittest
from unittest import mock

import standin
import support

from nozaos_ai import config, local
from nozaos_ai.core import Core
from nozaos_ai.history import History
from nozaos_ai.provider import Provider, ProviderError

BIG_CARD = "echo 'NVIDIA GeForce RTX 5060 Ti, 16311'"


class Ollama:
    """The two calls of Ollama's own interface that a download needs."""

    def __init__(self, steps=None, hold=None):
        outer = self
        self.pulled = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_arguments):
                pass

            def do_GET(self):
                standin.send_json(self, 200, {"version": "0.40.26"})

            def do_POST(self):
                outer.pulled.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200)
                self.end_headers()
                try:
                    for step in outer.steps:
                        self.wfile.write(json.dumps(step).encode() + b"\n")
                        self.wfile.flush()
                    while hold is not None and not hold.is_set():
                        self.wfile.write(json.dumps(outer.steps[-1]).encode() + b"\n")
                        self.wfile.flush()
                        time.sleep(0.02)
                    if not any("error" in step for step in outer.steps) and hold is None:
                        put_model_there()
                except OSError:
                    pass  # the download was stopped

        self.steps = steps if steps is not None else [
            {"status": "pulling manifest"},
            {"status": "pulling a", "digest": "a", "total": 6_000_000_000, "completed": 3_000_000_000},
            {"status": "pulling a", "digest": "a", "total": 6_000_000_000, "completed": 6_000_000_000},
            {"status": "verifying sha256 digest"}, {"status": "success"}]
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


def put_model_there():
    name, tag = local.MODEL.split(":")
    manifest = local.folder() / "manifests/registry.ollama.ai/library" / name / tag
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("{}")


class LocalCase(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.drm = self.home / "drm"
        self.drm.mkdir()
        os.environ["NOZAOS_DRM_DIR"] = str(self.drm)
        os.environ["NOZAOS_LOCAL_AI_PORT"] = str(support.free_port())
        # No systemd here: what would be started or stopped is written down.
        self.fake_commands({"nvidia-smi": BIG_CARD, "systemctl": f'echo "$@" >> "{self.home}/systemctl"'})
        self.core = Core(History(self.home / "history.db"))
        self.addCleanup(self.core.history.close)
        room = mock.patch.object(local, "free_bytes", return_value=100_000_000_000)
        self.room = room.start()
        self.addCleanup(room.stop)

    def ollama(self, **named):
        server = Ollama(**named)
        self.addCleanup(server.stop)
        os.environ["NOZAOS_LOCAL_AI_PORT"] = str(server.port)
        return server

    def asked_of_systemd(self):
        path = self.home / "systemctl"
        return path.read_text().splitlines() if path.exists() else []

    def finished(self):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            state = self.core.local()
            if not state["downloading"]:
                return state
            time.sleep(0.02)
        self.fail("the download did not end")


class WhatThePcCanHold(LocalCase):
    def test_a_large_card_is_offered_the_model(self):
        state = self.core.local()
        self.assertTrue(state["possible"], state)
        self.assertEqual(state["card"], "NVIDIA GeForce RTX 5060 Ti")
        self.assertFalse(state["installed"])
        self.assertEqual(state["obstacle"], "")

    def test_an_eight_gigabyte_card_is_enough_and_six_is_not(self):
        self.fake_commands({"nvidia-smi": "echo 'NVIDIA GeForce RTX 3060 Ti, 8188'"})
        self.assertTrue(self.core.local()["possible"])
        self.fake_commands({"nvidia-smi": "echo 'NVIDIA GeForce RTX 2060, 6144'"})
        state = self.core.local()
        self.assertFalse(state["possible"])
        self.assertIn("8 GB", state["obstacle"])
        self.assertFalse(self.core.local_step("download")["ok"])

    def test_a_pc_without_a_card(self):
        self.fake_commands({"nvidia-smi": "exit 9"})
        self.assertFalse(self.core.local()["possible"])

    def test_an_amd_card_is_found(self):
        self.fake_commands({"nvidia-smi": "exit 9"})
        device = self.drm / "card1" / "device"
        device.mkdir(parents=True)
        (device / "mem_info_vram_total").write_text(str(16 * 1024 ** 3))
        self.assertTrue(self.core.local()["possible"])

    def test_an_nvidia_card_without_its_driver_is_told_so(self):
        device = self.drm / "card0" / "device"
        device.mkdir(parents=True)
        (device / "vendor").write_text("0x10de\n")
        with mock.patch.object(local, "cards", return_value=[]), mock.patch.object(local.shutil, "which", return_value=None):
            self.assertIn("Nvidia version", self.core.local()["obstacle"])

    def test_a_full_disk(self):
        self.room.return_value = 8_000_000_000
        state = self.core.local()
        self.assertFalse(state["possible"])
        self.assertIn("6.6 GB", state["obstacle"])


class HowItIsRun(LocalCase):
    def test_on_this_pc_only_and_with_room_for_a_conversation(self):
        told = local.environment()
        self.assertTrue(told["OLLAMA_HOST"].startswith("127.0.0.1:"))
        # Ollama's own 4096 is filled by the assistant's rules and tools.
        self.assertEqual(told["OLLAMA_CONTEXT_LENGTH"], "32768")
        self.assertEqual(told["OLLAMA_NO_CLOUD"], "1")
        self.fake_commands({"nvidia-smi": "echo 'NVIDIA GeForce RTX 3060 Ti, 8188'"})
        self.assertEqual(local.environment()["OLLAMA_CONTEXT_LENGTH"], "16384")

    def test_each_account_has_its_own_port(self):
        del os.environ["NOZAOS_LOCAL_AI_PORT"]
        with mock.patch.object(os, "getuid", return_value=1000):
            first = local.port()
        with mock.patch.object(os, "getuid", return_value=1001):
            self.assertNotEqual(first, local.port())

    def test_the_service_is_shipped_and_not_started_for_anyone(self):
        units = support.REPO / "system_files/usr/lib/systemd/user"
        self.assertIn("nozaos-ai local serve", (units / local.UNIT).read_text())
        self.assertNotIn("[Install]", (units / local.UNIT).read_text())
        self.assertEqual([str(path) for path in units.glob(f"*.wants/{local.UNIT}")], [])

    def test_one_that_does_not_start_is_told_in_words(self):
        put_model_there()
        with mock.patch.object(local, "START_SECONDS", 2), self.assertRaises(local.LocalError):
            local.ensure_running()
        self.assertIn(f"--user start {local.UNIT}", self.asked_of_systemd())


class Download(LocalCase):
    def test_it_is_fetched_and_then_used(self):
        server = self.ollama()
        self.core.set_settings({"kind": "online", "url": "https://example.org/v1", "model": "m"})
        awake = []
        with mock.patch.object(local, "awake_hook", awake.append):
            self.assertTrue(self.core.local_step("download")["ok"])
            state = self.finished()
        self.assertEqual(state["problem"], "")
        self.assertTrue(state["installed"])
        self.assertEqual(server.pulled, [{"model": local.MODEL, "stream": True}])
        self.assertEqual(awake, [True, False])
        settings = self.core.get_settings()
        self.assertEqual(settings["kind"], "local")
        self.assertTrue(settings["configured"])
        # The service from before is still there to go back to.
        self.assertEqual((settings["url"], settings["model"]), ("https://example.org/v1", "m"))

    def test_the_bar_moves_and_the_service_stays(self):
        hold = threading.Event()
        self.addCleanup(hold.set)
        self.ollama(steps=[{"status": "pulling a", "digest": "a", "total": 6_600_000_000, "completed": 3_300_000_000}], hold=hold)
        self.core.local_step("download")
        deadline = time.monotonic() + 10
        while self.core.local()["percent"] != 50 and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual(self.core.local()["percent"], 50)
        # Otherwise the service would end itself after a quarter of an hour.
        self.assertTrue(self.core.busy())
        self.core.local_step("cancel")
        state = self.finished()
        self.assertEqual(state["problem"], "")
        self.assertFalse(state["installed"])
        self.assertFalse(local.folder().exists())
        self.assertFalse(self.core.busy())
        self.assertEqual(config.load()["kind"], "off")

    def test_a_download_that_breaks_off(self):
        self.ollama(steps=[{"status": "pulling manifest"}, {"error": "dial tcp: no such host"}])
        self.core.local_step("download")
        state = self.finished()
        self.assertIn("internet connection", state["problem"])
        self.assertEqual(config.load()["kind"], "off")
        self.assertFalse(self.core.busy())

    def test_removing_it_switches_the_assistant_off(self):
        put_model_there()
        self.core.set_settings({"kind": "local"})
        result = self.core.local_step("remove")
        self.assertTrue(result["ok"])
        self.assertEqual(result["settings"]["kind"], "off")
        self.assertFalse(result["local"]["installed"])
        self.assertIn(f"--user stop {local.UNIT}", self.asked_of_systemd())

    def test_removing_one_that_is_not_in_use_leaves_the_assistant_alone(self):
        put_model_there()
        self.core.set_settings({"kind": "online", "url": "https://example.org/v1", "model": "m"})
        self.assertEqual(self.core.local_step("remove")["settings"]["kind"], "online")


class Answers(LocalCase):
    def setUp(self):
        super().setUp()
        self.model = standin.StandIn().start()
        self.addCleanup(self.model.stop)
        for patch in (mock.patch.object(local, "MODEL", "stand-in"), mock.patch.object(local, "installed", return_value=True),
                      mock.patch.object(local, "address", return_value=self.model.url.removesuffix("/v1")),
                      mock.patch.object(local, "running", return_value=True)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_it_answers_without_thinking_and_without_the_key(self):
        os.environ["NOZAOS_AI_KEY"] = "the online service's key"
        awake = []
        with mock.patch.object(local, "awake_hook", awake.append), mock.patch("nozaos_ai.core.Provider", wraps=Provider) as made:
            self.assertTrue(self.core.set_settings({"kind": "local"})["ok"])
            started = self.core.ask("c1", "hello")
            while not (state := self.core.poll(started["request"]))["done"]:
                time.sleep(0.02)
        self.assertEqual(state["text"], "Hello from the stand-in model.", state)
        self.assertEqual(self.model.requests[-1]["reasoning_effort"], "none")
        self.assertEqual(self.model.requests[-1]["temperature"], 0.2)
        self.assertEqual(made.call_args.args[2], "")
        self.assertEqual(awake, [True, False])
        self.assertTrue(self.core.test()["ok"])

    def test_going_back_to_a_service_frees_the_card(self):
        self.core.set_settings({"kind": "local"})
        self.core.set_settings({"notices": False})
        self.assertEqual(self.asked_of_systemd(), [])
        self.core.set_settings({"kind": "online", "url": "https://example.org/v1"})
        self.assertEqual(self.asked_of_systemd(), [f"--user stop {local.UNIT}"])

    def test_a_model_that_cannot_start_ends_the_answer(self):
        # Before, an error at this point left the panel waiting for ever.
        self.core.set_settings({"kind": "local"})
        with mock.patch.object(local, "ensure_running", side_effect=local.LocalError("It could not be started.")):
            started = self.core.ask("c1", "hello")
            deadline = time.monotonic() + 5
            while not (state := self.core.poll(started["request"]))["done"] and time.monotonic() < deadline:
                time.sleep(0.02)
        self.assertTrue(state["done"])
        self.assertEqual(state["error"], "It could not be started.")

    def test_other_services_are_asked_as_before(self):
        self.core.set_settings({"kind": "network", "url": self.model.url, "model": "stand-in"})
        self.core.test()
        self.assertNotIn("reasoning_effort", self.model.requests[-1])


class NotThere(LocalCase):
    def test_it_cannot_be_chosen_before_it_is_downloaded(self):
        result = self.core.set_settings({"kind": "local"})
        self.assertFalse(result["ok"])
        self.assertIn("Download it first", result["message"])
        self.assertEqual(config.load()["kind"], "off")

    def test_a_model_deleted_by_hand(self):
        put_model_there()
        self.core.set_settings({"kind": "local"})
        local.shutil.rmtree(local.folder())
        self.assertFalse(self.core.get_settings()["configured"])
        self.assertIn("error", self.core.ask("c1", "hello"))
        # Another setting can still be changed.
        self.assertTrue(self.core.set_settings({"notices": False})["ok"])

    def test_too_long_a_text_is_told_in_words(self):
        class Full(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_arguments):
                pass

            def do_POST(self):
                standin.discard_body(self)
                standin.send_error(self, 400, "the prompt is longer than the context length currently available to the model")

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Full)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with self.assertRaises(ProviderError) as caught:
            Provider(f"http://127.0.0.1:{server.server_address[1]}", "m", on_this_pc=True).chat([{"role": "user", "content": "x"}])
        self.assertIn("Start a new chat", str(caught.exception))


class Page(unittest.TestCase):
    def test_every_question_on_a_settings_page_says_where_it_opens(self):
        # Without a parent it opened out of sight and only darkened the page
        # (seen 2026-12-28 with "Remove from this PC").
        for page in (support.REPO / "settings_pages").glob("*/ui/*.qml"):
            for block in page.read_text(encoding="utf-8").split("Kirigami.PromptDialog {")[1:]:
                with self.subTest(page=page.parts[-3], dialog=block.split("\n")[1].strip()):
                    self.assertIn("parent: page.QQC2.Overlay.overlay", block.split("onAccepted")[0])


if __name__ == "__main__":
    unittest.main()
