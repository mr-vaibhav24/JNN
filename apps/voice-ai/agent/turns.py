"""Decides when the caller starts and stops speaking.

Sound comes in as 16-bit numbers, 16,000 each second. Two listeners:
- Loudness: simple, no model. A loud room can fool it.
- Silero: a small model that knows voices from noise.
"""

import array
from pathlib import Path
from typing import Any, Protocol

from agent.tools import Language

RATE = 16_000
START_MS = 100  # a click is not speech
END_MS = 700  # this much silence ends a turn
MOST_MS = 28_000  # one turn
KEEP_BEFORE_MS = 400  # so a soft first letter is not lost


class Ears(Protocol):
    async def hear(self, sound: bytes, language: Language) -> str: ...


class Voice(Protocol):
    async def speak(self, words: str, language: Language) -> bytes: ...


class Listener(Protocol):
    frame_ms: int

    def is_speech(self, frame: bytes, speaking: bool) -> bool: ...


def loud(frame: bytes) -> float:
    numbers = array.array("h", frame)
    return (sum(n * n for n in numbers) / len(numbers)) ** 0.5 if numbers else 0.0


class Loudness:
    frame_ms = 20

    def __init__(self) -> None:
        self._noise = 150.0  # how loud this room is

    def is_speech(self, frame: bytes, speaking: bool) -> bool:
        level = loud(frame)
        found = level > max(400.0, self._noise * 3)
        if not speaking and not found:
            self._noise = 0.95 * self._noise + 0.05 * level
        return found


class Silero:
    """One for each call: it remembers the last moments. The file comes with apps/speech."""

    frame_ms = 32
    START, STAY = 0.5, 0.35  # how sure it must be

    def __init__(self, session: Any) -> None:
        import numpy as np

        self._np, self._session = np, session
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros((1, 1, 128), dtype=np.float32)
        self._before = np.zeros((1, 64), dtype=np.float32)

    @staticmethod
    def load(path: str) -> Any:
        import onnxruntime  # type: ignore[import-untyped]

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        return onnxruntime.InferenceSession(
            Path(path).read_bytes(), options, providers=["CPUExecutionProvider"]
        )

    def is_speech(self, frame: bytes, speaking: bool) -> bool:
        np = self._np
        numbers = np.frombuffer(frame, dtype="<i2").astype(np.float32)[None] / 32768
        both = np.concatenate([self._before, numbers], axis=1)
        sure, self._h, self._c = self._session.run(
            None, {"input": both, "h": self._h, "c": self._c}
        )
        self._before = numbers[:, -64:]
        return float(sure[0]) > (self.STAY if speaking else self.START)


class Turns:
    def __init__(self, listener: Listener | None = None) -> None:
        self._listener = listener or Loudness()
        ms = self._listener.frame_ms
        self._size = RATE * 2 * ms // 1000
        self._start, self._end = -(-START_MS // ms), END_MS // ms
        self._most, self._keep = MOST_MS // ms, -(-KEEP_BEFORE_MS // ms)
        self._rest = b""
        self._frames: list[bytes] = []
        self._heard = 0
        self._quiet = 0
        self.speaking = False

    def add(self, sound: bytes) -> list[bytes]:
        """Returns every finished turn."""
        done: list[bytes] = []
        self._rest += sound
        while len(self._rest) >= self._size:
            frame, self._rest = self._rest[: self._size], self._rest[self._size :]
            if turn := self._frame(frame):
                done.append(turn)
        return done

    def _frame(self, frame: bytes) -> bytes | None:
        is_speech = self._listener.is_speech(frame, self.speaking)
        self._frames.append(frame)
        if not self.speaking:
            self._heard = self._heard + 1 if is_speech else 0
            if self._heard >= self._start:
                self.speaking, self._quiet = True, 0
            else:
                self._frames = self._frames[-(self._keep + self._start) :]
            return None
        self._quiet = 0 if is_speech else self._quiet + 1
        if self._quiet < self._end and len(self._frames) < self._most:
            return None
        turn = b"".join(self._frames)
        self._frames, self._heard, self.speaking = [], 0, False
        return turn
