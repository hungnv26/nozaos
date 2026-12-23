"""Tests for nozaos_ai.provider, against the stand-in model in standin.py.

Nothing here leaves the machine: the "service" is a thread in this process,
listening on 127.0.0.1.
"""

import threading
import unittest

import support
import standin
from nozaos_ai import provider

HELLO = "Hello from the stand-in model."
ASK = [{"role": "user", "content": "Good morning"}]
# What the stand-in looks for is the presence of tools, not their content.
TOOLS = [{"type": "function", "function": {"name": "set_setting", "parameters": {"type": "object"}}}]


class NormaliseUrlTest(unittest.TestCase):
    def test_addresses_as_people_type_them(self):
        cases = {
            "192.168.1.20:11434": "http://192.168.1.20:11434/v1",
            "localhost:8080": "http://localhost:8080/v1",
            "pc.local": "http://pc.local/v1",
            "http://192.168.1.20:11434": "http://192.168.1.20:11434/v1",
            "http://192.168.1.20:11434/": "http://192.168.1.20:11434/v1",
            "https://api.example.com": "https://api.example.com/v1",
            "https://api.example.com/v1": "https://api.example.com/v1",
            "https://api.example.com/v1/": "https://api.example.com/v1",
            # A service that keeps its interface somewhere else is left alone.
            "https://example.com/api/v1": "https://example.com/api/v1",
            "https://example.com/openai": "https://example.com/openai",
            "  pc.local:1234/v1  ": "http://pc.local:1234/v1",
            "": "",
            "   ": "",
        }
        for typed, expected in cases.items():
            with self.subTest(typed=typed):
                self.assertEqual(provider.normalise_url(typed), expected)

    def test_the_provider_uses_the_normalised_address(self):
        self.assertEqual(provider.Provider("192.168.1.20:11434", "m").url, "http://192.168.1.20:11434/v1")


class ThinkFilterTest(unittest.TestCase):
    TEXT = "Before <think>hidden reasoning</think>after."
    SHOWN = "Before after."

    def shown(self, pieces):
        reader = provider.ThinkFilter()
        return "".join(reader.feed(piece) for piece in pieces) + reader.finish()

    def test_text_without_tags_passes_through(self):
        self.assertEqual(self.shown(["plain ", "text"]), "plain text")

    def test_a_span_in_one_piece_is_dropped(self):
        self.assertEqual(self.shown([self.TEXT]), self.SHOWN)

    def test_a_cut_at_any_place_gives_the_same_text(self):
        for cut in range(len(self.TEXT) + 1):
            with self.subTest(cut=cut):
                self.assertEqual(self.shown([self.TEXT[:cut], self.TEXT[cut:]]), self.SHOWN)

    def test_one_character_at_a_time(self):
        self.assertEqual(self.shown(list(self.TEXT)), self.SHOWN)

    def test_the_stand_ins_own_pieces(self):
        self.assertEqual(self.shown(standin.THINKING), "Visible answer.")

    def test_several_spans(self):
        self.assertEqual(self.shown(["a<think>1</think>b<think>2</think>c"]), "abc")

    def test_what_only_looks_like_a_tag_is_kept(self):
        for text in ("1 < 2 and 3 > 2", "a <thin line", "<thinker> is not a tag", "ends with <", "ends with <thi"):
            with self.subTest(text=text):
                self.assertEqual(self.shown([text]), text)
                self.assertEqual(self.shown(list(text)), text)

    def test_nothing_is_held_back_longer_than_needed(self):
        reader = provider.ThinkFilter()
        # "<th" could still become "<think>", so it waits; the rest need not.
        self.assertEqual(reader.feed("Hello <th"), "Hello ")
        self.assertEqual(reader.feed("ere"), "<there")

    def test_a_span_that_never_closes_stays_hidden(self):
        self.assertEqual(self.shown(["shown<think>never ", "closed"]), "shown")


class ProviderTestCase(support.CoreTestCase):
    """A test with a stand-in model running for as long as it lasts."""

    def serve(self, **options):
        model = standin.serve(**options)
        self.addCleanup(model.stop)
        return model

    def setUp(self):
        super().setUp()
        self.model = self.serve()
        self.provider = provider.Provider(self.model.url, "stand-in")


