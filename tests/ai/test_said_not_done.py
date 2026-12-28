"""The assistant may not say "done" when nothing was done (assistant.py,
_CLAIMS). The model here is a list of replies; no service and no PC is used."""

import unittest

import support  # noqa: F401  (finds the core)

from nozaos_ai import assistant
from nozaos_ai.history import History


class Model:
    def __init__(self, *replies):
        self.replies, self.asked = list(replies), []

    def chat(self, messages, tools=None, on_text=None, cancel=None):
        self.asked.append([dict(message) for message in messages])
        text, tool = self.replies.pop(0)
        if text:
            on_text(text)
        return {"content": text, "tool_calls": [{"id": "1", "name": tool, "arguments": {}}] if tool else []}


class Doer:
    KINDS = {"set_setting": "change", "run_command": "change", "get_setting": "read"}

    def __init__(self):
        self.carried = []

    def tools(self, settings):
        return [{"type": "function", "function": {"name": name}} for name in self.KINDS]

    def execute(self, name, arguments, settings, on_note=None):
        self.carried.append({"action": name, "arguments": arguments, "kind": self.KINDS[name], "result": "ok"})
        return "ok"


class SaidNotDone(unittest.TestCase):
    def ask(self, question, *replies):
        self.model, self.doer, self.steps, self.shown = Model(*replies), Doer(), [], []
        self.history = History(":memory:")
        self.addCleanup(self.history.close)
        self.history.add("c", "user", "Turn on dark mode")
        self.history.add("c", "assistant", "Dark mode is now on.")

        def on_step(said):
            self.steps.append(said)
            self.shown.clear()

        helper = assistant.Assistant(self.model, self.history, self.doer, {"level": 4, "keep_notes": False})
        answer = helper.answer("c", question, on_text=self.shown.append, on_step=on_step)
        self.assertEqual("".join(self.shown).strip(), answer.strip() if self.shown else "")
        return answer

    def test_it_is_made_to_do_it(self):
        answer = self.ask("Chuyển giao diện sang tiếng Việt", ("Đã chuyển thành công.", None), ("", "set_setting"),
                          ("Giao diện đã được chuyển sang tiếng Việt.", None))
        self.assertEqual(answer, "Giao diện đã được chuyển sang tiếng Việt.")
        self.assertEqual([step["action"] for step in self.doer.carried], ["set_setting"])
        self.assertIn("Chuyển giao diện sang tiếng Việt", self.model.asked[1][-1]["content"])
        # The person never sees the false one, and the model does not get it back later.
        self.assertNotIn("Đã chuyển thành công.", self.steps)
        self.assertNotIn("thành công", str(self.history.for_model("c")))

    def test_the_second_time_it_gets_the_question_alone(self):
        answer = self.ask("Make the volume 30%", ("The volume has been set to 30%.", None), ("The volume has been set to 30%.", None),
                          ("", "set_setting"), ("The volume is now set to 30%.", None))
        self.assertEqual(answer, "The volume is now set to 30%.")
        self.assertEqual([message["role"] for message in self.model.asked[2]], ["system", "user"])
        self.assertEqual(self.model.asked[2][-1]["content"], "Make the volume 30%")

    def test_when_it_insists_the_person_is_told(self):
        answer = self.ask("Make the volume 30%", *[("The volume has been set to 30%.", None)] * 3)
        self.assertTrue(answer.startswith("The volume has been set to 30%."))
        self.assertIn("Nothing on this PC was changed", answer)
        self.assertEqual(len(self.model.asked), 3)

    def test_an_empty_second_answer(self):
        self.assertIn("was not done", self.ask("Make the volume 30%", ("Done successfully.", None), ("", None)))

    def test_looking_is_not_doing(self):
        self.ask("Turn on dark mode", ("", "get_setting"), ("Dark mode is now on.", None), ("", "set_setting"), ("Dark mode is now on.", None))
        self.assertEqual([step["action"] for step in self.doer.carried], ["get_setting", "set_setting"])

    def test_what_was_done_may_be_said(self):
        self.assertEqual(self.ask("Turn on dark mode", ("", "set_setting"), ("Dark mode is now on.", None)), "Dark mode is now on.")
        self.assertEqual(len(self.model.asked), 2)

    def test_ordinary_answers_are_left_alone(self):
        for text in ("You have 363 GB of free disk space.", "The language is English.", "Good night!", "Thùng rác giữ những tệp bạn xoá.",
                     "I opened the Wallpaper page in Settings.", "Tôi đã mở trang Hình nền.", "Dark mode is on.", "Âm lượng đang là 40%.",
                     "You can change it in Settings > Personalization > Look.", "Bạn có thể đổi trong Cài đặt."):
            with self.subTest(text=text):
                self.assertEqual(self.ask("?", (text, None)), text)
                self.assertEqual(len(self.model.asked), 1)

    def test_the_answers_the_owner_got(self):
        for text in ("Bạn đã chuyển giao diện sang tiếng Việt thành công. Nếu bạn cần thêm gì nữa, hãy cho tôi biết nhé!",
                     "Tôi sẽ chuyển giao diện sang chế độ Minimal cho bạn.", "Tôi đã chuyển giao diện sang chế độ Minimal",
                     "The volume has been set to 30%.", "I've switched it to light.",
                     "Tôi sẽ khởi động lại máy tính ngay bây giờ.", "I will restart the PC now."):
            self.assertRegex(text, assistant._CLAIMS)

    def test_the_command_for_the_look_is_the_real_one(self):
        words = (support.REPO / "system_files/usr/bin/nozaos-look").read_text(encoding="utf-8")
        for word in ("nozaos", "minimal", "light", "blue", "graphite", "pine", "copper"):
            self.assertIn(word, words)
            self.assertIn(word, assistant.RULES_FULL)


if __name__ == "__main__":
    unittest.main()
