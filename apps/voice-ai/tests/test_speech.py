"""Spoken calls, with made-up ears and a made-up voice, from the website and the telephone."""

import array
import asyncio
import base64
import io
import json
import math
import time
import wave
from typing import Any
from uuid import uuid4

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession
from starlette.websockets import WebSocketDisconnect

from agent.line import PHONE_PIECE, change_rate
from agent.main import Service, create_app, from_exotel
from agent.neha import Conversation, Guided
from agent.record import Recorder
from agent.speech import FIXED, SpeechError, SpeechServer, from_wav, sentences, to_wav
from agent.tools import Language
from agent.turns import RATE, Silero, Turns
from tests.test_neha import ORIGIN, FakeCore

FRAME = 640  # bytes: 20 ms
LOUD, SILENCE = b"\x00\x20" * (FRAME // 2), bytes(FRAME)
PIECE = b"\x01\x00" * 100
KEY = "k" * 32


class Ear:
    """Hears the next line of a script."""

    def __init__(self, *lines: str) -> None:
        self.lines = list(lines)

    async def hear(self, sound: bytes, language: Language) -> str:
        if not self.lines:
            raise SpeechError("no more")
        return self.lines.pop(0)


class Mouth:
    def __init__(self) -> None:
        self.said: list[tuple[str, Language]] = []

    async def speak(self, words: str, language: Language) -> bytes:
        if "BREAK" in words:
            raise SpeechError("broken")
        self.said.append((words, language))
        return PIECE


def client(service: Service) -> TestClient:
    service.origins = [ORIGIN["origin"]]
    return TestClient(create_app(service))


START = {"type": "start", "consent": True, "recording": True, "training": False, "language": "en"}


def words_of(ws: WebSocketTestSession, kind: str) -> Any:
    """The next message of this kind; sound and others are skipped."""
    while True:
        message = ws.receive()
        if message["type"] == "websocket.close":
            raise WebSocketDisconnect(message["code"])
        if message.get("text"):
            news = json.loads(message["text"])
            if news.get("type", news.get("event")) == kind:
                return news


# ---------- the website ----------
def test_a_spoken_call_is_recorded() -> None:
    core, mouth = FakeCore(), Mouth()
    ear = Ear("light is off", "ward 72", "TEST street 1", "TEST Caller", "9876543210", "yes")
    service = Service(core, ears=ear, voice=mouth)
    with client(service).websocket_connect("/voice/call", headers=ORIGIN) as ws:
        ws.send_json(START)
        assert words_of(ws, "ready")["sound"] is True
        words_of(ws, "card")
        assert ws.receive_bytes() == PIECE  # the first sentence
        for n in range(6):
            ws.send_bytes(LOUD * 20)
            words_of(ws, "stop")  # Neha is interrupted
            ws.send_bytes(SILENCE * 40)
            words_of(ws, "heard")
            words_of(ws, "card")
            assert len(core.made) == (n == 5)
        ws.send_json({"type": "stop"})
        words_of(ws, "end")
        for _ in range(600):  # saved just after the call; slow on a busy computer
            if core.sounds:
                break
            time.sleep(0.05)
    assert core.started[0][1:] == (True, "WEBRTC") and core.channels == ["WEBRTC"]
    assert core.finished[0][0] == "JNN-0000001"
    assert core.sounds[0].startswith(b"OggS")


@pytest.mark.parametrize("recording", [True, False])
def test_no_recording_without_consent_or_complaint(recording: bool) -> None:
    core = FakeCore()
    service = Service(core, ears=Ear("light"), voice=Mouth())
    with client(service).websocket_connect("/voice/call", headers=ORIGIN) as ws:
        ws.send_json({**START, "recording": recording})
        words_of(ws, "card")
        ws.send_bytes(LOUD * 20)
        ws.send_json({"type": "stop"})
        words_of(ws, "end")
    assert core.sounds == []


def test_a_broken_speech_server_does_not_end_the_call() -> None:
    core = FakeCore()
    service = Service(core, ears=Ear(), voice=Mouth())
    with client(service).websocket_connect("/voice/call", headers=ORIGIN) as ws:
        ws.send_json(START)
        words_of(ws, "card")
        ws.send_bytes(LOUD * 20)
        ws.send_bytes(SILENCE * 40)
        assert "again" in words_of(ws, "say")["words"]
        ws.send_json({"type": "text", "words": "light off"})
        assert "ward" in words_of(ws, "say")["words"]
        ws.send_json({"type": "stop"})
        words_of(ws, "end")


def test_noise_without_words_is_not_answered() -> None:
    service = Service(FakeCore(), ears=Ear("  ", "light off"), voice=Mouth())
    with client(service).websocket_connect("/voice/call", headers=ORIGIN) as ws:
        ws.send_json(START)
        words_of(ws, "card")
        ws.send_bytes(LOUD * 20 + SILENCE * 30)
        ws.send_bytes(SILENCE * 20)
        ws.send_bytes(LOUD * 20 + SILENCE * 30)
        ws.send_bytes(SILENCE * 20)
        assert words_of(ws, "heard")["words"] == "light off"
        ws.send_json({"type": "stop"})
        words_of(ws, "end")


# ---------- the telephone ----------
def basic(key: str = KEY, name: str = "exotel") -> dict[str, str]:
    return {"authorization": "Basic " + base64.b64encode(f"{name}:{key}".encode()).decode()}


def phone_start(number: str = "+919876543210", rate: str = "8000") -> dict[str, Any]:
    return {
        "event": "start", "sequence_number": "1", "stream_sid": "S1",
        "start": {
            "stream_sid": "S1", "call_sid": "C1", "account_sid": "A1", "from": number, "to": "1",
            "media_format": {"encoding": "raw", "sample_rate": rate, "bit_rate": "16"},
        },
    }  # fmt: skip


def media(sound: bytes) -> dict[str, Any]:
    return {"event": "media", "media": {"payload": base64.b64encode(sound).decode()}}


def key(digit: str) -> dict[str, Any]:
    return {"event": "dtmf", "stream_sid": "S1", "dtmf": {"digit": digit, "duration": "100"}}


@pytest.mark.parametrize("rate", ["8000", "16000"])
def test_a_telephone_call_files_a_complaint(rate: str) -> None:
    core, mouth = FakeCore(), Mouth()
    ear = Ear("हाँ जी", "gali ki light band hai", "ward bahetar", "TEST street 1", "TEST Caller")
    service = Service(core, ears=ear, voice=mouth, phone_key=KEY)
    frames = FRAME if rate == "16000" else FRAME // 2
    loud, silence = b"\x00\x20" * (frames // 2), bytes(frames)
    with client(service).websocket_connect("/voice/phone", headers=basic()) as ws:
        ws.send_json({"event": "connected"})
        ws.send_json(phone_start(rate=rate))
        first = words_of(ws, "media")
        sound = base64.b64decode(first["media"]["payload"])
        assert first["stream_sid"] == "S1" and len(sound) == PHONE_PIECE and len(sound) % 320 == 0
        for _ in range(5):
            ws.send_json(media(loud * 20))
            words_of(ws, "clear")
            ws.send_json(media(silence * 40))
            words_of(ws, "media")
        assert core.made == []
        ws.send_json({"event": "mark", "mark": {"name": "x"}})
        ws.send_text("[]")
        ws.send_json(key("1"))  # 1 means yes
        words_of(ws, "media")
        ws.send_json({"event": "stop", "stop": {"reason": "callended"}})
        with pytest.raises(WebSocketDisconnect):
            words_of(ws, "never")
    made = core.made[0]
    assert (made.mobile, made.ward_id, made.name) == ("9876543210", 7, "TEST Caller")
    assert core.started == [("phone:9876543210", False, "PSTN")] and core.channels == ["PSTN"]
    assert core.sounds == []  # telephone calls are never recorded
    assert ("मैं नेहा बोल रही हूँ, कंप्यूटर सहायक।", "hi") in mouth.said


@pytest.mark.parametrize(
    "headers", [{}, basic("x" * 32), basic(name="other"), {"authorization": "Basic %%%"}, ORIGIN]
)
def test_only_exotel_may_use_the_telephone_line(headers: dict[str, str]) -> None:
    core = FakeCore()
    service = Service(core, ears=Ear(), voice=Mouth(), phone_key=KEY)
    with (
        pytest.raises(WebSocketDisconnect),
        client(service).websocket_connect("/voice/phone", headers=headers) as ws,
    ):
        ws.receive_json()
    assert core.started == []


def test_an_empty_key_never_fits() -> None:
    assert not from_exotel(basic("")["authorization"], "")
    assert from_exotel(basic()["authorization"], KEY)


@pytest.mark.parametrize(
    "first",
    [
        {"event": "start"}, {"event": "start", "start": 5}, phone_start(rate="44100"),
        phone_start(number="1" * 50), {"event": "start", "start": {"stream_sid": ""}}, "words", [],
    ],
)  # fmt: skip
def test_a_wrong_start_is_refused(first: Any) -> None:
    core = FakeCore()
    service = Service(core, ears=Ear(), voice=Mouth(), phone_key=KEY)
    with (
        pytest.raises(WebSocketDisconnect) as closed,
        client(service).websocket_connect("/voice/phone", headers=basic()) as ws,
    ):
        ws.send_json(first)
        ws.receive_json()
    assert closed.value.code == 4400 and core.started == [] and service.calls == 0


def test_without_speech_the_telephone_is_closed() -> None:
    service = Service(FakeCore(), phone_key=KEY)
    with (
        pytest.raises(WebSocketDisconnect) as closed,
        client(service).websocket_connect("/voice/phone", headers=basic()) as ws,
    ):
        ws.receive_json()
    assert closed.value.code == 1013


# ---------- consent on the telephone ----------
def phone_talk(core: FakeCore, number: str | None = None) -> Conversation:
    return Conversation(core, uuid4(), "hi", Guided(), agreed=False, caller=number)


def run(talk: Conversation, *lines: str) -> list[str]:
    async def all_lines() -> list[str]:
        return [await talk.hear(x) for x in lines]

    return asyncio.run(all_lines())


def test_nothing_is_filed_before_a_yes() -> None:
    core, talk = FakeCore(), phone_talk(FakeCore())
    said = run(talk, "light band hai", "ward 72", "nahin")
    assert "सहमत" in said[0] and "सहमत" in said[1] and talk.over
    assert talk.card.category is None and core.made == []


def test_after_three_unclear_answers_the_call_ends() -> None:
    talk = phone_talk(FakeCore())
    run(talk, "a b", "c d", "e f", "g h")
    assert talk.over


def test_keys_on_the_telephone() -> None:
    core = FakeCore()
    talk = phone_talk(core)

    async def press(digits: str) -> list[str | None]:
        return [await talk.press(d) for d in digits]

    assert "agree" in str(asyncio.run(press("2"))[0])  # English
    assert asyncio.run(press("5")) == [None]
    assert "problem" in str(asyncio.run(press("1"))[0])
    run(talk, "light is off", "ward 72", "TEST street 1", "TEST Caller")
    said = asyncio.run(press("98*9876543210"))
    assert said[:-1] == [None] * 12 and "9 8 7" in str(said[-1])
    assert "filed" in str(asyncio.run(press("1"))[0]) and core.made[0].mobile == "9876543210"


def test_a_no_asks_for_the_number_instead_of_using_the_callers() -> None:
    talk = phone_talk(FakeCore(), "9876543210")
    lines = ["haan", "light is off", "ward 72", "TEST street 1", "TEST Caller"]
    assert "9 8 7" in run(talk, *lines)[-1]
    run(talk, "nahin", "light is off", "ward 72", "TEST street 1")
    assert "मोबाइल" in run(talk, "TEST Caller")[0] and talk.card.mobile is None


# ---------- sound ----------
def test_change_rate() -> None:
    tone = array.array("h", [int(9000 * math.sin(n / 10)) for n in range(1600)]).tobytes()
    low = change_rate(tone, 16000, 8000)
    back = change_rate(low, 8000, 16000)
    assert len(low) == len(tone) // 2 and len(back) == len(tone)
    both = zip(array.array("h", tone)[10:-10], array.array("h", back)[10:-10], strict=True)
    assert max(abs(a - b) for a, b in both) < 1200
    assert change_rate(tone, 16000, 16000) == tone and change_rate(b"", 8000, 16000) == b""


def test_the_recorder_keeps_both_voices_in_time() -> None:
    clock = [0.0]
    recorder = Recorder(lambda: clock[0])
    recorder.neha(LOUD * 100)  # two seconds, sent at once
    clock[0] = 1.0
    recorder.quiet()  # the caller interrupts after one second
    clock[0] = 3.0
    recorder.caller(LOUD * 50)  # what was said from second 2 to 3
    assert len(recorder._neha) == RATE * 2 and len(recorder._caller) == RATE * 2 * 3
    assert recorder._caller[: RATE * 4] == bytes(RATE * 4)
    assert recorder.pack().startswith(b"OggS")
    assert Recorder().pack() == b""


def test_the_recorder_has_a_limit() -> None:
    clock = [599.9]
    recorder = Recorder(lambda: clock[0])
    recorder._began = 0
    recorder.caller(LOUD * 100)
    recorder.neha(LOUD * 100)
    assert max(len(recorder._caller), len(recorder._neha)) <= 600 * RATE * 2


class Always:
    frame_ms = 32

    def is_speech(self, frame: bytes, speaking: bool) -> bool:
        return frame[0] != 0


def test_turns_with_another_listener() -> None:
    turns = Turns(Always())
    assert turns.add(b"\x01" * 1024 * 10) == [] and turns.speaking
    (turn,) = turns.add(bytes(1024 * 22))
    assert len(turn) % 1024 == 0 and not turns.speaking


class FakeModel:
    """Sure of a voice when the sound is loud, and remembers the last moment."""

    def run(self, _: None, given: dict[str, Any]) -> list[Any]:
        assert given["input"].shape == (1, 576) and given["h"].shape == (1, 1, 128)
        sure = float(abs(given["input"][0, -1]) > 0.1)
        return [np.array([sure]), given["h"] + 1, given["c"]]


def test_turns_with_a_voice_model() -> None:
    silero = Silero(FakeModel())
    turns = Turns(silero)
    assert turns.add(b"\x00\x20" * 512 * 5) == [] and turns.speaking
    (turn,) = turns.add(bytes(1024 * 22))
    assert len(turn) % 1024 == 0 and not turns.speaking and float(silero._h[0, 0, 0]) == 27


# ---------- the speech server ----------
def test_sentences() -> None:
    assert sentences("नमस्ते। क्या  समस्या है? बताएँ।") == ["नमस्ते।", "क्या समस्या है?", "बताएँ।"]
    assert sentences(" ") == []
    assert all("{" not in s for fixed in FIXED.values() for s in fixed)


def test_wav() -> None:
    assert from_wav(to_wav(PIECE)) == PIECE
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(24000)
        file.writeframes(PIECE)
    for bad in (out.getvalue(), b"", b"RIFF"):
        with pytest.raises(SpeechError):
            from_wav(bad)


def test_the_speech_server_keeps_only_fixed_sentences() -> None:
    asked: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        if request.url.path.endswith("transcriptions"):
            return httpx.Response(200, json={"text": "light off"})
        return httpx.Response(200, content=to_wav(PIECE))

    async def work() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as http:
            server = SpeechServer(http, "http://127.0.0.1:8002", "secret")
            assert await server.hear(PIECE, "hi") == "light off"
            for words in (FIXED["hi"][0], FIXED["hi"][0], "मेरा नाम", "मेरा नाम"):
                assert await server.speak(words, "hi") == PIECE

    asyncio.run(work())
    assert len(asked) == 4 and all(r.headers["authorization"] == "Bearer secret" for r in asked)
    assert b'name="language"' in asked[0].content and b"RIFF" in asked[0].content


@pytest.mark.parametrize("status", [401, 500])
def test_speech_errors_hold_no_words(status: int) -> None:
    async def work() -> None:
        transport = httpx.MockTransport(lambda _: httpx.Response(status, text="TEST secret words"))
        async with httpx.AsyncClient(transport=transport) as http:
            server = SpeechServer(http, "http://127.0.0.1:8002", "secret")
            for job in (server.hear(PIECE, "hi"), server.speak("TEST secret words", "hi")):
                with pytest.raises(SpeechError) as error:
                    await job
                assert str(error.value) == f"status {status}"

    asyncio.run(work())


def test_voices_may_only_go_to_our_own_server() -> None:
    with pytest.raises(ValueError, match="https"):
        SpeechServer(httpx.AsyncClient(), "http://speech.example.com", "secret")


def test_people_come_before_the_warm_up() -> None:
    asked: list[str] = []
    go = asyncio.Event()

    async def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path.rsplit("/", 1)[1])
        if asked[-1] == "transcriptions":
            await go.wait()
            return httpx.Response(200, json={"text": "ok"})
        return httpx.Response(200, content=to_wav(PIECE))

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as http:
            server = SpeechServer(http, "http://127.0.0.1:8002", "secret")
            person = asyncio.create_task(server.hear(PIECE, "hi"))
            await asyncio.sleep(0.01)
            warm = asyncio.create_task(server.prepare())
            await asyncio.sleep(0.05)
            assert asked == ["transcriptions"]
            go.set()
            assert await person == "ok"
            await warm
            assert len(asked) == 1 + sum(map(len, FIXED.values()))

    asyncio.run(run())
