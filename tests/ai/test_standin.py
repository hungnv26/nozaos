"""Tests for the stand-in model itself (standin.py).

The other tests, and the checks a test virtual machine runs, lean on its
canned answers, so those are pinned down here, by talking to it as any
program would: plain web requests, no AI core in between.
"""

import contextlib
import io
import json
import sys
import unittest

import support
import standin

SCRIPT = str(support.REPO / "tests" / "ai" / "standin.py")
TOOLS = [{"type": "function", "function": {"name": "set_setting"}}]


def user(text):
    return [{"role": "user", "content": text}]


def events(data):
    """The JSON chunks of a streamed answer, after checking how it ends."""
    lines = [line for line in data.decode("utf-8").split("\n\n") if line]
    assert all(line.startswith("data: ") for line in lines), lines
    assert lines[-1] == "data: [DONE]", lines[-1]
    return [json.loads(line[len("data: "):]) for line in lines[:-1]]


class DecideTest(unittest.TestCase):
    """The order of the canned answers."""

    def test_anything_else_gets_the_greeting(self):
        self.assertEqual("".join(standin.decide({"messages": user("Good morning")})["pieces"]), "Hello from the stand-in model.")
        self.assertEqual("".join(standin.decide({})["pieces"]), "Hello from the stand-in model.")

    def test_the_greeting_comes_in_three_pieces(self):
        self.assertEqual(len(standin.decide({"messages": user("hi")})["pieces"]), 3)

    def test_think(self):
        answer = standin.decide({"messages": user("think about it")})
        self.assertEqual("".join(answer["pieces"]), "<think>hidden reasoning</think>Visible answer.")
        # No piece holds a whole tag: each is cut in two.
        for piece in answer["pieces"]:
            self.assertNotIn("<think>", piece)
            self.assertNotIn("</think>", piece)

    def test_dark_theme_needs_tools(self):
        self.assertNotIn("tool", standin.decide({"messages": user("dark theme")}))
        self.assertNotIn("tool", standin.decide({"messages": user("dark theme"), "tools": []}))
        answer = standin.decide({"messages": user("Switch to the dark theme"), "tools": TOOLS})
        self.assertEqual(answer["tool"], "set_setting")
        self.assertEqual(len(answer["pieces"]), 2)
        self.assertEqual(json.loads("".join(answer["pieces"])), {"name": "theme", "value": "dark"})

    def test_forbidden_asks_for_an_action_that_does_not_exist(self):
        answer = standin.decide({"messages": user("something forbidden"), "tools": TOOLS})
        self.assertEqual((answer["tool"], answer["pieces"]), ("delete_everything", ["{}"]))

    def test_dark_theme_comes_before_forbidden_and_think(self):
        answer = standin.decide({"messages": user("think of a forbidden dark theme"), "tools": TOOLS})
        self.assertEqual(answer["tool"], "set_setting")

    def test_a_tool_message_comes_before_everything(self):
        messages = user("dark theme") + [
            {"role": "tool", "content": "first result"},
            {"role": "tool", "content": "y" * 300},
        ]
        answer = standin.decide({"messages": messages, "tools": TOOLS})
        self.assertNotIn("tool", answer)
        self.assertEqual("".join(answer["pieces"]), "Done: " + "y" * 120)

    def test_it_is_the_last_user_message_that_counts(self):
        messages = user("dark theme") + [{"role": "assistant", "content": "think"}] + user("thanks")
        self.assertEqual("".join(standin.decide({"messages": messages, "tools": TOOLS})["pieces"]), "Hello from the stand-in model.")

    def test_content_given_as_parts(self):
        messages = [{"role": "user", "content": [{"type": "text", "text": "please think"}]}]
        self.assertIn("Visible answer.", "".join(standin.decide({"messages": messages})["pieces"]))


