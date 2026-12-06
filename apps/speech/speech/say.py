"""Makes a sound file in Neha's voice, for a telephone company (JNN-033).

Exotel plays a fixed greeting in reminder calls. Recorded in Neha's own voice, it sounds the
same as Neha on the website, not like a different robot. Telephone lines carry 8 000 numbers a
second, so the file is made at that rate:

    python -m speech.say "नमस्ते, मैं नेहा ..." greeting.wav
    python -m speech.say "Hello ..." greeting.wav --voice af_heart --rate 16000
"""

import argparse
from pathlib import Path

from speech.voice import VOICES
from speech.wav import RATE, Sound, change_rate, write

PHONE_RATE = 8_000


def for_phone(sound: Sound, rate: int = PHONE_RATE) -> bytes:
    """A WAV file for a telephone: one voice, 16-bit numbers, at the telephone's rate."""
    return write(change_rate(sound, RATE, rate), rate)


def main(args: list[str] | None = None) -> int:  # pragma: no cover - needs the models
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("words")
    parser.add_argument("file", type=Path)
    parser.add_argument("--voice", default="hf_alpha", choices=sorted(VOICES))
    parser.add_argument("--rate", type=int, default=PHONE_RATE, choices=[8_000, 16_000])
    given = parser.parse_args(args)
    from speech.settings import Settings
    from speech.voice import Kokoro

    sound = Kokoro(Settings()).speak(given.words, given.voice)
    given.file.write_bytes(for_phone(sound, given.rate))
    print(f"{given.file}: {len(sound) / RATE:.1f} seconds at {given.rate} a second")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
