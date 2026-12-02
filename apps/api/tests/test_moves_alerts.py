"""Moving and joining tickets, and alerts that are never lost."""

import asyncio
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from test_journey import (
    FakeSender,
    FakeStorage,
    at_once,
    do_the_work,
    file_one,
    link_for,
    login,
    run_jobs,
    sql,
    ticket_row,
)

from app.alerts import Alert, send_waiting
from app.database import make_engine
from app.main import create_app
from app.security import Vault

pytestmark = pytest.mark.database


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    sql("UPDATE jnn.notifications SET sent_at = now() WHERE sent_at IS NULL")
    with TestClient(create_app(make_settings(urls), FakeStorage(), FakeSender())) as client:
        yield client


def ward_id(number: int) -> int:
    return int(sql("SELECT id FROM jnn.wards WHERE ward_no = %s", number)[0][0])


def told(ticket: Any, template: str) -> list[str]:
    rows = sql(
        "SELECT coalesce(u.email, 'citizen') FROM jnn.notifications n"
        " LEFT JOIN jnn.users u ON u.id = n.user_id WHERE ticket_id = %s AND template = %s",
        ticket,
        template,
    )
    return sorted(r[0] for r in rows)


def ask_move(api: TestClient, ticket: Any, who: dict[str, str], ward: int = 44) -> Any:
    return api.post(
        f"/api/v1/staff/tickets/{ticket}/moves",
        headers=who,
        json={"to_ward_id": ward_id(ward), "reason": "TEST wrong ward"},
    )


# ---------- moves ----------
def test_admin_approves_a_move_and_everyone_is_told(api: TestClient) -> None:
    code = file_one(api)
    ticket = ticket_row(code)[0]
    parshad, nigam, other = (login(api, n) for n in ("parshad72", "nigam", "parshad44"))
    made = ask_move(api, ticket, parshad)
    assert made.status_code == 201, made.text
    move = made.json()["id"]
    assert told(ticket, "TRANSFER_REQUESTED") == ["nigam@example.com"]
    again = ask_move(api, ticket, parshad)
    assert (again.status_code, again.json()["detail"]) == (409, "already_requested")
    listed = api.get("/api/v1/staff/moves", headers=nigam).json()
    assert (move, 72, 44) in [(m["id"], m["from_ward"], m["to_ward"]) for m in listed]
    assert api.get("/api/v1/staff/moves", headers=other).json() == []
    decide = f"/api/v1/staff/moves/{move}/decide"
    for who in (parshad, other):
        assert api.post(decide, headers=who, json={"approve": True}).status_code == 403
    assert api.post(decide, headers=nigam, json={"approve": True}).status_code == 200
    assert api.post(decide, headers=nigam, json={"approve": True}).status_code == 409

    same_id, status, email = ticket_row(code)  # the number is kept
    assert (same_id, status, email[:8]) == (ticket, "TODO", "worker44")
    assert told(ticket, "TICKET_TRANSFERRED") == ["citizen", "parshad44@example.com"]
    tracked = api.post("/api/v1/public/track", json={"ticket_code": code}).json()
    assert tracked["ward_no"] == 44
    codes = [t["ticket_code"] for t in api.get("/api/v1/staff/tickets", headers=parshad).json()]
    assert code not in codes
    assert sql("SELECT count(*) FROM jnn.audit_log WHERE target_id = %s", str(ticket))[0][0] == 1


def test_refused_move_changes_nothing(api: TestClient) -> None:
    code = file_one(api)
    before = ticket_row(code)
    move = ask_move(api, before[0], login(api, "parshad72")).json()["id"]
    nigam = login(api, "nigam")
    answer = api.post(f"/api/v1/staff/moves/{move}/decide", headers=nigam, json={"approve": False})
    assert answer.status_code == 200
    assert ticket_row(code) == before
    assert told(before[0], "TRANSFER_REJECTED") == ["parshad72@example.com"]
    assert "citizen" not in told(before[0], "TICKET_TRANSFERRED")


