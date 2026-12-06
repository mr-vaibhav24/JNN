"""Trying a new hearing model on real calls (JNN-056), with a made-up speech server."""

import asyncio
from typing import Any
from uuid import uuid4

import httpx

from agent.main import Call, Service
from agent.neha import Conversation, Guided
from agent.speech import SpeechServer
from agent.trial import LEAST, Trial, difference
from tests.test_neha import FakeCore

PIECE = b"\x01\x00" * 100


def test_differences_are_counted_in_words() -> None:
    assert difference("ward 72", "ward 72") == 0
    assert difference("ward 72", "ward 73") == 0.5
    assert difference("वार्ड बहत्तर", "") == 1
    assert difference("", "") == 0
    assert difference("Light, is OFF!", "light is off") == 0


def test_the_switch_and_the_share_decide() -> None:
    trial = Trial(share=0.05)
    assert trial.mode(False, roll=0.0) == "off"
    assert trial.mode(True, roll=0.01) == "live"
    assert trial.mode(True, roll=0.5) == "shadow"
    assert (trial.live_calls, trial.shadow_calls) == (1, 1)
    modes = [trial.mode(True) for _ in range(2000)]
    assert 40 < modes.count("live") < 200  # about 5 of 100


def test_a_sudden_change_stops_live_calls() -> None:
    trial = Trial()
    for _ in range(LEAST - 1):
        trial.compare("ward 72 light off", "something else entirely here")
    assert not trial.alert and not trial.stopped  # too few to say
    trial.compare("ward 72 light off", "something else entirely here")
    assert trial.alert and trial.stopped
    assert trial.mode(True, roll=0.0) == "shadow"  # no live call after the alert
    report = trial.report()
    assert report["alert"] is True and report["compared"] == LEAST
    assert all(isinstance(v, int | float | bool) for v in report.values())  # no words


class Line:
    """Only what Neha shows as heard."""

    def __init__(self, shown: list[str]) -> None:
        self.shown = shown

    async def heard(self, words: str) -> None:
        self.shown.append(words)


def call_with(
    mode: Any, fail_trial: bool = False, second: bool = False, pieces: int = 1
) -> tuple[list[str], list[str], Service]:
    asked: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        ears = "main"
        for name in ("trial", "both"):
            if b'name="ears"\r\n\r\n' + name.encode() in request.content:
                ears = name
        asked.append(ears)
        if ears != "main" and fail_trial:
            return httpx.Response(422, json={"detail": "no_trial"})
        return httpx.Response(200, json={"text": f"heard by {ears}"})

    heard: list[str] = []

    async def run() -> Service:
        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as http:
            ears = SpeechServer(http, "http://127.0.0.1:8002", "secret")
            service = Service(FakeCore(), ears=ears, second_listener=second)
            talk = Conversation(service.core, uuid4(), "en", Guided())  # type: ignore[arg-type]
            call = Call(Line(heard), service, talk, None, mode)  # type: ignore[arg-type]
            for _ in range(pieces):
                await call._hear(PIECE)
            await asyncio.sleep(0)
            await asyncio.gather(*call._comparing)
            await call.close()
            return service

    service = asyncio.run(run())
    return asked, heard, service


def test_live_shadow_and_off_calls() -> None:
    asked, heard, service = call_with("live")
    assert asked == ["trial"] and heard == ["heard by trial"]
    asked, heard, service = call_with("shadow")
    assert sorted(asked) == ["main", "trial"] and heard == ["heard by main"]
    assert service.trial.report()["compared"] == 1
    asked, heard, _ = call_with("off")
    assert asked == ["main"] and heard == ["heard by main"]


def test_a_broken_trial_model_never_stops_a_call() -> None:
    asked, heard, service = call_with("live", fail_trial=True)
    assert asked == ["trial", "main"] and heard == ["heard by main"]
    assert service.trial.failed == 1
    asked, heard, service = call_with("shadow", fail_trial=True)
    assert heard == ["heard by main"] and service.trial.failed == 1


def test_both_listeners_hear_when_asked_and_neha_stops_asking_if_there_is_no_second() -> None:
    asked, heard, _ = call_with("off", second=True)
    assert asked == ["both"] and heard == ["heard by both"]
    asked, heard, service = call_with("off", fail_trial=True, second=True, pieces=2)
    assert asked == ["both", "main", "main"] and heard == ["heard by main"] * 2
    assert service.second_listener is False


def test_only_our_own_speech_server_can_have_a_trial() -> None:
    service = Service(FakeCore())
    assert service.trial_mode(True) == "off"