class ModelsTest(ProviderTestCase):
    def test_models_are_listed_in_order(self):
        self.assertEqual(self.provider.models(), ["other", "stand-in"])

    def test_an_address_without_the_v1_part_works_too(self):
        short = provider.Provider(f"127.0.0.1:{self.model.port}", "stand-in")
        self.assertEqual(short.models(), ["other", "stand-in"])


class ClaudeAddressTest(unittest.TestCase):
    """Claude's address refuses to list its models unless a version is named."""

    def test_the_list_of_models_names_a_version_and_asks_for_all_of_them(self):
        claude = provider.Provider("https://api.anthropic.com/v1", "claude-opus-5-6", key="a-key")
        request = claude._models_request()
        self.assertEqual(request.full_url, "https://api.anthropic.com/v1/models?limit=1000")
        self.assertEqual(request.get_header("Anthropic-version"), "2026-10-21")
        self.assertEqual(request.get_header("Authorization"), "Bearer a-key")

    def test_the_address_is_recognised_however_it_is_typed(self):
        for address in ("https://API.Anthropic.com", "https://api.anthropic.com/v1/"):
            with self.subTest(address=address):
                request = provider.Provider(address, "claude-opus-5-6")._models_request()
                self.assertEqual(request.get_header("Anthropic-version"), "2026-10-21")

    def test_chat_goes_the_way_it_does_everywhere(self):
        claude = provider.Provider("https://api.anthropic.com/v1", "claude-opus-5-6", key="a-key")
        request = claude._request("/chat/completions", {"model": "claude-opus-5-6"})
        self.assertEqual(request.full_url, "https://api.anthropic.com/v1/chat/completions")
        self.assertIsNone(request.get_header("Anthropic-version"))

    def test_other_services_are_asked_as_before(self):
        for address in ("https://api.openai.com/v1", "http://192.168.1.20:11434", "https://anthropic.com.example.org/v1"):
            with self.subTest(address=address):
                request = provider.Provider(address, "a-model")._models_request()
                self.assertTrue(request.full_url.endswith("/v1/models"))
                self.assertIsNone(request.get_header("Anthropic-version"))


class ServicesTest(unittest.TestCase):
    """The services that Settings > AI offers by name."""

    def test_each_has_a_name_and_an_address_that_is_kept_as_written(self):
        names = [service["name"] for service in provider.SERVICES]
        self.assertEqual(names, ["Claude", "OpenAI", "Gemini", "OpenRouter"])
        for service in provider.SERVICES:
            with self.subTest(service=service["name"]):
                self.assertEqual(sorted(service), ["name", "url"])
                self.assertTrue(service["url"].startswith("https://"))
                self.assertEqual(provider.normalise_url(service["url"]), service["url"])

    def test_claude_is_the_address_whose_list_of_models_is_asked_for_differently(self):
        claude = provider.SERVICES[0]["url"]
        request = provider.Provider(claude, "a-model")._models_request()
        self.assertEqual(request.get_header("Anthropic-version"), "2026-10-21")


