"""One interface to a model, whoever runs it.

Speaks the chat interface that OpenAI defined and that most services and
local model servers (Ollama, llama.cpp and others) also offer. A model on
this PC (local.py) is one more address here, not new code.

Uses only Python's standard library.
"""

import http.client
import json
import socket
import urllib.error
import urllib.parse
import urllib.request

from .i18n import _


class ProviderError(Exception):
    """Something went wrong talking to the model. The message is for the user."""


def normalise_url(url):
    """'192.168.1.20:11434' becomes 'http://192.168.1.20:11434/v1'."""
    url = url.strip().rstrip("/")
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    try:
        parts = urllib.parse.urlsplit(url)
        parts.port  # reading it is what checks that the port is a number
    except ValueError as error:
        raise ProviderError(_("That address is not written the way an address should be.")) from error
    if not parts.hostname or " " in url:
        raise ProviderError(_("That address is not written the way an address should be."))
    if parts.path in ("", "/"):
        url = url.rstrip("/") + "/v1"
    return url


# The online services that Settings > AI offers by name, in the order shown,
# so that nobody has to know or type an address. Any other service is still
# reached by typing its address.
SERVICES = (
    {"name": "Claude", "url": "https://api.anthropic.com/v1"},
    {"name": "OpenAI", "url": "https://api.openai.com/v1"},
    {"name": "Gemini", "url": "https://generativelanguage.googleapis.com/v1beta/openai"},
    {"name": "OpenRouter", "url": "https://openrouter.ai/api/v1"},
)

# Which model to offer first when a service is set up in one step (the
# first start). Names change too often to write one down: of the models the
# service lists, the newest whose name starts with the first of these that
# any name starts with. The person can pick another.
STARTERS = {
    "api.anthropic.com": ("claude-sonnet", "claude-opus", "claude-haiku", "claude"),
    "api.openai.com": ("gpt-5", "gpt-4o", "gpt-4", "gpt"),
    "generativelanguage.googleapis.com": ("models/gemini-2.5-flash", "gemini-2.5-flash", "models/gemini", "gemini"),
}


def starter(url, names):
    """The model to offer first of `names`, "" when there is nothing to go by."""
    host = urllib.parse.urlsplit(url).hostname or ""
    for start in STARTERS.get(host, ()):
        fitting = sorted(name for name in names if name.startswith(start))
        if fitting:
            return fitting[-1]
    return ""


# What a service asks for when its models are listed, on top of the interface
# they all share. Claude's address answers chat in the shared way, but lists
# its models only for a request that names a version of its own interface, and
# gives twenty of them at a time unless asked for more.
LISTING = {
    "api.anthropic.com": {
        "path": "/models?limit=1000",
        "headers": {"anthropic-version": "2026-10-21"},
    },
}


class ThinkFilter:
    """Drops <think>...</think> spans, which some models put in their answer.

    Text arrives in pieces, so a tag can be split across two of them.
    """

    OPEN, CLOSE = "<think>", "</think>"

    def __init__(self):
        self.inside = False
        self.held = ""

    def feed(self, text):
        self.held += text
        out = []
        while self.held:
            tag = self.CLOSE if self.inside else self.OPEN
            at = self.held.find(tag)
            if at >= 0:
                if not self.inside:
                    out.append(self.held[:at])
                self.held = self.held[at + len(tag):]
                self.inside = not self.inside
                continue
            # Keep back a tail that could be the start of a tag.
            keep = 0
            for size in range(len(tag) - 1, 0, -1):
                if self.held.endswith(tag[:size]):
                    keep = size
                    break
            if not self.inside:
                out.append(self.held[:len(self.held) - keep])
            self.held = self.held[len(self.held) - keep:] if keep else ""
            break
        return "".join(out)

    def finish(self):
        rest = "" if self.inside else self.held
        self.held = ""
        return rest


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """Refuses to be sent on to another address.

    Following a redirect would hand the key to an address the user never
    typed, and could leave https for http.
    """

    def redirect_request(self, *_arguments, **_named):
        return None


_opener = urllib.request.build_opener(_NoRedirects)
# What is on this PC is never asked for through a proxy.
_opener_here = urllib.request.build_opener(_NoRedirects, urllib.request.ProxyHandler({}))


