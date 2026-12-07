"""Connection to our own speech server (apps/speech): hearing and speaking (JNN-029).

Callers' voices and words may only go to our own server, never to a free public one.
"""

import asyncio
import io
import logging
import re
import wave
from typing import Any, Literal

import httpx

from agent.llm import checked
from agent.neha import SAY
from agent.sure import UNSURE_WORD, Signals
from agent.tools import Language
from agent.turns import RATE

log = logging.getLogger("uvicorn.error")
VOICES: dict[Language, str] = {"hi": "hf_alpha", "en": "af_heart"}
MOST_BYTES = 8_000_000


class SpeechError(Exception):
    """Holds only a short code, never the caller's words."""


def sentences(words: str) -> list[str]:
    """Neha starts to speak after the first sentence is ready, not after all of them."""
    parts = re.split(r"(?<=[।.?!])\s+", re.sub(r"\s+", " ", words).strip())
    return [p for p in parts if p]


# Neha's fixed sentences. Only these are kept, so nothing about a caller is.
FIXED: dict[Language, list[str]] = {
    language: sorted(
        {
            s
            for said in texts.values()
            for words in (said if isinstance(said, tuple) else (said,))
            for s in sentences(words)
            if "{" not in s and "}" not in s
        }
    )
    for language, texts in SAY.items()
}


def to_wav(sound: bytes) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(sound)
    return out.getvalue()


def from_wav(data: bytes) -> bytes:
    try:
        with wave.open(io.BytesIO(data)) as file:
            if (file.getnchannels(), file.getsampwidth(), file.getframerate()) != (1, 2, RATE):
                raise SpeechError("wrong sound")
            return bytes(file.readframes(file.getnframes()))
    except (wave.Error, EOFError):
        raise SpeechError("not a WAV file") from None


def signals_of(found: dict[str, Any]) -> Signals | None:
    """None if the server does not say how sure it is (an older or another speech server)."""
    segments = found.get("segments")
    if not isinstance(segments, list) or not segments:
        return None
    try:
        first = segments[0]  # Neha sends one short piece, so there is one
        found_words = found.get("words") or []
        words = tuple(float(w["probability"]) for w in found_words)
        unsure = tuple(
            str(w.get("word", "")).strip()
            for w in found_words
            if float(w["probability"]) < UNSURE_WORD and str(w.get("word", "")).strip()
        )
        agree = found.get("agreement")  # only when both listeners heard (JNN-053)
        return Signals(
            float(min(s["avg_logprob"] for s in segments)),
            float(max(s["no_speech_prob"] for s in segments)),
            float(first["compression_ratio"]),
            words,
            listeners_agree=min(max(float(agree), 0.0), 1.0) if agree is not None else None,
            unsure_words=unsure,
            second_words=str(found["second_text"]) if found.get("second_text") else None,
        )
    except (KeyError, TypeError, ValueError):
        return None


class SpeechServer:
    """Neha's ears and voice."""

    def __init__(self, client: httpx.AsyncClient, url: str, key: str) -> None:
        self._client, self._url = client, checked(url)
        self._headers = {"Authorization": f"Bearer {key}"}
        self._kept: dict[tuple[Language, str], bytes] = {}
        self._callers = 0  # waiting for an answer just now
        self._free = asyncio.Event()
        self._free.set()

    async def hear(self, sound: bytes, language: Language) -> str:
        return (await self.listen(sound, language))[0]

    async def listen(
        self, sound: bytes, language: Language, ears: Literal["main", "trial", "both"] = "main"
    ) -> tuple[str, Signals | None]:
        """The words, and how sure the ears were of them (JNN-054).
        `ears="trial"` asks the hearing model on trial instead (JNN-056). `ears="both"` asks both,
        answers with the main one's words, and says how much the two agree (JNN-053)."""
        self._callers += 1
        self._free.clear()
        try:
            answer = await self._client.post(
                f"{self._url}/v1/audio/transcriptions",
                headers=self._headers,
                files={"file": ("call.wav", to_wav(sound), "audio/wav")},
                data={"language": language, "response_format": "verbose_json", "ears": ears},
            )
            if not answer.is_success:
                raise SpeechError(f"status {answer.status_code}")
            found = answer.json()
            return str(found["text"]), signals_of(found)
        except httpx.HTTPError as error:
            raise SpeechError(type(error).__name__) from None
        except (KeyError, TypeError, ValueError):
            raise SpeechError("bad answer") from None
        finally:
            self._callers -= 1
            if not self._callers:
                self._free.set()

    async def speak(self, words: str, language: Language) -> bytes:
        kept = self._kept.get((language, words))
        if kept is not None:
            return kept
        try:
            answer = await self._client.post(
                f"{self._url}/v1/audio/speech",
                headers=self._headers,
                json={"input": words, "voice": VOICES[language], "response_format": "wav"},
            )
        except httpx.HTTPError as error:
            raise SpeechError(type(error).__name__) from None
        if not answer.is_success or len(answer.content) > MOST_BYTES:
            raise SpeechError(f"status {answer.status_code}")
        sound = from_wav(answer.content)
        if words in FIXED[language]:
            self._kept[(language, words)] = sound
        return sound

    async def prepare(self) -> None:
        """Gets the fixed sentences ready, so callers do not wait for them."""
        for language, fixed in FIXED.items():
            for words in fixed:
                for _ in range(30):
                    await self._free.wait()  # people come first
                    try:
                        await self.speak(words, language)
                        break
                    except SpeechError as error:  # the speech server may still be starting
                        log.warning("the speech server is not ready: %s", error)
                        await asyncio.sleep(10)
