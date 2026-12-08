"""Outside companies (JNN-069): Sarvam AI and Groq, with made-up keys and no real calls out."""

import asyncio
import base64
import io
import json
import wave
from typing import Any

import httpx
import pytest

from agent.companies import Companies, SarvamEars, SarvamVoice
from agent.llm import ModelServer
from agent.main import Service
from agent.speech import SpeechError
from agent.tools import Company, Started
from agent.turns import RATE

KEY = "TEST-key-" + "k" * 20  # made up
SOUND = b"\x01\x00" * 1600


def wav(rate: int = RATE) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(SOUND)
    return out.getvalue()


def fake(seen: list[httpx.Request], answer: Any, status: int = 200) -> httpx.AsyncClient:
    def reply(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=answer)

    return httpx.AsyncClient(transport=httpx.MockTransport(reply))


def test_sarvam_hears_in_hindi() -> None:
    seen: list[httpx.Request] = []
    ears = SarvamEars(fake(seen, {"transcript": "मेरी गली की लाइट बंद है"}), KEY, "saaras:v4")
    assert asyncio.run(ears.hear(SOUND, "hi")) == "मेरी गली की लाइट बंद है"
    sent = seen[0]
    assert str(sent.url) == "https://api.sarvam.ai/speech-to-text"
    assert sent.headers["api-subscription-key"] == KEY
    body = sent.read()
    assert b'name="language_code"\r\n\r\nhi-IN' in body and b"saaras:v4" in body


def test_sarvam_speaks_and_keeps_what_it_said() -> None:
    seen: list[httpx.Request] = []
    voice = SarvamVoice(fake(seen, {"audios": [base64.b64encode(wav()).decode()]}), KEY, "", "")
    assert asyncio.run(voice.speak("नमस्ते जी!", "hi")) == SOUND
    assert asyncio.run(voice.speak("नमस्ते जी!", "hi")) == SOUND
    assert len(seen) == 1  # the second time it was kept
    sent = json.loads(seen[0].read())
    assert sent["language_code"] == "hi-IN" and sent["speaker"] == "priya"
    assert sent["model"] == "bulbul:v3" and sent["speech_sample_rate"] == RATE


@pytest.mark.parametrize(
    ("answer", "status"),
    [({"audios": [base64.b64encode(wav(8000)).decode()]}, 200), ({}, 200), ({"x": 1}, 403)],
)
def test_a_bad_sarvam_answer_is_a_speech_error(answer: Any, status: int) -> None:
    voice = SarvamVoice(fake([], answer, status), KEY, "", "")
    with pytest.raises(SpeechError):
        asyncio.run(voice.speak("नमस्ते", "hi"))


def test_the_key_never_shows_in_a_log() -> None:
    company = Company(part="brain", company="groq", key=KEY, model="m")
    assert KEY not in repr(company) and KEY not in str(company)
    started = Started.model_validate(
        {"id": "00000000-0000-0000-0000-000000000001", "companies": [company.model_dump()]}
    )
    assert KEY not in repr(started)


def test_groq_and_sarvam_think_with_the_same_tools() -> None:
    seen: list[httpx.Request] = []
    answer = {"choices": [{"message": {"content": "जी, बताइए।"}}]}
    made = Companies(fake(seen, answer))
    for company, url, header in [
        (
            "groq",
            "https://api.groq.com/openai/v1/chat/completions",
            ("authorization", f"Bearer {KEY}"),
        ),
        ("sarvam", "https://api.sarvam.ai/v2/chat/completions", ("api-subscription-key", KEY)),
    ]:
        brain = made.brain([Company(part="brain", company=company, key=KEY, model="m")])  # type: ignore[arg-type]
        assert isinstance(brain, ModelServer)
        reply = asyncio.run(
            brain.ask([{"role": "user", "content": "नमस्ते"}], [{"type": "function"}])
        )
        assert reply.words == "जी, बताइए।"
        assert str(seen[-1].url) == url and seen[-1].headers[header[0]] == header[1]
        assert json.loads(seen[-1].read())["tools"] == [{"type": "function"}]


def test_a_call_uses_the_companies_switched_on() -> None:
    ours_ears, ours_voice = (
        SarvamEars(httpx.AsyncClient(), KEY, ""),
        SarvamVoice(httpx.AsyncClient(), KEY, "", ""),
    )
    service = Service(
        None, None, ours_ears, ours_voice, second_listener="after",
        companies=Companies(httpx.AsyncClient()),
    )  # fmt: skip
    assert service.for_call([]) is service
    chosen = [
        Company(part="ears", company="sarvam", key=KEY),
        Company(part="voice", company="sarvam", key=KEY, speaker="ritu"),
    ]
    call = service.for_call(chosen)
    assert isinstance(call.ears, SarvamEars) and isinstance(call.voice, SarvamVoice)
    assert call.model is None and call.second_listener == "off"
    assert service.ears is ours_ears and service.second_listener == "after"  # unchanged
    again = service.for_call(chosen)
    assert again.voice is call.voice  # made once, so spoken sentences are shared
    only_voice = service.for_call(chosen[1:])
    assert only_voice.ears is ours_ears and only_voice.second_listener == "after"
    # Without the helper (tests, or Neha built by hand) companies are ignored.
    assert Service(None).for_call(chosen).ears is None
