"""Comparing outside companies with our own models (JNN-069): made-up keys, no real calls out."""

import asyncio
import base64
import io
import json
import time
import wave
from pathlib import Path
from typing import Any

import httpx
from fastapi.testclient import TestClient

from agent.companies import Companies
from agent.compare import SENTENCES, Comparison, in_hindi, wrong_share
from agent.main import Service, create_app
from agent.neha import Reply
from agent.speech import SpeechError
from agent.tools import Company, Language
from agent.turns import RATE

KEY = "TEST-key-" + "k" * 20  # made up
NEHA_KEY = "TEST-neha-" + "n" * 20  # made up
SARVAM_SOUND = b"\x02\x00" * 800
SENTENCE = SENTENCES[0]


class OurVoice:
    async def speak(self, words: str, language: Language) -> bytes:
        return words.encode()


class OurEars:
    """Hears our voice perfectly, and Sarvam's voice with one word wrong."""

    async def hear(self, sound: bytes, language: Language) -> str:
        if sound == SARVAM_SOUND:
            return SENTENCE.replace("गली", "गाली")
        return sound.decode()


class OurModel:
    async def ask(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply:
        assert messages[0]["role"] == "system" and messages[-1]["content"] in SENTENCES
        return Reply("अच्छा जी, यह किस मोहल्ले में है?")


def wav() -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(SARVAM_SOUND)
    return out.getvalue()


def outside(seen: list[str]) -> httpx.AsyncClient:
    def reply(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/speech-to-text":
            return httpx.Response(200, json={"transcript": "कुछ और ही सुना"})
        if request.url.path == "/text-to-speech":
            return httpx.Response(200, json={"audios": [base64.b64encode(wav()).decode()]})
        if request.url.host == "api.groq.com":
            call = {"id": "1", "function": {"name": "delete_everything", "arguments": "{}"}}
            return httpx.Response(200, json={"choices": [{"message": {"tool_calls": [call]}}]})
        return httpx.Response(500)  # Sarvam's thinking is down

    return httpx.AsyncClient(transport=httpx.MockTransport(reply))


def chosen() -> list[Company]:
    return [
        Company(part="ears", company="sarvam", key=KEY, model="saaras:v4"),
        Company(part="voice", company="sarvam", key=KEY, model="bulbul:v3", speaker="priya"),
        Company(part="brain", company="groq", key=KEY, model="llama"),
        Company(part="brain", company="sarvam", key=KEY, model="sarvam-m"),
    ]


def comparison(seen: list[str]) -> Comparison:
    companies = Companies(outside(seen))
    return Comparison(OurEars(), OurVoice(), OurModel(), companies, (SENTENCE, SENTENCES[1]))


def test_every_company_with_a_key_is_compared_with_ours() -> None:
    seen: list[str] = []
    rows = asyncio.run(comparison(seen).compare(chosen()))
    found = {(r.part, r.who): r for r in rows}
    assert [r.part for r in rows] == ["ears", "ears", "voice", "voice", "brain", "brain", "brain"]

    assert found["ears", "ours"].wrong_words == 0 and found["ears", "ours"].tried == 2
    assert found["ears", "sarvam"].wrong_words == 1.0  # it heard something else
    assert found["voice", "ours"].wrong_words == 0
    sarvam_voice = found["voice", "sarvam"]
    assert sarvam_voice.wrong_words is not None and 0 < sarvam_voice.wrong_words < 1
    assert sarvam_voice.seconds is not None and sarvam_voice.name == "Sarvam AI"

    ours = found["brain", "ours"]
    assert (ours.hindi, ours.own_tools, ours.failed) == (2, 2, 0)
    groq = found["brain", "groq"]
    assert (groq.hindi, groq.own_tools) == (0, 0)  # a tool that Neha does not have
    assert groq.examples[0].tools == ["delete_everything"]
    sarvam = found["brain", "sarvam"]
    assert (sarvam.failed, sarvam.seconds, sarvam.note) == (2, None, "failed: status 500")
    assert KEY not in json.dumps([r.note for r in rows])


def test_without_a_speech_server_only_thinking_is_compared() -> None:
    plain = Comparison(None, None, None, None)
    rows = asyncio.run(plain.compare([]))
    assert [(r.part, r.who) for r in rows] == [("brain", "ours")]
    assert "JNN_LLM_URL" in rows[0].note and "JNN_SPEECH_URL" in plain.report.note


def test_a_voice_that_fails_gives_no_sounds_to_hear() -> None:
    class Broken:
        async def speak(self, words: str, language: Language) -> bytes:
            raise SpeechError("status 503")

    rows = asyncio.run(Comparison(OurEars(), Broken(), None, None, (SENTENCE,)).compare([]))
    voice, ears = rows[1], rows[0]
    assert (voice.part, voice.failed, voice.note) == ("voice", 1, "failed: status 503")
    assert (ears.part, ears.tried, ears.note) == ("ears", 0, "our voice made no test sounds")


def test_counting() -> None:
    assert wrong_share([("मेरी गली, की लाइट।", "मेरी गाली की लाइट")]) == 0.25
    assert wrong_share([]) is None
    # English letters for an English word are right; a wrong sound is still wrong
    said = "नाली ओवरफ्लो हो रही है, स्ट्रीट लाइट बंद है।"
    assert wrong_share([(said, "नाली Overflow हो रही है street light बंद है")]) == 0
    assert wrong_share([(said, "नाली ओवरअप्लो हो रही है street light बंद है")]) == 0.111
    assert in_hindi("अच्छा जी, वार्ड number?") and not in_hindi("Which ward, जी?")
    assert not in_hindi("")
    assert len(SENTENCES) == 10 and all(in_hindi(s) for s in SENTENCES)


def test_only_the_core_server_starts_a_comparison() -> None:
    seen: list[str] = []
    service = Service(None, OurModel(), OurEars(), OurVoice(), companies=Companies(outside(seen)))
    with TestClient(create_app(service, compare_key=NEHA_KEY)) as client:
        assert client.get("/compare").status_code == 401
        wrong = {"Authorization": "Bearer TEST-wrong"}
        assert client.post("/compare", json={}, headers=wrong).status_code == 401

        right = {"Authorization": f"Bearer {NEHA_KEY}"}
        body = {"companies": [c.model_dump() for c in chosen()[:1]]}
        started = client.post("/compare", json=body, headers=right)
        assert started.status_code == 202 and started.json()["started"] is True
        report: dict[str, Any] = {}
        for _ in range(100):
            report = client.get("/compare", headers=right).json()
            if report["state"] != "running":
                break
            time.sleep(0.05)
        assert report["state"] == "done" and report["sentences"] == 10
        assert {(r["part"], r["who"]) for r in report["rows"]} == {
            ("ears", "ours"), ("ears", "sarvam"), ("voice", "ours"), ("brain", "ours"),
        }  # fmt: skip
        assert KEY not in json.dumps(report)
    assert seen.count("/speech-to-text") == 10


def test_no_key_means_no_comparison() -> None:
    with TestClient(create_app(Service(None), compare_key="")) as client:
        assert (
            client.post("/compare", json={}, headers={"Authorization": "Bearer "}).status_code
            == 401
        )


def test_the_owners_recordings_are_heard_by_every_company() -> None:
    seen: list[str] = []
    recorded = {1: SENTENCE.encode(), 7: b"ignored: the comparison has two sentences here"}
    rows = asyncio.run(comparison(seen).compare(chosen(), recorded))
    owner = [r for r in rows if r.sounds == "owner"]
    assert [(r.part, r.who, r.tried) for r in owner] == [("ears", "ours", 1), ("ears", "sarvam", 1)]
    assert owner[0].wrong_words == 0 and owner[1].wrong_words == 1.0
    assert [r.sounds for r in rows[:4]] == ["computer", "computer", "owner", "owner"]


def test_counting_against_what_the_owner_really_said() -> None:
    spoken = "यार " + SENTENCE  # people add words when they speak
    recorded = {1: spoken.encode()}
    as_written = asyncio.run(comparison([]).compare([], recorded))
    owner = [r for r in as_written if r.sounds == "owner"]
    assert owner[0].wrong_words is not None and owner[0].wrong_words > 0
    really = asyncio.run(comparison([]).compare([], recorded, {1: spoken}))
    owner = [r for r in really if r.sounds == "owner"]
    assert owner[0].wrong_words == 0 and owner[0].examples[0].sentence == spoken


def test_neha_takes_the_recordings_from_the_core_server() -> None:
    service = Service(None, None, OurEars(), OurVoice(), companies=Companies(outside([])))
    right = {"Authorization": f"Bearer {NEHA_KEY}"}
    spoken = "भैया " + SENTENCES[2]
    sound = base64.b64encode(spoken.encode()).decode()
    with TestClient(create_app(service, compare_key=NEHA_KEY)) as client:
        bad = {"recordings": [{"number": 3, "sound": "not base64!"}]}
        assert client.post("/compare", json=bad, headers=right).status_code == 422
        eleven = {"recordings": [{"number": 11, "sound": sound}]}
        assert client.post("/compare", json=eleven, headers=right).status_code == 422
        too_long = {"recordings": [{"number": 3, "sound": sound, "said": "क" * 301}]}
        assert client.post("/compare", json=too_long, headers=right).status_code == 422
        body = {"recordings": [{"number": 3, "sound": sound, "said": spoken}]}
        assert client.post("/compare", json=body, headers=right).status_code == 202
        report: dict[str, Any] = {}
        for _ in range(100):
            report = client.get("/compare", headers=right).json()
            if report["state"] != "running":
                break
            time.sleep(0.05)
    owner = [r for r in report["rows"] if r["sounds"] == "owner"]
    assert len(owner) == 1 and owner[0]["examples"][0]["sentence"] == spoken
    assert owner[0]["wrong_words"] == 0


def test_the_web_page_shows_the_same_sentences() -> None:
    page = Path(__file__).parents[2] / "web" / "src" / "lib" / "test-sentences.ts"
    shown = page.read_text(encoding="utf-8")
    assert all(f'"{s}"' in shown for s in SENTENCES)
