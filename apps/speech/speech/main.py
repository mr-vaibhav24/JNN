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
from speech.settings import Settings
from speech.voice import VOICES

MOST_BYTES = 4_000_000


class Ears(Protocol):
    def hear(self, sound: wav.Sound, language: Literal["en", "hi"]) -> str: ...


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


def create_app(
    settings: Settings | None = None, ears: Ears | None = None, voice: Voice | None = None
) -> FastAPI:
    settings = settings or Settings()
    key = settings.speech_key.get_secret_value() if settings.speech_key else ""
    if ears is None:
        from speech.ears import Whisper

        ears = Whisper(settings)
    if voice is None:
        from speech.voice import Kokoro

        voice = Kokoro(settings)
    hearing, speaking = ears, voice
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
        return {"status": "ok"}

    @app.post("/v1/audio/transcriptions", dependencies=guard)
    async def hear(
        file: UploadFile, language: Annotated[Literal["en", "hi"], Form()] = "hi"
    ) -> Heard:
        try:
            sound = wav.read(await file.read())
        except wav.BadSound:
            raise HTTPException(422, "bad_sound") from None
        async with can_hear:
            return Heard(text=await asyncio.to_thread(hearing.hear, sound, language))

    @app.post("/v1/audio/speech", dependencies=guard)
    async def speak(body: Say) -> Response:
        if body.voice not in VOICES:
            raise HTTPException(422, "bad_voice")
        async with can_speak:
            sound = await asyncio.to_thread(speaking.speak, body.input, body.voice, body.speed)
        return Response(wav.write(np.asarray(sound, dtype=np.float32)), media_type="audio/wav")

    return app