class ChatTest(ProviderTestCase):
    def test_a_streamed_answer_arrives_in_pieces(self):
        pieces = []
        answer = self.provider.chat(ASK, on_text=pieces.append)
        self.assertEqual(answer, {"content": HELLO, "tool_calls": []})
        self.assertEqual("".join(pieces), HELLO)
        # In pieces as they were sent, not all at once at the end.
        self.assertEqual(pieces, list(standin.GREETING))

    def test_chat_works_without_a_listener(self):
        self.assertEqual(self.provider.chat(ASK)["content"], HELLO)

    def test_what_is_sent(self):
        self.provider.chat(ASK)
        self.assertEqual(self.model.requests, [{"model": "stand-in", "messages": ASK, "stream": True}])

    def test_tools_are_sent_only_when_there_are_some(self):
        self.provider.chat(ASK, tools=[])
        self.assertNotIn("tools", self.model.requests[-1])
        self.provider.chat(ASK, tools=TOOLS)
        self.assertEqual(self.model.requests[-1]["tools"], TOOLS)

    def test_the_other_model_can_be_asked(self):
        other = provider.Provider(self.model.url, "other")
        self.assertEqual(other.chat(ASK)["content"], HELLO)
        self.assertEqual(self.model.requests[-1]["model"], "other")

    def test_thinking_is_left_out_of_a_streamed_answer(self):
        pieces = []
        answer = self.provider.chat([{"role": "user", "content": "think about it"}], on_text=pieces.append)
        self.assertEqual(answer["content"], "Visible answer.")
        self.assertEqual("".join(pieces), "Visible answer.")
        self.assertNotIn("hidden", "".join(pieces))
        self.assertNotIn("think>", "".join(pieces))

    def test_a_tool_call_is_put_together_from_its_pieces(self):
        pieces = []
        answer = self.provider.chat(
            [{"role": "user", "content": "Switch to the dark theme"}], tools=TOOLS, on_text=pieces.append)
        self.assertEqual(answer["content"], "")
        self.assertEqual(pieces, [])
        self.assertEqual(answer["tool_calls"], [
            {"id": "call_standin_1", "name": "set_setting", "arguments": {"name": "theme", "value": "dark"}},
        ])

    def test_a_tool_call_without_arguments(self):
        answer = self.provider.chat([{"role": "user", "content": "do the forbidden thing"}], tools=TOOLS)
        self.assertEqual(answer["tool_calls"], [{"id": "call_standin_1", "name": "delete_everything", "arguments": {}}])

    def test_no_tool_call_when_no_tools_are_offered(self):
        answer = self.provider.chat([{"role": "user", "content": "Switch to the dark theme"}])
        self.assertEqual(answer, {"content": HELLO, "tool_calls": []})

    def test_the_result_of_a_tool_goes_back_to_the_model(self):
        conversation = [
            {"role": "user", "content": "Switch to the dark theme"},
            {"role": "assistant", "content": "", "tool_calls": [{
                "id": "call_standin_1", "type": "function",
                "function": {"name": "set_setting", "arguments": '{"name":"theme","value":"dark"}'}}]},
            {"role": "tool", "tool_call_id": "call_standin_1", "content": "Switched to the dark theme. " + "x" * 200},
        ]
        answer = self.provider.chat(conversation, tools=TOOLS)
        self.assertEqual(answer["content"], "Done: " + conversation[-1]["content"][:120])
        self.assertEqual(answer["tool_calls"], [])
        self.assertEqual(self.model.requests[-1]["messages"], conversation)


class NotStreamedTest(ProviderTestCase):
    """A service that ignores "stream" and answers in one piece."""

    def setUp(self):
        super().setUp()
        self.model = self.serve(ignore_stream=True)
        self.provider = provider.Provider(self.model.url, "stand-in")

    def test_text(self):
        pieces = []
        answer = self.provider.chat(ASK, on_text=pieces.append)
        self.assertEqual(answer, {"content": HELLO, "tool_calls": []})
        self.assertEqual(pieces, [HELLO])
        # It was asked to stream all the same.
        self.assertIs(self.model.requests[-1]["stream"], True)

    def test_thinking_is_left_out(self):
        pieces = []
        answer = self.provider.chat([{"role": "user", "content": "think"}], on_text=pieces.append)
        self.assertEqual(answer["content"], "Visible answer.")
        self.assertEqual("".join(pieces), "Visible answer.")

    def test_a_tool_call(self):
        answer = self.provider.chat([{"role": "user", "content": "dark theme please"}], tools=TOOLS)
        self.assertEqual(answer["content"], "")
        self.assertEqual(answer["tool_calls"], [
            {"id": "call_standin_1", "name": "set_setting", "arguments": {"name": "theme", "value": "dark"}},
        ])


