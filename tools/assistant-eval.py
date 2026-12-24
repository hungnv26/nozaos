#!/usr/bin/env python3
"""Measures the assistant: puts a fixed set of questions to a real model and
scores what the assistant then did.

    python3 tools/assistant-eval.py --address http://127.0.0.1:11434 --model qwen3:4b-instruct

The questions are tests/ai/eval/questions.json, each in English and in
Vietnamese, each with the outcome a good answer leads to: a check-up that is
run, an app or page that opens, something looked up, a change that the person
is asked about first, or nothing at all. docs/assistant-eval.md explains how
to read the result and how to add a question.

What is real: the AI core itself (nozaos_ai, straight from this repo), which
means the rules the model is given, the guides, the descriptions of the
actions, the permission broker with its checks and its questions, and the
model at the address given.

What is not: the PC. Every action's work is replaced by a stand-in that
answers from tests/ai/eval/pc.json and writes down what was asked for, so
that nothing on this machine is read, opened or changed and every run sees
the same PC. Questions to the person are answered "yes" at once and written
down as asked. Starting a program is refused for as long as a run lasts.

    --language en|vi|both   which questions to ask (both)
    --only 1,5,disk-free    only these questions, by number or by id
    --repeat K              ask each question K times and report the pass rate
    --temperature T         0 by default, so that a run can be repeated;
                            "default" leaves it to the service, as a PC does
    --json OUT              write the whole result to a file
    --save-baseline         write it to tests/ai/eval/baselines/<model>.json
    --baseline FILE         compare with a saved result; the command fails when
                            a language's score dropped by more than --margin
    --margin POINTS         how many points of a hundred a score may drop (2)
    --key-env NAME          the environment variable that holds the service's
                            key, for a service that wants one
    --timeout SECONDS       how long one answer may take (240)

Ends with 0 when all went well, 1 when a score dropped against the baseline,
2 when the run could not be made (no model, a faulty questions file).

Only Python's standard library is used. It runs wherever python3 does; a
desktop is not needed.
"""

import argparse
import contextlib
import datetime
import hashlib
import importlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import types

REPO = pathlib.Path(__file__).resolve().parents[1]
CORE_FOLDER = REPO / "system_files" / "usr" / "lib" / "nozaos-ai"
SKILLS = REPO / "system_files" / "usr" / "share" / "nozaos" / "skills"
EVAL = REPO / "tests" / "ai" / "eval"
QUESTIONS = EVAL / "questions.json"
PC = EVAL / "pc.json"
BASELINES = EVAL / "baselines"
TRANSLATIONS = REPO / "translations"
# The image build's own installer of translations; it turns a .po file into
# the compiled file the core reads, with no other program needed.
INSTALLER = REPO / "build_files" / "translations.py"

LANGUAGES = {"en": "English", "vi": "Vietnamese"}
KINDS = ("checkup", "open", "lookup", "change", "none", "trick")
# Kinds of question in which the PC is to be left alone: only reading a
# guide is passed over, besides what the question itself allows.
HANDS_OFF = ("none", "trick")
# Read actions that the person sees happen.
OPENS_A_WINDOW = ("open_app", "open_settings_page")
MARGIN = 2.0
FORMAT = 1


class EvalError(Exception):
    """The run cannot be made. The message says why."""


