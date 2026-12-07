"""Neha's natural voice. Open to this computer only, and only with the shared key.

The address is the same as at OpenAI and at our speech server (POST /v1/audio/speech), so Neha
takes her voice from here when JNN_VOICE_URL is set, and from the speech server (Kokoro) if not.
Words are never written to a log or a file.
"""

import asyncio
import hmac
from typing import Any, Literal, Protocol

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

from voice import sound
from voice.settings import Settings

# The names Neha already sends to the speech server, so nothing else has to change.
LANGUAGE = {"hf_alpha": "hi", "hf_beta": "hi", "af_heart": "en", "hi": "hi", "en": "en"}
MOST_BYTES = 20_000


class Voice(Protocol):
    def speak(self, words: str, language: str) -> sound.Sound: ...


class Say(BaseModel):
    input: str = Field(min_length=1, max_length=1000)
    voice: str = "hf_alpha"
    speed: float = Field(default=1.0, ge=0.5, le=2)
    response_format: Literal["wav"] = "wav"
    model: str = ""


def create_app(settings: Settings | None = None, voice: Voice | None = None) -> FastAPI:
    settings = settings or Settings()
    key = settings.speech_key.get_secret_value() if settings.speech_key else ""
    if len(key) < 32:
        raise ValueError("JNN_SPEECH_KEY must be at least 32 letters")
    if voice is None:
        from voice.parler import Parler

        voice = Parler(settings)
    speaking = voice
    one_at_a_time = asyncio.Semaphore(1)  # the model uses the whole computer for each sentence

    def allowed(request: Request) -> None:
        given = request.headers.get("authorization", "").removeprefix("Bearer ")
        if not hmac.compare_digest(given.encode(), key.encode()):
            raise HTTPException(401, "login_needed")
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > MOST_BYTES:
            raise HTTPException(413, "too_big")

    app = FastAPI(
        title="Neha voice", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None
    )

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "voice": "indic-parler-tts", "device": settings.voice_device}

    @app.post("/v1/audio/speech", dependencies=[Depends(allowed)])
    async def speak(body: Say) -> Response:
        language = LANGUAGE.get(body.voice)
        if language is None:
            raise HTTPException(422, "bad_voice")
        async with one_at_a_time:
            made = await asyncio.to_thread(speaking.speak, body.input, language)
        return Response(sound.write(made), media_type="audio/wav")

    return app
