"""Reminders and other timed work. Run one or more copies:

python -m procrastinate --app=app.jobs.app worker
"""

import procrastinate
from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.config import Settings
from app.database import check_account, make_engine

settings = Settings()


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


async def _call(function: str) -> None:
    if settings.jobs_database_url is None:
        raise RuntimeError("JNN_JOBS_DATABASE_URL is not set")
    engine = make_engine(settings.jobs_database_url.get_secret_value(), pool_size=1)
    try:
        await check_account(engine, "jnn_jobs")
        async with engine.begin() as connection:
            await connection.execute(text(f"SELECT jnn.{function}()"))  # noqa: S608 fixed names
    finally:
        await engine.dispose()


@app.periodic(cron="* * * * *")
@app.task(queueing_lock="sla", lock="sla", retry=3)
async def sla(timestamp: int) -> None:
    """Reminder 1, reminder 2, Parshad, then Nagar Nigam. Safe to run twice."""
    await _call("run_sla")


@app.periodic(cron="*/5 * * * *")
@app.task(queueing_lock="auto_close", lock="auto_close", retry=3)
async def auto_close(timestamp: int) -> None:
    await _call("run_auto_close")


@app.periodic(cron="20 21 * * *")  # 02:50 in India
@app.task(queueing_lock="clean", lock="clean", retry=3)
async def clean(timestamp: int) -> None:
    await _call("clean_login_data")