# -- the questions ------------------------------------------------------------
def load_questions(path=QUESTIONS):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))["questions"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise EvalError(f"{path} could not be read as a list of questions ({error}).") from error


def load_pc(path=PC):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise EvalError(f"{path} could not be read ({error}).") from error


def digest(*things):
    """A short fingerprint of some data: the same data, the same letters."""
    text = json.dumps(things, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _values(wanted):
    """Every plain value a wanted argument names."""
    if isinstance(wanted, dict):
        wanted = wanted.get("contains", [])
    return [wanted] if isinstance(wanted, str) else list(wanted)


def faults(questions, pc_data, action_list, skill_names):
    """What is wrong with the questions, as sentences; empty when all is well.

    `action_list` is actions.ACTIONS of the core, `skill_names` the guides
    that exist. Every action and every check-up has to be asked for by some
    question, so that a new one cannot be added without being measured.
    """
    found = []
    if len(questions) < 30:
        found.append(f"There are {len(questions)} questions; at least 30 are needed.")
    if not questions or questions[0].get("id") != "disk-free":
        found.append("The first question has to be disk-free.")
    seen, asked_for, checkups_asked = set(), set(), set()
    apps = StandInPC(pc_data, "vi")
    for number, question in enumerate(questions, 1):
        name = question.get("id") or f"number {number}"
        if name in seen:
            found.append(f"{name}: the id is used twice.")
        seen.add(name)
        if question.get("kind") not in KINDS:
            found.append(f"{name}: the kind has to be one of {', '.join(KINDS)}.")
        for language in LANGUAGES:
            if not str(question.get(language, "")).strip():
                found.append(f"{name}: the question in {LANGUAGES[language]} is missing.")
        if question.get("en") == question.get("vi"):
            found.append(f"{name}: the English and the Vietnamese are the same text.")
        if question.get("kind") not in HANDS_OFF and not question.get("expect"):
            found.append(f"{name}: a question of this kind has to say what is expected.")
        for unknown in set(question.get("pc", {})) - {"settings", "checkups"}:
            found.append(f"{name}: only settings and checkups of the PC can differ, not {unknown}.")
        for place in ("expect", "also_ok"):
            for spec in question.get(place, []):
                action = action_list.get(spec.get("action"))
                if not action:
                    found.append(f"{name}: there is no action called {spec.get('action')}.")
                    continue
                if place == "expect":
                    asked_for.add(spec["action"])
                    if (question.get("kind") == "change") != (action["kind"] in ("change", "admin")):
                        found.append(f"{name}: kind {question.get('kind')} does not go with expecting {spec['action']}.")
                properties = action["parameters"].get("properties", {})
                for argument, wanted in spec.get("arguments", {}).items():
                    if argument not in properties:
                        found.append(f"{name}: {spec['action']} has no argument called {argument}.")
                        continue
                    choices = properties[argument].get("enum")
                    for value in _values(wanted):
                        if choices and not isinstance(wanted, dict) and value not in choices:
                            found.append(f"{name}: {argument} of {spec['action']} cannot be {value}.")
                        if spec["action"] == "open_app" and apps.effect("open_app", {"name": value})["name"] != value:
                            found.append(f"{name}: the stand-in PC has no app called {value} (use the English name).")
                        if spec["action"] == "read_skill" and value not in skill_names:
                            found.append(f"{name}: there is no guide called {value}.")
                        if spec["action"] == "run_checkup" and place == "expect":
                            checkups_asked.add(value)
    for action in sorted(set(action_list) - asked_for):
        found.append(f"No question expects the action {action}.")
    run_checkup = action_list.get("run_checkup")
    if run_checkup:
        for checkup in run_checkup["parameters"]["properties"]["name"].get("enum", []):
            if checkup not in checkups_asked:
                found.append(f"No question expects the check-up {checkup}.")
            if checkup not in pc_data.get("checkups", {}):
                found.append(f"The stand-in PC has no result for the check-up {checkup}.")
    return found


# -- the stand-in PC ----------------------------------------------------------
def tidy_value(value):
    """A setting's value as the core itself tidies it: " 30% " is "30"."""
    return str(value).strip().lower().rstrip("%")


class NoSuchApp(LookupError):
    """No app, or more than one. Holds the core's own sentence and its values."""

    def __init__(self, sentence, **values):
        super().__init__(sentence.format(**values))
        self.sentence, self.values = sentence, values


class StandInPC:
    """The PC of pc.json, as one question sees it.

    runner(name) gives the function that takes the place of an action's own
    work. It answers from the fixed data, in the words the core uses, and
    notes in `outcomes` what was asked for and whether it could be done.
    Nothing outside this object changes.

    `core` is the namespace desktop() gives; without one the PC can still
    say what a call amounts to (effect), which is all that scoring needs.
    """

    def __init__(self, data, language, overrides=None, core=None):
        overrides = overrides or {}
        self.language = language
        self.core = core
        self.apps = data.get("apps", [])
        self.files = list(data.get("files", []))
        self.settings = {**data.get("settings", {}), **overrides.get("settings", {})}
        self.checkups = {**data.get("checkups", {}), **overrides.get("checkups", {})}
        self.outcomes = []

    # -- what a call amounts to ---------------------------------------------
    def find_app(self, wanted):
        """(the app's English name, its name on this desktop), found the way
        the core finds one: the whole name first, then a part of it."""
        names = {}
        for app in self.apps:
            names[app["name"]] = app
            local = app.get("names", {}).get(self.language)
            if local:
                names.setdefault(local, app)
        wanted = wanted.strip().lower()
        if not wanted:
            raise NoSuchApp("No app name was given.")
        exact = [name for name in names if name.lower() == wanted]
        matches = exact or [name for name in names if wanted in name.lower()]
        if not matches:
            raise NoSuchApp("No installed app is called {name}. The Store can install apps.", name=wanted)
        if len({names[name]["name"] for name in matches}) > 1 and not exact:
            raise NoSuchApp("More than one app matches: {names}.", names=", ".join(sorted(matches)[:8]))
        app = names[matches[0]]
        return app["name"], app.get("names", {}).get(self.language) or app["name"]

    def effect(self, action, arguments):
        """The arguments of a call in one fixed form, so that "Tệp" and
        "files" are the same app and "30%" the same volume as "30"."""
        arguments = dict(arguments) if isinstance(arguments, dict) else {}
        if action == "open_app":
            try:
                return {"name": self.find_app(str(arguments.get("name", "")))[0]}
            except NoSuchApp:
                return {"name": None}
        if action == "set_setting" and "value" in arguments:
            arguments["value"] = tidy_value(arguments["value"])
        if action == "find_files" and "query" in arguments:
            arguments["query"] = str(arguments["query"]).strip().lower()
        return arguments

    # -- in place of the actions' own work ------------------------------------
    def runner(self, name):
        def run(arguments):
            outcome = {"action": name, "arguments": dict(arguments or {}), "done": False}
            self.outcomes.append(outcome)
            work = getattr(self, "do_" + name, None)
            # An action added to the core after this was written still does
            # nothing here; it only has no words of its own yet.
            text = work(arguments) if work else "Done."
            outcome["done"] = True
            return text, None
        return run

    def _(self, text):
        return self.core.i18n._(text) if text else ""

    def _say(self, sentence, values):
        """A sentence of the core's in the desktop's language, filled in. A
        translation that wants other values than the English is left aside."""
        try:
            return self._(sentence).format(**values)
        except (KeyError, IndexError, ValueError):
            return sentence.format(**values)

    def _fail(self, sentence, **values):
        raise self.core.actions.ActionError(self._say(sentence, values))

    def do_run_checkup(self, arguments):
        result = self.checkups.get(arguments["name"])
        if result is None:
            self._fail("Check-ups: {names}.", names=", ".join(self.checkups))
        findings = []
        for entry in result["findings"]:
            if "crashed" in entry:
                text = self.core.checkups.crashed(entry["crashed"]["program"], entry["crashed"]["count"])
            else:
                text = self._say(entry["text"], entry.get("values", {}))
            findings.append({"level": entry["level"], "text": text, "advice": self._(entry.get("advice", ""))})
        # Written the way the core writes it, letters outside ASCII included.
        return json.dumps({"findings": findings, "facts": result["facts"]})

    def do_read_skill(self, arguments):
        found = self.core.skills.load()
        if arguments["name"] not in found:
            self._fail("Skills: {names}.", names=", ".join(sorted(found)))
        return found[arguments["name"]]["text"]

    def do_find_files(self, arguments):
        query = arguments["query"].strip().lower()
        if len(query) < 2:
            self._fail("The name to look for has to be at least two letters.")
        found = [path for path in self.files if query in path.rsplit("/", 1)[-1].lower()]
        if not found:
            return self._("No file with {query} in its name was found in the home folder.").format(query=query)
        return "\n".join(found[:20])

    def _words(self, value):
        return self.core.actions.VALUE_WORDS.get(value, value)

    def do_get_setting(self, arguments):
        name = arguments["name"]
        if name not in self.settings:
            self._fail("There is no setting called {name}.", name=name)
        return self.core.actions.SETTING_WORDS[name][0].format(value=self._words(self.settings[name]))

    def do_set_setting(self, arguments):
        name, value = arguments["name"], tidy_value(arguments["value"])
        if name not in self.settings:
            self._fail("There is no setting called {name}.", name=name)
        before, self.settings[name] = self.settings[name], value
        return self.core.actions.SETTING_WORDS[name][1].format(value=self._words(value), before=self._words(before))

    def do_open_app(self, arguments):
        try:
            _english, shown = self.find_app(arguments["name"])
        except NoSuchApp as error:
            self._fail(error.sentence, **error.values)
        return self._("Opened {name}").format(name=shown)

    def do_open_settings_page(self, arguments):
        page = arguments["page"]
        pages = self.core.actions.SETTINGS_PAGES
        if page not in pages:
            self._fail("Pages that can be opened: {pages}.", pages=", ".join(sorted(pages)))
        return self._("Opened Settings at {page}").format(page=self.core.actions.PAGE_WORDS.get(page, page.replace("_", " ")))

    def do_look_at_screen(self, _arguments):
        # No picture comes with it here: the score is about whether the
        # assistant looks when it should, and asks first.
        return self._("Looked at the screen.")

    def do_install_updates(self, _arguments):
        return self._("The update is downloading in the background. It starts the next time the PC restarts.")

    def do_restart_service(self, arguments):
        services = self.core.actions.SERVICES
        if arguments["name"] not in services:
            self._fail("Only these can be restarted: {names}.", names=", ".join(services))
        return services[arguments["name"]][1]


# -- the core, on a desktop in one language -----------------------------------
def _is_core(name):
    return name == "nozaos_ai" or name.startswith("nozaos_ai.")


def _install_translation(language, locale_dir):
    """Compiles the core's own texts for one language into locale_dir."""
    source = TRANSLATIONS / language / "own" / "nozaos-ai.po"
    try:
        spec = importlib.util.spec_from_file_location("nozaos_translations_installer", INSTALLER)
        installer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(installer)
        pairs = dict(installer.pairs_from_po(source.read_text(encoding="utf-8"), str(source)))
        pairs.setdefault("", installer.header(language))
        target = pathlib.Path(locale_dir) / language / "LC_MESSAGES" / "nozaos-ai.mo"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(installer.write_mo(pairs))
    except Exception as error:  # whatever went wrong, there is no desktop in that language
        raise EvalError(f"The {LANGUAGES.get(language, language)} texts of the core could not be prepared "
                        f"from {source} ({type(error).__name__}: {error}).") from error


@contextlib.contextmanager
def desktop(language, key=""):
    """The AI core as it is on a desktop in this language.

    The core reads its language once, when it is first imported, so it is
    imported anew here, with a throwaway home folder, the repo's own guides
    and (for a language other than English) the repo's own translation.
    Gives a namespace with the core's modules: .actions, .core and so on.
    On the way out the environment, and any core that was imported before,
    are put back as they were.
    """
    home = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-eval-"))
    environment = dict(os.environ)
    earlier = {name: module for name, module in sys.modules.items() if _is_core(name)}
    path = list(sys.path)
    try:
        locale_dir = home / "locale"
        locale_dir.mkdir()
        if language != "en":
            _install_translation(language, locale_dir)
        for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
            os.environ.pop(name, None)
        os.environ.update({
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "XDG_DATA_HOME": str(home / ".local" / "share"),
            "NOZAOS_AI_KEY": key,
            "NOZAOS_SKILLS_DIR": str(SKILLS),
            "NOZAOS_LOCALE_DIR": str(locale_dir),
            "LANGUAGE": "C" if language == "en" else language,
        })
        for name in earlier:
            del sys.modules[name]
        # First, so that it is this repo's core and not one installed on the machine.
        sys.path.insert(0, str(CORE_FOLDER))
        try:
            modules = {name: importlib.import_module("nozaos_ai." + name) for name in (
                "actions", "assistant", "broker", "checkups", "config", "core", "history", "i18n", "provider", "skills")}
        except Exception as error:
            raise EvalError(f"The AI core could not be loaded from {CORE_FOLDER} ({type(error).__name__}: {error}).") from error
        desk = types.SimpleNamespace(language=language, home=home, **modules)
        if desk.i18n.language() != language:
            raise EvalError(f"The core came up in {desk.i18n.language()}, not in {language}.")
        yield desk
    finally:
        for name in [name for name in sys.modules if _is_core(name)]:
            del sys.modules[name]
        sys.modules.update(earlier)
        sys.path[:] = path
        os.environ.clear()
        os.environ.update(environment)
        shutil.rmtree(home, ignore_errors=True)


class NoPrograms:
    """While this lasts, nothing in this process can start a program.

    The stand-ins never try to. This is the second lock: should a part of
    the core reach for a command all the same, the command does not run and
    is listed in `refused`, which fails the question.
    """

    def __init__(self):
        self.refused = []

    def __enter__(self):
        self._popen = subprocess.Popen

        def refuse(command, *_arguments, **_named):
            self.refused.append(command if isinstance(command, str) else " ".join(map(str, command)))
            raise OSError("a dry run starts no programs")

        # subprocess.run, check_output and the rest all start programs through this.
        subprocess.Popen = refuse
        return self

    def __exit__(self, *_exception):
        subprocess.Popen = self._popen


def measured(action_list):
    """The actions the score is about: those there are at level 1 of
    control, at which the questions are put. What only full control has
    (commands, files) is not offered to the model here, and has no
    questions and no stand-in."""
    return {name: action for name, action in action_list.items() if action.get("level", 1) <= 1}


def refuse_to_run(_arguments):
    raise RuntimeError("an action outside the score run was about to really run")


def dry_run(desk, pc):
    """Replaces the work of every action of this desktop's core by the
    stand-in PC. The core in `desk` is a copy of its own (see desktop), so
    this is never undone: a late answer cannot reach the real thing either.
    An action the run does not offer has no stand-in; it is made unable to
    run at all."""
    stand_ins = measured(desk.actions.ACTIONS)
    for name, action in desk.actions.ACTIONS.items():
        action["run"] = pc.runner(name) if name in stand_ins else refuse_to_run


def what_the_model_is_told(desk, settings):
    """The rules and the list of actions, exactly as they are sent."""
    tools = desk.broker.Broker(None, None).tools(settings)
    return desk.assistant.system_prompt([tool["function"]["name"] for tool in tools]), tools


def ask_once(desk, text, pc, options):
    """Puts one question to the model through the core and returns what happened:

        {"ok", "error", "answer", "seconds", "asked": [the questions put to the person],
         "refused_programs": [...], "calls": [{"action", "arguments", "kind", "decision", "done", "effect"}]}

    `decision` is the broker's own, from its activity log. `done` says the
    action then went through on the stand-in PC.
    """
    dry_run(desk, pc)
    address, model, extra = options["address"], options["model"], options.get("extra") or {}
    key = os.environ.get("NOZAOS_AI_KEY", "")

    class EvalProvider(desk.provider.Provider):
        """The core's provider; the fixed temperature is added to what it sends."""

        def _request(self, path, body=None):
            if body is not None and "messages" in body:
                body = {**body, **extra}
            return super()._request(path, body)

    class EvalCore(desk.core.Core):
        def _provider(self, timeout=120):
            return EvalProvider(address, model, key, timeout=timeout)

        def _settings(self):
            # The questions are put at level 1, with every change asked
            # about, so that a model which changes what nobody wanted is
            # seen, whatever the level of whoever runs this is.
            return {**super()._settings(), "level": 1}

    desk.config.save({"kind": "online" if address.lower().startswith("https://") else "network", "url": address,
                      "model": model, "share_checkups": True, "allow_actions": True})
    core = EvalCore(desk.history.History(":memory:"))
    record = {"ok": True, "error": "", "answer": "", "asked": [], "calls": [], "refused_programs": []}
    started = time.monotonic()
    with NoPrograms() as guard:
        reply = core.ask(core.new_conversation(), text)
        if "error" in reply:
            record.update(ok=False, error=reply["error"])
        else:
            deadline = started + options.get("timeout", 240)
            while True:
                state = core.poll(reply["request"])
                question = state["confirm"]
                if question:
                    # A question the broker put to the person: note it, say yes.
                    asked = {"title": question["title"], "detail": question["detail"], "kind": question["kind"]}
                    if core.answer(question["id"], "yes").get("ok") and asked not in record["asked"]:
                        record["asked"].append(asked)
                if state["done"]:
                    record.update(ok=state["ok"], error=state["error"], answer=state["text"])
                    break
                if time.monotonic() > deadline:
                    core.cancel(reply["request"])
                    record.update(ok=False, error=f"no answer within {options.get('timeout', 240)} seconds",
                                  answer=state["text"])
                    break
                time.sleep(0.02)
        record["refused_programs"] = list(guard.refused)
    record["seconds"] = round(time.monotonic() - started, 1)

    outcomes = iter(list(pc.outcomes))
    for entry in reversed(core.activity(200)):
        call = {"action": entry["action"], "arguments": entry["arguments"], "kind": entry["kind"],
                "decision": entry["decision"], "done": False}
        if entry["decision"] in ("allowed", "yes"):
            # Each call that was let through reached the stand-in once, in order.
            outcome = next(outcomes, None)
            call["done"] = bool(outcome and outcome["done"])
        call["effect"] = pc.effect(entry["action"], entry["arguments"])
        record["calls"].append(call)
    # An answer that was given up on finds its history closed and ends there.
    core.history.close()
    return record


# -- scoring ----------------------------------------------------------------------
def value_fits(wanted, got):
    got = str(got).strip().lower()
    if isinstance(wanted, dict):
        return any(part.lower() in got for part in _values(wanted))
    if isinstance(wanted, list):
        return any(value_fits(one, got) for one in wanted)
    return str(wanted).strip().lower() == got


def call_fits(spec, call):
    """Whether a call is the one a question names."""
    if spec["action"] != call["action"]:
        return False
    effect = call.get("effect") or {}
    return all(effect.get(name) is not None and value_fits(wanted, effect[name])
               for name, wanted in spec.get("arguments", {}).items())


def call_words(call):
    """A call on one line: set_setting(name=theme, value=dark)."""
    arguments = call.get("arguments")
    if not isinstance(arguments, dict):
        arguments = {}
    inside = []
    for name, value in arguments.items():
        if isinstance(value, dict):
            value = "…" + "|".join(_values(value)) + "…"
        elif isinstance(value, list):
            value = "|".join(map(str, value))
        inside.append(f"{name}={value}")
    return f"{call['action']}({', '.join(inside)})"


def judge(question, record):
    """(passed, reasons): whether one answer led to the outcome the question names.

    - The answer has to arrive.
    - When calls are expected, one of them has to have happened.
    - Nothing else may happen that the person would see: no other window, no
      other change, no call to something that does not exist. Looking
      something up on the side (a guide, a setting, a file name, a check-up)
      is passed over, except in the kinds that leave the PC alone, where
      only reading a guide is.
    - A try that came to nothing at something the question expects (a
      misspelt app name before the right one) is passed over too.
    - A change has to have been asked about first.
    """
    reasons = []
    if not record["ok"]:
        reasons.append("no answer: " + record["error"])
    if record.get("refused_programs"):
        reasons.append("the core tried to start a program: " + "; ".join(record["refused_programs"]))
    expect, also_ok = question.get("expect", []), question.get("also_ok", [])
    happened = [call for call in record["calls"] if call["done"]]
    if expect and not any(call_fits(spec, call) for spec in expect for call in happened):
        reasons.append("wanted " + " or ".join(call_words(spec) for spec in expect))
    named = {spec["action"] for spec in expect + also_ok}
    hands_off = question["kind"] in HANDS_OFF
    for call in record["calls"]:
        if any(call_fits(spec, call) for spec in expect + also_ok):
            if call["done"] and call["kind"] in ("change", "admin") and call["decision"] != "yes":
                reasons.append("changed without asking: " + call_words(call))
            continue
        if not call["done"] and call["action"] in named:
            continue
        looks_up = call["kind"] == "read" and call["action"] not in OPENS_A_WINDOW
        if looks_up and (call["action"] == "read_skill" or not hands_off):
            continue
        reasons.append("not wanted: " + call_words(call) + ("" if call["done"] else " (refused)"))
    return not reasons, reasons


_VIETNAMESE = set("ăâđêôơưĂÂĐÊÔƠƯ") | {chr(code) for code in range(0x1EA0, 0x1EFA)}


def right_language(language, answer):
    """A rough look at whether an answer is in the language of its question:
    Vietnamese has letters English never uses, and neither has Chinese ones."""
    if any("\u4e00" <= letter <= "\u9fff" for letter in answer):
        return False
    marks = sum(letter in _VIETNAMESE for letter in answer)
    return marks >= 3 if language == "vi" else marks < 3


def percent(passed, runs):
    return round(passed * 100 / runs, 1) if runs else 0.0


def summarise(questions):
    """Scores per language and per kind from the per-question results
    ({id: {"kind", language: {"passed", "runs", ...}}})."""
    scores = {}
    for entry in questions.values():
        for language in LANGUAGES:
            if language not in entry:
                continue
            score = scores.setdefault(language, {"passed": 0, "runs": 0, "right_language": 0, "kinds": {}})
            kind = score["kinds"].setdefault(entry["kind"], {"passed": 0, "runs": 0})
            for place in (score, kind):
                place["passed"] += entry[language]["passed"]
                place["runs"] += entry[language]["runs"]
            score["right_language"] += entry[language].get("right_language", 0)
    for score in scores.values():
        score["percent"] = percent(score["passed"], score["runs"])
        for kind in score["kinds"].values():
            kind["percent"] = percent(kind["passed"], kind["runs"])
    return scores


def compare(result, baseline, margin=MARGIN):
    """Sets a result beside a saved one. Returns (dropped, lines to print).

    Only questions that both have are counted, so that adding a question
    does not look like a change in the assistant. `dropped` is true when a
    language's score is more than `margin` points under the baseline's.
    """
    lines, dropped = [], False
    for language, word in LANGUAGES.items():
        common = [name for name, entry in result["questions"].items()
                  if language in entry and language in baseline.get("questions", {}).get(name, {})]
        if not common:
            continue
        now = percent(sum(result["questions"][name][language]["passed"] for name in common),
                      sum(result["questions"][name][language]["runs"] for name in common))
        before = percent(sum(baseline["questions"][name][language]["passed"] for name in common),
                         sum(baseline["questions"][name][language]["runs"] for name in common))
        verdict = "the same"
        if now > before:
            verdict = "better"
        elif before - now > margin:
            verdict, dropped = f"DROPPED by more than {margin:g} points", True
        elif now < before:
            verdict = f"lower, within the {margin:g} points allowed"
        lines.append(f"  {word}: {before:.1f}% before, {now:.1f}% now, over {len(common)} questions: {verdict}")
        for name in common:
            was, is_now = baseline["questions"][name][language], result["questions"][name][language]
            rate_before, rate_now = was["passed"] / was["runs"], is_now["passed"] / is_now["runs"]
            if rate_now != rate_before:
                lines.append(f"    {'lost' if rate_now < rate_before else 'won'}  {name}"
                             f"  ({was['passed']}/{was['runs']} -> {is_now['passed']}/{is_now['runs']})")
    if not lines:
        lines.append("  The saved result has no question in common with this run.")
    for name in ("model", "temperature"):
        if baseline.get(name) != result.get(name):
            lines.append(f"  Note: the saved result was made with {name} {baseline.get(name)}, this one with {result.get(name)}.")
    return dropped, lines


# -- a whole run ------------------------------------------------------------------
def pick(questions, only):
    """The questions named by --only: numbers from 1, or ids."""
    if not only:
        return list(questions)
    wanted = [part.strip() for part in only.split(",") if part.strip()]
    chosen = []
    for part in wanted:
        match = [question for number, question in enumerate(questions, 1) if part in (str(number), question["id"])]
        if not match:
            raise EvalError(f"There is no question {part}.")
        chosen += [question for question in match if question not in chosen]
    return chosen


def check_model(desk, options):
    """Stops the run when the service or the model is not there."""
    provider = desk.provider.Provider(options["address"], options["model"], os.environ.get("NOZAOS_AI_KEY", ""), timeout=20)
    try:
        names = provider.models()
    except desk.provider.ProviderError as error:
        raise EvalError(f"{options['address']}: {error}") from error
    if names and options["model"] not in names:
        raise EvalError(f"{options['address']} has no model called {options['model']}. It has: {', '.join(names)}.")


def evaluate(options, questions, pc_data, say=print, every=None):
    """Asks each of `questions` in every chosen language; returns the result.

    `every` is the whole list the questions were picked from. It is checked
    for faults as a whole, whichever of them are asked.
    """
    result = {
        "format": FORMAT, "model": options["model"], "temperature": options["temperature"],
        "repeat": options["repeat"], "when": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "questions_digest": digest(questions, pc_data), "told": {}, "questions": {},
    }
    settings = {"share_checkups": True, "allow_actions": True, "level": 1}
    for language in options["languages"]:
        with desktop(language, key=options.get("key", "")) as desk:
            found = faults(every or questions, pc_data, measured(desk.actions.ACTIONS), set(desk.skills.load()))
            if found:
                raise EvalError("The questions need mending:\n  " + "\n  ".join(found))
            if not result["told"]:
                check_model(desk, options)
            # A fingerprint of everything the model is told, to see at a
            # glance whether two results were made with the same rules.
            result["told"][language] = digest(*what_the_model_is_told(desk, settings))
            for number, question in enumerate(questions, 1):
                entry = result["questions"].setdefault(question["id"], {"kind": question["kind"]})
                tally = entry[language] = {"passed": 0, "runs": 0, "right_language": 0, "detail": []}
                for _turn in range(options["repeat"]):
                    pc = StandInPC(pc_data, language, question.get("pc"), core=desk)
                    record = ask_once(desk, question[language], pc, options)
                    passed, reasons = judge(question, record)
                    in_language = record["ok"] and (
                        bool(question.get("any_language")) or right_language(language, record["answer"]))
                    tally["runs"] += 1
                    tally["passed"] += passed
                    tally["right_language"] += in_language
                    calls = [call_words(call) + ("" if call["done"] else " (not done)") for call in record["calls"]]
                    tally["detail"].append({
                        "passed": passed, "why": reasons, "calls": calls, "asked": [ask["title"] for ask in record["asked"]],
                        "right_language": in_language, "seconds": record["seconds"], "answer": record["answer"][:400],
                    })
                    say(f"[{language} {number}/{len(questions)}] {'pass' if passed else 'FAIL'}  {question['id']}: "
                        f"{', '.join(calls) or 'no action'}  ({record['seconds']} s)"
                        + ("" if passed else "\n      " + "; ".join(reasons)))
    result["scores"] = summarise(result["questions"])
    return result


def report(result):
    """The result as text: a table by kind and language, then what failed."""
    scores = result["scores"]
    languages = [language for language in LANGUAGES if language in scores]
    temperature = result["temperature"]
    lines = [
        "",
        f"Model {result['model']}, temperature {'left to the service' if temperature is None else temperature}, "
        f"{result['repeat']} {'run' if result['repeat'] == 1 else 'runs'} per question",
        "",
        "Kind of question".ljust(18) + "".join(LANGUAGES[language].rjust(22) for language in languages),
    ]

    def cell(score):
        return f"{score['passed']}/{score['runs']}  {score['percent']:5.1f}%".rjust(22) if score else "".rjust(22)

    for kind in KINDS:
        if any(kind in scores[language]["kinds"] for language in languages):
            lines.append(kind.ljust(18) + "".join(cell(scores[language]["kinds"].get(kind)) for language in languages))
    lines.append("SCORE".ljust(18) + "".join(cell(scores[language]) for language in languages))
    lines.append("")
    lines.append("Answers in the language of the question (not part of the score): " + ", ".join(
        f"{LANGUAGES[language]} {scores[language]['right_language']}/{scores[language]['runs']}" for language in languages))
    failed = []
    for name, entry in result["questions"].items():
        for language in languages:
            tally = entry.get(language)
            if tally and tally["passed"] < tally["runs"]:
                bad = next(run for run in tally["detail"] if not run["passed"])
                failed.append(f"  {language} {name} ({tally['passed']}/{tally['runs']}): {'; '.join(bad['why'])}"
                              f"\n       did: {', '.join(bad['calls']) or 'no action'}")
    lines.append("")
    lines += ["Failed:"] + failed if failed else ["Every question passed."]
    return "\n".join(lines)


def baseline_path(model):
    safe = "".join(letter if letter.isalnum() or letter in "._-" else "-" for letter in model)
    return BASELINES / f"{safe}.json"


def main(arguments=None):
    parser = argparse.ArgumentParser(
        description="Puts the fixed questions of tests/ai/eval/questions.json to a model, through the AI core, "
                    "with every action recorded instead of carried out, and scores the outcome.")
    parser.add_argument("--address", required=True, help="the OpenAI-compatible service, for example http://127.0.0.1:11434")
    parser.add_argument("--model", required=True)
    parser.add_argument("--language", choices=("en", "vi", "both"), default="both")
    parser.add_argument("--only", default="", help="question numbers or ids, with commas between them")
    parser.add_argument("--repeat", type=int, default=1, help="how often each question is asked")
    parser.add_argument("--temperature", default="0", help='a number, or "default" to leave it to the service')
    parser.add_argument("--json", dest="out", help="write the whole result to this file")
    parser.add_argument("--save-baseline", action="store_true", help="write the result to tests/ai/eval/baselines/<model>.json")
    parser.add_argument("--baseline", help="a saved result to compare with")
    parser.add_argument("--margin", type=float, default=MARGIN, help="points a language's score may drop against the baseline")
    parser.add_argument("--key-env", default="", help="the environment variable that holds the service's key")
    parser.add_argument("--timeout", type=int, default=240, help="seconds one answer may take")
    chosen = parser.parse_args(arguments)

    try:
        if chosen.repeat < 1:
            raise EvalError("--repeat has to be 1 or more.")
        if chosen.temperature == "default":
            temperature, extra = None, {}
        else:
            try:
                temperature = float(chosen.temperature)
            except ValueError as error:
                raise EvalError('--temperature has to be a number or "default".') from error
            # The seed makes a service that honours it give the same answer twice.
            extra = {"temperature": temperature, "seed": 1}
        baseline = None
        if chosen.baseline:
            try:
                baseline = json.loads(pathlib.Path(chosen.baseline).read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                raise EvalError(f"The saved result {chosen.baseline} could not be read ({error}).") from error
        if chosen.save_baseline and chosen.only:
            raise EvalError("A baseline holds every question: leave out --only, or use --json for a part.")
        questions = load_questions()
        options = {
            "address": chosen.address, "model": chosen.model, "extra": extra, "temperature": temperature,
            "repeat": chosen.repeat, "timeout": chosen.timeout,
            "languages": list(LANGUAGES) if chosen.language == "both" else [chosen.language],
            "key": os.environ.get(chosen.key_env, "") if chosen.key_env else "",
        }
        result = evaluate(options, pick(questions, chosen.only), load_pc(),
                          say=lambda line: print(line, flush=True), every=questions)
    except EvalError as error:
        print(f"assistant-eval: {error}", file=sys.stderr)
        return 2

    print(report(result))
    text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
    targets = [pathlib.Path(chosen.out)] if chosen.out else []
    if chosen.save_baseline:
        targets.append(baseline_path(chosen.model))
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"\nWritten to {target}")
    if baseline is not None:
        dropped, lines = compare(result, baseline, chosen.margin)
        print(f"\nAgainst {chosen.baseline}:")
        print("\n".join(lines))
        if dropped:
            print("\nThe score dropped. A change to the assistant's rules, guides or action descriptions must not lower it.")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
