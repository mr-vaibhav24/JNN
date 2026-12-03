"""The two ways a caller reaches Neha: the website, and the telephone (Exotel, JNN-032)."""

import array
import asyncio
import base64
import binascii
import contextlib
from dataclasses import asdict, dataclass
from typing import Annotated, Any, Literal, Protocol

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from agent.neha import Card
from agent.tools import Language
from agent.turns import RATE

MOST_SOUND = 32_000  # bytes in one message: one second


@dataclass
class Key:
    """A key pressed on the telephone."""

    digit: str


Heard = bytes | str | Key


class Line(Protocol):
    async def ready(self, sound: bool) -> None: ...
    async def say(self, words: str, card: Card) -> None: ...
    async def heard(self, words: str) -> None: ...
    async def sound(self, piece: bytes) -> None: ...
    async def quiet(self) -> None: ...
    async def next(self) -> Heard | None: ...
    async def end(self) -> None: ...


# ---------- the website ----------
class Start(BaseModel):
    type: Literal["start"]
    consent: Literal[True]  # the complaint details may be used
    recording: bool
    training: bool
    language: Language


class Text(BaseModel):
    type: Literal["text"]
    words: str = Field(max_length=2000)


class Stop(BaseModel):
    type: Literal["stop"]


MESSAGE: TypeAdapter[Text | Stop] = TypeAdapter(Annotated[Text | Stop, Field(discriminator="type")])


class WebLine:
    """JSON for words, raw sound for voices."""

    def __init__(self, socket: WebSocket) -> None:
        self._socket = socket

    async def ready(self, sound: bool) -> None:
        await self._socket.send_json({"type": "ready", "sound": sound})

    async def say(self, words: str, card: Card) -> None:
        await self._socket.send_json({"type": "say", "words": words})
        await self._socket.send_json({"type": "card", **asdict(card)})

    async def heard(self, words: str) -> None:
        await self._socket.send_json({"type": "heard", "words": words})

    async def sound(self, piece: bytes) -> None:
        for at in range(0, len(piece), MOST_SOUND):
            await self._socket.send_bytes(piece[at : at + MOST_SOUND])

    async def quiet(self) -> None:
        await self._socket.send_json({"type": "stop"})

    async def next(self) -> Heard | None:
        while True:
            message = await self._socket.receive()
            if message["type"] == "websocket.disconnect":
                return None
            if sound := message.get("bytes"):
                if len(sound) <= MOST_SOUND:
                    return bytes(sound)
                continue
            try:
                got = MESSAGE.validate_json(message.get("text") or "")
            except ValidationError:
                continue
            return None if isinstance(got, Stop) else got.words

    async def end(self) -> None:
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await self._socket.send_json({"type": "end"})
            await self._socket.close()


# ---------- the telephone ----------
class PhoneStart(BaseModel):
    """What Exotel says about a new call."""

    stream: str = Field(min_length=1, max_length=100)
    call: str = Field(max_length=100)
    caller: str = Field(max_length=40)
    rate: Literal[8000, 16000]


PHONE_PIECE = 3200  # Exotel wants at least this much, and always a multiple of 320


def change_rate(sound: bytes, old: int, new: int) -> bytes:
    """Between 8,000 and 16,000 numbers each second."""
    if old == new:
        return sound
    numbers = array.array("h", sound[: len(sound) - len(sound) % 2])
    if old > new:  # the middle of two numbers
        pairs = zip(numbers[::2], numbers[1::2], strict=False)
        return array.array("h", [(a + b) // 2 for a, b in pairs]).tobytes()
    out = array.array("h", bytes(len(numbers) * 4))
    out[::2] = numbers
    after = array.array("h", numbers[1:])
    after.extend(numbers[-1:])
    out[1::2] = array.array("h", [(a + b) // 2 for a, b in zip(numbers, after, strict=True)])
    return out.tobytes()


def phone_start(message: Any) -> PhoneStart:
    """Raises KeyError, TypeError or ValueError when something is missing."""
    start = message["start"]
    return PhoneStart(
        stream=start["stream_sid"],
        call=start["call_sid"],
        caller=str(start.get("from", "")),
        rate=int(start["media_format"]["sample_rate"]),  # type: ignore[arg-type]
    )


class PhoneLine:
    """Exotel's Voicebot: JSON with sound inside. Captions and the card stay here."""

    def __init__(self, socket: WebSocket, start: PhoneStart) -> None:
        self._socket, self._start = socket, start

    async def _send(self, event: str, **values: Any) -> None:
        await self._socket.send_json({"event": event, "stream_sid": self._start.stream, **values})

    async def ready(self, sound: bool) -> None:
        return

    async def say(self, words: str, card: Card) -> None:
        return

    async def heard(self, words: str) -> None:
        return

    async def sound(self, piece: bytes) -> None:
        piece = change_rate(piece, RATE, self._start.rate)
        piece += bytes(-len(piece) % PHONE_PIECE)
        for at in range(0, len(piece), PHONE_PIECE):
            payload = base64.b64encode(piece[at : at + PHONE_PIECE]).decode()
            await self._send("media", media={"payload": payload})

    async def quiet(self) -> None:
        await self._send("clear")

    async def next(self) -> Heard | None:
        while True:
            try:
                message = await self._socket.receive_json()
                event = message["event"]
                if event == "stop":
                    return None
                if event == "media":
                    sound = base64.b64decode(message["media"]["payload"], validate=True)
                    if len(sound) <= MOST_SOUND:
                        return change_rate(sound, self._start.rate, RATE)
                elif event == "dtmf":
                    digit = str(message["dtmf"]["digit"])
                    if len(digit) == 1 and digit in "0123456789*#":
                        return Key(digit)
            except WebSocketDisconnect:
                return None
            except (ValueError, KeyError, TypeError, binascii.Error):
                await asyncio.sleep(0)  # not a message we know

    async def end(self) -> None:
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await self._socket.close()