class Provider:
    def __init__(self, url, model, key="", timeout=90, extra=None, on_this_pc=False):
        # `extra` goes into every question, for what only one service knows.
        self.extra = dict(extra or {})
        self.on_this_pc = on_this_pc
        # A badly written address is reported when the connection is used,
        # so that making a Provider never fails.
        self.problem = ""
        try:
            self.url = normalise_url(url)
        except ProviderError as error:
            self.url, self.problem = "", str(error)
        self.model = model
        self.key = key
        self.timeout = timeout

    # -- plumbing ---------------------------------------------------------
    def _request(self, path, body=None, extra=None):
        if not self.url:
            raise ProviderError(self.problem or _("There is no address to connect to yet."))
        headers = {"Accept": "application/json", "User-Agent": "nozaos-ai"}
        headers.update(extra or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        return urllib.request.Request(self.url + path, data=data, headers=headers)

    def _open(self, request):
        host = urllib.parse.urlsplit(self.url).netloc or self.url
        try:
            return (_opener_here if self.on_this_pc else _opener).open(request, timeout=self.timeout)
        except urllib.error.HTTPError as error:
            detail = ""
            if 300 <= error.code < 400:
                error.close()
                raise ProviderError(
                    _("{host} points to another address. Put the service's real address in Settings > AI.").format(host=host)
                ) from error
            try:
                answer = json.loads(error.read().decode("utf-8", "replace"))
                problem = answer.get("error", answer)
                detail = problem.get("message", "") if isinstance(problem, dict) else str(problem)
            except Exception:
                pass
            finally:
                error.close()
            if error.code in (401, 403):
                raise ProviderError(_("The service did not accept the key.")) from error
            if error.code == 404:
                raise ProviderError(
                    detail or _("{host} answered, but not as an AI service. Check the address and the model name.").format(host=host)
                ) from error
            if self.on_this_pc and "context length" in detail:
                raise ProviderError(
                    _("That is more text than the model on this PC can hold at once. Start a new chat, or ask about a shorter piece.")
                ) from error
            if error.code == 429:
                raise ProviderError(_("The service says it is busy or the account's limit is reached. Try again later.")) from error
            raise ProviderError(detail or _("The service answered with error {code}.").format(code=error.code)) from error
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as error:
            # OSError covers time-outs and refused or dropped connections.
            if self.on_this_pc:
                raise ProviderError(_("The model on this PC did not answer. Try again in a moment.")) from error
            raise ProviderError(_("Could not reach {host}. Check the address and the network connection.").format(host=host)) from error

    @staticmethod
    def _went_quiet(error):
        return ProviderError(_("The service stopped answering part of the way through. Try again."))

    def _lines(self, response):
        """The answer line by line; a connection that dies becomes a ProviderError."""
        try:
            yield from response
        except (OSError, http.client.HTTPException) as error:
            raise self._went_quiet(error) from error

    def _models_request(self):
        host = (urllib.parse.urlsplit(self.url).hostname or "").lower()
        listing = LISTING.get(host, {})
        return self._request(listing.get("path", "/models"), extra=listing.get("headers"))

    # -- what the rest of the core uses -----------------------------------
    def models(self):
        """Names of the models the service offers."""
        with self._open(self._models_request()) as response:
            try:
                answer = json.loads(response.read().decode("utf-8", "replace"))
            except ValueError as error:
                raise ProviderError(_("The address answered, but not as an AI service.")) from error
            except (OSError, http.client.HTTPException) as error:
                raise self._went_quiet(error) from error
        if not isinstance(answer, dict):
            raise ProviderError(_("The address answered, but not as an AI service."))
        return sorted(entry.get("id", "") for entry in answer.get("data", []) if entry.get("id"))

    def chat(self, messages, tools=None, on_text=None, cancel=None):
        """Sends a conversation, returns {"content": str, "tool_calls": [...]}.

        on_text is called with each piece of the answer as it arrives.
        tool_calls entries are {"id", "name", "arguments" (a dict)}.
        """
        body = {"model": self.model, "messages": messages, "stream": True, **self.extra}
        if tools:
            body["tools"] = tools
        shown = ThinkFilter()
        content = []
        calls = {}

        def emit(text):
            text = shown.feed(text)
            if not content:
                # Blank lines before the first words are not part of the answer.
                text = text.lstrip()
            if text:
                content.append(text)
                if on_text:
                    on_text(text)

        def take(message):
            if message.get("content"):
                emit(message["content"])
            for call in message.get("tool_calls") or []:
                slot = calls.setdefault(call.get("index", len(calls)), {"id": "", "name": "", "arguments": ""})
                function = call.get("function") or {}
                slot["id"] = call.get("id") or slot["id"]
                slot["name"] = function.get("name") or slot["name"]
                arguments = function.get("arguments")
                if isinstance(arguments, dict):
                    slot["arguments"] = json.dumps(arguments)
                elif arguments:
                    slot["arguments"] += arguments

        with self._open(self._request("/chat/completions", body)) as response:
            whole = []
            streamed = False
            for raw in self._lines(response):
                if cancel is not None and cancel.is_set():
                    break
                line = raw.decode("utf-8", "replace").strip()
                if line.startswith("data:"):
                    streamed = True
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                    except ValueError:
                        continue
                    if chunk.get("error"):
                        problem = chunk["error"]
                        raise ProviderError(problem.get("message", str(problem)) if isinstance(problem, dict) else str(problem))
                    for choice in chunk.get("choices") or []:
                        take(choice.get("delta") or {})
                elif not streamed and line:
                    whole.append(line)
            if not streamed and whole:
                # A service that ignored "stream" and answered in one piece.
                try:
                    answer = json.loads("".join(whole))
                except ValueError as error:
                    raise ProviderError(_("The address answered, but not as an AI service.")) from error
                for choice in answer.get("choices") or []:
                    take(choice.get("message") or {})
        rest = shown.finish()
        if not content:
            rest = rest.lstrip()
        if rest:
            content.append(rest)
            if on_text:
                on_text(rest)

        tool_calls = []
        for index in sorted(calls):
            slot = calls[index]
            try:
                arguments = json.loads(slot["arguments"]) if slot["arguments"] else {}
            except ValueError:
                # A call that was cut off. None makes the broker refuse it,
                # where {} could pass for "no arguments".
                arguments = None
            if arguments is not None and not isinstance(arguments, dict):
                arguments = None
            tool_calls.append({"id": slot["id"] or f"call_{index}", "name": slot["name"], "arguments": arguments})
        return {"content": "".join(content).strip(), "tool_calls": tool_calls}

    def test(self):
        """Checks address, key and model. Returns a sentence for the user."""
        names = self.models()
        if self.model and names and self.model not in names:
            raise ProviderError(_("Connected, but there is no model called {model} there.").format(model=self.model))
        if not self.model:
            raise ProviderError(_("Connected. Now choose a model."))
        answer = self.chat([{"role": "user", "content": "Reply with the single word: ready"}])
        if not answer["content"]:
            raise ProviderError(_("Connected, but the model gave an empty answer."))
        return _("It works: {model} answered.").format(model=self.model)
