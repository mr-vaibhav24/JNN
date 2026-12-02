"""Database connections. Each kind of work logs in with its own limited account."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from app.config import Settings

Account = Literal["jnn_app", "jnn_public", "jnn_jobs", "jnn_auth"]


class UnsafeAccountError(RuntimeError):
    """The server was given a database account with too much power."""


def make_engine(url: str, pool_size: int = 5) -> AsyncEngine:
    return create_async_engine(
        url, pool_size=pool_size, max_overflow=0, pool_pre_ping=True, hide_parameters=True
    )


async def check_account(engine: AsyncEngine, expected: Account) -> None:
    """Refuse the wrong account, or one that can skip the ward rules."""
    async with engine.connect() as connection:
        row = (
            await connection.execute(
                text(
                    "SELECT current_user::text AS name, rolsuper OR rolbypassrls AS unsafe,"
                    " (SELECT count(*) FROM pg_roles r WHERE r.rolname <> current_user"
                    "   AND pg_has_role(current_user, r.oid, 'MEMBER')) AS extra"
                    " FROM pg_roles WHERE rolname = current_user"
                )
            )
        ).one()
    if row.name != expected or row.unsafe or row.extra:
        raise UnsafeAccountError(f"expected the limited account {expected}")


@asynccontextmanager
async def session(engine: AsyncEngine, user_id: UUID | None = None) -> AsyncIterator[AsyncSession]:
    """One transaction. The user is cleared when it ends (the last value below is `true`).

    Pass only a user id taken from a checked login token.
    """
    async with AsyncSession(engine, expire_on_commit=False) as db, db.begin():
        await db.execute(
            text("SELECT set_config('app.user_id', :user_id, true)"),
            {"user_id": str(user_id) if user_id else ""},
        )
        yield db


@dataclass(frozen=True)
class Engines:
    app: AsyncEngine
    public: AsyncEngine
    jobs: AsyncEngine
    auth: AsyncEngine

    async def check(self) -> None:
        await check_account(self.app, "jnn_app")
        await check_account(self.public, "jnn_public")
        await check_account(self.jobs, "jnn_jobs")
        await check_account(self.auth, "jnn_auth")

    async def close(self) -> None:
        for engine in (self.app, self.public, self.jobs, self.auth):
            await engine.dispose()


def make_engines(settings: Settings) -> Engines | None:
    urls = (
        settings.app_database_url,
        settings.public_database_url,
        settings.jobs_database_url,
        settings.auth_database_url,
    )
    if all(url is None for url in urls):
        return None
    app, public, jobs, auth = urls
    if app is None or public is None or jobs is None or auth is None:
        raise ValueError("set all four database URLs, or none")
    return Engines(
        app=make_engine(app.get_secret_value()),
        public=make_engine(public.get_secret_value()),
        jobs=make_engine(jobs.get_secret_value()),
        auth=make_engine(auth.get_secret_value()),
    )
