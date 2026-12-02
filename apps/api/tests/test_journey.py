"""The whole journey through the API, on a real PostgreSQL with test data."""

import asyncio
import json
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import procrastinate
import psycopg
import pytest
from conftest import DEMO_PASSWORD, admin_url, fresh_database, make_settings, plain
from fastapi.testclient import TestClient
from test_security import photo

from app.main import create_app

pytestmark = pytest.mark.database


class FakeStorage:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def save(self, key: str, data: bytes) -> None:
        self.files[key] = data

    def load(self, key: str) -> bytes | None:
        return self.files.get(key)

    def delete(self, key: str) -> None:
        self.files.pop(key, None)


class FakeSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    async def send(self, mobile: str, code: str) -> None:
        self.sent.append((mobile, code))


storage = FakeStorage()
sender = FakeSender()


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    with TestClient(create_app(make_settings(urls), storage, sender)) as client:
        yield client


def sql(query: str, *values: Any) -> list[Any]:
    with psycopg.connect(plain(admin_url())) as db:
        cursor = db.execute(query.encode(), values or None)
        return cursor.fetchall() if cursor.description else []


def login(api: TestClient, name: str) -> dict[str, str]:
    answer = api.post(
        "/api/v1/auth/password",
        json={"login": f"{name}@example.com", "password": DEMO_PASSWORD},
    )
    assert answer.status_code == 200, answer.text
    return {"Authorization": f"Bearer {answer.json()['access_token']}"}


def complaint(ward: int = 72, **changes: Any) -> dict[str, Any]:
    category = sql("SELECT id FROM jnn.categories WHERE code = 'LIGHT'")[0][0]
    ward_id = sql("SELECT id FROM jnn.wards WHERE ward_no = %s", ward)[0][0]
    return {
        "key": str(uuid4()),
        "name": "TEST Citizen",
        "mobile": "6999999999",
        "ward_id": ward_id,
        "category_id": category,
        "description": "TEST light is off",
        "address": "TEST street 1",
        "consent": True,
        "language": "hi",
        **changes,
    }


def send(api: TestClient, data: dict[str, Any], photos: int = 0) -> Any:
    files = [("photos", (f"{n}.jpg", photo(), "image/jpeg")) for n in range(photos)]
    return api.post(
        "/api/v1/public/complaints", data={"data": json.dumps(data)}, files=files or None
    )


def file_one(api: TestClient, ward: int = 72, **changes: Any) -> str:
    answer = send(api, complaint(ward, **changes))
    assert answer.status_code == 201, answer.text
    return str(answer.json()["ticket_code"])


def ticket_row(code: str) -> Any:
    return sql(
        "SELECT t.id, t.status::text, u.email FROM jnn.tickets t"
        " LEFT JOIN jnn.users u ON u.id = t.worker_id WHERE ticket_code = %s",
        code,
    )[0]


def link_for(api: TestClient, code: str) -> str:
    nonce = sql(
        "SELECT link_nonce FROM jnn.approval_requests a JOIN jnn.tickets t ON t.id = a.ticket_id"
        " WHERE t.ticket_code = %s AND a.decision IS NULL",
        code,
    )[0][0]
    return str(api.app.state.services.vault.link_token(nonce))  # type: ignore[attr-defined]


def do_the_work(api: TestClient, code: str) -> str:
    """Start, photo, finish. Returns the citizen's secret link."""
    ticket, _, email = ticket_row(code)
    worker = login(api, email.split("@")[0])
    base = f"/api/v1/staff/tickets/{ticket}"
    assert api.post(f"{base}/start", headers=worker).status_code == 200
    early = api.post(f"{base}/finish", headers=worker)
    assert (early.status_code, early.json()["detail"]) == (409, "after_photo_needed")
    added = api.post(
        f"{base}/photos",
        headers=worker,
        data={"kind": "AFTER", "lat": "26.9", "lon": "75.8"},
        files={"photo": ("a.jpg", photo(), "image/jpeg")},
    )
    assert added.status_code == 201, added.text
    done = api.post(f"{base}/finish", headers=worker)
    assert done.status_code == 200, done.text
    return link_for(api, code)


def decide(api: TestClient, token: str, **body: Any) -> Any:
    return api.post("/api/v1/public/approval/decide", json={"token": token, **body})


