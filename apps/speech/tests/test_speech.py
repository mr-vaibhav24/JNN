"""The speech server with made-up ears and a made-up voice. The models are not needed."""

import io
import wave
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from speech import measure, wav
from speech.ears import Hearing, Whisper, clean, compression, once, repeats, word_chances
from speech.gate import agreement
from speech.main import create_app
from speech.models import MODELS
from speech.settings import Settings
from speech.voice import pieces

KEY = {"authorization": "Bearer " + "k" * 32}
TONE = (np.sin(np.arange(16_000) / 20) * 0.5).astype(np.float32)


class Ear:
    def __init__(self) -> None:
        self.heard: list[tuple[int, str]] = []

    def listen(self, sound: wav.Sound, language: str) -> Hearing:
        self.heard.append((len(sound), language))
        return Hearing("वार्ड बहत्तर", -0.2, 0.01, 1.1, [("वार्ड", 0.9), ("बहत्तर", 0.7)])


class Mouth:
    def speak(self, words: str, voice: str, speed: float = 1.0) -> wav.Sound:
        return TONE[: len(words) * 100]


def client(key: str = "k" * 32) -> tuple[TestClient, Ear]:
    ear = Ear()
    settings = Settings(_env_file=None, speech_key=SecretStr(key))  # type: ignore[call-arg]
    return TestClient(create_app(settings, ear, Mouth())), ear


def send(http: TestClient, data: bytes, headers: dict[str, str] = KEY, **form: str) -> Any:
    files = {"file": ("a.wav", data, "audio/wav")}
    return http.post("/v1/audio/transcriptions", files=files, data=form, headers=headers)


def test_hearing() -> None:
    http, ear = client()
    answer = send(http, wav.write(TONE, 8_000), language="en")
    assert answer.json() == {"text": "वार्ड बहत्तर"}
    assert send(http, wav.write(TONE)).status_code == 200
    assert ear.heard == [(32_000, "en"), (16_000, "hi")]


def test_hearing_says_how_sure_it_is() -> None:
    http, _ = client()
    answer = send(http, wav.write(TONE), response_format="verbose_json").json()
    assert answer["text"] == "वार्ड बहत्तर" and answer["language"] == "hi"
    assert answer["segments"] == [
        {
            "text": "वार्ड बहत्तर",
            "avg_logprob": -0.2,
            "no_speech_prob": 0.01,
            "compression_ratio": 1.1,
        }
    ]
    assert answer["words"][1] == {"word": "बहत्तर", "probability": 0.7}
    assert send(http, wav.write(TONE), response_format="srt").status_code == 422


def test_speaking() -> None:
    http, _ = client()
    answer = http.post("/v1/audio/speech", json={"input": "नमस्ते"}, headers=KEY)
    with wave.open(io.BytesIO(answer.content)) as file:
        assert (file.getframerate(), file.getnchannels()) == (16_000, 1)
        assert file.getnframes() == 600


@pytest.mark.parametrize(
    "headers", [{}, {"authorization": "Bearer wrong"}, {"authorization": "Bearer "}]
)
def test_without_the_key_nothing_works(headers: dict[str, str]) -> None:
    http, ear = client()
    assert send(http, wav.write(TONE), headers).status_code == 401
    say = http.post("/v1/audio/speech", json={"input": "a"}, headers=headers)
    assert say.status_code == 401 and ear.heard == []
    empty, _ = client("")
    assert send(empty, wav.write(TONE), headers).status_code == 401
    health = http.get("/health").json()
    assert health["status"] == "ok" and health["voice"] == "kokoro"
    assert health["hearing"] in {"whisper-turbo", "whisper-small"}
    assert http.get("/docs").status_code == 404 and http.get("/openapi.json").status_code == 404


def stereo(rate: int, width: int, channels: int) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(channels)
        file.setsampwidth(width)
        file.setframerate(rate)
        file.writeframes(bytes(width * channels * 100))
    return out.getvalue()


@pytest.mark.parametrize(
    "data",
    [
        b"", b"RIFF", b"\x00" * 500, wav.write(np.zeros(16_000 * 36, dtype=np.float32)),
        stereo(16_000, 1, 1), stereo(16_000, 2, 3), stereo(4_000, 2, 1), stereo(96_000, 2, 1),
    ],
)  # fmt: skip
def test_bad_sound_is_refused(data: bytes) -> None:
    http, ear = client()
    assert send(http, data).status_code == 422 and ear.heard == []


def test_two_voices_become_one() -> None:
    assert len(wav.read(stereo(16_000, 2, 2))) == 100


def test_too_much_is_refused() -> None:
    http, _ = client()
    assert send(http, bytes(4_100_000)).status_code == 413
    for body in ({"input": ""}, {"input": "a" * 1001}, {"input": "a", "voice": "../x"}):
        assert http.post("/v1/audio/speech", json=body, headers=KEY).status_code == 422
    assert send(http, wav.write(TONE), language="fr").status_code == 422