def test_wrong_people_and_wrong_wards_cannot_move(api: TestClient) -> None:
    code = file_one(api)
    ticket, _, email = ticket_row(code)
    for name in ("parshad44", email.split("@")[0]):
        assert ask_move(api, ticket, login(api, name)).status_code == 403, name
    assert ask_move(api, uuid4(), login(api, "nigam")).status_code == 403
    parshad = login(api, "parshad72")
    assert ask_move(api, ticket, parshad, ward=72).status_code == 422  # same ward
    bad = {"to_ward_id": 99999, "reason": "TEST"}
    url = f"/api/v1/staff/tickets/{ticket}/moves"
    assert api.post(url, headers=parshad, json=bad).status_code == 422
    empty = {"to_ward_id": ward_id(44), "reason": "   "}
    assert api.post(url, headers=parshad, json=empty).status_code == 422
    assert api.post(url, json=empty).status_code == 401


def test_finished_work_cannot_be_moved(api: TestClient) -> None:
    code = file_one(api)
    ticket = ticket_row(code)[0]
    do_the_work(api, code)
    answer = ask_move(api, ticket, login(api, "parshad72"))
    assert (answer.status_code, answer.json()["detail"]) == (409, "wrong_status")


def test_only_one_move_decision_wins(api: TestClient) -> None:
    ticket = ticket_row(file_one(api))[0]
    move = ask_move(api, ticket, login(api, "parshad72")).json()["id"]
    admin = str(sql("SELECT id FROM jnn.users WHERE email = 'nigam@example.com'")[0][0])
    results = at_once(10, "SELECT jnn.decide_transfer(%s, true)::text", move, user=admin)
    assert results.count("refused") == 9


# ---------- duplicates ----------
def test_duplicates_are_joined_and_the_citizen_is_told(api: TestClient) -> None:
    main, extra = file_one(api, mobile="6111111111"), file_one(api, mobile="6222222222")
    main_id, extra_id = ticket_row(main)[0], ticket_row(extra)[0]
    parshad, other = login(api, "parshad72"), login(api, "parshad44")
    url = f"/api/v1/staff/tickets/{extra_id}"
    listed = api.get(f"{url}/duplicates", headers=parshad).json()
    assert main in [c["ticket_code"] for c in listed]
    assert extra not in [c["ticket_code"] for c in listed]
    for who in (other, login(api, "worker721")):
        assert api.get(f"{url}/duplicates", headers=who).json() == []
        refused = api.post(f"{url}/merge", headers=who, json={"main_id": str(main_id)})
        assert refused.status_code == 403
    joined = api.post(f"{url}/merge", headers=parshad, json={"main_id": str(main_id)})
    assert joined.status_code == 200, joined.text
    assert ticket_row(extra)[1] == "DUPLICATE"
    assert told(extra_id, "TICKET_MERGED") == ["citizen"]
    again = api.post(f"{url}/merge", headers=parshad, json={"main_id": str(main_id)})
    assert (again.status_code, again.json()["detail"]) == (409, "cannot_merge")


def test_different_problems_cannot_be_joined(api: TestClient) -> None:
    drain = sql("SELECT id FROM jnn.categories WHERE code = 'DRAIN'")[0][0]
    one, two = ticket_row(file_one(api))[0], ticket_row(file_one(api, category_id=drain))[0]
    three = ticket_row(file_one(api, ward=44))[0]
    nigam = login(api, "nigam")
    for other in (two, three, one):
        answer = api.post(
            f"/api/v1/staff/tickets/{one}/merge", headers=nigam, json={"main_id": str(other)}
        )
        assert answer.status_code == 409


# ---------- alerts ----------
class Outbox:
    def __init__(self, error: Exception | None = None) -> None:
        self.alerts: list[Alert] = []
        self.error = error

    async def send(self, alert: Alert) -> None:
        await asyncio.sleep(0.005)
        if self.error:
            raise self.error
        self.alerts.append(alert)


def dispatch(urls: dict[str, str], outbox: Outbox, copies: int = 1) -> None:
    async def work() -> None:
        engine = make_engine(urls["jnn_jobs"], pool_size=10)
        vault = Vault(make_settings(urls))
        await asyncio.gather(
            *(send_waiting(engine, vault, outbox, "http://test") for _ in range(copies))
        )
        await engine.dispose()

    asyncio.run(work())


def make_due(ticket: Any) -> None:
    sql("UPDATE jnn.notifications SET send_after = now() WHERE ticket_id = %s", ticket)