def test_seed_is_complete_and_marked_as_test(api: TestClient) -> None:
    catalog = api.get("/api/v1/public/catalog").json()
    assert len(catalog["wards"]) == 150
    assert all(w["name"].startswith("TEST") for w in catalog["wards"])
    assert len([c for c in catalog["categories"] if c["parent_id"] is None]) >= 10
    assert sql("SELECT count(*) FROM jnn.zones")[0][0] == 13


def test_ward_is_found_by_place_and_by_colony(api: TestClient) -> None:
    place = api.post("/api/v1/public/ward", json={"lat": 26.81, "lon": 75.71})
    assert [w["ward_no"] for w in place.json()] == [1]
    assert api.post("/api/v1/public/ward", json={"lat": 1, "lon": 1}).json() == []
    colony = api.post("/api/v1/public/ward", json={"colony": "TEST Colny 72"})  # spelling mistake
    assert 72 in [w["ward_no"] for w in colony.json()]
    assert api.post("/api/v1/public/ward", json={"lat": 1}).status_code == 422


def test_full_journey_with_photo(api: TestClient) -> None:
    data = complaint()
    first = send(api, data, photos=1)
    assert first.status_code == 201, first.text
    code = first.json()["ticket_code"]
    again = send(api, data, photos=1)  # Submit pressed twice
    assert again.json()["ticket_code"] == code
    ticket, status, email = ticket_row(code)
    assert (status, email[:8]) == ("TODO", "worker72")
    assert sql("SELECT count(*) FROM jnn.attachments WHERE ticket_id = %s", ticket)[0][0] == 1
    assert b"SECRET" not in b"".join(storage.files.values())
    saved = sql("SELECT mobile_enc FROM jnn.citizens")
    assert all(b"6999999999" not in row[0] for row in saved)
    # Both the Parshad and Nagar Nigam can see it; another ward cannot.
    for name, sees in (("parshad72", True), ("nigam", True), ("parshad44", False)):
        listed = api.get("/api/v1/staff/tickets", headers=login(api, name)).json()
        assert (code in [t["ticket_code"] for t in listed]) is sees, name

    token = do_the_work(api, code)
    for _ in range(2):  # opening the link changes nothing
        view = api.post("/api/v1/public/approval/view", json={"token": token}).json()
        assert (view["ticket_code"], view["decided"]) == (code, False)
    assert decide(api, token, approve=True).json()["detail"] == "rating_needed"
    assert decide(api, token, approve=True, rating=5).json()["status"] == "CLOSED"
    assert decide(api, token, approve=True, rating=1).status_code == 409

    tracked = api.post("/api/v1/public/track", json={"ticket_code": code})
    body = tracked.json()
    assert (body["status"], body["ward_no"], body["worker"]) == ("CLOSED", 72, "T***")
    assert [e["kind"] for e in body["events"]][-1] == "APPROVED"
    for private in ("TEST Citizen", "6999999999", "TEST street", "TEST light"):
        assert private not in tracked.text


def test_rejected_work_is_reopened_and_needs_a_new_photo(api: TestClient) -> None:
    code = file_one(api)
    token = do_the_work(api, code)
    assert decide(api, token, approve=False).json()["detail"] == "reason_needed"
    assert decide(api, token, approve=False, feedback="TEST still off").status_code == 200
    ticket, status, _ = ticket_row(code)
    assert status == "REOPENED"
    told = sql(
        "SELECT count(*) FROM jnn.notifications n JOIN jnn.users u ON u.id = n.user_id"
        " WHERE n.ticket_id = %s AND n.template = 'TICKET_REOPENED' AND u.role = 'PARSHAD'",
        ticket,
    )
    assert told[0][0] == 1
    second = do_the_work(api, code)  # also checks that the old photo is not enough
    assert second != token
    assert decide(api, token, approve=True, rating=5).status_code == 409  # old link


