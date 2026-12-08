"""A new live server: the rules it needs and its first admin. People and numbers are made up."""

import secrets
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from conftest import admin_url, fresh_database, plain

from app import load_rules
from app.add_admin import add
from app.security import check_password


@pytest.fixture(scope="module")
def ready() -> None:
    fresh_database(with_seed=False)


@pytest.fixture
def db(ready: None) -> Iterator[psycopg.Connection[Any]]:
    with psycopg.connect(plain(admin_url())) as connection:
        yield connection
        connection.rollback()


def saved(db: psycopg.Connection[Any], login: str) -> tuple[str, str]:
    row = db.execute("SELECT role, password_hash FROM jnn.auth_find(%s)", (login,)).fetchone()
    assert row is not None
    return row[0], row[1]


def test_the_first_admin_can_log_in_with_the_number_or_email(db: psycopg.Connection[Any]) -> None:
    password = secrets.token_hex(8)
    said = add(db, "NIGAM_ADMIN", " TEST Admin ", "69222 00001", "Admin@Example.com", password)
    assert said == "Added NIGAM_ADMIN +916922200001."
    role, hashed = saved(db, "+916922200001")
    assert role == "NIGAM_ADMIN"
    assert check_password(hashed, password)
    assert password not in hashed
    assert saved(db, "admin@example.com")[0] == "NIGAM_ADMIN"


def test_running_it_again_gives_a_new_password(db: psycopg.Connection[Any]) -> None:
    add(db, "DEV_ADMIN", "TEST Dev", "6922200002", None, secrets.token_hex(8))
    newer = secrets.token_hex(8)
    assert add(db, "DEV_ADMIN", "TEST Dev", "6922200002", None, newer) == (
        "New password for +916922200002."
    )
    assert check_password(saved(db, "+916922200002")[1], newer)
    assert db.execute("SELECT count(*) FROM jnn.users").fetchone() == (1,)


@pytest.mark.parametrize(
    ("mobile", "password", "name", "why"),
    [
        ("12345", "a-long-password", "TEST", "Indian mobile"),
        ("6922200003", "short", "TEST", "at least 12"),
        ("6922200003", "a-long-password", " ", "name is empty"),
    ],
)
def test_bad_details_change_nothing(
    db: psycopg.Connection[Any], mobile: str, password: str, name: str, why: str
) -> None:
    with pytest.raises(SystemExit, match=why):
        add(db, "NIGAM_ADMIN", name, mobile, None, password)
    assert db.execute("SELECT count(*) FROM jnn.users").fetchone() == (0,)


def test_a_worker_never_becomes_an_admin(db: psycopg.Connection[Any]) -> None:
    db.execute(
        "INSERT INTO jnn.users(role, full_name, phone) VALUES ('WORKER', 'TEST W', '+916922200004')"
    )
    with pytest.raises(SystemExit, match="Parshad or a worker"):
        add(db, "NIGAM_ADMIN", "TEST", "6922200004", None, secrets.token_hex(8))
    assert saved(db, "+916922200004")[0] == "WORKER"


def test_a_new_server_gets_the_official_categories_once(db: psycopg.Connection[Any]) -> None:
    said = load_rules.load(db)
    assert said == "Added working hours and categories and deadlines and keep-times."
    official = load_rules.nigam_categories()
    count = db.execute("SELECT count(*) FROM jnn.categories WHERE level = 1").fetchone()
    assert count == (len(official),)
    deadlines = db.execute("SELECT count(*) FROM jnn.sla_policies").fetchone()
    assert deadlines == (len(official) * len(load_rules.DEADLINES),)
    assert db.execute("SELECT count(*) FROM jnn.working_hours").fetchone() == (6,)
    kept = db.execute("SELECT data_type, keep_days FROM jnn.retention_policies").fetchall()
    assert dict(kept) == load_rules.KEEP_DAYS
    db.execute("UPDATE jnn.retention_policies SET keep_days = 730 WHERE data_type = 'CALLS'")
    db.execute(
        "UPDATE jnn.categories SET is_active = false"
        " WHERE id = (SELECT min(id) FROM jnn.categories)"
    )
    assert load_rules.load(db) == "The rules are already there."
    assert db.execute("SELECT count(*) FROM jnn.categories WHERE NOT is_active").fetchone() == (1,)
    calls = "SELECT keep_days FROM jnn.retention_policies WHERE data_type = 'CALLS'"
    assert db.execute(calls).fetchone() == (730,)  # an admin's change stays
