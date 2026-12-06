"""A telephone call to Neha, without a telephone company (JNN-032, JNN-028).

It speaks to Neha's telephone line exactly as Exotel does (JSON with 8 000 numbers a second
inside), with a made-up caller whose voice is made by our own speech server. It shows how many
seconds Neha needs to start answering each time, and can save the whole call to listen to.
The made-up caller is a test person: no real number or name.

    set -a; . ./.env; set +a
    apps/voice-ai/.venv/Scripts/python scripts/phone_call_test.py --save call.wav

Needs Neha (port 8001) with JNN_PHONE_STREAM_KEY, the speech server (8002) and the main server.
"""

import argparse
import asyncio
import base64
import io
import json
import os
import statistics
import sys
import time
import wave
from pathlib import Path

import httpx
import websockets

RATE = 8_000  # a telephone line
PIECE = 3_200  # Exotel sends at least this much at a time
QUIET = 2.0  # seconds without sound from Neha: she has finished
CALLER = [  # what the made-up caller says, after each thing Neha asks
    "हाँ जी",
    "हमारी गली की स्ट्रीट लाइट तीन दिन से बंद है",
    "वार्ड नंबर बहत्तर",
    "मालवीय नगर, गली नंबर तीन, शिव मंदिर के पास",
    "मेरा नाम टेस्ट सुनीता है",
]


def to_phone(wav_bytes: bytes) -> bytes:
    """The speech server's 16 000 a second, as 8 000 a second (the middle of two numbers)."""
    with wave.open(io.BytesIO(wav_bytes)) as file:
        if file.getframerate() != 16_000:
            raise ValueError("the speech server should give 16 000 numbers a second")
        raw = file.readframes(file.getnframes())
    numbers = memoryview(raw).cast("h")
    out = bytearray()
    for at in range(0, len(numbers) - 1, 2):
        out += ((numbers[at] + numbers[at + 1]) // 2).to_bytes(2, "little", signed=True)
    return bytes(out)


async def caller_voice(client: httpx.AsyncClient, url: str, key: str, words: str) -> bytes:
    answer = await client.post(
        f"{url}/v1/audio/speech",
        headers={"Authorization": f"Bearer {key}"},
        json={"input": words, "voice": "hf_beta"},  # another voice than Neha's
        timeout=120,
    )
    answer.raise_for_status()
    return to_phone(answer.content)


def wav_of(sound: bytes) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(sound)
    return out.getvalue()


async def words_of(client: httpx.AsyncClient, url: str, key: str, sound: bytes) -> str:
    """What Neha said, written down by our own speech server. Long answers are cut in pieces."""
    said = []
    step = RATE * 2 * 25  # the speech server takes at most about 30 seconds at once
    for at in range(0, len(sound), step):
        answer = await client.post(
            f"{url}/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {key}"},
            files={"file": ("neha.wav", wav_of(sound[at : at + step]), "audio/wav")},
            data={"language": "hi"},
            timeout=120,
        )
        if answer.is_success:
            said.append(answer.json()["text"].strip())
    return " ".join(said)


