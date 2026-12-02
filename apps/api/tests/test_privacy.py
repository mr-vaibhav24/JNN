"""Leaving the contact list, deletion, and keep-times."""

import asyncio
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from test_journey import (
    FakeSender,
    FakeStorage,
    complaint,
    decide,
    do_the_work,
    file_one,
    login,
    send,
    sql,
    ticket_row,
)

from app.database import make_engine
from app.main import create_app
from app.privacy import clear_private_data

pytestmark = pytest.mark.database
SECRETS = ("PRIVATE NAME", "PRIVATE STREET", "PRIVATE COLONY", "PRIVATE PROBLEM", "PRIVATE NOTE")
storage = FakeStorage()
sender = FakeSender()


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    sql("DELETE FROM jnn.retention_policies")
    with TestClient(create_app(make_settings(urls), storage, sender)) as client:
        yield client


def ask(api: TestClient, mobile: str, action: str) -> str:
    sql("DELETE FROM jnn.otp_challenges")
    sent = api.post("/api/v1/auth/code", json={"mobile": mobile, "purpose": "ERASE"})
    assert sent.status_code == 200, sent.text
    body = {"mobile": mobile, "code": sender.sent[-1][1], "action": action}
    answer = api.post("/api/v1/auth/code/privacy", json=body)
    assert answer.status_code == 200, answer.text
    again = api.post("/api/v1/auth/code/privacy", json=body)
    assert again.status_code == 401  # a code works once
    return str(answer.json()["status"])


def clear(urls: dict[str, str], files: FakeStorage | None = storage, copies: int = 1) -> list[int]:
    async def work() -> list[int]:
        engine = make_engine(urls["jnn_jobs"], pool_size=10)
        done = await asyncio.gather(*(clear_private_data(engine, files) for _ in range(copies)))
        await engine.dispose()
        return done

    return asyncio.run(work())


def private(mobile: str, **changes: Any) -> dict[str, Any]:
    return complaint(
        mobile=mobile,
        name="PRIVATE NAME",
        address="PRIVATE STREET",
        colony="PRIVATE COLONY",
        description="PRIVATE PROBLEM",
        directory=True,
        **changes,
    )


def citizen_of(code: str) -> Any:
    return sql("SELECT citizen_id FROM jnn.tickets WHERE ticket_code = %s", code)[0][0]


def everything() -> str:
    """Every row of every table in our part of the database, as text."""
    tables = sql("SELECT tablename FROM pg_tables WHERE schemaname = 'jnn'")
    return "\n".join(
        str(sql(f"SELECT string_agg(t::text, chr(10)) FROM jnn.{table[0]} t")) for table in tables
    )


def test_everything_private_is_gone(api: TestClient, urls: dict[str, str]) -> None:
    mobile = "6411111111"
    code = send(api, private(mobile), photos=1).json()["ticket_code"]
    ticket, citizen = ticket_row(code)[0], citizen_of(code)
    token = do_the_work(api, code)
    assert decide(api, token, approve=False, feedback="PRIVATE NOTE").status_code == 200
    token = do_the_work(api, code)
    assert decide(api, token, approve=True, rating=4, feedback="PRIVATE NOTE").status_code == 200
    vault = api.app.state.services.vault  # type: ignore[attr-defined]
    old_hash = vault.keyed_hash("mobile", "+91" + mobile).hex()
    sql(
        "INSERT INTO jnn.ai_calls(ticket_id, direction, channel, recording_consent, audio_key,"
        " transcript) VALUES (%s, 'INBOUND', 'PSTN', true, 'calls/a.ogg', 'PRIVATE NOTE')",
        ticket,
    )
    storage.files["calls/a.ogg"] = b"x"
    keys = [r[0] for r in sql("SELECT object_key FROM jnn.attachments WHERE ticket_id=%s", ticket)]
    assert len(keys) == 3 and all(k in storage.files for k in keys)
    before = everything()
    assert all(s in before for s in SECRETS) and old_hash in before

    assert ask(api, mobile, "ERASE") == "REQUESTED"
    assert clear(urls) == [1]
    after = everything()
    for text in (*SECRETS, old_hash, *keys, "calls/a.ogg"):
        assert text not in after, text
    assert not [k for k in (*keys, "calls/a.ogg") if k in storage.files]
    assert storage.files[f"erasures/{citizen}"] == b"1"
    # The ticket stays for honest totals, and its old links are dead.
    tracked = api.post("/api/v1/public/track", json={"ticket_code": code}).json()
    assert (tracked["status"], tracked["ward_no"]) == ("CLOSED", 72)
    assert decide(api, token, approve=False, feedback="again").status_code == 404
    # A late photo is refused.
    with pytest.raises(psycopg.errors.RaiseException):
        sql(
            "INSERT INTO jnn.attachments(ticket_id, kind, object_key, mime_type, size_bytes)"
            " VALUES (%s, 'AFTER', 'late', 'image/jpeg', 1)",
            ticket,
        )
    # The same phone starts again as a new person.
    new = file_one(api, mobile=mobile)
    assert citizen_of(new) != citizen
    assert clear(urls) == [0]


