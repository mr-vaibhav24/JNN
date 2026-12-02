"""Sends waiting alerts. An alert is marked as sent only after the provider accepts it."""

import asyncio
import logging
from dataclasses import dataclass
from typing import Any, Protocol

from sqlalchemy import Row, text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database import session
from app.security import Vault

log = logging.getLogger("jnn.alerts")
BATCH = 10
SEND_SECONDS = 20  # must stay well below the 2 minutes an alert is hidden for


@dataclass(frozen=True)
class Alert:
    key: str  # the same on every try, so a provider can drop repeats
    template: str
    ticket_code: str | None
    phone: str
    link: str | None
    payload: dict[str, Any]


class AlertSender(Protocol):
    async def send(self, alert: Alert) -> None: ...


class LogAlertSender:
    """Developer PC only. Real SMS and WhatsApp come with JNN-024."""

    async def send(self, alert: Alert) -> None:
        log.warning("TEST ALERT %s %s", alert.template, alert.ticket_code)


async def _send_one(
    engine: AsyncEngine, vault: Vault, sender: AlertSender, site_url: str, row: Row[Any]
) -> bool:
    try:
        phone = row.staff_phone or vault.decrypt(bytes(row.citizen_mobile))
        link = f"{site_url}/approve/{vault.link_token(row.link_nonce)}" if row.link_nonce else None
        alert = Alert(row.dedupe_key, row.template, row.ticket_code, phone, link, row.payload)
        await asyncio.wait_for(sender.send(alert), SEND_SECONDS)
    except Exception as error:
        # Only the kind of error is saved: the message could hold a phone number.
        log.warning("alert %s not sent: %s", row.id, type(error).__name__)
        async with session(engine) as db:
            await db.execute(
                text("SELECT jnn.alert_failed(:id, CAST(:attempt AS smallint), :error)"),
                {"id": row.id, "attempt": row.attempt, "error": type(error).__name__},
            )
        return False
    async with session(engine) as db:
        await db.execute(
            text("SELECT jnn.alert_done(:id, CAST(:attempt AS smallint))"),
            {"id": row.id, "attempt": row.attempt},
        )
    return True


async def send_waiting(
    engine: AsyncEngine, vault: Vault, sender: AlertSender, site_url: str, most: int = 500
) -> int:
    sent = 0
    for _ in range(most // BATCH):
        async with session(engine) as db:
            rows = (
                await db.execute(text("SELECT * FROM jnn.alerts_claim(:n)"), {"n": BATCH})
            ).all()
        if not rows:
            break
        # If saving one result fails, the others still finish; that alert comes back later.
        results = await asyncio.gather(
            *(_send_one(engine, vault, sender, site_url, row) for row in rows),
            return_exceptions=True,
        )
        sent += sum(result is True for result in results)
    return sent
