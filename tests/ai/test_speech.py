"""Tests for talking to the assistant (speech.py), without a microphone, a
graphics card or a download: programs of the same names stand in for them."""

import array
import hashlib
import http.server
import math
import os
import pathlib
import re
import threading
import time
import unittest
from unittest import mock

import standin
import support

from nozaos_ai import config, local, speech, talk_key
from nozaos_ai.core import Core
from nozaos_ai.history import History

BIG_CARD = "echo 'NVIDIA GeForce RTX 5060 Ti, 16311'"


def tone(seconds, loud=0.3):
    return array.array("h", (round(32767 * loud * math.sin(n / 5)) for n in range(int(speech.RATE * seconds))))


class Whisper:
    """The recogniser: answers what it is told to, and keeps what it was asked."""

    def __init__(self):
        outer = self
        self.asked = []
        self.text = {"auto": "Turn on dark mode.", "en": "Turn on dark mode.", "vi": "Bật chế độ tối."}
        self.language = "english"
        self.likely = [0.9, 0.8]

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_arguments):
                pass

            def do_GET(self):
                standin.send_json(self, 200, {"status": "ok"})

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                fields = dict(re.findall(rb'name="(\w+)"\r\n\r\n(.*?)\r\n--', body, re.DOTALL))
                fields = {name.decode(): value.decode() for name, value in fields.items()}
                fields["sound"] = b"RIFF" in body and b"WAVE" in body
                outer.asked.append(fields)
                standin.send_json(self, 200, {"text": outer.text[fields["language"]], "detected_language": outer.language, "language": outer.language,
                                                "segments": [{"words": [{"word": "x", "probability": value} for value in outer.likely]}]})

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


