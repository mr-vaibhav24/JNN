"""Measures Neha's voice and ears together, without any real caller:  python -m speech.measure

Neha says known sentences, some through a bad phone line, and the ears write down what they hear.
A computer voice is easier and stranger than real people: measure again with real recordings
(apps/voice-ai/agent/training.py) before Neha answers real citizens.
"""

import sys
import time

import numpy as np

from speech.ears import Language, Whisper
from speech.settings import Settings
from speech.voice import Kokoro
from speech.wav import RATE, Sound, change_rate

SENTENCES: dict[Language, list[str]] = {
    "hi": [
        "हमारी गली की स्ट्रीट लाइट तीन दिन से बंद है।",
        "मानसरोवर में नाली भर गई है और गंदा पानी सड़क पर आ रहा है।",
        "यहाँ एक हफ़्ते से कचरा नहीं उठा है।",
        "सड़क पर बहुत बड़ा गड्ढा है।",
        "वार्ड नंबर बहत्तर",
        "मालवीय नगर",
        "मकान नंबर पैंतालीस, गली नंबर तीन, शिव मंदिर के पास",
        "मेरा नाम सुनीता शर्मा है।",
        "हाँ जी, सही है।",
        "नहीं, यह गलत है।",
    ],
    "en": [
        "The street light near my house is off.",
        "Ward number seventy two",
        "Garbage was not collected for one week.",
        "Yes, that is correct.",
    ],
}
VOICE: dict[Language, str] = {"hi": "hf_alpha", "en": "af_heart"}


def plain(words: str) -> list[str]:
    return [w.strip(".,!?।\"'").lower() for w in words.split() if w.strip(".,!?।\"'")]


def wrong_words(wanted: list[str], heard: list[str]) -> int:
    row = list(range(len(heard) + 1))
    for n, word in enumerate(wanted, 1):
        before, row[0] = row[0], n
        for m, other in enumerate(heard, 1):
            before, row[m] = row[m], min(row[m] + 1, row[m - 1] + 1, before + (word != other))
    return row[-1]


def phone_line(sound: Sound, seed: int) -> Sound:
    """Half of the tones, and hiss."""
    narrow = change_rate(change_rate(sound, RATE, 8_000), 8_000, RATE)
    noise = np.random.default_rng(seed).normal(0, 0.01, len(narrow))  # noqa: S311
    return (narrow + noise).astype(np.float32)


def main() -> None:
    settings = Settings()
    voice, ears = Kokoro(settings), Whisper(settings)
    voice.speak("नमस्ते", "hf_alpha")  # the first time is always slower
    ears.hear(np.zeros(RATE, dtype=np.float32), "hi")
    for line in ("clear", "phone"):
        wrong = total = 0
        speak_times: list[float] = []
        hear_times: list[float] = []
        for language, sentences in SENTENCES.items():
            for n, sentence in enumerate(sentences):
                began = time.perf_counter()
                sound = voice.speak(sentence, VOICE[language])
                speak_times.append(time.perf_counter() - began)
                if line == "phone":
                    sound = phone_line(sound, n)
                began = time.perf_counter()
                heard = ears.hear(sound, language)
                hear_times.append(time.perf_counter() - began)
                total += len(plain(sentence))
                wrong += wrong_words(plain(sentence), plain(heard))
                if "-v" in sys.argv:
                    print(f"  {hear_times[-1]:.1f}s {sentence} -> {heard}")
        speak, hear = sorted(speak_times), sorted(hear_times)
        print(
            f"{line}: {wrong}/{total} words wrong ({100 * wrong / total:.0f}%),"
            f" hearing {hear[len(hear) // 2]:.1f} s (slowest {hear[-1]:.1f}),"
            f" speaking {speak[len(speak) // 2]:.1f} s (slowest {speak[-1]:.1f})"
        )


if __name__ == "__main__":
    main()
