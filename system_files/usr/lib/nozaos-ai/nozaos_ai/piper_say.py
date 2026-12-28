"""Reads text from its input aloud with a Piper voice, sentence by sentence,
as plain 16-bit sound on its output. Run by speech.py as a program of its own:
what it needs (onnxruntime) is large, and only there while it speaks."""

import sys


def main():
    from piper_tts import PiperVoice, SynthesisConfig
    voice = PiperVoice.load(sys.argv[1])
    text = sys.stdin.read()
    for chunk in voice.synthesize(text, SynthesisConfig(length_scale=1.0)):
        sys.stdout.buffer.write(chunk.audio_int16_bytes)
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
