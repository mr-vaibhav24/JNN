"""Outside companies for Neha's brain, ears or voice (JNN-069): Sarvam AI and Groq.

Only on the test site with made-up callers (owner's choice, 8 December 2026). The core server
sends the companies switched on with each new call, and never on the live site. Neha's three tools
stay the same whoever thinks for her. Keys and callers' words are never written to a log.
"""

import base64

import httpx

from agent.llm import ModelServer
from agent.speech import SpeechError, from_wav, to_wav
from agent.tools import Company, Language
from agent.turns import RATE

SARVAM = "https://api.sarvam.ai"
GROQ = "https://api.groq.com/openai/v1"
LANGUAGE_CODE: dict[Language, str] = {"hi": "hi-IN", "en": "en-IN"}
MOST_BYTES = 4_000_000  # far more than one sentence of speech


class SarvamEars:
    """Sarvam's speech to text (saaras), one piece of the call at a time."""

    def __init__(self, client: httpx.AsyncClient, key: str, model: str) -> None:
        self._client, self._model = client, model or "saaras:v4"
        self._headers = {"api-subscription-key": key}

    async def hear(self, sound: bytes, language: Language) -> str:
        try:
            answer = await self._client.post(
                f"{SARVAM}/speech-to-text",
                headers=self._headers,
                files={"file": ("call.wav", to_wav(sound), "audio/wav")},
                data={"model": self._model, "language_code": LANGUAGE_CODE[language]},
            )
            if not answer.is_success:
                raise SpeechError(f"status {answer.status_code}")
            return str(answer.json()["transcript"])
        except httpx.HTTPError as error:
            raise SpeechError(type(error).__name__) from None
        except (KeyError, TypeError, ValueError):
            raise SpeechError("bad answer") from None


class SarvamVoice:
    """Sarvam's text to speech (bulbul). Sentences said before are kept, so they come at once."""

    def __init__(self, client: httpx.AsyncClient, key: str, model: str, speaker: str) -> None:
        self._client = client
        self._model, self._speaker = model or "bulbul:v3", speaker or "priya"
        self._headers = {"api-subscription-key": key}
        self._kept: dict[tuple[Language, str], bytes] = {}

    async def speak(self, words: str, language: Language) -> bytes:
        kept = self._kept.get((language, words))
        if kept is not None:
            return kept
        body = {
            "text": words[:2500],
            "language_code": LANGUAGE_CODE[language],
            "model": self._model,
            "speaker": self._speaker,
            "speech_sample_rate": RATE,
            "output_audio_codec": "wav",
        }
        try:
            answer = await self._client.post(
                f"{SARVAM}/text-to-speech", headers=self._headers, json=body
            )
            if not answer.is_success or len(answer.content) > MOST_BYTES:
                raise SpeechError(f"status {answer.status_code}")
            sound = from_wav(base64.b64decode(answer.json()["audios"][0], validate=True))
        except httpx.HTTPError as error:
            raise SpeechError(type(error).__name__) from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise SpeechError("bad answer") from None
        if len(self._kept) < 500:
            self._kept[(language, words)] = sound
        return sound


def brain(client: httpx.AsyncClient, choice: Company) -> ModelServer:
    if choice.company == "groq":
        return ModelServer(client, GROQ, choice.model, choice.key)
    return ModelServer(
        client, f"{SARVAM}/v2", choice.model, headers={"api-subscription-key": choice.key}
    )


class Companies:
    """Makes each company's helper once, so what it keeps (spoken sentences) is shared by calls."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client
        self._made: dict[tuple[str, ...], object] = {}

    def _get(self, choice: Company) -> object:
        name = (choice.part, choice.company, choice.key, choice.model, choice.speaker)
        made = self._made.get(name)
        if made is None:
            if len(self._made) > 20:  # old keys and settings are forgotten
                self._made.clear()
            if choice.part == "brain":
                made = brain(self._client, choice)
            elif choice.part == "ears":
                made = SarvamEars(self._client, choice.key, choice.model)
            else:
                made = SarvamVoice(self._client, choice.key, choice.model, choice.speaker)
            self._made[name] = made
        return made

    def ears(self, chosen: list[Company]) -> SarvamEars | None:
        for c in chosen:
            if c.part == "ears" and c.company == "sarvam":
                found = self._get(c)
                assert isinstance(found, SarvamEars)  # noqa: S101 made above for this part
                return found
        return None

    def voice(self, chosen: list[Company]) -> SarvamVoice | None:
        for c in chosen:
            if c.part == "voice" and c.company == "sarvam":
                found = self._get(c)
                assert isinstance(found, SarvamVoice)  # noqa: S101 made above for this part
                return found
        return None

    def brain(self, chosen: list[Company]) -> ModelServer | None:
        for c in chosen:
            if c.part == "brain":
                found = self._get(c)
                assert isinstance(found, ModelServer)  # noqa: S101 made above for this part
                return found
        return None
