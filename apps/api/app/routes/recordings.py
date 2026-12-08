"""The owner's own voice saying the 10 made-up test sentences (JNN-029, JNN-069), test site only.

A developer admin records each sentence once on /dev/companies. The comparison of voice companies
then also hears a real voice: our ears and the outside companies' ears. No caller's voice is kept
here, and on the live site nothing can be recorded.
"""

import base64
import io
import wave
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import session
from app.routes.public import Status
from app.services import ServicesDep, UserDep

router = APIRouter(prefix="/api/v1", tags=["calls"])

RATE = 16_000  # what Neha hears: one channel, 16-bit numbers
MOST_SECONDS = 20
MOST_BYTES = 44 + RATE * 2 * MOST_SECONDS + 1024
Number = Annotated[int, Path(ge=1, le=10)]


class Recording(BaseModel):
    number: int
    seconds: float
    recorded_at: datetime
    said: str | None = None  # what the owner actually said; None: as written


class TestSound(BaseModel):
    """For Neha's service: the sound without the WAV header, in base64."""

    number: int
    sound: str
    said: str | None = None


class Said(BaseModel):
    """What the owner actually said in a recording. Empty: as written."""

    said: str = Field(default="", max_length=300)


def read_wav(data: bytes) -> bytes:
    """The sound itself, only in the form Neha hears."""
    try:
        with wave.open(io.BytesIO(data)) as file:
            if (file.getnchannels(), file.getsampwidth(), file.getframerate()) != (1, 2, RATE):
                raise HTTPException(422, "wrong_sound")
            sound = bytes(file.readframes(file.getnframes()))
    except (wave.Error, EOFError):
        raise HTTPException(422, "wrong_sound") from None
    if not RATE * 2 // 10 <= len(sound) <= RATE * 2 * MOST_SECONDS:
        raise HTTPException(422, "wrong_length")
    return sound


def to_wav(sound: bytes) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(sound)
    return out.getvalue()


def test_site_only(services: ServicesDep) -> None:
    if services.settings.environment == "production":
        raise HTTPException(403, "test_site_only")


async def test_sounds(db: AsyncSession) -> list[TestSound]:
    rows = await db.execute(text("SELECT * FROM jnn.dev_test_sounds(NULL)"))
    return [
        TestSound(number=r.number, sound=base64.b64encode(r.sound).decode(), said=r.said)
        for r in rows
    ]


@router.get("/dev/test-recordings")
async def recordings(user: UserDep, services: ServicesDep) -> list[Recording]:
    async with session(services.engines.app, user) as db:
        rows = await db.execute(text("SELECT * FROM jnn.dev_test_recordings()"))
        return [Recording.model_validate(dict(r._mapping)) for r in rows]


@router.post("/dev/test-recordings/{number}")
async def record(number: Number, request: Request, user: UserDep, services: ServicesDep) -> Status:
    """A WAV file: one channel, 16 kHz, 16-bit, at most 20 seconds. Saving again replaces it."""
    test_site_only(services)
    data = bytearray()
    async for piece in request.stream():
        data += piece
        if len(data) > MOST_BYTES:
            raise HTTPException(413, "too_big")
    sound = read_wav(bytes(data))
    async with session(services.engines.app, user) as db:
        await db.execute(
            text("SELECT jnn.set_test_recording(:n, :sound, :seconds)"),
            {"n": number, "sound": sound, "seconds": round(len(sound) / (RATE * 2), 1) or 0.1},
        )
    return Status(status="OK")


@router.post("/dev/test-recordings/{number}/said")
async def said(number: Number, body: Said, user: UserDep, services: ServicesDep) -> Status:
    """People add words when they speak; the comparison then counts against these words."""
    test_site_only(services)
    async with session(services.engines.app, user) as db:
        found = await db.scalar(
            text("SELECT jnn.set_test_said(:n, :said)"), {"n": number, "said": body.said}
        )
    if not found:
        raise HTTPException(404, "not_found")
    return Status(status="OK")


@router.post("/dev/test-recordings/{number}/remove")
async def remove(number: Number, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.set_test_recording(:n, NULL, NULL)"), {"n": number})
    return Status(status="OK")


@router.get("/dev/test-recordings/{number}/audio")
async def listen(number: Number, user: UserDep, services: ServicesDep) -> Response:
    async with session(services.engines.app, user) as db:
        rows = await db.execute(text("SELECT * FROM jnn.dev_test_sounds(:n)"), {"n": number})
        found = rows.first()
    if found is None:
        raise HTTPException(404, "not_found")
    return Response(
        to_wav(found.sound), media_type="audio/wav", headers={"Cache-Control": "no-store"}
    )