def test_many_workers_send_each_alert_once(api: TestClient, urls: dict[str, str]) -> None:
    for n in range(15):
        file_one(api, mobile=f"63000000{n:02d}")
    waiting = sql("SELECT count(*) FROM jnn.notifications WHERE sent_at IS NULL")[0][0]
    outbox = Outbox()
    dispatch(urls, outbox, copies=8)
    keys = [a.key for a in outbox.alerts]
    assert len(keys) == len(set(keys)) == waiting == 45  # worker, Parshad, citizen
    assert "+916300000000" in [a.phone for a in outbox.alerts]
    dispatch(urls, outbox)
    assert len(outbox.alerts) == 45


def test_server_stopped_before_sending_loses_nothing(api: TestClient, urls: dict[str, str]) -> None:
    ticket = ticket_row(file_one(api))[0]
    # A worker took the alerts, then the power went off: nothing else was saved.
    assert len(sql("SELECT * FROM jnn.alerts_claim(100)")) == 3
    outbox = Outbox()
    dispatch(urls, outbox)
    assert outbox.alerts == []  # still hidden
    make_due(ticket)  # two minutes later
    dispatch(urls, outbox)
    assert len(outbox.alerts) == 3
    late = sql(
        "SELECT jnn.alert_failed(id, 1::smallint, 'x') FROM jnn.notifications WHERE ticket_id = %s",
        ticket,
    )
    assert [r[0] for r in late] == [False] * 3  # the old worker cannot undo it


def test_provider_errors_are_tried_again_and_then_reported(
    api: TestClient, urls: dict[str, str]
) -> None:
    ticket = ticket_row(file_one(api))[0]
    broken = Outbox(RuntimeError("phone +916999999999 is bad"))
    dispatch(urls, broken)
    state = sql(
        "SELECT attempts, last_error, sent_at, send_after > now() FROM jnn.notifications"
        " WHERE ticket_id = %s",
        ticket,
    )
    assert state == [(1, "RuntimeError", None, True)] * 3  # and no phone number is saved
    for _ in range(11):
        make_due(ticket)
        dispatch(urls, broken)
    gave_up = sql(
        "SELECT count(*) FROM jnn.notifications WHERE ticket_id = %s AND failed_at IS NOT NULL",
        ticket,
    )
    assert gave_up[0][0] == 3
    assert sql("SELECT failed FROM jnn.alerts_status()")[0][0] >= 3
    make_due(ticket)
    outbox = Outbox()
    dispatch(urls, outbox)
    assert outbox.alerts == []


def test_approval_alert_has_the_real_link(api: TestClient, urls: dict[str, str]) -> None:
    code = file_one(api)
    do_the_work(api, code)
    outbox = Outbox()
    dispatch(urls, outbox)
    links = [a.link for a in outbox.alerts if a.template == "APPROVAL_REQUEST"]
    assert links == [f"http://test/approve/{link_for(api, code)}"]
    assert all(a.link is None for a in outbox.alerts if a.template != "APPROVAL_REQUEST")


def test_old_reminders_are_not_sent(api: TestClient, urls: dict[str, str]) -> None:
    code = file_one(api)
    ticket = ticket_row(code)[0]
    sql("UPDATE jnn.tickets SET reminder1_at = now() WHERE id = %s", ticket)
    sql("SELECT jnn.run_sla()")
    do_the_work(api, code)  # finished before the reminder was sent
    outbox = Outbox()
    dispatch(urls, outbox)
    assert "REMINDER_1" not in [a.template for a in outbox.alerts]
    assert "APPROVAL_REQUEST" in [a.template for a in outbox.alerts]


def test_the_real_job_sends_alerts(api: TestClient, urls: dict[str, str]) -> None:
    ticket = ticket_row(file_one(api))[0]
    run_jobs(urls)
    left = sql(
        "SELECT count(*) FROM jnn.notifications WHERE ticket_id = %s AND sent_at IS NULL", ticket
    )
    assert left[0][0] == 0


def test_jobs_account_cannot_read_alerts_directly(urls: dict[str, str]) -> None:
    import psycopg

    address = urls["jnn_jobs"].replace("postgresql+asyncpg", "postgresql")
    for query in ("SELECT * FROM jnn.notifications", "UPDATE jnn.notifications SET sent_at=now()"):
        with psycopg.connect(address) as db, pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute(query.encode())
    with (
        psycopg.connect(urls["jnn_app"].replace("postgresql+asyncpg", "postgresql")) as db,
        pytest.raises(psycopg.errors.InsufficientPrivilege),
    ):
        db.execute("SELECT * FROM jnn.alerts_claim(1)")