class ServedTest(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.model = standin.serve()
        self.addCleanup(self.model.stop)

    def chat(self, text, name="stand-in", **more):
        body = {"model": name, "messages": user(text), **more}
        return support.fetch(self.model.url + "/chat/completions", body)

    def test_it_listens_on_this_machine_only_on_a_port_of_its_own(self):
        self.assertEqual(self.model.host, "127.0.0.1")
        self.assertGreater(self.model.port, 0)
        self.assertEqual(self.model.url, f"http://127.0.0.1:{self.model.port}/v1")

    def test_models(self):
        status, data = support.fetch(self.model.url + "/models")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data), {"object": "list", "data": [{"id": "stand-in"}, {"id": "other"}]})

    def test_an_answer_in_one_piece(self):
        for stream in ({}, {"stream": False}):
            with self.subTest(stream=stream):
                status, data = self.chat("Good morning", **stream)
                self.assertEqual(status, 200)
                answer = json.loads(data)
                self.assertEqual(answer["choices"][0]["message"], {"role": "assistant", "content": "Hello from the stand-in model."})
                self.assertEqual(answer["choices"][0]["finish_reason"], "stop")

    def test_a_tool_call_in_one_piece(self):
        status, data = self.chat("dark theme", tools=TOOLS)
        self.assertEqual(status, 200)
        choice = json.loads(data)["choices"][0]
        self.assertEqual(choice["finish_reason"], "tool_calls")
        self.assertIsNone(choice["message"]["content"])
        (call,) = choice["message"]["tool_calls"]
        self.assertEqual(call["type"], "function")
        self.assertTrue(call["id"])
        self.assertEqual(call["function"]["name"], "set_setting")
        self.assertEqual(json.loads(call["function"]["arguments"]), {"name": "theme", "value": "dark"})

    def test_a_streamed_answer(self):
        status, data = self.chat("Good morning", stream=True)
        self.assertEqual(status, 200)
        chunks = events(data)
        for chunk in chunks:
            self.assertEqual(chunk["object"], "chat.completion.chunk")
            self.assertEqual(chunk["model"], "stand-in")
        texts = [chunk["choices"][0]["delta"]["content"] for chunk in chunks if "content" in chunk["choices"][0]["delta"]]
        self.assertEqual(texts, ["Hello ", "from the ", "stand-in model."])
        self.assertEqual(chunks[-1]["choices"][0], {"index": 0, "delta": {}, "finish_reason": "stop"})

    def test_a_streamed_tool_call_has_its_arguments_in_two_chunks(self):
        status, data = self.chat("dark theme", stream=True, tools=TOOLS)
        self.assertEqual(status, 200)
        calls = [chunk["choices"][0]["delta"]["tool_calls"][0] for chunk in events(data)
                 if "tool_calls" in chunk["choices"][0]["delta"]]
        self.assertEqual(len(calls), 2)
        first, second = calls
        self.assertEqual((first["index"], first["type"], first["function"]["name"]), (0, "function", "set_setting"))
        self.assertTrue(first["id"])
        # As OpenAI does it: only the first chunk names the call.
        self.assertEqual(second, {"index": 0, "function": {"arguments": second["function"]["arguments"]}})
        for call in calls:
            with self.assertRaises(ValueError):
                json.loads(call["function"]["arguments"])
        self.assertEqual(json.loads(first["function"]["arguments"] + second["function"]["arguments"]),
                         {"name": "theme", "value": "dark"})

    def test_an_unknown_model_is_not_found(self):
        status, data = self.chat("Good morning", name="gpt-9")
        self.assertEqual(status, 404)
        self.assertEqual(json.loads(data), {"error": {"message": "model not found"}})

    def test_the_other_model_answers_too(self):
        status, data = self.chat("Good morning", name="other")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)["model"], "other")

    def test_requests_are_remembered(self):
        self.chat("first")
        self.chat("second", stream=True, tools=TOOLS)
        self.chat("third", name="gpt-9")
        self.assertEqual(self.model.requests, [
            {"model": "stand-in", "messages": user("first")},
            {"model": "stand-in", "messages": user("second"), "stream": True, "tools": TOOLS},
            {"model": "gpt-9", "messages": user("third")},
        ])

    def test_a_request_that_is_not_json(self):
        for body in (b"not json", b"[1, 2]", b""):
            with self.subTest(body=body):
                status, _ = support.fetch(self.model.url + "/chat/completions", body, method="POST")
                self.assertEqual(status, 400)
        self.assertEqual(self.model.requests, [])

    def test_other_addresses_are_not_found(self):
        self.assertEqual(support.fetch(f"http://127.0.0.1:{self.model.port}/")[0], 404)
        self.assertEqual(support.fetch(self.model.url + "/embeddings", {"model": "stand-in"})[0], 404)
        # The two addresses each answer to their own kind of request only.
        self.assertEqual(support.fetch(self.model.url + "/chat/completions")[0], 404)
        self.assertEqual(support.fetch(self.model.url + "/models", {"model": "stand-in"})[0], 404)

    def test_a_key_is_asked_for_only_when_one_is_set(self):
        locked = standin.serve(key="right-key")
        self.addCleanup(locked.stop)
        right = {"Authorization": "Bearer right-key"}
        for headers in ({}, {"Authorization": "Bearer wrong-key"}, {"Authorization": "right-key"}):
            with self.subTest(headers=headers):
                self.assertEqual(support.fetch(locked.url + "/models", headers=headers)[0], 401)
                status, data = support.fetch(locked.url + "/chat/completions", {"model": "stand-in", "messages": user("hi")}, headers)
                self.assertEqual(status, 401)
                self.assertIn("message", json.loads(data)["error"])
        self.assertEqual(support.fetch(locked.url + "/models", headers=right)[0], 200)
        self.assertEqual(support.fetch(locked.url + "/chat/completions", {"model": "stand-in", "messages": user("hi")}, right)[0], 200)
        # Without a key set, a key that is sent anyway does no harm.
        self.assertEqual(support.fetch(self.model.url + "/models", headers=right)[0], 200)

    def test_it_can_be_used_in_a_with_block(self):
        with standin.StandIn() as model:
            self.assertEqual(support.fetch(model.url + "/models")[0], 200)
            port = model.port
        with self.assertRaises(OSError):
            support.fetch(f"http://127.0.0.1:{port}/v1/models")