def test_deletion_waits_for_an_open_complaint(api: TestClient, urls: dict[str, str]) -> None:
    mobile = "6422222222"
    code = send(api, private(mobile)).json()["ticket_code"]
    assert ask(api, mobile, "ERASE") == "REQUESTED"
    assert ask(api, mobile, "ERASE") == "REQUESTED"  # asking twice makes one request
    assert clear(urls) == [0]
    assert "PRIVATE STREET" in everything()  # the worker still needs the address
    citizen = citizen_of(code)
    left = sql("SELECT count(*) FROM jnn.directory_entries WHERE citizen_id = %s", citizen)
    assert left[0][0] == 0  # but the contact list ends at once
    token = do_the_work(api, code)
    assert decide(api, token, approve=True, rating=5).status_code == 200
    assert clear(urls) == [1]
    assert "PRIVATE STREET" not in everything()


def test_delete_now_cancels_open_complaints(api: TestClient, urls: dict[str, str]) -> None:
    mobile = "6433333333"
    codes = [send(api, private(mobile)).json()["ticket_code"] for _ in range(2)]
    do_the_work(api, codes[0])  # waiting for the citizen
    assert ask(api, mobile, "ERASE") == "REQUESTED"
    assert ask(api, mobile, "ERASE_NOW") == "REQUESTED"  # changed their mind
    assert clear(urls) == [1]
    assert [ticket_row(c)[1] for c in codes] == ["CLOSED", "CLOSED"]
    told = "SELECT count(*) FROM jnn.notifications WHERE ticket_id = %s AND template = %s"
    assert sql(told, ticket_row(codes[1])[0], "TASK_CANCELLED")[0][0] == 1
    assert "PRIVATE STREET" not in everything()


def test_a_main_complaint_is_not_cancelled_for_others(
    api: TestClient, urls: dict[str, str]
) -> None:
    main, extra = file_one(api, mobile="6444444441"), file_one(api, mobile="6444444442")
    main_id = str(ticket_row(main)[0])
    joined = api.post(
        f"/api/v1/staff/tickets/{ticket_row(extra)[0]}/merge",
        headers=login(api, "parshad72"),
        json={"main_id": main_id},
    )
    assert joined.status_code == 200
    assert ask(api, "6444444441", "ERASE_NOW") == "REQUESTED"
    assert clear(urls) == [0]
    assert ticket_row(main)[1] == "TODO"
    token = do_the_work(api, main)
    assert decide(api, token, approve=True, rating=5).status_code == 200
    assert clear(urls) == [1]


def test_leaving_the_contact_list(api: TestClient) -> None:
    mobile = "6455555555"
    citizen = citizen_of(send(api, private(mobile)).json()["ticket_code"])
    assert ask(api, mobile, "LEAVE_DIRECTORY") == "DONE"
    entries = sql("SELECT count(*) FROM jnn.directory_entries WHERE citizen_id = %s", citizen)
    assert entries[0][0] == 0
    rows = sql(
        "SELECT purpose, withdrawn_at IS NOT NULL FROM jnn.consents WHERE citizen_id = %s"
        " ORDER BY purpose",
        citizen,
    )
    assert rows == [("COMPLAINT", False), ("DIRECTORY", True)]
    assert ask(api, "6455555556", "LEAVE_DIRECTORY") == "NOTHING_SAVED"
    assert ask(api, "6455555556", "ERASE_NOW") == "NOTHING_SAVED"