class RefusedTest(ProviderTestCase):
    def test_a_missing_key_is_explained(self):
        locked = self.serve(key="right-key")
        for key in ("", "wrong-key"):
            with self.subTest(key=key):
                keyless = provider.Provider(locked.url, "stand-in", key=key)
                with self.assertRaises(provider.ProviderError) as models:
                    keyless.models()
                self.assertIn("key", str(models.exception))
                with self.assertRaises(provider.ProviderError) as chat:
                    keyless.chat(ASK)
                self.assertIn("key", str(chat.exception))

    def test_the_right_key_is_accepted(self):
        locked = self.serve(key="right-key")
        with_key = provider.Provider(locked.url, "stand-in", key="right-key")
        self.assertEqual(with_key.models(), ["other", "stand-in"])
        self.assertEqual(with_key.chat(ASK)["content"], HELLO)

    def test_a_model_the_service_does_not_have(self):
        missing = provider.Provider(self.model.url, "no-such-model")
        with self.assertRaises(provider.ProviderError) as raised:
            missing.chat(ASK)
        # The service's own words are passed on.
        self.assertEqual(str(raised.exception), "model not found")

    def test_an_address_that_is_not_an_ai_service(self):
        elsewhere = provider.Provider(f"http://127.0.0.1:{self.model.port}/somewhere/else", "stand-in")
        for call in (elsewhere.models, lambda: elsewhere.chat(ASK)):
            with self.assertRaises(provider.ProviderError) as raised:
                call()
            self.assertIn(f"127.0.0.1:{self.model.port}", str(raised.exception))
            self.assertIn("Check the address", str(raised.exception))

    def test_a_port_nothing_listens_on(self):
        port = support.free_port()
        nobody = provider.Provider(f"127.0.0.1:{port}", "stand-in", timeout=5)
        for call in (nobody.models, lambda: nobody.chat(ASK), nobody.test):
            with self.assertRaises(provider.ProviderError) as raised:
                call()
            self.assertIn(f"Could not reach 127.0.0.1:{port}", str(raised.exception))

    # An address with a space in it and a port that is not a number are
    # things people type; urllib answers them with ValueError or InvalidURL,
    # which must reach the caller as a sentence for the user like any other.
    def test_an_address_that_makes_no_sense_is_explained(self):
        for address in ("", "my server", "192.168.1.20:port", "http://[bad"):
            with self.subTest(address=address):
                with self.assertRaises(provider.ProviderError):
                    provider.Provider(address, "stand-in", timeout=5).models()


class CancelTest(ProviderTestCase):
    def test_cancel_stops_the_answer_early(self):
        cancel = threading.Event()
        pieces = []

        def listen(text):
            pieces.append(text)
            cancel.set()

        answer = self.provider.chat(ASK, on_text=listen, cancel=cancel)
        self.assertEqual(pieces, ["Hello "])
        self.assertEqual(answer, {"content": "Hello", "tool_calls": []})

    def test_cancelled_before_it_starts(self):
        cancel = threading.Event()
        cancel.set()
        pieces = []
        answer = self.provider.chat(ASK, on_text=pieces.append, cancel=cancel)
        self.assertEqual(answer, {"content": "", "tool_calls": []})
        self.assertEqual(pieces, [])

    def test_an_event_that_is_never_set_changes_nothing(self):
        answer = self.provider.chat(ASK, cancel=threading.Event())
        self.assertEqual(answer["content"], HELLO)

    def test_cancel_while_the_model_is_slow(self):
        # A second between pieces: without the cancel this would take three
        # seconds and give the whole sentence. The cancel is noticed when the
        # second piece arrives, and that piece is not taken.
        slow = self.serve(delay=1)
        cancel = threading.Event()
        timer = threading.Timer(0.2, cancel.set)
        self.addCleanup(timer.cancel)
        timer.start()
        answer = provider.Provider(slow.url, "stand-in").chat(ASK, cancel=cancel)
        self.assertEqual(answer["content"], "Hello")

    # The time limit also holds in the middle of an answer, not only while
    # connecting.
    def test_a_service_that_goes_quiet_mid_answer_is_explained(self):
        slow = self.serve(delay=2)
        impatient = provider.Provider(slow.url, "stand-in", timeout=0.3)
        with self.assertRaises(provider.ProviderError):
            impatient.chat(ASK)


class TestButtonTest(ProviderTestCase):
    """Provider.test(), the Test button in Settings > AI."""

    def test_success(self):
        self.assertEqual(self.provider.test(), "It works: stand-in answered.")
        # It really asked the model, not only for the list.
        self.assertEqual(len(self.model.requests), 1)

    def test_a_model_that_is_not_there(self):
        wrong = provider.Provider(self.model.url, "gpt-9")
        with self.assertRaises(provider.ProviderError) as raised:
            wrong.test()
        self.assertIn("no model called gpt-9", str(raised.exception))
        # Found out from the list alone: nothing was sent to a model.
        self.assertEqual(self.model.requests, [])

    def test_no_model_chosen_yet(self):
        with self.assertRaises(provider.ProviderError) as raised:
            provider.Provider(self.model.url, "").test()
        self.assertIn("choose a model", str(raised.exception))

    def test_a_wrong_key(self):
        locked = self.serve(key="right-key")
        with self.assertRaises(provider.ProviderError) as raised:
            provider.Provider(locked.url, "stand-in", key="wrong").test()
        self.assertIn("key", str(raised.exception))
        self.assertEqual(provider.Provider(locked.url, "stand-in", key="right-key").test(), "It works: stand-in answered.")


if __name__ == "__main__":
    unittest.main()