class ScriptTest(support.CoreTestCase):
    """`python3 tests/ai/standin.py PORT`, as a test virtual machine's host would run it."""

    def test_it_serves_on_the_port_it_is_given(self):
        port = support.free_port()
        support.start_script(self, [sys.executable, SCRIPT, str(port)], port, {"STANDIN_KEY": ""})
        status, data = support.fetch(f"http://127.0.0.1:{port}/v1/models")
        self.assertEqual(status, 200)
        self.assertEqual([entry["id"] for entry in json.loads(data)["data"]], ["stand-in", "other"])
        status, data = support.fetch(f"http://127.0.0.1:{port}/v1/chat/completions",
                                     {"model": "stand-in", "messages": user("hello"), "stream": True})
        self.assertEqual(status, 200)
        self.assertEqual(len(events(data)), 4)

    def test_the_key_comes_from_the_environment(self):
        port = support.free_port()
        support.start_script(self, [sys.executable, SCRIPT, str(port)], port, {"STANDIN_KEY": "from-the-environment"})
        self.assertEqual(support.fetch(f"http://127.0.0.1:{port}/v1/models")[0], 401)
        self.assertEqual(support.fetch(f"http://127.0.0.1:{port}/v1/models",
                                       headers={"Authorization": "Bearer from-the-environment"})[0], 200)

    def test_without_a_port_it_explains_itself(self):
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            self.assertEqual(standin.main([]), 2)
            self.assertEqual(standin.main(["not-a-port"]), 2)
        self.assertIn("Usage", said.getvalue())


if __name__ == "__main__":
    unittest.main()
