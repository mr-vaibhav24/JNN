"""The voice server with a made-up voice. The model is not needed."""

import io
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from voice import sound
from voice.main import create_app
from voice.settings import Settings
from voice.tone import describe, mood

KEY = {"authorization": "Bearer " + "k" * 32}


class Mouth:
    def __init__(self) -> None:
        self.said: list[tuple[str, str]] = []

    def speak(self, words: str, language: str) -> sound.Sound:
        self.said.append((words, language))
        return (np.sin(np.arange(len(words) * 100) / 20) * 0.5).astype(np.float32)


def client() -> tuple[TestClient, Mouth]:
    mouth = Mouth()
    app = create_app(Settings(speech_key=SecretStr("k" * 32)), mouth)
    return TestClient(app), mouth


def test_speaks_a_wav_neha_can_play() -> None:
    api, mouth = client()
    answer = api.post(
        "/v1/audio/speech", headers=KEY, json={"input": "नमस्ते जी!", "voice": "hf_alpha"}
    )
    assert answer.status_code == 200
    with wave.open(io.BytesIO(answer.content)) as file:
        assert (file.getnchannels(), file.getsampwidth(), file.getframerate()) == (1, 2, 16_000)
    assert mouth.said == [("नमस्ते जी!", "hi")]
    api.post("/v1/audio/speech", headers=KEY, json={"input": "Hello", "voice": "af_heart"})
    assert mouth.said[-1] == ("Hello", "en")


def test_only_with_the_key_and_known_voices() -> None:
    api, mouth = client()
    body = {"input": "नमस्ते", "voice": "hf_alpha"}
    assert api.post("/v1/audio/speech", json=body).status_code == 401
    wrong = {"authorization": "Bearer " + "x" * 32}
    assert api.post("/v1/audio/speech", headers=wrong, json=body).status_code == 401
    bad = {"input": "नमस्ते", "voice": "someone"}
    assert api.post("/v1/audio/speech", headers=KEY, json=bad).status_code == 422
    assert api.post("/v1/audio/speech", headers=KEY, json={"input": ""}).status_code == 422
    assert mouth.said == []
    with pytest.raises(ValueError, match="32"):
        create_app(Settings(speech_key=SecretStr("short")), Mouth())


@pytest.mark.parametrize(
    ("sentence", "feeling"),
    [
        ("आपका शुभ नाम क्या है?", "curious"),
        ("माफ़ कीजिए, मैं ठीक से समझ नहीं पाई।", "apologetic"),
        ("ओह, यह तो परेशानी वाली बात है।", "apologetic"),
        ("धन्यवाद, रमेश जी।", "cheerful"),
        ("शिकायत नंबर है J N N 0 0 1 2 1 3 0।", "number"),
        ("मैंने सुना: मोबाइल 9 8 7 6 5 4 3 2 1 0।", "number"),
        ("जी, ठीक है।", "calm"),
    ],
)
def test_each_sentence_gets_its_own_feeling(sentence: str, feeling: str) -> None:
    assert feeling in mood(sentence)
    told = describe(sentence, "Divya")
    assert told.startswith("Divya speaks") and sentence not in told  # never the caller's words


def test_lower_rate_and_sentences() -> None:
    tone = np.sin(np.arange(44_100) / 10).astype(np.float32)
    assert len(sound.change_rate(tone, 44_100, 16_000)) == 16_000
    assert sound.pieces("नमस्ते जी!  क्या  परेशानी है? बताइए।") == [
        "नमस्ते जी!",
        "क्या परेशानी है?",
        "बताइए।",
    ]


def test_numbers_and_letters_are_read_as_hindi_words() -> None:
    said = sound.readable("शिकायत नंबर है J N N 0 0 1 2।", "hi")
    assert said == "शिकायत नंबर है जे एन एन शून्य शून्य एक दो।"
    assert sound.readable("Ward 72.", "en") == "Ward 72."


class FakeTorch:
    float32, float16, bfloat16 = "float32", "float16", "bfloat16"

    def __init__(self, bf16: bool) -> None:
        self.cuda = type("Cuda", (), {"is_bf16_supported": staticmethod(lambda: bf16)})


@pytest.mark.parametrize(
    ("device", "chosen", "bf16", "used"),
    [
        ("cpu", "auto", True, "float32"),  # the CPU is always full size
        ("cpu", "bfloat16", True, "float32"),
        ("cuda", "auto", True, "bfloat16"),  # L4, A10 and newer
        ("cuda", "auto", False, "float16"),  # T4
        ("cuda", "float32", True, "float32"),
        ("cuda", "float16", True, "float16"),
    ],
)
def test_number_size_fits_the_card(device: str, chosen: str, bf16: bool, used: str) -> None:
    from voice.parler import precision

    settings = Settings(voice_device=device, voice_precision=chosen)  # type: ignore[arg-type]
    assert precision(FakeTorch(bf16), settings) == used
