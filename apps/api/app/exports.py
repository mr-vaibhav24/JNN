"""The daily Excel files. They have no name, phone, address or words of any citizen."""

from datetime import UTC, datetime, timedelta

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database import session
from app.photos import Storage
from app.routes.workspace import as_xlsx, safe_cell

QUERIES = {
    "tickets": "SELECT * FROM jnn.export_tickets()",
    "workers": "SELECT * FROM jnn.export_workers()",
    "calls": "SELECT * FROM jnn.export_calls()",
}


async def save_daily_exports(engine: AsyncEngine, storage: Storage) -> list[str]:
    """Safe to run again on the same day: the files are replaced."""
    day = (datetime.now(UTC) + timedelta(hours=5, minutes=30)).date().isoformat()
    keys = []
    for kind, query in QUERIES.items():
        async with session(engine) as db:
            result = await db.execute(text(query))
            head = list(result.keys())
            rows = [[safe_cell(v) for v in row] for row in result]
        key = f"exports/{kind}-{day}.xlsx"
        data = await run_in_threadpool(as_xlsx, head, rows)
        await run_in_threadpool(storage.save, key, data)
        async with session(engine) as db:
            await db.execute(
                text("SELECT jnn.export_saved(:key, :kind, :rows)"),
                {"key": key, "kind": kind, "rows": len(rows)},
            )
        keys.append(key)
    return keys
