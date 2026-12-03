"""Keeps the sound of one call, both voices, only when the caller said yes to it (JNN-034)."""

import io
import time
from collections.abc import Callable

import numpy as np

from agent.turns import RATE

MOST_SECONDS = 600


class Recorder:
    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        self._now, self._began = now, now()
        self._caller, self._neha = bytearray(), bytearray()

    def _at(self) -> int:
        """The place of this moment, in bytes."""
        return min(int((self._now() - self._began) * RATE), MOST_SECONDS * RATE) * 2

    def _put(self, track: bytearray, sound: bytes, at: int) -> None:
        if len(track) < at:
            track.extend(bytes(at - len(track)))
        room = MOST_SECONDS * RATE * 2 - len(track)
        track.extend(sound[: max(room, 0)])

    def caller(self, sound: bytes) -> None:
        # The sound that has just arrived was spoken just before.
        at = self._at() - len(sound)
        self._put(self._caller, sound, at if at - len(self._caller) > RATE // 2 else 0)

    def neha(self, sound: bytes) -> None:
        """Her voice is sent faster than it is played."""
        self._put(self._neha, sound, self._at())

    def quiet(self) -> None:
        """The caller interrupted: the rest was never heard."""
        del self._neha[self._at() :]

    def pack(self) -> bytes:
        """One small sound file. Empty if nothing was said."""
        size = max(len(self._caller), len(self._neha))
        size -= size % 2
        if size == 0:
            return b""
        both = np.zeros(size // 2, dtype=np.int32)
        for track in (self._caller, self._neha):
            part = np.frombuffer(bytes(track[: len(track) - len(track) % 2]), dtype="<i2")
            both[: len(part)] += part
        return opus(np.clip(both, -32768, 32767).astype(np.int16))


def opus(sound: np.ndarray) -> bytes:
    import av

    out = io.BytesIO()
    with av.open(out, "w", format="ogg") as file:
        stream = file.add_stream("libopus", rate=48_000, layout="mono")
        stream.bit_rate = 24_000
        resampler = av.AudioResampler(format="s16", layout="mono", rate=48_000, frame_size=960)
        frame = av.AudioFrame.from_ndarray(sound[None], format="s16", layout="mono")
        frame.sample_rate = RATE
        for piece in [*resampler.resample(frame), *resampler.resample(None)]:
            file.mux(stream.encode(piece))
        file.mux(stream.encode(None))
    return out.getvalue()