def test_other_staff_cannot_do_the_work(api: TestClient) -> None:
    code = file_one(api)
    ticket, _, email = ticket_row(code)
    other = "worker722" if email.startswith("worker721") else "worker721"
    for name in (other, "worker441", "parshad72", "nigam"):
        headers = login(api, name)
        for step in ("start", "finish"):
            answer = api.post(f"/api/v1/staff/tickets/{ticket}/{step}", headers=headers)
            assert answer.status_code == 403, name
        added = api.post(
            f"/api/v1/staff/tickets/{ticket}/photos",
            headers=headers,
            data={"kind": "AFTER", "lat": "26.9", "lon": "75.8"},
            files={"photo": ("a.jpg", photo(), "image/jpeg")},
        )
        assert added.status_code == 403
    assert api.get("/api/v1/staff/tickets").status_code == 401


def test_bad_complaints_are_refused(api: TestClient) -> None:
    for changes in (
        {"consent": False},
        {"mobile": "1234567890"},
        {"description": "    "},
        {"ward_id": 99999},
        {"category_id": 99999},
        {"lat": 200, "lon": 1},
    ):
        answer = send(api, complaint(**changes))
        assert answer.status_code == 422, changes
        assert "1234567890" not in answer.text
    assert send(api, complaint(), photos=4).status_code == 422
    bad = api.post(
        "/api/v1/public/complaints",
        data={"data": json.dumps(complaint())},
        files=[("photos", ("a.jpg", b"not a photo", "image/jpeg"))],
    )
    assert (bad.status_code, bad.json()["detail"]) == (422, "bad_photo")
    used = complaint()
    assert send(api, used).status_code == 201
    stolen = send(api, {**used, "mobile": "6888888888"})
    assert (stolen.status_code, stolen.json()["detail"]) == (409, "key_used")


def test_one_phone_cannot_send_too_many(api: TestClient) -> None:
    codes = [send(api, complaint(mobile="6777777777")).status_code for _ in range(11)]
    assert codes == [201] * 10 + [429]


def test_password_login(api: TestClient) -> None:
    assert api.get("/api/v1/auth/me", headers=login(api, "parshad72")).json()["ward_no"] == 72
    wrong = {"login": "nigam@example.com", "password": "wrong-password"}
    unknown = {"login": "nobody@example.com", "password": "wrong-password"}
    one = api.post("/api/v1/auth/password", json=wrong)
    two = api.post("/api/v1/auth/password", json=unknown)
    assert (one.status_code, one.json()) == (two.status_code, two.json())
    codes = [api.post("/api/v1/auth/password", json=wrong).status_code for _ in range(10)]
    assert codes[-1] == 429
    assert sql("SELECT count(*) FROM jnn.audit_log WHERE action = 'LOGIN'")[0][0] > 0


def test_removed_staff_lose_access_at_once(api: TestClient) -> None:
    headers = login(api, "parshad44")
    cookie = api.cookies.get("jnn_refresh")
    sql("UPDATE jnn.users SET is_active = false WHERE email = 'parshad44@example.com'")
    try:
        assert api.get("/api/v1/auth/me", headers=headers).status_code == 401
        assert api.get("/api/v1/staff/tickets", headers=headers).json() == []
        assert cookie and api.post("/api/v1/auth/refresh").status_code == 401
    finally:
        sql("UPDATE jnn.users SET is_active = true WHERE email = 'parshad44@example.com'")


def refresh(api: TestClient, token: str) -> Any:
    api.cookies.clear()
    return api.post("/api/v1/auth/refresh", headers={"Cookie": f"jnn_refresh={token}"})


def test_stolen_refresh_token_ends_the_login(api: TestClient) -> None:
    answer = api.post(
        "/api/v1/auth/password", json={"login": "nigam@example.com", "password": DEMO_PASSWORD}
    )
    cookie = answer.headers["set-cookie"].lower()
    for part in ("httponly", "samesite=strict", "path=/api/v1/auth"):
        assert part in cookie
    first = answer.cookies["jnn_refresh"]
    second = refresh(api, first).cookies["jnn_refresh"]
    assert refresh(api, first).status_code == 200  # two tabs at the same moment
    sql("UPDATE jnn.refresh_sessions SET revoked_at = revoked_at - interval '1 minute'")
    assert refresh(api, first).status_code == 401  # late: treated as stolen
    assert refresh(api, second).status_code == 401  # and everything is ended


