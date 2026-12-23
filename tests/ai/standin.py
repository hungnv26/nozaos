#!/usr/bin/env python3
"""A stand-in for a model service, so the AI core can be tested with no provider.

It speaks the same chat interface as OpenAI (and Ollama, llama.cpp and the
rest), but its "model" is a few lines of fixed logic, so every answer is known
in advance and no graphics card, key or network is needed.

    GET  /v1/models             the two models it claims to have
    POST /v1/chat/completions   a canned answer, streamed or in one piece

What it answers is decided from the request, in this order:

    1. the conversation holds a "tool" message
           -> the text "Done: " and the first 120 characters of the last one
    2. tools are offered and the last user message contains "dark theme"
           -> one call: set_setting {"name": "theme", "value": "dark"}
    3. tools are offered and the last user message contains "forbidden"
           -> one call: delete_everything {}   (an action that does not exist)
    4. the last user message contains "think"
           -> "<think>hidden reasoning</think>Visible answer."
    5. anything else
           -> "Hello from the stand-in model."

A model name other than "stand-in" or "other" gets a 404, and when a key is
set, a request without "Authorization: Bearer <key>" gets a 401.

Use it from a test:

    import standin
    with standin.StandIn() as model:       # a free port on 127.0.0.1
        ... talk to model.url ...
        model.requests                     # what was sent, as parsed JSON

or on its own (STANDIN_KEY in the environment makes it ask for that key):

    python3 tests/ai/standin.py 8642

The CI host's helper for test virtual machines (.github/scripts/vm-host.py)
imports the Model class from here, so a VM and the unit tests talk to the
very same canned answers.

Only Python's standard library is used.
"""

import http.server
import json
import os
import sys
import threading
import time
import urllib.parse

MODELS = ("stand-in", "other")
MODELS_PATH = "/v1/models"
CHAT_PATH = "/v1/chat/completions"

# The pieces a streamed answer arrives in. They are fixed, so that a test can
# count on a boundary falling where it is awkward for the reader.
GREETING = ("Hello ", "from the ", "stand-in model.")
# Both tags are cut in two: a reader that looks for "<think>" one piece at a
# time never sees it whole.
THINKING = ("<thi", "nk>hidden rea", "soning</th", "ink>Visible ", "answer.")
# The arguments of the theme call, cut in the middle of the JSON.
THEME_ARGUMENTS = ('{"name":"theme",', '"value":"dark"}')

# Requests larger than this are refused instead of read into memory.
LIMIT = 5 * 1024 * 1024


