"""The daily Excel file. It has no name, phone, address or description of any citizen."""

from datetime import UTC, datetime, timedelta

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database import session
from app.photos import Storage
from app.routes.workspace import as_xlsx, safe_cell


async def save_daily_export(engine: AsyncEngine, storage: Storage) -> str:
    """Safe to run again on the same day: the file is replaced."""
    async with session(engine) as db:
        result = await db.execute(text("SELECT * FROM jnn.export_tickets()"))
        head = list(result.keys())
        rows = [[safe_cell(v) for v in row] for row in result]
    day = (datetime.now(UTC) + timedelta(hours=5, minutes=30)).date().isoformat()
    key = f"exports/tickets-{day}.xlsx"
    data = await run_in_threadpool(as_xlsx, head, rows)
    await run_in_threadpool(storage.save, key, data)
    async with session(engine) as db:
        await db.execute(
            text("SELECT jnn.export_saved(:key, 'tickets', :rows)"), {"key": key, "rows": len(rows)}
        )
    return key
