"""Reminder calls to workers and Parshads (JNN-033). Off until a phone company is chosen.

The call says only the number of late complaints and one complaint number: never anything about a
citizen. The database allows calls only from 8 in the morning to 9 in the evening in India.
"""

import asyncio
import logging
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx
from sqlalchemy import Row, text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings
from app.database import session
from app.senders import post

log = logging.getLogger("jnn.phone")
PEOPLE = 20  # in one minute
CALL_SECONDS = 20


class Phone(Protocol):
    async def call(self, number: str, words: str, key: str) -> None: ...


class LogPhone:
    """Developer PC only."""

    async def call(self, number: str, words: str, key: str) -> None:
        log.warning("TEST CALL %s", words)


class HttpPhone:
    """A plain JSON request. The chosen company's exact format may need a small change here."""

    def __init__(self, client: httpx.AsyncClient, url: str, key: str, from_number: str) -> None:
        self._client, self._url, self._key, self._from = client, url, key, from_number

    async def call(self, number: str, words: str, key: str) -> None:
        body = {
            "to": number,
            "from": self._from,
            "say": words,
            "language": "hi-IN",
            "reference": key,  # the same on every try, so repeats can be dropped
        }
        await post(self._client, self._url, self._key, body)


def spoken(code: str) -> str:
    """JNN-0012130 is read digit by digit, without the zeros in front."""
    return " ".join(code.removeprefix("JNN-").lstrip("0") or "0")


def reminder(count: int, code: str) -> str:
    return (
        "नमस्ते, मैं नेहा, जे एन एन की कंप्यूटर आवाज़ हूँ।"
        f" आपकी {count} शिकायतें देर से चल रही हैं। पहली शिकायत का नंबर है {spoken(code)}।"
        " कृपया इसे जल्दी पूरा करवाएँ। धन्यवाद।"
    )


def make_phone(settings: Settings, client: httpx.AsyncClient) -> Phone | None:
    if settings.phone_url and settings.phone_key and settings.phone_number:
        address = urlsplit(settings.phone_url)
        if address.scheme != "https" or not address.hostname or address.username:
            raise ValueError("JNN_PHONE_URL must be a plain https address")
        key = settings.phone_key.get_secret_value()
        return HttpPhone(client, settings.phone_url, key, settings.phone_number)
    return LogPhone() if settings.environment != "production" else None


async def _call_one(engine: AsyncEngine, phone: Phone, row: Row[Any]) -> bool:
    ok = False
    try:
        key = f"reminder:{row.calls[0]}"
        words = reminder(row.complaints, row.first_code)
        await asyncio.wait_for(phone.call(row.phone, words, key), CALL_SECONDS)
        ok = True
    except Exception as error:
        # Only the kind of error: the message could hold a phone number.
        log.warning("a reminder call failed: %s", type(error).__name__)
    async with session(engine) as db:
        await db.execute(
            text("SELECT jnn.reminder_call_result(:calls, :ok)"), {"calls": row.calls, "ok": ok}
        )
    return ok


async def make_reminder_calls(engine: AsyncEngine, phone: Phone) -> int:
    async with session(engine) as db:
        rows = (
            await db.execute(text("SELECT * FROM jnn.reminder_calls_claim(:n)"), {"n": PEOPLE})
        ).all()
    results = await asyncio.gather(
        *(_call_one(engine, phone, row) for row in rows), return_exceptions=True
    )
    return sum(r is True for r in results)