def test_nobody_can_delete_for_someone_else(api: TestClient) -> None:
    mobile = "6466666666"
    file_one(api, mobile=mobile)
    body = {"mobile": mobile, "code": "000000", "action": "ERASE_NOW"}
    assert api.post("/api/v1/auth/code/privacy", json=body).status_code == 401
    # A tracking code is not enough.
    api.post("/api/v1/auth/code", json={"mobile": mobile, "purpose": "TRACK"})
    body["code"] = sender.sent[-1][1]
    assert api.post("/api/v1/auth/code/privacy", json=body).status_code == 401
    waiting = sql(
        "SELECT count(*) FROM jnn.erasure_requests r JOIN jnn.citizens c ON c.id = r.citizen_id"
        " WHERE r.state = 'REQUESTED'"
    )
    assert waiting[0][0] == 0


def test_storage_problem_is_tried_again(api: TestClient, urls: dict[str, str]) -> None:
    class Broken(FakeStorage):
        def delete(self, key: str) -> None:
            raise OSError

        def save(self, key: str, data: bytes) -> None:
            raise OSError

    mobile = "6477777777"
    code = send(api, private(mobile), photos=1).json()["ticket_code"]
    key = sql("SELECT object_key FROM jnn.attachments WHERE ticket_id = %s", ticket_row(code)[0])[
        0
    ][0]
    ask(api, mobile, "ERASE_NOW")
    assert clear(urls, Broken()) == [1]
    assert key in storage.files and key in everything()
    assert sql("SELECT files FROM jnn.privacy_status()")[0][0] == 1
    clear(urls, None)  # no storage set up: still waiting
    clear(urls)
    assert key not in storage.files and key not in everything()


def test_many_workers_delete_once(api: TestClient, urls: dict[str, str]) -> None:
    for n in range(5):
        mobile = f"648000000{n}"
        file_one(api, mobile=mobile)
        ask(api, mobile, "ERASE_NOW")
    assert sum(clear(urls, copies=6)) == 5
    done = sql("SELECT count(*) FROM jnn.audit_log WHERE action = 'ERASED'")[0][0]
    people = sql("SELECT count(*) FROM jnn.citizens WHERE erased_at IS NOT NULL")[0][0]
    assert done == people


def test_new_complaints_during_deletion_are_never_lost(
    api: TestClient, urls: dict[str, str]
) -> None:
    mobile = "6490000000"
    file_one(api, mobile=mobile)
    ask(api, mobile, "ERASE")
    phone_hash = api.app.state.services.vault.keyed_hash("mobile", "+91" + mobile)  # type: ignore[attr-defined]
    sql("UPDATE jnn.erasure_requests SET cancel_open = true WHERE state = 'REQUESTED'")
    query = (
        "SELECT CASE WHEN %s THEN (SELECT jnn.erase_one(r.id)::text FROM jnn.erasure_requests r"
        " WHERE r.state = 'REQUESTED' LIMIT 1) ELSE jnn.submit_complaint(gen_random_uuid(), 'T',"
        " 'x', %s, w.id, c.id, NULL, NULL, 'T', 'T', 'T', NULL, NULL, 'WEB_GUEST', 'MEDIUM', false,"
        " 'test-v1', 'en') END FROM jnn.wards w, jnn.categories c"
        " WHERE w.ward_no = 72 AND c.code = 'LIGHT'"
    )
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(lambda n: sql(query, n % 4 == 0, phone_hash), range(12)))
    # Every ticket is either completely cleared or completely kept.
    mixed = (
        "SELECT count(*) FROM jnn.tickets t JOIN jnn.citizens c ON c.id = t.citizen_id"
        " WHERE (t.erased_at IS NULL) <> (c.erased_at IS NULL)"
    )
    assert sql(mixed)[0][0] == 0
    clear(urls)  # a request that met a new complaint waits, then finishes here
    assert sql("SELECT requests FROM jnn.privacy_status()")[0][0] == 0
    assert sql(mixed)[0][0] == 0


