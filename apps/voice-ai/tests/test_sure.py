"""How sure Neha is (JNN-054): the score, its check against corrected calls, and what she does."""

import asyncio
import random

import httpx
import pytest

from agent.main import listen
from agent.neha import Conversation
from agent.speech import SpeechServer, signals_of
from agent.sure import Calibration, Limits, Signals, calibration_error, fit, marked, score
from tests.test_neha import FakeCore, talk
from tests.test_speech import PIECE, Ear

SURE = Signals(-0.1, 0.01, 1.1, (0.9,))
MIDDLE = Signals(-0.5, 0.2, 1.2, (0.5,))
LOW = Signals(-1.5, 0.5, 1.2, (0.1,))
START = ("light band hai",)
REST = ("TEST street 1", "mera naam TEST Caller hai", "9876543210")


def hear(conversation: Conversation, *lines: tuple[str, Signals | None]) -> list[str]:
    async def run() -> list[str]:
        return [await conversation.hear(words, signals) for words, signals in lines]

    return asyncio.run(run())


# ---------- the score ----------
def test_the_score_goes_from_0_to_1_and_follows_the_ears() -> None:
    values = [score(s) for s in (SURE, MIDDLE, LOW)]
    assert all(0 < v < 1 for v in values) and values == sorted(values, reverse=True)
    assert [Limits().step(v) for v in values] == ["go", "check", "again"]
    assert Limits().step(None) == "go"


def test_a_known_place_helps_and_an_unknown_place_hurts() -> None:
    assert score(MIDDLE, True) > score(MIDDLE) > score(MIDDLE, False)


def test_repeated_words_and_silence_lower_the_score() -> None:
    assert score(Signals(-0.1, 0.01, 4.0, (0.9,))) < score(SURE)
    assert score(Signals(-0.1, 0.9, 1.1, (0.9,))) < score(SURE)
    assert score(Signals(-0.1, 0.01, 1.1, (0.9, 0.05))) < score(SURE)


def test_two_listeners_agreeing_is_ready_for_later() -> None:
    agree = Signals(-0.5, 0.2, 1.2, (0.5,), listeners_agree=1.0)
    disagree = Signals(-0.5, 0.2, 1.2, (0.5,), listeners_agree=0.0)
    assert score(agree) > score(MIDDLE) > score(disagree)


# ---------- checking against corrected calls ----------
def test_a_fit_makes_the_score_mean_what_it_says() -> None:
    rng = random.Random(7)  # noqa: S311 - made-up test numbers
    # A score that is too sure: it is right only (score - 0.3) of the time.
    pairs = [(s, rng.random() < s - 0.3) for s in (rng.uniform(0.3, 1) for _ in range(4000))]
    calibrated = fit(pairs)
    after = [(calibrated(s), right) for s, right in pairs]
    assert calibration_error(pairs) > 0.25 and calibration_error(after) < 0.05
    assert all(a <= b for a, b in zip(calibrated.values, calibrated.values[1:], strict=False))


def test_calibration_edges() -> None:
    assert calibration_error([]) == 0.0 and calibration_error([(1.0, True), (0.0, False)]) == 0.0
    assert calibration_error([(0.9, False)]) == pytest.approx(0.9)
    assert Calibration()(0.42) == 0.42
    step = fit([(0.2, False), (0.4, True), (0.6, False), (0.8, True)])
    assert step(0.1) == 0.0 and step(0.5) == 0.5 and step(0.99) == 1.0


# ---------- what Neha does ----------
def test_a_sure_call_goes_on_as_before() -> None:
    core = FakeCore()
    conversation = talk(core)
    said = hear(conversation, *((w, SURE) for w in (*START, "ward 72", *REST)), ("yes", SURE))
    assert "address" in said[1] and core.made and "REVIEW" not in conversation.transcript()


def test_a_middle_score_reads_the_ward_back_and_waits_for_yes() -> None:
    core = FakeCore()
    conversation = talk(core)
    said = hear(conversation, (START[0], SURE), ("ward 72", MIDDLE), ("maybe", SURE))
    assert "I heard ward 72" in said[1] and "yes or no" in said[2].lower()
    assert "address" in hear(conversation, ("yes", SURE))[0]
    assert conversation.card.ward_no == 72


def test_no_to_the_read_back_asks_for_the_ward_again() -> None:
    conversation = talk(FakeCore())
    said = hear(conversation, (START[0], SURE), ("ward 72", MIDDLE), ("no", SURE))
    assert "Which ward" in said[2] and conversation.card.ward_id is None


def test_a_middle_score_reads_the_number_back() -> None:
    conversation = talk(FakeCore())
    hear(conversation, (START[0], SURE), ("ward 72", SURE), (REST[0], SURE), (REST[1], SURE))
    # The whole complaint is read back after the number, so that is the check.
    assert "9 8 7 6 5 4 3 2 1 0" in hear(conversation, (REST[2], MIDDLE))[0]


def test_a_low_score_asks_once_more_then_marks_the_call() -> None:
    core = FakeCore()
    conversation = talk(core)
    said = hear(conversation, (START[0], SURE), ("ward 72", LOW))
    assert "say it again" in said[1] and conversation.card.ward_no is None
    assert "REVIEW" not in conversation.transcript()
    said = hear(conversation, ("ward 72", LOW))
    assert "I heard ward 72" in said[0]  # the second time she goes on, carefully
    assert conversation.transcript().splitlines()[-1].startswith("REVIEW: unsure hearing")


