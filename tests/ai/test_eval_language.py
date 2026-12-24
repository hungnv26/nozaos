"""The stand-in PC of tools/assistant-eval.py, for the language."""

import importlib.util
import json
import pathlib
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("assistant_eval_language", REPO / "tools/assistant-eval.py")
assistant_eval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(assistant_eval)
PC = json.loads((REPO / "tests/ai/eval/pc.json").read_text(encoding="utf-8"))


class LanguageOfTheStandIn(unittest.TestCase):
    def test_a_change_is_remembered(self):
        with assistant_eval.desktop("en") as desk:
            pc = assistant_eval.StandInPC(PC, "en", {"settings": {"language": "vi"}}, core=desk)
            run = {name: pc.runner(name) for name in ("get_setting", "set_setting")}
            self.assertEqual(run["get_setting"]({"name": "language"})[0], "The language is Vietnamese. Dates, times and numbers are written the English way.")
            said = run["set_setting"]({"name": "language", "value": "en"})[0]
            self.assertIn("now English (it was Vietnamese)", said)
            self.assertEqual(run["get_setting"]({"name": "language"})[0], "The language is English. Dates, times and numbers are written the English way.")
            with self.assertRaises(desk.actions.ActionError):
                run["set_setting"]({"name": "language", "value": "fr"})


if __name__ == "__main__":
    unittest.main()