class SpeechCase(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        os.environ["NOZAOS_SPEECH_PORT"] = str(support.free_port())
        os.environ["NOZAOS_DRM_DIR"] = str(self.home)
        self.program = self.home / "whisper-server"
        self.program.write_text("#!/bin/sh\n")
        self.program.chmod(0o755)
        self.commands(BIG_CARD)
        for patch in (mock.patch.object(speech, "PROGRAM", str(self.program)), mock.patch.object(speech, "TAIL_SECONDS", 0),
                      mock.patch.object(local, "free_bytes", return_value=100_000_000_000)):
            patch.start()
            self.addCleanup(patch.stop)
        self.core = Core(History(self.home / "history.db"))
        self.addCleanup(self.core.history.close)
        self.addCleanup(self.core.talk.close)

    def commands(self, card, recorder="exit 1"):
        self.fake_commands({"nvidia-smi": card, "systemctl": f'echo "$@" >> "{self.home}/systemctl"', "pw-record": recorder})

    def says(self, samples):
        (self.home / "said.raw").write_bytes(samples.tobytes())
        self.commands(BIG_CARD, f'cat "{self.home}/said.raw"; exec sleep 30')

    def whisper(self):
        server = Whisper()
        self.addCleanup(server.stop)
        os.environ["NOZAOS_SPEECH_PORT"] = str(server.port)
        return server

    def put_files_there(self):
        speech.folder().mkdir(parents=True, exist_ok=True)
        for name, *_rest in speech.FILES:
            (speech.folder() / name).write_text("x")

    def asked_of_systemd(self):
        path = self.home / "systemctl"
        return path.read_text().splitlines() if path.exists() else []


class WhoGetsIt(SpeechCase):
    def test_an_nvidia_card_that_holds_the_model(self):
        self.assertTrue(self.core.speech()["offered"])
        self.commands("echo 'NVIDIA GeForce RTX 3060 Ti, 8188'")
        self.assertTrue(self.core.speech()["offered"])

    def test_nobody_else(self):
        self.commands("echo 'NVIDIA GeForce RTX 2060, 6144'")
        self.assertFalse(self.core.speech()["offered"])
        # A large AMD card: the model of "This PC" yes, talking no.
        self.commands("exit 9")
        device = self.home / "card1" / "device"
        device.mkdir(parents=True)
        (device / "mem_info_vram_total").write_text(str(16 * 1024 ** 3))
        self.assertTrue(self.core.local()["possible"])
        self.assertFalse(self.core.speech()["offered"])

    def test_not_the_standard_version(self):
        self.program.unlink()
        self.put_files_there()
        self.assertFalse(self.core.speech()["offered"])
        self.assertFalse(self.core.speech()["installed"])
        self.assertFalse(self.core.speech_step("download")["ok"])
        self.assertFalse(self.core.listen("start")["ok"])
        self.assertFalse(self.core.say("Hello")["ok"])

    def test_the_service_is_shipped_and_not_started_for_anyone(self):
        units = support.REPO / "system_files/usr/lib/systemd/user"
        self.assertIn("nozaos-ai speech serve", (units / speech.UNIT).read_text())
        self.assertNotIn("[Install]", (units / speech.UNIT).read_text())


class Listening(SpeechCase):
    def setUp(self):
        super().setUp()
        self.put_files_there()
        self.server = self.whisper()

    def talk(self, samples):
        self.says(samples)
        started = self.core.listen("start")
        self.assertTrue(started["ok"], started)
        self.assertTrue(self.core.busy())
        time.sleep(0.4)
        return self.core.listen("stop")

    def test_what_was_said_comes_back(self):
        heard = self.talk(tone(1.5))
        self.assertEqual((heard["ok"], heard["text"], heard["language"]), (True, "Turn on dark mode.", "en"))
        self.assertTrue(self.server.asked[0]["sound"])
        self.assertFalse(self.core.busy())

    def test_english_is_heard_with_the_everyday_words(self):
        self.talk(tone(1.5))
        self.assertIn("Recycle Bin", self.server.asked[-1]["prompt"])

    def test_a_bluetooth_microphone_is_waited_for(self):
        # It sends zeros until it is on: nobody is told to speak before.
        (self.home / "said.raw").write_bytes(tone(1.5).tobytes())
        self.commands(BIG_CARD, f'head -c 9600 /dev/zero; sleep 0.8; head -c 9600 /dev/zero; cat "{self.home}/said.raw"; exec sleep 30')
        begun = time.monotonic()
        started = self.core.listen("start")
        self.assertGreater(time.monotonic() - begun, 0.75)
        self.assertTrue(started["ready"])
        time.sleep(0.3)
        self.assertAlmostEqual(len(self.core.talk.recorder.sound), 2 * len(tone(1.5)), delta=4)
        self.assertEqual(self.core.listen("stop")["text"], "Turn on dark mode.")

    def test_a_muted_microphone_is_not_waited_for_for_ever(self):
        self.commands(BIG_CARD, "head -c 64000 /dev/zero; exec sleep 30")
        with mock.patch.object(speech, "READY_SECONDS", 0.2):
            started = self.core.listen("start")
        self.assertEqual((started["ok"], started["ready"]), (True, False))
        self.assertFalse(self.core.listen("stop")["ok"])
        self.assertEqual(self.server.asked, [])

    def test_the_name_of_the_microphone(self):
        for node, name in (("bluez_input.00:11", "My Headset"), ("alsa_input.usb-Maker_Mic-00.mono", "My Headset"), ("alsa_input.pci-0000_00.stereo", "")):
            self.fake_commands({"wpctl": f"""printf '    device.api = "x"\n  * node.description = "My Headset"\n  * node.name = "{node}"\n'"""})
            self.assertEqual(speech.microphone(), name)

    def test_no_recording_is_left_on_the_disk(self):
        before = {path for path in self.home.rglob("*")}
        self.talk(tone(1.5))
        new = {path for path in self.home.rglob("*")} - before
        self.assertEqual({path.name for path in new} - {"said.raw", "systemctl"}, set())

    def test_vietnamese_is_heard_with_the_everyday_words(self):
        self.server.language = "vietnamese"
        heard = self.talk(tone(1.5))
        self.assertEqual((heard["text"], heard["language"]), ("Bật chế độ tối.", "vi"))
        self.assertIn("thùng rác", self.server.asked[-1]["prompt"])
        self.assertEqual(self.server.asked[-1]["beam_size"], "5")

    def test_a_third_language_is_taken_for_the_desktops(self):
        self.server.language = "korean"
        samples = tone(1.5)
        self.assertEqual(speech.hear(samples, "vi")[1], "vi")
        self.assertEqual(speech.hear(samples, "en")[1], "en")

    def test_silence_is_not_sent_to_the_recogniser(self):
        heard = self.talk(tone(1.5, loud=0.001))
        self.assertFalse(heard["ok"])
        self.assertIn("plugged in", heard["message"])
        self.assertEqual(self.server.asked, [])

    def test_a_tap(self):
        self.assertIn("too short", self.talk(tone(0.1))["message"])

    def test_sentences_made_up_from_noise_are_dropped(self):
        for made_up in ("Hãy subscribe cho kênh Ghiền Mì Gõ Để không bỏ lỡ những video hấp dẫn", "Thanks for watching!",
                        "Cảm ơn các bạn đã theo dõi và hẹn gặp lại.", "Thank you.", "♪", "", "...", "you"):
            with self.subTest(made_up=made_up):
                self.assertFalse(speech.believable(made_up, 2))
        self.assertFalse(speech.believable("a long sentence that nobody can say " * 5, 1))
        for real in ("Turn on Night Light", "Tắt Bluetooth giúp tôi", "Thank you, now open Files", "Yes", "Mở kênh YouTube"):
            self.assertTrue(speech.believable(real, 1.5), real)

    def test_no_microphone(self):
        self.commands(BIG_CARD, "exit 1")
        started = self.core.listen("start")
        self.assertFalse(started["ok"])
        self.assertIn("No microphone", started["message"])
        # One that is pulled out in the middle.
        with mock.patch.object(speech.subprocess.Popen, "wait", side_effect=speech.subprocess.TimeoutExpired("pw-record", 1)):
            recorder = speech.Recorder()
        recorder.program.wait(5)
        self.assertRaises(speech.SpeechError, recorder.finish)
        self.assertFalse(self.core.busy())

    def test_never_mind(self):
        self.says(tone(1.5))
        self.core.listen("start")
        self.core.listen("cancel")
        self.assertFalse(self.core.busy())
        self.assertEqual(self.core.listen("stop"), {"ok": False, "text": "", "message": ""})
        self.assertEqual(self.server.asked, [])

    def test_a_second_press_starts_afresh(self):
        self.says(tone(1.5))
        self.core.listen("start")
        first = self.core.talk.recorder
        self.core.listen("start")
        self.assertIsNotNone(first.program.poll())
        self.assertTrue(self.core.listen("stop")["ok"])

    def test_a_recording_has_an_end(self):
        with mock.patch.object(speech, "LONGEST_SECONDS", 1):
            for endless in ("/dev/zero", "/dev/urandom"):
                self.commands(BIG_CARD, "exec cat " + endless)
                recorder = speech.Recorder()
                recorder.program.wait(5)
                self.assertLessEqual(len(recorder.finish()), 3 * speech.RATE)

    def test_a_small_card_holds_one_model_at_a_time(self):
        self.commands("echo 'NVIDIA GeForce RTX 3060 Ti, 8188'")
        os.environ["NOZAOS_SPEECH_PORT"] = str(support.free_port())
        with self.assertRaises(speech.SpeechError), mock.patch.object(speech.time, "monotonic", side_effect=range(0, 1000, 20)):
            speech.ensure_running()
        self.assertEqual(self.asked_of_systemd()[:2], [f"--user stop {local.UNIT}", f"--user start {speech.UNIT}"])
        self.core.talk._later_stop()
        self.assertEqual(self.asked_of_systemd()[-1], f"--user stop {speech.UNIT}")


class ReadingAloud(SpeechCase):
    def test_signs_tables_and_programs_are_left_out(self):
        said = speech.sayable("## Disk space\nYou have **364 GB** free.\n- `df -h` says so\n\n```\nrm -rf x\n```\n| a | b |\n|---|---|\n[Help](https://example.org/x) https://example.org")
        self.assertEqual(said, "Disk space. You have 364 GB free. df -h says so. Help.")
        self.assertLessEqual(len(speech.sayable("One sentence. " * 200)), 700)
        self.assertEqual(speech.sayable("```\nonly program text\n```"), "")

    def test_sizes_are_said_in_full_in_vietnamese(self):
        self.assertEqual(speech.sayable("Còn trống 363 GB, bộ nhớ 512MB."), "Còn trống 363 gi ga bai, bộ nhớ 512 mê ga bai.")
        self.assertEqual(speech.sayable("363 GB are free."), "363 GB are free.")

    def test_vietnamese_gets_its_voice(self):
        self.put_files_there()
        self.assertIn("nozaos_ai.piper_say", speech.Voice._commands("Đã bật chế độ tối.")[0])
        self.assertIn("en-us", speech.Voice._commands("Dark mode is on.")[0])

    def test_it_can_be_stopped(self):
        self.fake_commands({"espeak-ng": "exec sleep 30", "pw-play": "exec sleep 30"})
        told = []
        self.assertTrue(self.core.say("Hello there.", told.append)["ok"])
        deadline = time.monotonic() + 5
        while told != [True] and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertTrue(self.core.busy())
        self.core.say("")
        while told != [True, False] and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual(told, [True, False])
        self.assertFalse(self.core.busy())


class Download(SpeechCase):
    def setUp(self):
        super().setUp()
        outer = self
        self.content = {"one.bin": b"1" * 3_000_000, "two.onnx": b"2" * 1000}
        self.ranges = []
        self.damaged = False

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_arguments):
                pass

            def do_GET(self):
                data = outer.content[self.path.strip("/")]
                wanted = self.headers.get("Range")
                outer.ranges.append(wanted)
                start = int(wanted.split("=")[1].rstrip("-")) if wanted else 0
                self.send_response(206 if wanted else 200)
                self.end_headers()
                self.wfile.write(b"x" * len(data[start:]) if outer.damaged else data[start:])

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f"http://127.0.0.1:{server.server_address[1]}/"
        files = tuple((name, self.address + name, len(data), hashlib.sha256(data).hexdigest()) for name, data in self.content.items())
        for patch in (mock.patch.object(speech, "FILES", files), mock.patch.object(speech, "TOTAL_BYTES", 3_001_000)):
            patch.start()
            self.addCleanup(patch.stop)

    def fetch(self):
        self.assertTrue(self.core.speech_step("download")["ok"])
        self.core.talk.store.thread.join(10)
        return self.core.speech()

    def test_everything_is_fetched_and_checked(self):
        awake = []
        with mock.patch.object(local, "awake_hook", awake.append):
            state = self.fetch()
        self.assertTrue(state["installed"], state)
        self.assertEqual(awake, [True, False])
        self.assertEqual(sorted(path.name for path in speech.folder().iterdir()), ["one.bin", "two.onnx"])

    def test_it_carries_on_where_it_was(self):
        speech.folder().mkdir(parents=True)
        (speech.folder() / "one.bin.part").write_bytes(b"1" * 1_000_000)
        self.assertTrue(self.fetch()["installed"])
        self.assertEqual(self.ranges[0], "bytes=1000000-")

    def test_a_damaged_file_is_not_kept(self):
        self.damaged = True
        state = self.fetch()
        self.assertFalse(state["installed"])
        self.assertIn("damaged", state["problem"])
        self.assertEqual(list(speech.folder().iterdir()), [])

    def test_removing_it(self):
        self.fetch()
        self.assertTrue(self.core.speech_step("remove")["ok"])
        self.assertFalse(speech.folder().exists())
        self.assertFalse(self.core.speech()["installed"])


