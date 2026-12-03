"""Reminder calls to workers and Parshads, by Exotel (JNN-033). Off until its keys are set.

The call always says the same words (GREETING), so it can never say anything about a citizen.
The words are kept in a call flow at Exotel (docs/COMPANIES.md). The database allows calls only
from 8 in the morning to 9 in the evening in India.
"""

import asyncio
import logging
import re
from typing import Any, Protocol

import httpx
from sqlalchemy import Row, text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings
from app.database import session
from app.senders import post

log = logging.getLogger("jnn.phone")
PEOPLE = 20  # in one minute
CALL_SECONDS = 20
GREETING = (
    "नमस्ते, मैं नेहा, जे एन एन की कंप्यूटर आवाज़ हूँ। आपकी कुछ शिकायतें देर से चल रही हैं।"
    " कृपया जे एन एन खोलकर उन्हें जल्दी पूरा करवाएँ। धन्यवाद।"
)


class Phone(Protocol):
    async def call(self, number: str, key: str) -> None: ...


class LogPhone:
    """Developer PC only."""

    async def call(self, number: str, key: str) -> None:
        log.warning("TEST CALL %s", GREETING)


class Exotel:
    """Rings the number, then plays the call flow. The key lets us find the call at Exotel."""

    def __init__(
        self, client: httpx.AsyncClient, host: str, account: str, login: tuple[str, str],
        from_number: str, flow: str,
    ) -> None:  # fmt: skip
        self._client, self._login, self._from = client, login, from_number
        self._url = f"https://{host}/v1/Accounts/{account}/Calls/connect"
        # Exotel's own name for a call flow. Nothing is ever opened at this address.
        self._flow = f"http://my.exotel.com/{account}/exoml/start_voice/{flow}"

    async def call(self, number: str, key: str) -> None:
        form = {
            "From": number,
            "CallerId": self._from,
            "Url": self._flow,
            "CallType": "trans",
            "TimeLimit": "60",
            "TimeOut": "30",
            "CustomField": key,
        }
        await post(self._client, self._url, data=form, auth=self._login)


def make_phone(settings: Settings, client: httpx.AsyncClient) -> Phone | None:
    account, key, token = settings.phone_account, settings.phone_key, settings.phone_token
    number, flow = settings.phone_number, settings.phone_flow
    if account and key and token and number and flow:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", account) or not re.fullmatch(r"[0-9]+", flow):
            raise ValueError("JNN_PHONE_ACCOUNT or JNN_PHONE_FLOW is not right")
        login = (key, token.get_secret_value())
        return Exotel(client, settings.phone_host, account, login, number, flow)
    return LogPhone() if settings.environment != "production" else None


async def _call_one(engine: AsyncEngine, phone: Phone, row: Row[Any]) -> bool:
    ok = False
    try:
        key = f"reminder:{row.calls[0]}"
        await asyncio.wait_for(phone.call(row.phone, key), CALL_SECONDS)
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