@pytest.mark.parametrize(("old", "new"), [(24_000, 16_000), (8_000, 16_000), (16_000, 8_000)])
def test_changing_the_rate_keeps_the_tone(old: int, new: int) -> None:
    tone = np.sin(2 * np.pi * 440 * np.arange(old) / old).astype(np.float32)
    changed = wav.change_rate(tone, old, new)
    wanted = np.sin(2 * np.pi * 440 * np.arange(new) / new)
    assert abs(len(changed) - new) <= 1
    assert np.abs(changed[200:-200] - wanted[: len(changed)][200:-200]).max() < 0.05


def test_a_lower_rate_has_no_false_tones() -> None:
    high = np.sin(2 * np.pi * 11_000 * np.arange(24_000) / 24_000).astype(np.float32)
    assert np.abs(wav.change_rate(high, 24_000, 16_000)[100:-100]).max() < 0.1


def test_sentences() -> None:
    assert pieces("नमस्ते।  क्या हाल है? ठीक।") == ["नमस्ते।", "क्या हाल है?", "ठीक।"]
    assert pieces("  ") == []


def test_repeated_and_invented_words() -> None:
    assert repeats("नहीं गलत है, " * 10) and not repeats("नहीं गलत है। नहीं गलत है।")
    assert not repeats("मकान नंबर पैंतालीस, गली नंबर तीन, शिव मंदिर के पास, मानसरोवर, जयपुर")
    assert clean("Thanks for watching!") == "" and clean("वार्ड बहत्तर") == "वार्ड बहत्तर"