def text_of(content):
    """A message's content as plain text; it may also be a list of parts."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ""


def last_text(messages, role):
    """The text of the last message with this role, or None when there is none."""
    for message in reversed(messages):
        if isinstance(message, dict) and message.get("role") == role:
            return text_of(message.get("content"))
    return None


def decide(body):
    """The canned answer to a chat request.

    Returns {"pieces": [text, ...]} for a text answer, or
    {"tool": name, "pieces": [part of the arguments, ...]} for a tool call.
    """
    messages = body.get("messages")
    if not isinstance(messages, list):
        messages = []
    tool_result = last_text(messages, "tool")
    if tool_result is not None:
        return {"pieces": ["Done: ", tool_result[:120]]}
    asked = last_text(messages, "user") or ""
    if body.get("tools"):
        if "dark theme" in asked:
            return {"tool": "set_setting", "pieces": list(THEME_ARGUMENTS)}
        if "forbidden" in asked:
            return {"tool": "delete_everything", "pieces": ["{}"]}
    if "think" in asked:
        return {"pieces": list(THINKING)}
    return {"pieces": list(GREETING)}


def stream_chunks(model, answer):
    """The answer as the series of chunks OpenAI would stream."""
    def chunk(delta, finish=None):
        return {
            "id": "chatcmpl-standin", "object": "chat.completion.chunk",
            "created": int(time.time()), "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }

    if "tool" in answer:
        for number, piece in enumerate(answer["pieces"]):
            call = {"index": 0, "function": {"arguments": piece}}
            if number == 0:
                # Only the first chunk names the call; later ones add to it.
                call.update(id="call_standin_1", type="function")
                call["function"]["name"] = answer["tool"]
                yield chunk({"role": "assistant", "content": None, "tool_calls": [call]})
            else:
                yield chunk({"tool_calls": [call]})
        yield chunk({}, "tool_calls")
        return
    for number, piece in enumerate(answer["pieces"]):
        yield chunk({"role": "assistant", "content": piece} if number == 0 else {"content": piece})
    yield chunk({}, "stop")


def whole_answer(model, answer):
    """The answer as the single JSON body of a request that did not ask to stream."""
    if "tool" in answer:
        message = {
            "role": "assistant", "content": None,
            "tool_calls": [{
                "id": "call_standin_1", "type": "function",
                "function": {"name": answer["tool"], "arguments": "".join(answer["pieces"])},
            }],
        }
        finish = "tool_calls"
    else:
        message = {"role": "assistant", "content": "".join(answer["pieces"])}
        finish = "stop"
    return {
        "id": "chatcmpl-standin", "object": "chat.completion",
        "created": int(time.time()), "model": model,
        "choices": [{"index": 0, "message": message, "finish_reason": finish}],
    }


def send_json(handler, status, answer):
    data = json.dumps(answer).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def send_error(handler, status, message):
    send_json(handler, status, {"error": {"message": message}})


def discard_body(handler):
    """Reads a request's body and throws it away.

    Needed before refusing a POST: closing a connection that still has unread
    data in it can reach the sender as "connection reset" instead of as the
    answer that was written first.
    """
    try:
        size = int(handler.headers.get("Content-Length", "0"))
    except ValueError:
        return
    if 0 < size <= LIMIT:
        handler.rfile.read(size)


class Model:
    """The canned model, apart from any web server.

    A request handler passes itself to handle_get() or handle_post(); each
    returns False when the address is not one of the model's, so the handler
    can go on to whatever else it serves.

    key            when not empty, requests have to carry it as a Bearer token
    ignore_stream  answer in one piece even when asked to stream, as some
                   services do
    delay          seconds to wait before each streamed chunk after the first
    requests       the body of every chat request received, as parsed JSON
    """

    def __init__(self, key="", ignore_stream=False, delay=0.0):
        self.key = key or ""
        self.ignore_stream = ignore_stream
        self.delay = delay
        self.requests = []
        self._lock = threading.Lock()

    def _key_accepted(self, handler):
        if not self.key or handler.headers.get("Authorization", "") == "Bearer " + self.key:
            return True
        send_error(handler, 401, "the key is missing or wrong")
        return False

    @staticmethod
    def _address(handler):
        return urllib.parse.urlsplit(handler.path).path.rstrip("/")

    def handle_get(self, handler):
        if self._address(handler) != MODELS_PATH:
            return False
        if self._key_accepted(handler):
            send_json(handler, 200, {"object": "list", "data": [{"id": name} for name in MODELS]})
        return True

    def handle_post(self, handler):
        if self._address(handler) != CHAT_PATH:
            return False
        try:
            size = int(handler.headers.get("Content-Length", "0"))
        except ValueError:
            size = -1
        if size < 0 or size > LIMIT:
            send_error(handler, 400, "the request has no usable length")
            return True
        try:
            body = json.loads(handler.rfile.read(size).decode("utf-8"))
        except ValueError:
            body = None
        if not isinstance(body, dict):
            send_error(handler, 400, "the request is not a JSON object")
            return True
        # Remembered before anything is refused, so that a test can also see
        # what was sent with a wrong key or a wrong model name.
        with self._lock:
            self.requests.append(body)
        if not self._key_accepted(handler):
            return True
        if body.get("model") not in MODELS:
            send_error(handler, 404, "model not found")
            return True

        answer = decide(body)
        if not body.get("stream") or self.ignore_stream:
            send_json(handler, 200, whole_answer(body["model"], answer))
            return True
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.send_header("Cache-Control", "no-cache")
        # No length is known in advance: the end of the answer is the end of
        # the connection.
        handler.send_header("Connection", "close")
        handler.end_headers()
        handler.close_connection = True
        try:
            for number, chunk in enumerate(stream_chunks(body["model"], answer)):
                if number and self.delay:
                    time.sleep(self.delay)
                handler.wfile.write(b"data: " + json.dumps(chunk).encode("utf-8") + b"\n\n")
                handler.wfile.flush()
            handler.wfile.write(b"data: [DONE]\n\n")
        except (BrokenPipeError, ConnectionResetError):
            # The reader stopped listening (it was cancelled, or gave up
            # waiting). That is the reader's business, not an error here.
            pass
        return True


def handler_for(model):
    """A request handler class that serves this model and nothing else."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if not model.handle_get(self):
                self.send_error(404)

        def do_POST(self):
            if not model.handle_post(self):
                discard_body(self)
                self.send_error(404)

        def log_message(self, *args):
            # Quiet: test output should be the tests' own.
            pass

    return Handler


class StandIn:
    """The stand-in model on a port of its own, served from a background thread.

    Port 0 (the default) takes any free port; .port and .url say which.
    The other options are those of Model.
    """

    def __init__(self, port=0, key="", ignore_stream=False, delay=0.0, host="127.0.0.1"):
        self.model = Model(key=key, ignore_stream=ignore_stream, delay=delay)
        self.server = http.server.ThreadingHTTPServer((host, port), handler_for(self.model))
        self.host = host
        self.port = self.server.server_address[1]
        # What goes into the "url" setting of the AI core.
        self.url = f"http://{host}:{self.port}/v1"
        self._thread = None

    @property
    def requests(self):
        return self.model.requests

    def start(self):
        # The short interval is how long stop() may have to wait; the default
        # of half a second would be most of the time a test run takes.
        self._thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, name="stand-in model", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        if self._thread is not None:
            self.server.shutdown()
            self._thread.join()
            self._thread = None
        self.server.server_close()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exception):
        self.stop()


def serve(port=0, **options):
    """Starts a stand-in in the background and returns it; .stop() ends it."""
    return StandIn(port, **options).start()


def main(arguments):
    if len(arguments) != 1 or not arguments[0].isdigit():
        print("Usage: standin.py PORT   (STANDIN_KEY in the environment makes it ask for that key)", file=sys.stderr)
        return 2
    standin = StandIn(int(arguments[0]), key=os.environ.get("STANDIN_KEY", ""))
    print(f"Stand-in model at {standin.url}", flush=True)
    try:
        standin.server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        standin.server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
