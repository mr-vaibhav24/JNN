"""Tests on a real PostgreSQL. They erase the test database, so its name must end in _test."""

import asyncio
import os
import subprocess
import sys
from collections.abc import Coroutine, Iterator
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings
from app.database import UnsafeAccountError, check_account, make_engine, session
from app.main import create_app

pytestmark = pytest.mark.database
API = Path(__file__).resolve().parents[1]
P44 = UUID(int=44)
P72 = UUID(int=72)
W1 = UUID(int=1)
W2 = UUID(int=2)

SEED = f"""
SET search_path = jnn, public;
INSERT INTO zones VALUES (1, 'T1', 'TEST zone', NULL);
INSERT INTO delimitations(name, valid_during) VALUES ('TEST', '[2020-01-01,)');
INSERT INTO wards(delimitation_id, ward_no, zone_id, name)
  SELECT d.id, n, 1, 'TEST' FROM delimitations d, (VALUES (44), (72)) w(n);
INSERT INTO users(id, role, full_name, phone) VALUES
  ('{P44}', 'PARSHAD', 'TEST', 't1'), ('{P72}', 'PARSHAD', 'TEST', 't2'),
  ('{W1}', 'WORKER', 'TEST', 't3'), ('{W2}', 'WORKER', 'TEST', 't4');
INSERT INTO parshad_terms(user_id, ward_id, during)
  SELECT CASE ward_no WHEN 44 THEN '{P44}'::uuid ELSE '{P72}' END, id, '[2020-01-01,)' FROM wards;
INSERT INTO worker_profiles(user_id, ward_id, max_open)
  SELECT u, w.id, 10 FROM wards w, unnest(ARRAY['{W1}'::uuid, '{W2}']) u WHERE ward_no = 72;
INSERT INTO categories(level, code, name_en, name_hi) VALUES (1, 'TEST', 'TEST', 'TEST');
INSERT INTO worker_skills SELECT p.user_id, c.id FROM worker_profiles p, categories c;
INSERT INTO sla_policies(category_id, priority, reminder1_min, reminder2_min, escalate_min,
  round_the_clock) SELECT id, 'MEDIUM', 10, 20, 30, true FROM categories;
"""

SUBMIT = text(
    "SELECT jnn.submit_complaint(:key, 'TEST', 'x', convert_to(:phone, 'UTF8'), w.id, c.id,"
    " NULL, NULL, 'TEST', 'TEST', 'TEST', NULL, NULL, 'WEB_GUEST', 'MEDIUM', false, 'v1', 'hi')"
    " FROM jnn.wards w, jnn.categories c WHERE w.ward_no = :ward"
)


def admin_url() -> URL:
    raw = os.environ.get("JNN_TEST_DATABASE_URL")
    if not raw:
        if os.environ.get("JNN_REQUIRE_DB") == "1":
            pytest.fail("JNN_TEST_DATABASE_URL is missing")
        pytest.skip("no test database")
    url = make_url(raw)
    if not (url.database or "").endswith("_test"):
        pytest.fail("the test database name must end in _test")
    return url


def plain(url: URL) -> str:
    return url.set(drivername="postgresql").render_as_string(hide_password=False)


@pytest.fixture(scope="module")
def urls() -> Iterator[dict[str, str]]:
    admin = admin_url()
    password = uuid4().hex
    env = dict(os.environ)
    env["JNN_MIGRATION_DATABASE_URL"] = admin.render_as_string(hide_password=False)
    result = {}
    for account in ("jnn_app", "jnn_public", "jnn_jobs"):
        url = admin.set(drivername="postgresql+asyncpg", username=account, password=password)
        result[account] = url.render_as_string(hide_password=False)
        env[f"{account.upper()}_DATABASE_URL"] = result[account]
    with psycopg.connect(plain(admin), autocommit=True) as db:
        db.execute("DROP SCHEMA IF EXISTS jnn CASCADE")
        db.execute("DROP TABLE IF EXISTS public.alembic_version")
    for command in (["-m", "alembic", "upgrade", "head"], ["-m", "app.set_passwords"]):
        subprocess.run([sys.executable, *command], cwd=API, env=env, check=True)
    with psycopg.connect(plain(admin), autocommit=True) as db:
        db.execute(SEED.encode())
    result["admin"] = admin.set(drivername="postgresql+asyncpg").render_as_string(
        hide_password=False
    )
    yield result


