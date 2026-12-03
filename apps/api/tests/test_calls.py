"""Call-back requests and reminder calls, on a real PostgreSQL with made-up people."""

import asyncio
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from pydantic import SecretStr
from test_journey import FakeSender, FakeStorage, login, sql

from app.config import Settings
from app.database import make_engine
from app.main import create_app
from app.phone import GREETING, Exotel, LogPhone, make_phone, make_reminder_calls

P, S = "/api/v1/public/callbacks", "/api/v1/staff/callbacks"


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    sql("DELETE FROM jnn.callbacks")
    with TestClient(create_app(make_settings(urls), FakeStorage(), FakeSender())) as client:
        yield client


def ward_id(number: int) -> int:
    return int(sql("SELECT id FROM jnn.wards WHERE ward_no = %s", number)[0][0])


def ask(api: TestClient, **changes: Any) -> Any:
    body = {
        "name": "TEST Caller", "mobile": "6955555555", "ward_id": ward_id(72),
        "consent": True, "language": "hi", **changes,
    }  # fmt: skip
    return api.post(P, json=body)


# ---------- no database ----------
def test_the_greeting_is_listed() -> None:
    listed = (Path(__file__).parents[3] / "docs" / "COMPANIES.md").read_text(encoding="utf-8")
    assert GREETING in listed


def test_phone_company_request() -> None:
    seen: list[httpx.Request] = []

    def company(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200)

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(company)) as client:
            phone = Exotel(client, "api.exotel.com", "test1", ("k", "t"), "+911", "7")
            await phone.call("+916", "reminder:1")

    asyncio.run(run())
    assert str(seen[0].url) == "https://api.exotel.com/v1/Accounts/test1/Calls/connect"
    assert seen[0].headers["authorization"].startswith("Basic ")
    form = parse_qs(seen[0].content.decode())
    assert form["From"] == ["+916"] and form["CustomField"] == ["reminder:1"]
    assert form["Url"] == ["http://my.exotel.com/test1/exoml/start_voice/7"]


def test_phone_settings() -> None:
    settings = Settings(environment="test")
    client = httpx.AsyncClient()
    assert isinstance(make_phone(settings, client), LogPhone)
    settings.environment = "production"
    assert make_phone(settings, client) is None
    settings.phone_account, settings.phone_number = "test1", "+911"
    settings.phone_key, settings.phone_token = "k", SecretStr("t")
    assert make_phone(settings, client) is None  # no call flow yet
    settings.phone_flow = "7"
    assert isinstance(make_phone(settings, client), Exotel)
    settings.phone_account = "../test1"
    with pytest.raises(ValueError):
        make_phone(settings, client)


# ---------- call-backs ----------
@pytest.mark.database
def test_a_call_back_stays_in_the_ward(api: TestClient) -> None:
    assert ask(api).status_code == 201
    assert ask(api, name="TEST Other", ward_id=ward_id(44)).status_code == 201  # changes nothing
    parshad, far = login(api, "parshad72"), login(api, "parshad44")
    rows = api.get(S, headers=parshad).json()
    assert [(r["name"], r["ward_no"]) for r in rows] == [("TEST Caller", 72)]
    assert "6955555555" not in str(rows)
    item = rows[0]["id"]
    assert api.get(S, headers=far).json() == []
    assert len(api.get(S, headers=login(api, "nigam")).json()) == 1
    assert api.get(S, headers=login(api, "worker721")).status_code == 403
    for path, body in (("number", {}), ("result", {"reached": True})):
        assert api.post(f"{S}/{item}/{path}", headers=far, json=body).status_code == 403
    got = api.post(f"{S}/{item}/number", headers=parshad)
    assert got.json() == {"mobile": "+916955555555"}
    seen = "SELECT count(*) FROM jnn.audit_log WHERE action = 'CALLBACK_NUMBER_SEEN'"
    assert sql(seen)[0][0] == 1
    for left in (1, 1, 0):  # three tries without an answer
        answer = api.post(f"{S}/{item}/result", headers=parshad, json={"reached": False})
        assert answer.status_code == 200
        assert sql("SELECT count(*) FROM jnn.callbacks")[0][0] == left
    ask(api)
    item = api.get(S, headers=parshad).json()[0]["id"]
    api.post(f"{S}/{item}/result", headers=parshad, json={"reached": True})
    assert sql("SELECT count(*) FROM jnn.callbacks")[0][0] == 0


@pytest.mark.database
def test_wrong_requests_are_refused(api: TestClient) -> None:
    assert ask(api, consent=False).status_code == 422
    assert ask(api, mobile="12345678901").status_code == 422
    assert ask(api, ward_id=999999).status_code == 422
    sql("DELETE FROM jnn.rate_limits")
    answers = [ask(api).status_code for _ in range(5)]
    assert answers == [201, 201, 201, 429, 429]


