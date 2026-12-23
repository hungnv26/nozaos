"""Tests for .github/scripts/vm-host.py, the CI host's helper for test virtual machines.

It hands out files, takes results back, and is also the stand-in model a VM
talks to. The script is run the way the workflows run it, on a free port.
"""

import json
import shutil
import sys
import unittest

import support
import standin
from nozaos_ai import provider

SCRIPT = str(support.REPO / ".github" / "scripts" / "vm-host.py")


class VmHostTest(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.offered = self.home / "offered" / "vm-checks.sh"
        self.offered.parent.mkdir()
        self.offered.write_text("echo these are the checks\n")
        self.saved = self.home / "from-the-vm"
        self.port = support.free_port()
        self.address = f"http://127.0.0.1:{self.port}"
        support.start_script(
            self, [sys.executable, SCRIPT, str(self.port), str(self.saved), str(self.offered)], self.port,
            {"STANDIN_KEY": ""})

    # -- what it did before it was also a model ---------------------------------
    def test_it_hands_out_the_files_it_was_given(self):
        status, data = support.fetch(self.address + "/vm-checks.sh")
        self.assertEqual(status, 200)
        self.assertEqual(data, b"echo these are the checks\n")

    def test_it_hands_out_nothing_else(self):
        for name in ("/", "/other.sh", "/offered/vm-checks.sh", "/../vm-checks.sh", "/v1", "/v1/other"):
            with self.subTest(name=name):
                self.assertEqual(support.fetch(self.address + name)[0], 404)

    def test_it_saves_what_the_vm_sends(self):
        status, _ = support.fetch(self.address + "/results.txt", b"PASS  everything\n", method="PUT")
        self.assertEqual(status, 201)
        self.assertEqual((self.saved / "results.txt").read_bytes(), b"PASS  everything\n")

    def test_it_saves_nothing_outside_its_folder(self):
        for name in ("/../escaped.txt", "/folder/file.txt", "/.hidden", "/v1/models"):
            with self.subTest(name=name):
                self.assertEqual(support.fetch(self.address + name, b"data", method="PUT")[0], 400)
        self.assertFalse((self.home / "escaped.txt").exists())
        self.assertFalse(self.saved.exists())

    # -- the stand-in model -------------------------------------------------------
    def test_it_lists_the_stand_ins_models(self):
        status, data = support.fetch(self.address + "/v1/models")
        self.assertEqual(status, 200)
        self.assertEqual([entry["id"] for entry in json.loads(data)["data"]], list(standin.MODELS))

    def test_the_ai_core_can_talk_to_it(self):
        # As the VM's assistant would, with "url" set to the host's address.
        through_host = provider.Provider(f"127.0.0.1:{self.port}", "stand-in")
        self.assertEqual(through_host.test(), "It works: stand-in answered.")
        pieces = []
        answer = through_host.chat([{"role": "user", "content": "think"}], on_text=pieces.append)
        self.assertEqual(answer["content"], "Visible answer.")
        answer = through_host.chat([{"role": "user", "content": "dark theme"}], tools=[{"type": "function"}])
        self.assertEqual(answer["tool_calls"][0]["name"], "set_setting")
        self.assertEqual(answer["tool_calls"][0]["arguments"], {"name": "theme", "value": "dark"})

    def test_it_gives_the_same_answers_as_the_stand_in(self):
        alone = standin.serve()
        self.addCleanup(alone.stop)
        requests = [
            {"model": "stand-in", "messages": [{"role": "user", "content": "hello"}]},
            {"model": "stand-in", "messages": [{"role": "user", "content": "forbidden"}], "tools": [{"type": "function"}]},
            {"model": "stand-in", "messages": [{"role": "tool", "content": "it is done"}]},
            {"model": "gpt-9", "messages": []},
        ]
        for request in requests:
            with self.subTest(request=request):
                here = support.fetch(self.address + "/v1/chat/completions", request)
                there = support.fetch(alone.url + "/chat/completions", request)
                self.assertEqual(here[0], there[0])
                # All but the time stamp, which may fall either side of a second.
                self.assertEqual({**json.loads(here[1]), "created": 0}, {**json.loads(there[1]), "created": 0})

    def test_other_posts_are_not_found(self):
        self.assertEqual(support.fetch(self.address + "/results.txt", b"data", method="POST")[0], 404)


class VmHostWithKeyTest(support.CoreTestCase):
    def test_the_key_comes_from_the_environment_and_files_need_none(self):
        offered = self.home / "vm-checks.sh"
        offered.write_text("echo checks\n")
        port = support.free_port()
        support.start_script(
            self, [sys.executable, SCRIPT, str(port), str(self.home / "out"), str(offered)], port,
            {"STANDIN_KEY": "vm-key"})
        address = f"http://127.0.0.1:{port}"
        self.assertEqual(support.fetch(address + "/v1/models")[0], 401)
        self.assertEqual(support.fetch(address + "/v1/models", headers={"Authorization": "Bearer vm-key"})[0], 200)
        # The key is the model's. The VM fetches its checks with a bare curl.
        self.assertEqual(support.fetch(address + "/vm-checks.sh")[0], 200)
        self.assertEqual(support.fetch(address + "/results.txt", b"data", method="PUT")[0], 201)


class VmHostAloneTest(support.CoreTestCase):
    def test_without_the_stand_in_it_still_serves_its_files(self):
        # A copy of the script with no tests/ai beside it, as in a checkout
        # that left the tests out. The model's addresses are then not found,
        # which a VM's AI checks report; everything else works as before.
        scripts = self.home / "checkout" / ".github" / "scripts"
        scripts.mkdir(parents=True)
        shutil.copy(SCRIPT, scripts / "vm-host.py")
        offered = self.home / "vm-checks.sh"
        offered.write_text("echo checks\n")
        port = support.free_port()
        support.start_script(
            self, [sys.executable, str(scripts / "vm-host.py"), str(port), str(self.home / "out"), str(offered)], port)
        address = f"http://127.0.0.1:{port}"
        self.assertEqual(support.fetch(address + "/vm-checks.sh"), (200, b"echo checks\n"))
        self.assertEqual(support.fetch(address + "/results.txt", b"data", method="PUT")[0], 201)
        self.assertEqual(support.fetch(address + "/v1/models")[0], 404)
        self.assertEqual(support.fetch(address + "/v1/chat/completions", {"model": "stand-in", "messages": []})[0], 404)


if __name__ == "__main__":
    unittest.main()
