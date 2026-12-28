"""Tests for nozaos_ai.config: the settings file and what update() lets through."""

import json
import unittest

import support
from nozaos_ai import config


class ConfigTest(support.CoreTestCase):
    def stored(self):
        return json.loads((self.config_folder / "settings.json").read_text())

    def write_settings_file(self, text):
        self.config_folder.mkdir(parents=True, exist_ok=True)
        (self.config_folder / "settings.json").write_text(text)

    # -- where things are kept ----------------------------------------------
    def test_folders_follow_the_environment(self):
        self.assertEqual(config.config_dir(), self.config_folder)
        self.assertEqual(config.data_dir(), self.data_folder)

    # -- defaults -------------------------------------------------------------
    def test_defaults_when_nothing_is_stored(self):
        settings = config.load()
        self.assertEqual(settings, {
            "kind": "off", "url": "", "model": "",
            "share_checkups": False, "allow_actions": True, "keep_notes": True,
            "notices": True, "speech_send": False, "speech_answers": False,
        })
        # Nothing goes to a model, and no check-up is shared, until the user says so.
        self.assertFalse(config.configured())
        self.assertFalse(settings["share_checkups"])

    def test_load_writes_nothing(self):
        config.load()
        self.assertFalse(self.config_folder.exists())

    def test_load_returns_a_copy_of_the_defaults(self):
        config.load()["kind"] = "online"
        self.assertEqual(config.load()["kind"], "off")
        self.assertEqual(config.DEFAULTS["kind"], "off")

    # -- update ---------------------------------------------------------------
    def test_update_saves_and_returns_the_new_settings(self):
        settings, problem = config.update({"kind": "network", "url": "http://192.168.1.20:11434/v1", "model": "llama"})
        self.assertEqual(problem, "")
        self.assertEqual(settings["kind"], "network")
        self.assertEqual(settings["model"], "llama")
        self.assertEqual(self.stored(), settings)
        self.assertEqual(config.load(), settings)

    def test_update_keeps_what_it_was_not_given(self):
        config.update({"kind": "network", "url": "pc.local:8080", "model": "one"})
        settings, problem = config.update({"share_checkups": True})
        self.assertEqual(problem, "")
        self.assertEqual((settings["kind"], settings["url"], settings["model"]), ("network", "pc.local:8080", "one"))
        self.assertTrue(settings["share_checkups"])

    def test_update_trims_address_and_model(self):
        settings, problem = config.update({"kind": "online", "url": "  https://api.example.com/v1 \n", "model": " small "})
        self.assertEqual(problem, "")
        self.assertEqual(settings["url"], "https://api.example.com/v1")
        self.assertEqual(settings["model"], "small")

    def test_update_rejects_an_unknown_name(self):
        settings, problem = config.update({"colour": "blue"})
        self.assertIn("colour", problem)
        self.assertNotIn("colour", settings)
        self.assertFalse((self.config_folder / "settings.json").exists())

    def test_update_rejects_a_value_of_the_wrong_type(self):
        wrong = [
            {"model": 5}, {"url": None}, {"url": True}, {"kind": 1},
            {"share_checkups": "yes"}, {"allow_actions": 1}, {"allow_actions": None},
        ]
        for changes in wrong:
            with self.subTest(changes=changes):
                settings, problem = config.update(changes)
                name = next(iter(changes))
                self.assertIn(name, problem)
                self.assertEqual(settings[name], config.DEFAULTS[name])
                self.assertEqual(config.load(), config.DEFAULTS)

    def test_update_rejects_a_kind_that_does_not_exist(self):
        settings, problem = config.update({"kind": "cloud"})
        self.assertIn("off, online or network", problem)
        self.assertEqual(settings["kind"], "off")
        self.assertEqual(config.load()["kind"], "off")

    def test_online_needs_an_encrypted_address(self):
        for address in ("http://api.example.com/v1", "api.example.com", "192.168.1.20:11434"):
            with self.subTest(address=address):
                settings, problem = config.update({"kind": "online", "url": address, "model": "m"})
                self.assertIn("https://", problem)
                # Nothing of the refused change is kept, not even the model.
                self.assertEqual(settings, config.DEFAULTS)
                self.assertEqual(config.load(), config.DEFAULTS)

    def test_online_accepts_https_however_it_is_typed(self):
        for address in ("https://api.example.com/v1", "HTTPS://API.EXAMPLE.COM/v1"):
            with self.subTest(address=address):
                settings, problem = config.update({"kind": "online", "url": address})
                self.assertEqual(problem, "")
                self.assertEqual(settings["url"], address)

    def test_online_can_be_chosen_before_the_address_is_typed(self):
        settings, problem = config.update({"kind": "online"})
        self.assertEqual(problem, "")
        self.assertEqual(settings["kind"], "online")
        self.assertFalse(config.configured())

    def test_network_accepts_plain_http(self):
        for address in ("http://192.168.1.20:11434/v1", "192.168.1.20:11434", "https://pc.local/v1"):
            with self.subTest(address=address):
                settings, problem = config.update({"kind": "network", "url": address, "model": "m"})
                self.assertEqual(problem, "")
                self.assertEqual(settings["url"], address)

    def test_switching_to_online_checks_the_address_already_stored(self):
        config.update({"kind": "network", "url": "http://192.168.1.20:11434/v1", "model": "m"})
        settings, problem = config.update({"kind": "online"})
        self.assertIn("https://", problem)
        self.assertEqual(settings["kind"], "network")
        self.assertEqual(config.load()["kind"], "network")

    def test_a_refused_update_returns_what_is_really_stored(self):
        settings, problem = config.update({"model": "new", "colour": "blue"})
        self.assertNotEqual(problem, "")
        # SetSettings hands these back to the screen: they must not show the
        # model from the same call, which was not saved.
        self.assertEqual(config.load()["model"], "")
        self.assertEqual(settings, config.load())

    # -- configured -----------------------------------------------------------
    def test_configured_needs_a_kind_an_address_and_a_model(self):
        complete = {"kind": "network", "url": "pc.local:8080", "model": "m"}
        self.assertTrue(config.configured({**config.DEFAULTS, **complete}))
        for missing in ({"kind": "off"}, {"url": ""}, {"model": ""}):
            with self.subTest(missing=missing):
                self.assertFalse(config.configured({**config.DEFAULTS, **complete, **missing}))

    def test_configured_reads_the_stored_settings_by_default(self):
        self.assertFalse(config.configured())
        config.update({"kind": "network", "url": "pc.local:8080"})
        self.assertFalse(config.configured())
        config.update({"model": "m"})
        self.assertTrue(config.configured())
        config.update({"kind": "off"})
        self.assertFalse(config.configured())

    # -- a settings file someone else wrote -------------------------------------
    def test_load_ignores_stored_values_of_the_wrong_type(self):
        self.write_settings_file(json.dumps({
            "kind": "network", "url": 7, "model": ["a"], "share_checkups": "true",
            "allow_actions": False, "something_else": 1,
        }))
        self.assertEqual(config.load(), {
            "kind": "network", "url": "", "model": "",
            "share_checkups": False, "allow_actions": False, "keep_notes": True,
            "notices": True, "speech_send": False, "speech_answers": False,
        })

    def test_load_turns_an_unknown_kind_off(self):
        self.write_settings_file(json.dumps({"kind": "cloud", "url": "https://x/v1", "model": "m"}))
        self.assertEqual(config.load()["kind"], "off")
        self.assertFalse(config.configured())

    def test_load_survives_a_file_that_is_not_json(self):
        for text in ("", "{not json", "\x00\x01"):
            with self.subTest(text=text):
                self.write_settings_file(text)
                self.assertEqual(config.load(), config.DEFAULTS)

    def test_load_survives_json_that_is_not_an_object(self):
        for text in ("[]", '"text"', "null", "3"):
            with self.subTest(text=text):
                self.write_settings_file(text)
                self.assertEqual(config.load(), config.DEFAULTS)

    def test_save_keeps_only_known_settings(self):
        saved = config.save({"kind": "network", "model": "m", "password": "do not keep"})
        self.assertEqual(set(saved), set(config.DEFAULTS))
        self.assertEqual(set(self.stored()), set(config.DEFAULTS))
        self.assertEqual(saved["url"], "")
        # The scratch file it writes first does not stay behind.
        self.assertEqual([path.name for path in self.config_folder.iterdir()], ["settings.json"])


if __name__ == "__main__":
    unittest.main()