def run(work: Coroutine[Any, Any, None]) -> None:
    asyncio.run(work)


async def submit(engine: AsyncEngine, ward: int, key: UUID, phone: str) -> str:
    async with session(engine) as db:
        return str((await db.execute(SUBMIT, {"key": key, "phone": phone, "ward": ward})).scalar())


async def visible_wards(engine: AsyncEngine, user: UUID | None) -> set[int]:
    async with session(engine, user) as db:
        rows = await db.execute(
            text("SELECT DISTINCT w.ward_no FROM jnn.tickets t JOIN jnn.wards w ON w.id=t.ward_id")
        )
        return set(rows.scalars())


def test_server_accounts_are_limited(urls: dict[str, str]) -> None:
    async def work() -> None:
        for name in ("jnn_app", "jnn_public", "jnn_jobs"):
            engine = make_engine(urls[name])
            await check_account(engine, name)
            await engine.dispose()
        powerful = make_engine(urls["admin"])
        with pytest.raises(UnsafeAccountError):
            await check_account(powerful, "jnn_app")
        await powerful.dispose()

    run(work())


def test_reused_connection_forgets_the_last_user(urls: dict[str, str]) -> None:
    async def work() -> None:
        public = make_engine(urls["jnn_public"])
        await submit(public, 44, uuid4(), "p44")
        await submit(public, 72, uuid4(), "p72")
        await public.dispose()
        app = make_engine(urls["jnn_app"], pool_size=1)  # forces reuse
        assert await visible_wards(app, P72) == {72}
        assert await visible_wards(app, None) == set()
        assert await visible_wards(app, P44) == {44}
        with pytest.raises(RuntimeError, match="stop"):
            async with session(app, P72):
                raise RuntimeError("stop")
        assert await visible_wards(app, None) == set()
        await app.dispose()

    run(work())


def test_many_complaints_at_once(urls: dict[str, str]) -> None:
    async def work() -> None:
        public = make_engine(urls["jnn_public"], pool_size=20)
        codes = await asyncio.gather(*(submit(public, 72, uuid4(), f"m{i}") for i in range(50)))
        assert len(set(codes)) == 50
        key = uuid4()
        same = await asyncio.gather(*(submit(public, 72, key, "same") for _ in range(20)))
        assert len(set(same)) == 1
        await public.dispose()

    run(work())
    with psycopg.connect(plain(admin_url())) as db:
        loads = db.execute(
            "SELECT count(*) FROM jnn.tickets WHERE worker_id IS NOT NULL GROUP BY worker_id"
        ).fetchall()
        assert sorted(n for (n,) in loads) == [10, 10]  # max_open is 10
        row = db.execute("SELECT count(*) FROM jnn.tickets WHERE needs_worker").fetchone()
        assert row is not None and row[0] == 1 + 52 - 20  # ward 44 has no worker


def test_ready_uses_the_real_database(urls: dict[str, str]) -> None:
    settings = Settings(
        app_database_url=SecretStr(urls["jnn_app"]),
        public_database_url=SecretStr(urls["jnn_public"]),
        jobs_database_url=SecretStr(urls["jnn_jobs"]),
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/ready").status_code == 200


def test_server_refuses_to_start_with_a_powerful_account(urls: dict[str, str]) -> None:
    settings = Settings(
        app_database_url=SecretStr(urls["admin"]),
        public_database_url=SecretStr(urls["jnn_public"]),
        jobs_database_url=SecretStr(urls["jnn_jobs"]),
    )
    with pytest.raises(UnsafeAccountError), TestClient(create_app(settings)):
        pass


def test_running_migrations_again_changes_nothing(urls: dict[str, str]) -> None:
    env = {
        **os.environ,
        "JNN_MIGRATION_DATABASE_URL": plain(admin_url()).replace(
            "postgresql://", "postgresql+psycopg://", 1
        ),
    }
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=API, env=env, check=True
    )
