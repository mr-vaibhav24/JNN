"""Trying a new hearing model on real calls (JNN-056), with a made-up speech server."""

import asyncio
from typing import Any
from uuid import uuid4

import httpx

from agent.main import Call, Service, Settings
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
    mode: Any, fail_trial: bool = False, second: Any = "off", pieces: int = 1, after: bool = False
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
        if ears == "both":  # how sure, and how much the two agree
            segment = {"avg_logprob": -0.1, "no_speech_prob": 0.01, "compression_ratio": 1.2}
            return httpx.Response(200, json={
                "text": "heard by both", "segments": [segment],
                "words": [{"word": "heard", "probability": 0.9}],
                "agreement": 0.4, "second_text": "heard by the second",
            })  # fmt: skip
        return httpx.Response(200, json={"text": f"heard by {ears}"})

    heard: list[str] = []
    transcripts: list[str] = []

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
            if after:
                await call.hear_again()
                transcripts.append(talk.transcript())
            return service

    service = asyncio.run(run())
    if after:
        heard.append(transcripts[0])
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
    asked, heard, _ = call_with("off", second="live")
    assert asked == ["both"] and heard == ["heard by both"]
    asked, heard, service = call_with("off", fail_trial=True, second="live", pieces=2)
    assert asked == ["both", "main", "main"] and heard == ["heard by main"] * 2
    assert service.second_listener == "off"


def test_after_the_call_both_listeners_hear_each_piece_again() -> None:
    asked, heard, service = call_with("off", second="after", pieces=2, after=True)
    assert asked == ["main", "main", "both", "both"]  # nobody waited for the second one
    transcript = heard[-1].splitlines()
    assert [line.split(":")[0] for line in transcript[:6]] == [
        "CALLER", "SECOND", "NEHA", "CALLER", "SECOND", "NEHA",
    ]  # fmt: skip
    assert transcript[1] == "SECOND: heard by the second"
    assert "listeners agree 0.40" in transcript[-1]  # on the check list (JNN-055)
    asked, heard, service = call_with("off", fail_trial=True, second="after", after=True)
    assert asked == ["main", "both"] and service.second_listener == "off"
    assert "SECOND" not in heard[-1]
    _, heard, _ = call_with("off", second="off", after=True)
    assert "SECOND" not in heard[-1]


def test_the_old_true_or_false_switch_still_works() -> None:
    def second(value: str) -> str:
        return Settings(_env_file=None, second_listener=value).second_listener  # type: ignore[call-arg, arg-type]

    assert (second("true"), second("false"), second("after")) == ("live", "off", "after")
    assert Settings(_env_file=None).second_listener == "after"  # type: ignore[call-arg]


def test_only_our_own_speech_server_can_have_a_trial() -> None:
    service = Service(FakeCore())
    assert service.trial_mode(True) == "off"