def test_logout(api: TestClient) -> None:
    login(api, "nigam")
    token = api.cookies["jnn_refresh"]
    api.cookies.clear()
    out = api.post("/api/v1/auth/logout", headers={"Cookie": f"jnn_refresh={token}"})
    assert out.status_code == 204
    assert refresh(api, token).status_code == 401


def test_code_login(api: TestClient) -> None:
    phone = "+916000001072"  # parshad72
    sender.sent.clear()
    assert api.post("/api/v1/auth/code", json={"mobile": phone, "purpose": "LOGIN"}).json()["sent"]
    code = sender.sent[-1][1]
    wrong = "000000" if code != "000000" else "111111"
    check = "/api/v1/auth/code/login"
    assert api.post(check, json={"mobile": phone, "code": wrong}).status_code == 401
    assert api.post(check, json={"mobile": phone, "code": code}).status_code == 200
    assert api.post(check, json={"mobile": phone, "code": code}).status_code == 401  # used
    # Three wrong tries block even the right code.
    api.post("/api/v1/auth/code", json={"mobile": phone, "purpose": "LOGIN"})
    code = sender.sent[-1][1]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(3):
        assert api.post(check, json={"mobile": phone, "code": wrong}).status_code == 401
    assert api.post(check, json={"mobile": phone, "code": code}).status_code == 401
    api.post("/api/v1/auth/code", json={"mobile": phone, "purpose": "LOGIN"})
    fourth = api.post("/api/v1/auth/code", json={"mobile": phone, "purpose": "LOGIN"})
    assert fourth.status_code == 429
    # Admins and unknown people get the same answer, but no code.
    sender.sent.clear()
    for mobile in ("+916000000002", "6123456789"):
        same = api.post("/api/v1/auth/code", json={"mobile": mobile, "purpose": "LOGIN"})
        assert (same.status_code, same.json()) == (200, {"sent": True})
    assert sender.sent == []


def test_citizen_sees_own_tickets_after_a_code(api: TestClient) -> None:
    code = file_one(api, mobile="6555555555")
    body = {"mobile": "6555555555", "purpose": "TRACK"}
    api.post("/api/v1/auth/code", json=body)
    otp = sender.sent[-1][1]
    check = {"mobile": "6555555555", "code": otp}
    assert api.post("/api/v1/auth/code/login", json=check).status_code == 401  # wrong purpose
    mine = api.post("/api/v1/auth/code/tickets", json=check).json()
    assert [t["ticket_code"] for t in mine] == [code]


def test_big_requests_are_refused(api: TestClient) -> None:
    answer = api.post("/api/v1/public/track", headers={"content-length": "99999999"})
    assert answer.status_code == 413


def at_once(count: int, query: str, *values: Any, user: str | None = None) -> list[str]:
    """Runs the same query on many connections at the same moment."""

    def one(_: int) -> str:
        try:
            with psycopg.connect(plain(admin_url())) as db:
                if user:
                    db.execute("SELECT set_config('app.user_id', %s, true)", (user,))
                row = db.execute(query.encode(), values).fetchone()
                return str(row[0]) if row else "none"
        except psycopg.errors.RaiseException:
            return "refused"

    with ThreadPoolExecutor(count) as pool:
        return list(pool.map(one, range(count)))


def test_only_one_decision_wins(api: TestClient) -> None:
    from app.security import token_hash

    token = do_the_work(api, file_one(api))
    results = at_once(
        12, "SELECT jnn.citizen_decide(%s, true, 5::smallint, NULL)::text", token_hash(token)
    )
    assert sorted(results) == ["CLOSED"] + ["refused"] * 11


def test_only_one_start_wins(api: TestClient) -> None:
    code = file_one(api)
    ticket, _, email = ticket_row(code)
    worker = str(sql("SELECT id FROM jnn.users WHERE email = %s", email)[0][0])
    results = at_once(12, "SELECT jnn.worker_start(%s)::text", ticket, user=worker)
    assert results.count("refused") == 11


