"""Deletes personal details that a citizen asked to remove, and their photos."""

import logging
from uuid import UUID

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database import session
from app.photos import Storage

log = logging.getLogger("jnn.privacy")

# The version of the permission sentences citizens agree to (docs/OWNER.md, section 4).
# Approved by the owner on 8 December 2026. A new wording gets a new version.
CONSENT_VERSION = "v1"


async def _list(engine: AsyncEngine, function: str) -> list[str]:
    async with session(engine) as db:
        # Only fixed words of our own are added.
        # nosemgrep: avoid-sqlalchemy-text
        rows = await db.execute(text(f"SELECT * FROM jnn.{function}()"))  # noqa: S608 fixed names
        return [str(r[0]) for r in rows]


async def _call(engine: AsyncEngine, function: str, value: UUID | str) -> bool:
    async with session(engine) as db:
        # Only fixed words of our own are added.
        # nosemgrep: avoid-sqlalchemy-text
        query = text(f"SELECT jnn.{function}(:value)")  # noqa: S608 fixed names
        return bool((await db.execute(query, {"value": value})).scalar())


async def clear_private_data(engine: AsyncEngine, storage: Storage | None) -> int:
    """One bad item never stops the others. Everything left is tried again next time."""
    done = 0
    for request in await _list(engine, "erasures_due"):
        try:
            done += await _call(engine, "erase_one", UUID(request))
        except Exception as error:
            log.error("deletion %s failed: %s", request, type(error).__name__)
    if storage is None:
        return done
    # A marker holds only a random id. It lets a restored old backup be cleaned again.
    for citizen in await _list(engine, "erasures_to_mark"):
        try:
            await run_in_threadpool(storage.save, f"erasures/{citizen}", b"1")
            await _call(engine, "erasure_marked", UUID(citizen))
        except Exception as error:
            log.error("deletion marker failed: %s", type(error).__name__)
    for key in await _list(engine, "files_due"):
        try:
            await run_in_threadpool(storage.delete, key)
            await _call(engine, "file_deleted", key)
        except Exception as error:
            log.error("a file was not deleted: %s", type(error).__name__)
    return done
