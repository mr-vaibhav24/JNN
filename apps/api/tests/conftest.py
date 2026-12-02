"""Shared test database. It is erased first, so its name must end in _test."""

import os
import secrets
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from pydantic import SecretStr
from sqlalchemy.engine import URL, make_url

from app.config import Settings

API = Path(__file__).resolve().parents[1]
ACCOUNTS = ("jnn_app", "jnn_public", "jnn_jobs", "jnn_auth")
DEMO_PASSWORD = secrets.token_hex(16)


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


def run_module(*command: str, env: dict[str, str]) -> None:
    subprocess.run([sys.executable, "-m", *command], cwd=API, env=env, check=True)


def fresh_database(with_seed: bool) -> dict[str, str]:
    """Runs every migration on an empty database and returns the login addresses."""
    admin = admin_url()
    password = uuid4().hex
    env = dict(os.environ)
    env["JNN_ENVIRONMENT"] = "test"
    env["JNN_DEMO_PASSWORD"] = DEMO_PASSWORD
    env["JNN_MIGRATION_DATABASE_URL"] = admin.render_as_string(hide_password=False)
    result = {}
    for account in ACCOUNTS:
        url = admin.set(drivername="postgresql+asyncpg", username=account, password=password)
        result[account] = url.render_as_string(hide_password=False)
        env[f"{account.upper()}_DATABASE_URL"] = result[account]
    with psycopg.connect(plain(admin), autocommit=True) as db:
        db.execute("DROP SCHEMA IF EXISTS jnn CASCADE")
        db.execute("DROP SCHEMA IF EXISTS jobs CASCADE")
        db.execute("DROP TABLE IF EXISTS public.alembic_version")
    run_module("alembic", "upgrade", "head", env=env)
    run_module("app.set_passwords", env=env)
    if with_seed:
        run_module("app.seed_jaipur", env=env)
        run_module("app.seed_jaipur", env=env)  # running it again changes nothing
    asyncpg = admin.set(drivername="postgresql+asyncpg")
    result["admin"] = asyncpg.render_as_string(hide_password=False)
    return result


def make_settings(urls: dict[str, str]) -> Settings:
    return Settings(
        environment="test",
        app_database_url=SecretStr(urls["jnn_app"]),
        public_database_url=SecretStr(urls["jnn_public"]),
        jobs_database_url=SecretStr(urls["jnn_jobs"]),
        auth_database_url=SecretStr(urls["jnn_auth"]),
        pii_key=SecretStr("a" * 64),
        hash_key=SecretStr("b" * 64),
        jwt_key=SecretStr("c" * 64),
        link_key=SecretStr("d" * 64),
        s3_endpoint=None,
    )
