"""Decides when the caller starts and stops speaking.

Sound comes in as 16-bit numbers, 16,000 each second. This simple version listens to loudness.
The better Silero listener can replace `loud` when the speech models arrive (JNN-029).
"""

import array
from typing import Protocol

RATE = 16_000
FRAME_MS = 20
FRAME_BYTES = RATE * 2 * FRAME_MS // 1000
START_FRAMES = 5  # 100 ms of sound: a click is not speech
END_FRAMES = 35  # 700 ms of silence ends a turn
MOST_FRAMES = 30 * 1000 // FRAME_MS  # one turn is at most 30 seconds
KEEP_BEFORE = 10  # 200 ms before the start, so the first letter is not lost


class Ears(Protocol):
    async def hear(self, sound: bytes) -> str: ...


class Voice(Protocol):
    async def speak(self, words: str) -> bytes: ...


def loud(frame: bytes) -> float:
    numbers = array.array("h", frame)
    return (sum(n * n for n in numbers) / len(numbers)) ** 0.5 if numbers else 0.0


class Turns:
    def __init__(self) -> None:
        self._rest = b""
        self._frames: list[bytes] = []
        self._noise = 150.0  # how loud this room is
        self._loud = 0
        self._quiet = 0
        self.speaking = False

    def add(self, sound: bytes) -> list[bytes]:
        """Returns every finished turn."""
        done: list[bytes] = []
        self._rest += sound
        while len(self._rest) >= FRAME_BYTES:
            frame, self._rest = self._rest[:FRAME_BYTES], self._rest[FRAME_BYTES:]
            if turn := self._frame(frame):
                done.append(turn)
        return done

    def _frame(self, frame: bytes) -> bytes | None:
        level = loud(frame)
        is_speech = level > max(400.0, self._noise * 3)
        self._frames.append(frame)
        if not self.speaking:
            if not is_speech:
                self._noise = 0.95 * self._noise + 0.05 * level
            self._loud = self._loud + 1 if is_speech else 0
            if self._loud >= START_FRAMES:
                self.speaking, self._quiet = True, 0
            else:
                self._frames = self._frames[-(KEEP_BEFORE + START_FRAMES) :]
            return None
        self._quiet = 0 if is_speech else self._quiet + 1
        if self._quiet < END_FRAMES and len(self._frames) < MOST_FRAMES:
            return None
        turn = b"".join(self._frames)
        self._frames, self._loud, self.speaking = [], 0, False
        return turn