def test_reminders_run_once_at_the_deadline(api: TestClient, urls: dict[str, str]) -> None:
    code = file_one(api)
    ticket = ticket_row(code)[0]
    clock = "SELECT reminder_count, escalation_level FROM jnn.tickets WHERE id = %s"
    before = sql("SELECT reminder1_at > now() FROM jnn.tickets WHERE id = %s", ticket)
    assert before[0][0]
    run_jobs(urls)
    assert sql(clock, ticket)[0] == (0, 0)  # too early: nothing happens
    for column, expected in (
        ("reminder1_at", (1, 0)),
        ("reminder2_at", (2, 0)),
        ("escalate_at", (2, 1)),
        ("nigam_at", (2, 2)),
    ):
        sql(f"UPDATE jnn.tickets SET {column} = now() - interval '1 second' WHERE id = %s", ticket)
        at_once(8, "SELECT jnn.run_sla()")  # eight copies at the same moment
        assert sql(clock, ticket)[0] == expected, column
    sent = sql(
        "SELECT template, count(*) FROM jnn.notifications WHERE ticket_id = %s AND template IN"
        " ('REMINDER_1', 'REMINDER_2', 'ESCALATED', 'SLA_BREACHED') GROUP BY template",
        ticket,
    )
    assert dict(sent) == {"REMINDER_1": 1, "REMINDER_2": 1, "ESCALATED": 1, "SLA_BREACHED": 1}
    run_jobs(urls)
    assert sql(clock, ticket)[0] == (2, 2)


def test_no_answer_for_72_hours_closes_and_can_be_reopened(api: TestClient) -> None:
    code = file_one(api)
    token = do_the_work(api, code)
    sql("UPDATE jnn.approval_requests SET auto_close_at = now() WHERE decision IS NULL")
    at_once(6, "SELECT jnn.run_auto_close()")
    assert ticket_row(code)[1] == "AUTO_CLOSED"
    view = api.post("/api/v1/public/approval/view", json={"token": token}).json()
    assert view["can_reopen"]
    assert decide(api, token, approve=False, feedback="TEST not fixed").status_code == 200
    assert ticket_row(code)[1] == "REOPENED"


JOBS = ("app.jobs.sla", "app.jobs.alerts", "app.jobs.auto_close", "app.jobs.clean")


def run_jobs(urls: dict[str, str]) -> None:
    """Puts the real jobs in the real queue, then runs a worker until the queue is empty."""
    import app.jobs as jobs

    jobs.settings = make_settings(urls)
    address = urls["jnn_jobs"].replace("postgresql+asyncpg", "postgresql")
    connector = procrastinate.PsycopgConnector(
        conninfo=address, kwargs={"options": "-c search_path=jobs"}
    )

    async def work() -> None:
        with jobs.app.replace_connector(connector) as queue:
            async with queue.open_async():
                for name in JOBS:
                    await queue.configure_task(name).defer_async(timestamp=0)
                await queue.run_worker_async(wait=False, install_signal_handlers=False)

    asyncio.run(work())
    failed = sql("SELECT task_name FROM jobs.procrastinate_jobs WHERE status <> 'succeeded'")
    assert [row for row in failed if row[0].startswith("app.jobs")] == []
    done = sql("SELECT DISTINCT task_name FROM jobs.procrastinate_jobs WHERE status = 'succeeded'")
    assert set(JOBS) <= {row[0] for row in done}


def test_accounts_cannot_use_each_others_functions(urls: dict[str, str]) -> None:
    def denied(account: str, query: str) -> None:
        address = urls[account].replace("postgresql+asyncpg", "postgresql")
        with psycopg.connect(address) as db, pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute(query.encode())

    for account in ("jnn_app", "jnn_public", "jnn_jobs"):
        denied(account, "SELECT * FROM jnn.auth_find('x')")
        denied(account, "SELECT * FROM jnn.tickets_of_mobile('x')")
    for account in ("jnn_app", "jnn_public", "jnn_jobs", "jnn_auth"):
        denied(account, "SELECT password_hash FROM jnn.users")
        denied(account, "SELECT * FROM jnn.otp_challenges")
        denied(account, "SELECT * FROM jnn.refresh_sessions")
        denied(account, "SELECT * FROM jnn.rate_limits")
    denied("jnn_auth", "SELECT * FROM jnn.tickets")
    for account in ("jnn_app", "jnn_public", "jnn_auth"):
        denied(account, "SELECT * FROM jobs.procrastinate_jobs")
    denied("jnn_app", "SELECT link_nonce FROM jnn.approval_requests")