class Call:
    def __init__(self, socket: websockets.ClientConnection) -> None:
        self.socket = socket
        self.heard = bytearray()  # the whole call, both sides, for listening
        self.neha = bytearray()  # what Neha said since the caller last spoke
        self.last_sound = time.monotonic()
        self.first_sound: float | None = None

    async def send(self, event: dict[str, object]) -> None:
        await self.socket.send(json.dumps(event))

    async def say(self, sound: bytes) -> float:
        """Sends the caller's words and a second of silence; returns when the words ended."""
        sound += bytes(-len(sound) % PIECE)
        for at in range(0, len(sound), PIECE):
            piece = sound[at : at + PIECE]
            await self.send(
                {"event": "media", "media": {"payload": base64.b64encode(piece).decode()}}
            )
        self.heard += sound
        ended = time.monotonic()
        silence = bytes(PIECE)
        for _ in range(RATE * 2 // PIECE * 1):  # one second
            await self.send(
                {"event": "media", "media": {"payload": base64.b64encode(silence).decode()}}
            )
        self.heard += bytes(RATE * 2)
        self.first_sound = None
        self.neha = bytearray()
        return ended

    async def listen(self) -> None:
        """Takes Neha's sound until the call closes."""
        try:
            async for message in self.socket:
                event = json.loads(message)
                if event.get("event") == "media":
                    now = time.monotonic()
                    if self.first_sound is None:
                        self.first_sound = now
                    self.last_sound = now
                    piece = base64.b64decode(event["media"]["payload"])
                    self.heard += piece
                    self.neha += piece
        except websockets.ConnectionClosed:
            return

    async def neha_done(self, most: float = 90) -> None:
        """Waits until Neha has spoken and then been quiet for a while."""
        began = time.monotonic()
        while time.monotonic() - began < most:
            await asyncio.sleep(0.2)
            if self.first_sound is not None and time.monotonic() - self.last_sound > QUIET:
                return
        raise TimeoutError("Neha did not answer")


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--neha", default="ws://127.0.0.1:8001/voice/phone")
    parser.add_argument("--save", type=Path, help="a WAV file with the whole call")
    given = parser.parse_args()
    key = os.environ.get("JNN_PHONE_STREAM_KEY", "")
    speech_key = os.environ.get("JNN_SPEECH_KEY", "")
    speech_url = os.environ.get("JNN_SPEECH_URL", "http://127.0.0.1:8002")
    if not key or not speech_key:
        print("Set JNN_PHONE_STREAM_KEY and JNN_SPEECH_KEY first (from .env).")
        return 2
    login = "Basic " + base64.b64encode(f"exotel:{key}".encode()).decode()
    waits: list[float] = []
    async with httpx.AsyncClient(trust_env=False) as client:
        lines = [await caller_voice(client, speech_url, speech_key, w) for w in CALLER]
        async with websockets.connect(
            given.neha, additional_headers={"Authorization": login}, max_size=2**22
        ) as socket:
            call = Call(socket)
            await call.send({"event": "connected"})
            start = {
                "stream_sid": "TEST-S1", "call_sid": "TEST-C1", "account_sid": "TEST",
                "from": "+919000000001", "to": "1",
                "media_format": {"encoding": "raw", "sample_rate": str(RATE), "bit_rate": "16"},
            }  # fmt: skip
            await call.send({"event": "start", "stream_sid": "TEST-S1", "start": start})
            listening = asyncio.create_task(call.listen())
            try:
                began = time.monotonic()
                await call.neha_done()
                hello = (call.first_sound or began) - began
                print(f"Neha: {await words_of(client, speech_url, speech_key, bytes(call.neha))}")
                print(f"  (she said hello after {hello:.1f} s)")
                for words, sound in zip(CALLER, lines, strict=True):
                    ended = await call.say(sound)
                    await call.neha_done()
                    wait = (call.first_sound or ended) - ended
                    waits.append(wait)
                    print(f"Caller: {words}")
                    print(
                        f"Neha: {await words_of(client, speech_url, speech_key, bytes(call.neha))}"
                    )
                    print(f"  (she started answering after {wait:.1f} s)")
                # 1 means yes on the telephone: the complaint is filed.
                await call.send({"event": "dtmf", "stream_sid": "TEST-S1", "dtmf": {"digit": "1"}})
                call.first_sound, call.neha = None, bytearray()
                await call.neha_done()
                print("Caller presses 1 (yes)")
                print(f"Neha: {await words_of(client, speech_url, speech_key, bytes(call.neha))}")
                await call.send({"event": "stop", "stop": {"reason": "callended"}})
            finally:
                listening.cancel()
                if given.save:
                    given.save.write_bytes(wav_of(bytes(call.heard)))
                    print(f"The whole call is in {given.save}")
    if waits:
        print(
            f"Neha's answer time: middle {statistics.median(waits):.1f} s, longest {max(waits):.1f} s"
        )
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