@pytest.mark.database
def test_old_and_unwanted_requests_go(api: TestClient) -> None:
    ask(api)
    gone = "SELECT jnn.privacy_ask_erase((SELECT mobile_hash FROM jnn.callbacks), true)"
    assert sql(gone)[0][0] is True  # this person has no complaint, only a call-back
    assert sql("SELECT count(*) FROM jnn.callbacks")[0][0] == 0
    ask(api)
    sql("UPDATE jnn.callbacks SET created_at = now() - interval '31 days'")
    sql("SELECT jnn.callbacks_clear()")
    assert sql("SELECT count(*) FROM jnn.callbacks")[0][0] == 0


# ---------- reminder calls ----------
DAY, NIGHT = "2026-12-03T10:00:00+05:30", "2026-12-03T21:00:00+05:30"


@pytest.mark.database
@pytest.mark.parametrize(
    ("at", "allowed"), [("07:59:59", False), ("08:00", True), ("20:59:59", True), ("21:00", False)]
)
def test_quiet_hours(urls: dict[str, str], at: str, allowed: bool) -> None:
    found = sql("SELECT jnn.is_call_time(CAST(%s AS timestamptz))", f"2026-12-03T{at}+05:30")
    assert found[0][0] is allowed


class FakePhone:
    def __init__(self, broken: bool = False) -> None:
        self.calls: list[tuple[str, str]] = []  # number and key
        self.broken = broken

    async def call(self, number: str, key: str) -> None:
        self.calls.append((number, key))
        if self.broken:
            raise RuntimeError("TEST broken")


@pytest.mark.database
def test_one_call_about_all_late_complaints(
    api: TestClient, urls: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    worker = sql("SELECT id FROM jnn.users WHERE email = 'worker721@example.com'")[0][0]
    sql(
        "INSERT INTO jnn.citizens(id, full_name, mobile_enc, mobile_hash) VALUES"
        " ('00000000-0000-0000-0000-0000000000c1', 'TEST C', 'x', 'y')"
    )
    for n in range(2):
        sql(
            "INSERT INTO jnn.tickets(id, citizen_id, ward_id, category_id, description, address,"
            " source, status, worker_id, idempotency_key)"
            " SELECT %s, '00000000-0000-0000-0000-0000000000c1', %s, min(id), 'TEST x', 'TEST',"
            " 'WEB_GUEST', 'IN_PROGRESS', %s, gen_random_uuid() FROM jnn.categories",
            f"00000000-0000-0000-0000-00000000000{n}", ward_id(72), worker,
        )  # fmt: skip
        for template in ("REMINDER_1", "REMINDER_2"):
            sql(
                "INSERT INTO jnn.notifications(ticket_id, user_id, template, dedupe_key)"
                " VALUES (%s, %s, %s, %s)",
                f"00000000-0000-0000-0000-00000000000{n}", worker, template, f"t{n}{template}",
            )  # fmt: skip
    assert sql("SELECT count(*) FROM jnn.reminder_calls")[0][0] == 2  # not for the first reminder
    claim = "SELECT count(*) FROM jnn.reminder_calls_claim(20, CAST(%s AS timestamptz))"
    assert sql(claim, NIGHT)[0][0] == 0

    def run(phone: FakePhone) -> int:
        async def go() -> int:
            engine = make_engine(urls["jnn_jobs"])
            try:
                return await make_reminder_calls(engine, phone)
            finally:
                await engine.dispose()

        return asyncio.run(go())

    # The real clock may say night while this test runs.
    sql(
        "CREATE OR REPLACE FUNCTION jnn.is_call_time(p_at timestamptz) RETURNS boolean"
        " LANGUAGE sql IMMUTABLE AS 'SELECT true'"
    )
    broken, phone = FakePhone(broken=True), FakePhone()
    assert run(broken) == 0 and len(broken.calls) == 1
    assert run(phone) == 0  # waits 15 minutes before the next try
    sql("UPDATE jnn.reminder_calls SET call_after = now()")
    assert run(phone) == 1
    assert len(phone.calls) == 1  # both complaints in one call
    sql("UPDATE jnn.reminder_calls SET done_at = NULL, call_after = now() WHERE attempts > 0")
    kinds = sql("SELECT DISTINCT direction FROM jnn.ai_calls")
    assert kinds == [("OUTBOUND_REMINDER",)]
    # Finished work is not called about.
    sql("UPDATE jnn.tickets SET status = 'PENDING_APPROVAL' WHERE description = 'TEST x'")
    assert run(phone) == 0 and len(phone.calls) == 1
    assert sql("SELECT count(*) FROM jnn.reminder_calls WHERE skipped_at IS NULL")[0][0] == 0
    # Old alerts are removed together with their calls.
    sql("DELETE FROM jnn.notifications")
    assert sql("SELECT count(*) FROM jnn.reminder_calls")[0][0] == 0