class FakeWhisper:
    """Repeats itself when it gets less than 30 seconds."""

    def __init__(self, loops: bool, sure: bool = True) -> None:
        self.sizes: list[int] = []
        self.loops, self.sure = loops, sure
        self.model = self

    def feature_extractor(self, sound: wav.Sound) -> Any:
        self.sizes.append(len(sound) // 16_000)
        return np.zeros((128, len(sound) // 160 + 1), dtype=np.float32)

    def encode(self, features: Any, to_cpu: bool) -> str:
        return "encoded"

    def generate(self, *_: Any, **__: Any) -> list[Any]:
        ids = list(range(500 if self.loops and self.sizes[-1] < 30 else 3))
        no_speech, score = (0.0, -0.1) if self.sure else (0.9, -1.5)
        return [SimpleNamespace(sequences_ids=[ids], scores=[score], no_speech_prob=no_speech)]


class FakeWords:
    sot_prev, no_timestamps, sot_sequence = 1, 2, (3, 4)

    def encode(self, words: str) -> list[int]:
        return [5]

    def decode(self, ids: list[int]) -> str:
        return "हाँ " * (50 if len(ids) > 3 else 1)


def whisper(fake: FakeWhisper, speech: bool = True) -> Whisper:
    made = Whisper.__new__(Whisper)
    made._least, made._model, made._words = 10, fake, {"hi": FakeWords(), "en": FakeWords()}
    made._fix_places = True
    made._has_speech = lambda _: [{"start": 0}] if speech else []
    return made


def test_a_short_piece_is_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeWhisper(loops=False)
    assert whisper(fake).hear(TONE, "hi") == "हाँ" and fake.sizes == [10]


def test_repeated_words_are_tried_again_with_all_30_seconds() -> None:
    fake = FakeWhisper(loops=True)
    assert whisper(fake).hear(TONE, "hi") == "हाँ" and fake.sizes == [10, 30]


def test_silence_and_noise_give_no_words() -> None:
    fake = FakeWhisper(loops=False, sure=False)
    assert whisper(fake).hear(TONE, "hi") == ""
    assert whisper(fake, speech=False).hear(TONE, "hi") == ""
    assert whisper(fake).hear(TONE[:1000], "hi") == "" and fake.sizes == [10]


def test_model_versions_are_fixed() -> None:
    assert all(len(m.version) == 40 and int(m.version, 16) for m in MODELS.values())


def test_counting_wrong_words() -> None:
    assert measure.wrong_words(["a", "b", "c"], ["a", "x", "c", "d"]) == 2
    assert measure.plain("हाँ जी, सही है।") == ["हाँ", "जी", "सही", "है"]
    assert len(measure.phone_line(TONE, 1)) == len(TONE)


@pytest.mark.parametrize(
    ("said", "words"),
    [
        ("Ward number seventy-two. Ward number seventy-two. Ward", "Ward number seventy-two."),
        ("Yes. Yes. Yes.", "Yes."),
        ("वार्ड बहत्तर। वार्ड बहत्तर।", "वार्ड बहत्तर।"),
        ("9. 9. 9.", "9. 9. 9."),
        ("Yes. No.", "Yes. No."),
        ("The light is off. The road is bad. The light is off.",) * 2,
        ("", ""),
    ],
)
def test_one_copy_is_kept(said: str, words: str) -> None:
    assert once(said) == words


class Pieces:
    """Token 0 is " वार्ड", 1 is " बह", 2 is "त्तर"."""

    TEXT = (" वार्ड", " बह", "त्तर")

    def decode(self, ids: list[int]) -> str:
        return "".join(self.TEXT[i] for i in ids)


def test_each_word_gets_a_chance() -> None:
    sure, unsure = [9.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    words = word_chances(Pieces(), [0, 1, 2], [[sure, [0.0, 9.0, 0.0], unsure]])
    assert [w for w, _ in words] == ["वार्ड", "बहत्तर"]
    assert words[0][1] > 0.99 and abs(words[1][1] - 1 / 3) < 0.01  # the least sure piece
    assert word_chances(Pieces(), [0, 1], None) == []
    assert word_chances(Pieces(), [0, 1], [[sure]]) == []


def test_listening_gives_whispers_own_certainty() -> None:
    heard = whisper(FakeWhisper(loops=False)).listen(TONE, "hi")
    assert heard.text == "हाँ" and heard.avg_logprob == pytest.approx(-0.075)
    assert heard.no_speech_prob == 0.0 and heard.words == []
    assert whisper(FakeWhisper(loops=False), speech=False).listen(TONE, "hi").no_speech_prob == 1
    assert compression("") == 1.0 and compression("नहीं गलत है, " * 10) > 2.4


def test_a_trial_model_hears_only_when_asked() -> None:
    http, ear = client()
    assert send(http, wav.write(TONE), ears="trial").json() == {"detail": "no_trial"}
    assert http.get("/health").json()["trial"] is None
    main, trial = Ear(), Ear()
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None, speech_key=SecretStr("k" * 32), speech_trial="whisper-small"
    )
    http = TestClient(create_app(settings, main, Mouth(), trial))
    assert http.get("/health").json()["trial"] == "whisper-small"
    assert send(http, wav.write(TONE), ears="trial").status_code == 200
    assert send(http, wav.write(TONE)).status_code == 200
    assert len(main.heard) == 1 and len(trial.heard) == 1
    assert send(http, wav.write(TONE), ears="other").status_code == 422


class OtherEar(Ear):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.text = text

    def listen(self, sound: wav.Sound, language: str) -> Hearing:
        self.heard.append((len(sound), language))
        return Hearing(self.text)


def test_both_listeners_hear_and_their_agreement_is_given() -> None:
    http, _ = client()
    assert send(http, wav.write(TONE), ears="both").json() == {"detail": "no_trial"}
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None, speech_key=SecretStr("k" * 32), speech_trial="indic-conformer"
    )
    main, trial = Ear(), OtherEar("वार्ड बासठ")
    http = TestClient(create_app(settings, main, Mouth(), trial))
    found = send(http, wav.write(TONE), ears="both", response_format="verbose_json").json()
    assert found["text"] == "वार्ड बहत्तर" and found["words"][1]["word"] == "बहत्तर"  # the main one
    assert found["agreement"] == 0.667  # 72 and 62: one of three pieces (ward, 7 or 6, 2) differs
    assert found["second_text"] == "वार्ड बासठ"
    assert len(main.heard) == 1 and len(trial.heard) == 1
    plain = send(http, wav.write(TONE)).json()
    assert plain == {"text": "वार्ड बहत्तर"}  # without "both" there is no agreement


def test_agreement_does_not_care_which_letters_english_words_are_in() -> None:
    assert agreement("मेरे घर के पास street light off है", "मेरे घर के पास स्ट्रीट लाइट ऑफ है") == 1
    assert agreement("", "") == 1
    assert agreement("हाँ", "नहीं") == 0


def test_agreement_does_not_care_if_numbers_are_in_words_or_digits() -> None:
    assert agreement("वार्ड बासठ में लाइट", "वार्ड 62 में लाइट") == 1
    assert agreement("नंबर नौ आठ सात छह पांच चार तीन दो एक शून्य", "नंबर 98765 43210") == 1
    assert agreement("ward seventy two", "वार्ड बहत्तर") == 1
    assert agreement("ward सेवेंटी टू", "ward 72") == 1
    assert agreement("double nine", "99") == agreement("अड़तीस", "३८") == 1
    # a wrong digit still counts, once for each wrong digit
    assert agreement("नंबर 98765 43210", "नंबर 98765 43211") == pytest.approx(10 / 11)
    assert agreement("वार्ड बासठ", "वार्ड बावन") == pytest.approx(2 / 3)


def test_a_telephone_file_has_8000_numbers_a_second() -> None:
    import io
    import wave as wave_file

    from speech.say import for_phone

    one_second = np.zeros(16_000, dtype=np.float32)
    with wave_file.open(io.BytesIO(for_phone(one_second))) as made:
        assert (made.getframerate(), made.getnchannels(), made.getsampwidth()) == (8_000, 1, 2)
        assert made.getnframes() == 8_000
