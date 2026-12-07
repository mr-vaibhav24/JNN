"""The made-up complaints for the officers' demo (JNN-044): full charts, and nothing is broken."""

import os
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from conftest import DEMO_PASSWORD, admin_url, fresh_database, make_settings, plain, run_module
from fastapi.testclient import TestClient

from app.main import create_app

pytestmark = pytest.mark.database


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    found = fresh_database(with_seed=True)
    env = dict(os.environ)
    env["JNN_ENVIRONMENT"] = "test"
    env["JNN_MIGRATION_DATABASE_URL"] = admin_url().render_as_string(hide_password=False)
    for name, letter in (("PII", "a"), ("HASH", "b"), ("JWT", "c"), ("LINK", "d")):
        env[f"JNN_{name}_KEY"] = letter * 64  # the same keys as make_settings
    run_module("app.seed_demo", env=env)
    run_module("app.seed_demo", env=env)  # running it again changes nothing
    return found


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    with TestClient(create_app(make_settings(urls))) as client:
        yield client


def sql(query: str) -> list[Any]:
    with psycopg.connect(plain(admin_url())) as db:
        cursor = db.execute(query.encode())
        return cursor.fetchall() if cursor.description else []


def login(api: TestClient, name: str) -> dict[str, str]:
    answer = api.post(
        "/api/v1/auth/password", json={"login": f"{name}@example.com", "password": DEMO_PASSWORD}
    )
    assert answer.status_code == 200, answer.text
    return {"Authorization": f"Bearer {answer.json()['access_token']}"}


def test_every_state_once_and_only_once(urls: dict[str, str]) -> None:
    states = dict(sql("SELECT status::text, count(*) FROM jnn.tickets GROUP BY 1"))
    assert sum(states.values()) == 320
    for status in ("TODO", "IN_PROGRESS", "PENDING_APPROVAL", "REOPENED", "CLOSED", "AUTO_CLOSED"):
        assert states.get(status, 0) > 0, status
    assert sql("SELECT count(DISTINCT ward_id) FROM jnn.tickets")[0][0] > 40
    assert sql("SELECT count(*) FROM jnn.ward_events WHERE is_published")[0][0] == 6
    assert sql("SELECT count(*) FROM jnn.notifications")[0][0] == 0  # nobody gets an SMS


def test_the_story_holds_together(urls: dict[str, str]) -> None:
    # Each complaint starts with CREATED, and nothing happens before it or in the future.
    assert sql(
        "SELECT count(*) FROM jnn.tickets t WHERE (SELECT e.kind FROM jnn.ticket_events e"
        " WHERE e.ticket_id = t.id ORDER BY e.created_at, e.id LIMIT 1) <> 'CREATED'"
    ) == [(0,)]
    assert sql(
        "SELECT count(*) FROM jnn.ticket_events e JOIN jnn.tickets t ON t.id = e.ticket_id"
        " WHERE e.created_at < t.created_at OR e.created_at > now()"
    ) == [(0,)]
    # A closed one was approved with stars; one waiting for the citizen has one open request.
    assert sql(
        "SELECT count(*) FROM jnn.tickets t WHERE t.status = 'CLOSED' AND NOT EXISTS"
        " (SELECT FROM jnn.approval_requests a WHERE a.ticket_id = t.id"
        "  AND a.decision = 'APPROVED' AND a.rating > 0)"
    ) == [(0,)]
    assert sql(
        "SELECT count(*) FROM jnn.tickets t WHERE t.status = 'PENDING_APPROVAL' AND NOT EXISTS"
        " (SELECT FROM jnn.approval_requests a WHERE a.ticket_id = t.id AND a.decision IS NULL)"
    ) == [(0,)]
    # Every place is inside its own ward.
    assert sql(
        "SELECT count(*) FROM jnn.tickets t JOIN jnn.wards w ON w.id = t.ward_id"
        " WHERE NOT ST_Covers(w.boundary, t.location)"
    ) == [(0,)]


def test_the_charts_are_full(api: TestClient) -> None:
    city = api.get("/api/v1/staff/overview?days=60", headers=login(api, "nigam")).json()
    assert sum(d["filed"] for d in city["days"]) > 250
    assert city["closed"] > 100
    assert 3 <= city["rating"] <= 5
    assert any(k["late"] for k in city["kinds"])
    ward = api.get("/api/v1/staff/overview?days=60", headers=login(api, "parshad72")).json()
    assert 0 < sum(d["filed"] for d in ward["days"]) < sum(d["filed"] for d in city["days"])
    tasks = api.get("/api/v1/staff/tickets", headers=login(api, "worker721")).json()
    assert tasks
