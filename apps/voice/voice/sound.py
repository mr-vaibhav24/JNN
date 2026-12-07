"""Sound in and out: 16-bit WAV at the rate Neha uses."""

import io
import re
import wave

import numpy as np
from numpy.typing import NDArray

Sound = NDArray[np.float32]
RATE = 16_000  # what Neha speaks


def change_rate(sound: Sound, old: int, new: int) -> Sound:
    if old == new or not len(sound):
        return sound
    if old > new:  # remove tones that the lower rate cannot hold, or they become noise
        size = 63
        place = np.arange(size) - (size - 1) / 2
        filt = np.sinc(new / old * 0.92 * place) * np.hamming(size)
        sound = np.convolve(sound, filt / filt.sum(), mode="same").astype(np.float32)
    count = int(len(sound) * new / old)
    out: Sound = np.interp(np.arange(count) * (old / new), np.arange(len(sound)), sound).astype(
        np.float32
    )
    return out


def write(sound: Sound, rate: int = RATE) -> bytes:
    pcm = (np.clip(sound, -1, 1) * 32767).astype("<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(pcm.tobytes())
    return out.getvalue()


DIGITS = ["शून्य", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ"]
LETTERS = dict(
    zip(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "ए बी सी डी ई एफ़ जी एच आई जे के एल एम एन ओ पी क्यू आर एस टी यू वी डब्ल्यू एक्स वाई ज़ेड".split(),
        strict=True,
    )
)


def readable(sentence: str, language: str) -> str:
    """In Hindi the model reads words well and single digits or English letters badly, so a
    complaint or mobile number is written out: "J N N 0 0 1" becomes "जे एन एन शून्य शून्य एक"."""
    if language != "hi":
        return sentence
    sentence = re.sub(r"\d", lambda m: f" {DIGITS[int(m.group())]} ", sentence)
    sentence = re.sub(r"\b[A-Z]\b", lambda m: LETTERS[m.group()], sentence)
    return re.sub(r" +", " ", sentence).replace(" ।", "।").strip()


def pieces(words: str) -> list[str]:
    """Sentences: each gets its own feeling, and a long answer is never cut in the middle."""
    parts = re.split(r"(?<=[।.?!])\s+", re.sub(r"\s+", " ", words).strip())
    return [p for p in parts if p]
