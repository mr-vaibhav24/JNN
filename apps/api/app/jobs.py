"""Reminders, alerts and other timed work. Run one or more copies:

python -m procrastinate --app=app.jobs.app worker

Every job is safe to run twice, or in two places at once, because the database locks each row.
So jobs use no "lock" and no "retry": a worker that is killed must never block the next
minute's job. The next run simply tries again.
"""

import logging

import procrastinate
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine

from app.alerts import send_waiting
from app.config import Settings
from app.database import check_account, make_engine
from app.exports import save_daily_exports
from app.phone import make_phone, make_reminder_calls
from app.photos import S3Storage
from app.privacy import clear_private_data
from app.security import Vault
from app.senders import make_alert_sender, make_client

log = logging.getLogger("jnn.jobs")
settings = Settings()
# Checked at the start, so a wrong setting is seen at once. Without a sender, alerts wait safely.
HAS_SENDER = make_alert_sender(settings, make_client()) is not None


def _conninfo() -> str:
    if settings.jobs_database_url is None:
        return ""
    url = make_url(settings.jobs_database_url.get_secret_value()).set(drivername="postgresql")
    return url.render_as_string(hide_password=False)


app = procrastinate.App(
    connector=procrastinate.PsycopgConnector(
        conninfo=_conninfo(), kwargs={"options": "-c search_path=jobs"}
    )
)


async def _open() -> AsyncEngine:
    if settings.jobs_database_url is None:
        raise RuntimeError("JNN_JOBS_DATABASE_URL is not set")
    engine = make_engine(settings.jobs_database_url.get_secret_value())
    try:
        await check_account(engine, "jnn_jobs")
    except BaseException:
        await engine.dispose()
        raise
    return engine


async def _call(function: str) -> None:
    engine = await _open()
    try:
        async with engine.begin() as connection:
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            await connection.execute(text(f"SELECT jnn.{function}()"))  # noqa: S608 fixed names
    finally:
        await engine.dispose()


@app.periodic(cron="* * * * *")
@app.task(queueing_lock="sla")
async def sla(timestamp: int) -> None:
    """Reminder 1, reminder 2, Parshad, then Nagar Nigam."""
    await _call("run_sla")


@app.periodic(cron="* * * * *")
@app.task(queueing_lock="alerts")
async def alerts(timestamp: int) -> None:
    if not HAS_SENDER:
        log.warning("no alert sender is set up; alerts are waiting")
        return
    engine = await _open()
    try:
        async with make_client() as client:
            sender = make_alert_sender(settings, client)
            if sender is not None:
                await send_waiting(engine, Vault(settings), sender, settings.site_url)
    finally:
        await engine.dispose()


@app.periodic(cron="* * * * *")
@app.task(queueing_lock="calls")
async def calls(timestamp: int) -> None:
    """Reminder calls. Without a phone company nothing is called."""
    async with make_client() as client:
        phone = make_phone(settings, client)
        if phone is None:
            return
        engine = await _open()
        try:
            await make_reminder_calls(engine, phone)
        finally:
            await engine.dispose()


@app.periodic(cron="*/5 * * * *")
@app.task(queueing_lock="auto_close")
async def auto_close(timestamp: int) -> None:
    await _call("run_auto_close")


@app.periodic(cron="* * * * *")
@app.task(queueing_lock="privacy")
async def privacy(timestamp: int) -> None:
    """Deletion requests, and photos that must go."""
    engine = await _open()
    try:
        await clear_private_data(engine, S3Storage(settings) if settings.s3_endpoint else None)
    finally:
        await engine.dispose()


@app.periodic(cron="0 21 * * *")  # 02:30 in India
@app.task(queueing_lock="export")
async def export(timestamp: int) -> None:
    """The daily Excel files for Nagar Nigam."""
    if not settings.s3_endpoint:
        return
    engine = await _open()
    try:
        await save_daily_exports(engine, S3Storage(settings))
    finally:
        await engine.dispose()


@app.periodic(cron="20 21 * * *")  # 02:50 in India
@app.task(queueing_lock="clean")
async def clean(timestamp: int) -> None:
    await _call("clean_login_data")
    await _call("callbacks_clear")
    await _call("run_retention")
    await app.job_manager.delete_old_jobs(nb_hours=48, include_failed=True)
