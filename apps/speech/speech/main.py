"""Neha's hearing and speaking. Open to this computer only, and only with the shared key.

The addresses are the same as at OpenAI, so another speech server can take its place.
Words and voices are never written to a log or a file.
"""

import asyncio
import hmac
from typing import Annotated, Any, Literal, Protocol

import numpy as np
from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from speech import wav
from speech.ears import Hearing
from speech.gate import agreement
from speech.settings import Settings
from speech.voice import VOICES

MOST_BYTES = 4_000_000


class Ears(Protocol):
    def listen(self, sound: wav.Sound, language: Literal["en", "hi"]) -> Hearing: ...


class Voice(Protocol):
    def speak(self, words: str, voice: str, speed: float = 1.0) -> wav.Sound: ...


class Say(BaseModel):
    input: str = Field(min_length=1, max_length=1000)
    voice: str = "hf_alpha"
    speed: float = Field(default=1.0, ge=0.5, le=2)
    response_format: Literal["wav"] = "wav"
    model: str = ""


class Heard(BaseModel):
    text: str


class Segment(BaseModel):
    text: str
    avg_logprob: float
    no_speech_prob: float
    compression_ratio: float


class Word(BaseModel):
    word: str
    probability: float


class HeardFully(Heard):
    """Like OpenAI's "verbose_json": how sure the ears were, for Neha's score (JNN-054)."""

    language: str
    segments: list[Segment]
    words: list[Word]
    # Only with ears="both": how much the trial listener agrees with the main one, 0 to 1,
    # and its own words, for the check list (JNN-055).
    agreement: float | None = None
    second_text: str | None = None


def create_app(
    settings: Settings | None = None,
    ears: Ears | None = None,
    voice: Voice | None = None,
    trial: Ears | None = None,
) -> FastAPI:
    settings = settings or Settings()
    key = settings.speech_key.get_secret_value() if settings.speech_key else ""
    if ears is None:
        from speech.ears import make_ears

        ears = make_ears(settings, settings.speech_ears)
    if voice is None:
        from speech.voice import Kokoro

        voice = Kokoro(settings)
    trial_name = settings.speech_trial if settings.speech_trial != settings.speech_ears else None
    if trial is None and trial_name is not None:
        from speech.ears import make_ears

        trial = make_ears(settings, trial_name)
    if trial is None:
        trial_name = None
    hearing, speaking, trying = ears, voice, trial
    can_hear = asyncio.Semaphore(settings.speech_at_once)
    can_speak = asyncio.Semaphore(settings.speech_at_once)

    def allowed(request: Request) -> None:
        given = request.headers.get("authorization", "").removeprefix("Bearer ")
        if not key or not hmac.compare_digest(given.encode(), key.encode()):
            raise HTTPException(401, "login_needed")
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > MOST_BYTES:
            raise HTTPException(413, "too_big")

    app = FastAPI(
        title="Neha speech", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None
    )
    guard = [Depends(allowed)]

    @app.get("/health")
    async def health() -> dict[str, Any]:
        # Which models answer now, for the developer page. Nothing about any caller.
        return {
            "status": "ok",
            "hearing": settings.speech_ears,
            "voice": "kokoro",
            "device": settings.speech_device,
            "trial": trial_name,
        }

    @app.post("/v1/audio/transcriptions", dependencies=guard)
    async def hear(
        file: UploadFile,
        language: Annotated[Literal["en", "hi"], Form()] = "hi",
        response_format: Annotated[Literal["json", "verbose_json"], Form()] = "json",
        ears: Annotated[Literal["main", "trial", "both"], Form()] = "main",
    ) -> Heard | HeardFully:
        try:
            sound = wav.read(await file.read())
        except wav.BadSound:
            raise HTTPException(422, "bad_sound") from None
        listener = hearing
        if ears != "main" and trying is None:
            raise HTTPException(422, "no_trial")
        if ears == "trial" and trying is not None:
            listener = trying
        agrees, second = None, None
        async with can_hear:
            if ears == "both" and trying is not None:
                # Both hear the same sound at once: the caller waits only for the slower one.
                heard, other = await asyncio.gather(
                    asyncio.to_thread(hearing.listen, sound, language),
                    asyncio.to_thread(trying.listen, sound, language),
                )
                agrees, second = round(agreement(heard.text, other.text), 3), other.text
            else:
                heard = await asyncio.to_thread(listener.listen, sound, language)
        if response_format == "json":
            return Heard(text=heard.text)
        segment = Segment(
            text=heard.text,
            avg_logprob=heard.avg_logprob,
            no_speech_prob=heard.no_speech_prob,
            compression_ratio=heard.compression_ratio,
        )
        return HeardFully(
            text=heard.text,
            language=language,
            segments=[segment],
            words=[Word(word=w, probability=p) for w, p in heard.words],
            agreement=agrees,
            second_text=second,
        )

    @app.post("/v1/audio/speech", dependencies=guard)
    async def speak(body: Say) -> Response:
        if body.voice not in VOICES:
            raise HTTPException(422, "bad_voice")
        async with can_speak:
            sound = await asyncio.to_thread(speaking.speak, body.input, body.voice, body.speed)
        return Response(wav.write(np.asarray(sound, dtype=np.float32)), media_type="audio/wav")

    return app
