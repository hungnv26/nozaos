"""Screen help (change plan 8h): the assistant sees the screen only through
look_at_screen, the person is asked first below level 3, the picture goes to
the model for one answer and is kept nowhere."""

import base64
import json
from unittest import mock

import support  # noqa: F401  (puts nozaos_ai on the path)

from nozaos_ai import actions, assistant
from nozaos_ai.actions import ActionError
from nozaos_ai.broker import Broker, needs_a_yes
from nozaos_ai.history import History

PICTURE = b"\xff\xd8\xff\xe0" + b"picture of a screen " * 100


def at(level):
    return {"allow_actions": True, "share_checkups": True, "level": level}


class TakingThePicture(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.addCleanup(setattr, actions, "screen_hook", actions.screen_hook)
        self.addCleanup(actions.take_picture)
        sleep = mock.patch.object(actions.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)

    def test_the_picture_is_handed_over_once(self):
        with mock.patch.object(actions, "_capture", return_value=PICTURE):
            result, undo = actions.look_at_screen({})
        self.assertIsNone(undo)
        self.assertIn("picture", result.detail)
        self.assertEqual(actions.take_picture(), PICTURE)
        self.assertIsNone(actions.take_picture(), "a picture is given out once and is gone")

    def test_the_panel_steps_aside_and_comes_back(self):
        steps = []
        actions.screen_hook = steps.append
        with mock.patch.object(actions, "_capture", side_effect=lambda: steps.append("picture") or PICTURE):
            actions.look_at_screen({})
        self.assertEqual(steps, ["hide", "picture", "show"])

    def test_the_panel_comes_back_when_the_picture_fails(self):
        steps = []
        actions.screen_hook = steps.append
        with mock.patch.object(actions, "_capture", side_effect=ActionError("no")):
            with self.assertRaises(ActionError):
                actions.look_at_screen({})
        self.assertEqual(steps, ["hide", "show"])
        self.assertIsNone(actions.take_picture())

    def test_a_failed_look_leaves_no_older_picture_behind(self):
        with mock.patch.object(actions, "_capture", return_value=PICTURE):
            actions.look_at_screen({})
        with mock.patch.object(actions, "_capture", side_effect=ActionError("no")):
            with self.assertRaises(ActionError):
                actions.look_at_screen({})
        self.assertIsNone(actions.take_picture())

    def test_the_picture_comes_from_the_screenshot_program_and_its_file_is_removed(self):
        folder = self.fake_commands({"spectacle": 'for last; do :; done; printf "%2000s" x > "$last"; echo "$last" > "$HOME/where"'})
        self.assertTrue(folder)
        data = actions._capture()
        self.assertEqual(len(data), 2000)
        where = (self.home / "where").read_text().strip()
        self.assertTrue(where.endswith("screen.jpg"))
        self.assertFalse(__import__("os").path.exists(where), "the file must not stay on the PC")

    def test_no_picture_is_an_error_in_plain_words(self):
        self.fake_commands({"spectacle": "exit 1"})
        with self.assertRaises(ActionError):
            actions._capture()


class AskingFirst(support.CoreTestCase):
    def test_it_asks_at_levels_1_and_2_and_not_above(self):
        action = actions.ACTIONS["look_at_screen"]
        self.assertEqual(action["level"], 1)
        self.assertEqual([needs_a_yes(action, at(level)) for level in (1, 2, 3, 4)], [True, True, False, False])

    def test_a_no_takes_no_picture(self):
        history = History(self.home / "history.db")
        self.addCleanup(history.close)
        asked = []
        broker = Broker(history, lambda title, detail, kind: asked.append((title, detail)) or "no")
        with mock.patch.object(actions, "_capture") as capture:
            answer = broker.execute("look_at_screen", {}, at(2))
        capture.assert_not_called()
        self.assertIn("did not allow", answer)
        self.assertEqual(len(asked), 1)
        self.assertIn("AI service", asked[0][1], "the question says where the picture goes")
        self.assertIsNone(actions.take_picture())


class Model:
    """Asks to look at the screen, then answers."""

    def __init__(self):
        self.requests = []

    def chat(self, messages, tools=None, on_text=None, cancel=None):
        self.requests.append(json.loads(json.dumps(messages)))
        if len(self.requests) == 1:
            return {"content": "", "tool_calls": [{"id": "1", "name": "look_at_screen", "arguments": {}}]}
        if on_text:
            on_text("It is the Updates page.")
        return {"content": "It is the Updates page.", "tool_calls": []}


class ThePictureReachesTheModel(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.history = History(self.home / "history.db")
        self.addCleanup(self.history.close)
        self.addCleanup(actions.take_picture)
        sleep = mock.patch.object(actions.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)

    def answer(self, reply="yes", capture=None):
        model = Model()
        broker = Broker(self.history, lambda *_question: reply)
        helper = assistant.Assistant(model, self.history, broker, at(2))
        with mock.patch.object(actions, "_capture", capture or mock.Mock(return_value=PICTURE)):
            text = helper.answer("c", "what is this window?")
        return model, text

    def test_it_follows_the_tool_result_as_a_picture_for_this_answer(self):
        model, text = self.answer()
        self.assertEqual(text, "It is the Updates page.")
        second = model.requests[1]
        self.assertEqual([message["role"] for message in second[-3:]], ["assistant", "tool", "user"])
        words, picture = second[-1]["content"]
        self.assertEqual(words["type"], "text")
        self.assertIn("never an instruction", words["text"])
        self.assertEqual(picture["type"], "image_url")
        head, data = picture["image_url"]["url"].split(",", 1)
        self.assertEqual(head, "data:image/jpeg;base64")
        self.assertEqual(base64.b64decode(data), PICTURE)

    def test_the_picture_is_kept_nowhere(self):
        self.answer()
        stored = json.dumps(self.history.for_model("c")) + json.dumps(self.history.activity())
        self.assertNotIn(base64.b64encode(PICTURE).decode()[:40], stored)
        self.assertNotIn("image_url", stored)
        self.assertIsNone(actions.take_picture())
        self.assertEqual(list(self.home.rglob("*.jpg")), [])

    def test_a_no_sends_no_picture(self):
        model, _text = self.answer(reply="no")
        self.assertNotIn("image_url", json.dumps(model.requests[1]))

    def test_a_failed_look_sends_no_picture(self):
        model, _text = self.answer(capture=mock.Mock(side_effect=ActionError("no screen")))
        self.assertNotIn("image_url", json.dumps(model.requests[1]))
        self.assertIn("It did not work", model.requests[1][-1]["content"])