def test_restored_old_backup_is_cleaned_again(api: TestClient, urls: dict[str, str]) -> None:
    code = send(api, private("6401010101")).json()["ticket_code"]
    citizen = citizen_of(code)
    assert sql("SELECT jnn.erase_again(%s)", citizen)[0][0] is True
    assert sql("SELECT jnn.erase_again(%s)", uuid4())[0][0] is False
    assert clear(urls) == [1]
    assert sql("SELECT jnn.erase_again(%s)", citizen)[0][0] is False
    saved = sql(
        "SELECT t.address, c.full_name FROM jnn.tickets t"
        " JOIN jnn.citizens c ON c.id = t.citizen_id WHERE c.id = %s",
        citizen,
    )
    assert saved == [("[removed]", "[removed]")]


# ---------- keep-times ----------
def test_only_nagar_nigam_sets_keep_times(api: TestClient) -> None:
    url, body = "/api/v1/staff/keep-times", {"data_type": "CLOSED_TICKETS", "keep_days": 365}
    for name in ("parshad72", "worker721"):
        assert api.post(url, headers=login(api, name), json=body).status_code == 403
        assert api.get(url, headers=login(api, name)).json() == []
    nigam = login(api, "nigam")
    assert api.post(url, headers=nigam, json={**body, "keep_days": 5}).status_code == 422
    assert api.post(url, headers=nigam, json=body).status_code == 200
    assert api.get(url, headers=nigam).json() == [body]
    assert api.post(url, json=body).status_code == 401


def test_old_closed_complaints_are_cleared(api: TestClient, urls: dict[str, str]) -> None:
    def closed(mobile: str, days: int, **changes: Any) -> Any:
        code = send(api, complaint(mobile=mobile, name="OLD NAME", **changes)).json()
        ticket = ticket_row(code["ticket_code"])[0]
        sql(
            "UPDATE jnn.tickets SET status = 'CLOSED',"
            " closed_at = now() - make_interval(days => %s) WHERE id = %s",
            days,
            ticket,
        )
        sql(
            "UPDATE jnn.citizens SET created_at = now() - interval '9 years' WHERE id ="
            " (SELECT citizen_id FROM jnn.tickets WHERE id = %s)",
            ticket,
        )
        return ticket

    old = closed("6511111111", 400)
    recent = closed("6522222222", 10)
    member = closed("6533333333", 400, directory=True)
    still_open = ticket_row(file_one(api, mobile="6544444444"))[0]

    def state() -> list[tuple[bool, bool]]:
        return [
            sql(
                "SELECT t.erased_at IS NOT NULL, c.erased_at IS NOT NULL FROM jnn.tickets t"
                " JOIN jnn.citizens c ON c.id = t.citizen_id WHERE t.id = %s",
                t,
            )[0]
            for t in (old, recent, member, still_open)
        ]

    assert sql("SELECT jnn.run_retention()")[0][0] == 0  # nothing is approved yet
    assert state() == [(False, False)] * 4
    api.post(
        "/api/v1/staff/keep-times",
        headers=login(api, "nigam"),
        json={"data_type": "CLOSED_TICKETS", "keep_days": 365},
    )
    address = urls["jnn_jobs"].replace("postgresql+asyncpg", "postgresql")
    with psycopg.connect(address) as db:
        db.execute("SELECT jnn.run_retention()")
    # Someone in the contact list stays there, but the old complaint is cleared.
    assert state() == [(True, True), (False, False), (True, False), (False, False)]


def test_accounts_cannot_use_private_functions(urls: dict[str, str]) -> None:
    for account in ("jnn_app", "jnn_public", "jnn_auth"):
        address = urls[account].replace("postgresql+asyncpg", "postgresql")
        for query in (
            "SELECT jnn.erase_one(gen_random_uuid())",
            "SELECT jnn._erase_citizen(gen_random_uuid())",
            "SELECT jnn.erase_again(gen_random_uuid())",
            "SELECT jnn.run_retention()",
            "SELECT * FROM jnn.files_to_delete",
            "SELECT * FROM jnn.erasure_requests",
        ):
            with psycopg.connect(address) as db:
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    db.execute(query.encode())
