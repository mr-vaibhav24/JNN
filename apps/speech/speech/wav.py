"""WAV files and changing how many numbers there are in one second."""

import io
import wave

import numpy as np
from numpy.typing import NDArray

Sound = NDArray[np.float32]  # one voice, numbers from -1 to 1
RATE = 16_000  # what Neha hears and speaks
MOST_SECONDS = 35


class BadSound(ValueError):
    pass


def change_rate(sound: Sound, old: int, new: int) -> Sound:
    if old == new or not len(sound):
        return sound
    if old > new:  # remove tones that the lower rate cannot hold, or they become noise
        size = 63
        place = np.arange(size) - (size - 1) / 2
        cut = new / old * 0.92
        filt = np.sinc(cut * place) * np.hamming(size)
        sound = np.convolve(sound, filt / filt.sum(), mode="same").astype(np.float32)
    count = int(len(sound) * new / old)
    at = np.arange(count) * (old / new)
    out: Sound = np.interp(at, np.arange(len(sound)), sound).astype(np.float32)
    return out


def read(data: bytes) -> Sound:
    """A 16-bit WAV file. Two voices become one."""
    try:
        with wave.open(io.BytesIO(data)) as file:
            rate, channels = file.getframerate(), file.getnchannels()
            count = file.getnframes()
            if file.getsampwidth() != 2 or channels not in (1, 2):
                raise BadSound("wrong kind")
            if not 8_000 <= rate <= 48_000 or count > rate * MOST_SECONDS:
                raise BadSound("wrong size")
            raw = file.readframes(count)
    except (wave.Error, EOFError):
        raise BadSound("not a WAV file") from None
    raw = raw[: len(raw) - len(raw) % (2 * channels)]
    sound = np.frombuffer(raw, dtype="<i2") / 32768
    if channels == 2:
        sound = sound.reshape(-1, 2).mean(axis=1)
    return change_rate(sound.astype(np.float32), rate, RATE)


def write(sound: Sound, rate: int = RATE) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    return out.getvalue()