def test_an_unsure_yes_never_files_a_complaint() -> None:
    core = FakeCore()
    conversation = talk(core)
    hear(conversation, *((w, SURE) for w in (*START, "ward 72", *REST)))
    assert conversation.waiting
    for _ in range(3):
        assert "yes or no" in hear(conversation, ("yes", LOW))[0].lower()
    assert core.made == [] and "REVIEW" in conversation.transcript()
    hear(conversation, ("yes", SURE))
    assert len(core.made) == 1


def test_typed_words_have_no_score() -> None:
    core = FakeCore()
    conversation = talk(core)
    said = hear(conversation, *((w, None) for w in (*START, "ward 72")))
    assert "address" in said[1]


def test_an_unsure_consent_is_not_a_yes() -> None:
    conversation = talk(FakeCore())
    conversation.agreed = False
    assert "Do you agree" in hear(conversation, ("yes", LOW))[0] and not conversation.agreed
    hear(conversation, ("yes", SURE))
    assert conversation.agreed


def test_the_limits_can_be_changed() -> None:
    middle = score(MIDDLE)
    assert Limits(0.5, 0.2).step(middle) == "go" and Limits(0.99, 0.9).step(middle) == "again"
    conversation = talk(FakeCore())
    conversation.limits = Limits(0.5, 0.2)
    assert "address" in hear(conversation, (START[0], SURE), ("ward 72", MIDDLE))[1]


# ---------- the speech server says how sure it is ----------
def test_signals_from_the_speech_server() -> None:
    found = {
        "text": "ward 72",
        "segments": [{"avg_logprob": -0.3, "no_speech_prob": 0.1, "compression_ratio": 1.2}],
        "words": [{"word": "ward", "probability": 0.9}, {"word": "72", "probability": 0.4}],
    }
    assert signals_of(found) == Signals(-0.3, 0.1, 1.2, (0.9, 0.4), unsure_words=("72",))
    assert signals_of({"text": "x"}) is None
    assert signals_of({"text": "x", "segments": [{"avg_logprob": "x"}]}) is None

    def answer(request: httpx.Request) -> httpx.Response:
        assert b"verbose_json" in request.content
        return httpx.Response(200, json=found)

    async def work() -> tuple[tuple[str, Signals | None], tuple[str, Signals | None]]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as http:
            server = SpeechServer(http, "http://127.0.0.1:8002", "secret")
            return await listen(server, PIECE, "en"), await listen(Ear("light"), PIECE, "en")

    heard, plain = asyncio.run(work())
    assert heard == ("ward 72", signals_of(found)) and plain == ("light", None)


def test_both_listeners_hear_and_their_agreement_counts() -> None:
    found = {
        "text": "ward 72",
        "segments": [{"avg_logprob": -0.3, "no_speech_prob": 0.1, "compression_ratio": 1.2}],
        "words": [{"word": "ward", "probability": 0.9}, {"word": "72", "probability": 0.8}],
        "agreement": 0.5,
    }
    signals = signals_of(found)
    assert signals is not None and signals.listeners_agree == 0.5
    agreed = signals_of({**found, "agreement": 1.0})
    assert agreed is not None and score(agreed) > score(signals)
    asked: list[bytes] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request.content)
        return httpx.Response(200, json=found)

    async def work() -> tuple[str, Signals | None]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as http:
            server = SpeechServer(http, "http://127.0.0.1:8002", "secret")
            return await listen(server, PIECE, "hi", both=True)

    assert asyncio.run(work()) == ("ward 72", signals)
    assert b'name="ears"\r\n\r\nboth' in asked[0]


# ---------- unsure words are marked for the check list (JNN-055) ----------
def test_unsure_words_are_marked_in_the_transcript() -> None:
    assert marked("वार्ड नंबर बासठ।", ["बासठ"]) == "वार्ड नंबर [?बासठ।]"
    assert marked("ward 72", []) == "ward 72"
    conversation = talk(FakeCore())
    unsure = Signals(-0.1, 0.0, 1.0, (0.9, 0.3), unsure_words=("72",))
    hear(conversation, ("ward 72", unsure))
    assert "CALLER: ward [?72]" in conversation.transcript()


def test_a_call_where_the_listeners_disagree_goes_on_the_check_list() -> None:
    conversation = talk(FakeCore())
    hear(conversation, ("ward 72", Signals(-0.1, 0.0, 1.0, (0.9,), listeners_agree=0.9)))
    assert conversation.doubts.line() is None  # they agree: nothing to check
    hear(conversation, ("ward 72", Signals(-0.1, 0.0, 1.0, (0.9,), listeners_agree=0.2)))
    note = conversation.doubts.line()
    assert note is not None and note.startswith("REVIEW: unsure hearing")
    assert "listeners agree 0.20" in note


def test_the_second_listeners_words_are_kept_only_when_they_differ() -> None:
    conversation = talk(FakeCore())
    same = Signals(-0.1, 0.0, 1.0, (0.9,), listeners_agree=1.0, second_words="ward 72")
    hear(conversation, ("ward 72", same))
    assert "SECOND" not in conversation.transcript()
    other = Signals(-0.1, 0.0, 1.0, (0.9,), listeners_agree=0.5, second_words="ward 62")
    hear(conversation, ("ward 72", other))
    lines = conversation.transcript().splitlines()
    assert lines[lines.index("CALLER: ward 72", 1) + 1] == "SECOND: ward 62"
    found = {
        "text": "ward 72",
        "segments": [{"avg_logprob": -0.3, "no_speech_prob": 0.1, "compression_ratio": 1.2}],
        "agreement": 0.5,
        "second_text": "ward 62",
    }
    signals = signals_of(found)
    assert signals is not None and signals.second_words == "ward 62"