class TheFiles(unittest.TestCase):
    def test_the_real_files_are_named_exactly(self):
        for _name, address, size, checksum in speech.FILES:
            self.assertRegex(address, r"^https://huggingface\.co/.+/resolve/[0-9a-f]{40}/")
            self.assertEqual(len(checksum), 64)
            self.assertGreater(size, 0)


class TheKey(unittest.TestCase):
    def test_it_is_written_as_people_read_it(self):
        self.assertEqual(talk_key.spell(talk_key.WIN_H), "Win+H")
        self.assertEqual(talk_key.spell(0x04000000 | 0x02000000 | 0x20), "Ctrl+Shift+Space")
        self.assertEqual(talk_key.spell(0x01000030 + 34), "F35")

    def test_nobody_else_in_nozaos_uses_it(self):
        found = [str(path) for path in pathlib.Path(support.REPO / "system_files").rglob("*")
                 if path.is_file() and path.suffix in ("", ".js", ".desktop", ".kksrc") and b"Meta+H" in path.read_bytes()]
        self.assertEqual(found, [])


class Settings(SpeechCase):
    def test_it_is_sent_at_once_and_not_read_aloud_unasked(self):
        # Sent at once: the owner's word of 2026-12-29.
        state = self.core.speech()
        self.assertTrue(state["send"])
        self.assertFalse(state["answers"])
        self.assertTrue(self.core.set_settings({"speech_send": False, "speech_answers": True})["ok"])
        self.assertFalse(self.core.speech()["send"])
        self.assertTrue(config.load()["speech_answers"])


class Certain(unittest.TestCase):
    def answer(self, *likely):
        return {"segments": [{"words": [{"word": "x", "probability": value} for value in likely]}]}

    def test_one_doubtful_word_is_enough(self):
        self.assertTrue(speech.certain(self.answer(0.9, 0.3)))
        self.assertFalse(speech.certain(self.answer(0.9, 0.05, 0.9)))

    def test_a_recogniser_that_does_not_say_is_believed(self):
        self.assertTrue(speech.certain({"text": "Hello"}))
        self.assertTrue(speech.certain({"segments": [{"words": [{"word": "x"}]}]}))


if __name__ == "__main__":
    unittest.main()
