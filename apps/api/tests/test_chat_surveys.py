"""Staff chat, surveys and the daily export file, on a real PostgreSQL."""

import asyncio
import io
import time
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from test_journey import FakeSender, FakeStorage, file_one, login, sql, ticket_row

from app.database import make_engine
from app.exports import save_daily_exports
from app.main import create_app

pytestmark = pytest.mark.database
storage = FakeStorage()
C = "/api/v1/staff/chat"
Who = dict[str, str]


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    with TestClient(create_app(make_settings(urls), storage, FakeSender())) as client:
        yield client


def ward_id(number: int) -> int:
    return int(sql("SELECT id FROM jnn.wards WHERE ward_no = %s", number)[0][0])


def user_id(name: str) -> str:
    return str(sql("SELECT id FROM jnn.users WHERE email = %s", f"{name}@example.com")[0][0])


def say(api: TestClient, who: Who, thread: str, words: str = "TEST hello") -> Any:
    return api.post(f"{C}/threads/{thread}/messages", headers=who, json={"body": words})


def threads(api: TestClient, who: Who) -> Any:
    return api.get(f"{C}/threads", headers=who).json()


def bodies(api: TestClient, who: Who, thread: str) -> list[str]:
    answer = api.get(f"{C}/threads/{thread}/messages", headers=who)
    return [m["body"] for m in answer.json()]


# ---------- chat ----------
def test_two_people_chat_and_nobody_else_sees_it(api: TestClient) -> None:
    parshad, worker, other = (login(api, n) for n in ("parshad72", "worker721", "parshad44"))
    opened = api.post(f"{C}/people/{user_id('worker721')}", headers=parshad)
    assert opened.status_code == 200, opened.text
    thread = opened.json()["id"]
    back = api.post(f"{C}/people/{user_id('parshad72')}", headers=worker)
    assert back.json()["id"] == thread  # the same chat from both sides
    sent = say(api, parshad, thread)
    assert sent.status_code == 201, sent.text
    assert threads(api, worker)[0]["unread"] == 1 and threads(api, parshad)[0]["unread"] == 0
    assert bodies(api, worker, thread) == ["TEST hello"]
    read = {"to": sent.json()["id"]}
    assert api.post(f"{C}/threads/{thread}/read", headers=worker, json=read).is_success
    assert threads(api, worker)[0]["unread"] == 0
    for stranger in (other, login(api, "nigam"), login(api, "dev")):
        assert bodies(api, stranger, thread) == []
        assert say(api, stranger, thread).status_code == 403
        assert all(t["id"] != thread for t in threads(api, stranger))


def test_who_can_be_found(api: TestClient) -> None:
    people = api.get(f"{C}/people", headers=login(api, "parshad72")).json()
    assert {p["ward_no"] for p in people if p["role"] == "WORKER"} == {72}
    assert {p["role"] for p in people} == {"WORKER", "NIGAM_ADMIN"}
    people = api.get(f"{C}/people", headers=login(api, "worker721")).json()
    assert [(p["role"], p["ward_no"]) for p in people] == [("PARSHAD", 72)]
    far = api.post(f"{C}/people/{user_id('parshad44')}", headers=login(api, "worker721"))
    assert far.status_code == 403


def test_complaint_chat_follows_the_worker(api: TestClient) -> None:
    ticket, _, email = ticket_row(file_one(api))
    name = email.split("@")[0]
    parshad, worker = login(api, "parshad72"), login(api, name)
    thread = api.post(f"{C}/tickets/{ticket}", headers=parshad).json()["id"]
    assert api.post(f"{C}/tickets/{ticket}", headers=worker).json()["id"] == thread
    assert say(api, worker, thread).status_code == 201
    far = api.post(f"{C}/tickets/{ticket}", headers=login(api, "parshad44"))
    assert far.status_code == 403
    assert bodies(api, login(api, "nigam"), thread) == ["TEST hello"]
    new = sql(
        "SELECT split_part(u.email, '@', 1) FROM jnn.users u JOIN jnn.worker_profiles p"
        " ON p.user_id = u.id WHERE p.ward_id = %s AND u.email <> %s LIMIT 1",
        ward_id(72),
        email,
    )[0][0]
    sql("UPDATE jnn.tickets SET worker_id = %s WHERE id = %s", user_id(new), ticket)
    assert bodies(api, worker, thread) == [] and say(api, worker, thread).status_code == 403
    assert bodies(api, login(api, new), thread) == ["TEST hello"]
    # Deleting the citizen's details clears the chat about them.
    sql("UPDATE jnn.tickets SET erased_at = now() WHERE id = %s", ticket)
    assert bodies(api, parshad, thread) == ["[removed]"]
    assert say(api, parshad, thread).status_code == 409


WEBM = bytes.fromhex("1a45dfa3") + b"TEST voice" * 20  # made-up sound: only its first bytes count


def voice(api: TestClient, who: Who, thread: str, data: bytes = WEBM, seconds: int = 7) -> Any:
    files = {"voice": ("note.webm", data, "audio/webm")}
    return api.post(
        f"{C}/threads/{thread}/voice", headers=who, data={"seconds": seconds}, files=files
    )


def test_voice_notes_only_for_the_chat(api: TestClient) -> None:
    parshad, worker = login(api, "parshad72"), login(api, "worker722")
    thread = api.post(f"{C}/people/{user_id('worker722')}", headers=parshad).json()["id"]
    sent = voice(api, parshad, thread)
    assert sent.status_code == 201, sent.text
    said = api.get(f"{C}/threads/{thread}/messages", headers=worker).json()[-1]
    assert said["voice_seconds"] == 7 and said["body"] == "[voice note]"
    heard = api.get(f"{C}/messages/{said['id']}/voice", headers=worker)
    assert heard.status_code == 200 and heard.content == WEBM
    assert heard.headers["content-type"] == "audio/webm"
    for stranger in (login(api, "parshad44"), login(api, "nigam")):
        assert api.get(f"{C}/messages/{said['id']}/voice", headers=stranger).status_code == 404
        before = len(storage.files)
        assert voice(api, stranger, thread).status_code == 403
        assert len(storage.files) == before  # a refused sound is not kept
    assert voice(api, worker, thread, b"<html>" * 50).status_code == 422
    assert voice(api, worker, thread, seconds=121).status_code == 422
    big = bytes.fromhex("1a45dfa3") + bytes(2 * 1024 * 1024)
    assert voice(api, worker, thread, big).status_code == 413


def test_voice_notes_wait_when_the_store_is_down(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    parshad = login(api, "parshad72")
    thread = api.post(f"{C}/people/{user_id('worker722')}", headers=parshad).json()["id"]

    def down(key: str, data: bytes) -> None:
        raise OSError("TEST store is down")

    monkeypatch.setattr(storage, "save", down)
    answer = voice(api, parshad, thread)
    assert answer.status_code == 503 and answer.json()["detail"] == "voice_not_available"


def test_deleting_a_complaint_deletes_its_voice_notes(api: TestClient) -> None:
    ticket, _, email = ticket_row(file_one(api))
    worker = login(api, email.split("@")[0])
    thread = api.post(f"{C}/tickets/{ticket}", headers=worker).json()["id"]
    assert voice(api, worker, thread).status_code == 201
    key = sql("SELECT voice_object_key FROM jnn.messages WHERE thread_id = %s", thread)[0][0]
    sql("UPDATE jnn.tickets SET erased_at = now() WHERE id = %s", ticket)
    assert sql("SELECT voice_object_key FROM jnn.messages WHERE thread_id = %s", thread) == [
        (None,)
    ]
    assert sql("SELECT count(*) FROM jnn.files_to_delete WHERE object_key = %s", key) == [(1,)]


def test_notices(api: TestClient) -> None:
    nigam, parshad = login(api, "nigam"), login(api, "parshad72")
    worker, far = login(api, "worker721"), login(api, "worker441")

    def notice(who: Who, audience: str) -> Any:
        body = {"title": "TEST Notice", "body": "TEST words", "audience": audience}
        return api.post(f"{C}/notices", headers=who, json=body)

    assert notice(worker, "WORKER").status_code == 403
    assert notice(parshad, "PARSHAD").status_code == 403
    ours = notice(parshad, "WORKER")
    assert ours.status_code == 201, ours.text
    assert bodies(api, worker, ours.json()["id"]) == ["TEST words"]
    assert bodies(api, far, ours.json()["id"]) == []
    all_parshads = notice(nigam, "PARSHAD").json()["id"]
    assert bodies(api, parshad, all_parshads) == ["TEST words"]
    assert bodies(api, worker, all_parshads) == []
    assert say(api, parshad, all_parshads).status_code == 403  # only the writer writes
    shown = next(t for t in threads(api, parshad) if t["id"] == all_parshads)
    assert not shown["can_post"] and shown["title"] == "TEST Notice"


def test_live_news_has_no_words(api: TestClient) -> None:
    parshad, worker = login(api, "parshad72"), login(api, "worker721")
    thread = api.post(f"{C}/people/{user_id('worker721')}", headers=parshad).json()["id"]
    with api.websocket_connect(f"{C}/live") as live:
        live.send_text(worker["Authorization"].removeprefix("Bearer "))
        assert live.receive_text() == "ready"
        time.sleep(1)  # the server may still be connecting to the database
        assert say(api, parshad, thread, "TEST secret words").status_code == 201
        assert live.receive_text() == thread
        live.close()
        # The test tool stops the server's side at once, so let it finish first.
        time.sleep(1)
    assert api.app.state.hub.people == {}  # type: ignore[attr-defined]


@pytest.mark.parametrize("token", ["", "bad", "a.b.c"])
def test_live_needs_a_login(api: TestClient, token: str) -> None:
    with (
        pytest.raises(WebSocketDisconnect) as closed,
        api.websocket_connect(f"{C}/live") as live,
    ):
        live.send_text(token)
        live.receive_text()
    assert closed.value.code == 4401


def test_too_many_messages_are_refused(api: TestClient) -> None:
    parshad = login(api, "parshad72")
    thread = api.post(f"{C}/people/{user_id('worker721')}", headers=parshad).json()["id"]
    answers = {say(api, parshad, thread).status_code for _ in range(62)}
    assert answers == {201, 429}
    sql("DELETE FROM jnn.rate_limits")
    for bad in ("", "   ", "x" * 4001):
        assert say(api, parshad, thread, bad).status_code == 422


# ---------- surveys ----------
QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "q1", "kind": "CHOICE", "text_en": "TEST Water?", "text_hi": "TEST पानी?",
        "choices": ["Good", "Bad"],
    },
    {"id": "q2", "kind": "RATING", "text_en": "TEST Rate it", "text_hi": "TEST अंक दें"},
    {
        "id": "q3", "kind": "TEXT", "text_en": "TEST Words", "text_hi": "TEST शब्द",
        "required": False,
    },
]  # fmt: skip
GOOD = {"q1": "Good", "q2": 4, "q3": "TEST answer"}


def make(api: TestClient, who: Who, **changes: Any) -> Any:
    now = datetime.now(UTC)
    body = {
        "title": "TEST Survey",
        "questions": QUESTIONS,
        "opens_at": (now - timedelta(hours=1)).isoformat(),
        "closes_at": (now + timedelta(days=1)).isoformat(),
        **changes,
    }
    return api.post("/api/v1/staff/surveys", headers=who, json=body)


def answer(api: TestClient, slug: str, answers: Any, ward: int = 72, contact: Any = None) -> Any:
    body = {"ward_id": ward_id(ward), "answers": answers, "contact": contact, "language": "en"}
    return api.post(f"/api/v1/public/surveys/{slug}", json=body)


def test_survey_from_start_to_end(api: TestClient) -> None:
    parshad, other = login(api, "parshad72"), login(api, "parshad44")
    made = make(api, parshad)
    assert made.status_code == 201, made.text
    survey, slug = made.json()["id"], made.json()["slug"]
    api.cookies.clear()
    page = api.get(f"/api/v1/public/surveys/{slug}")
    assert page.status_code == 200, page.text
    assert [w["ward_no"] for w in page.json()["wards"]] == [72]
    assert answer(api, slug, GOOD).status_code == 201
    assert answer(api, slug, {"q1": "Bad", "q2": 1}).status_code == 201
    far = answer(api, slug, GOOD, ward=44)
    assert far.status_code == 422, far.text
    bad_answers: list[dict[str, Any]] = [
        {}, {"q1": "Other", "q2": 3}, {"q1": "Good", "q2": 6}, {"q1": "Good", "q2": "4"},
        {**GOOD, "q9": "x"}, {**GOOD, "q3": "x" * 1001},
    ]  # fmt: skip
    for bad in bad_answers:
        assert answer(api, slug, bad).status_code == 422, bad
    url = f"/api/v1/staff/surveys/{survey}"
    found = api.get(f"{url}/results", headers=parshad)
    assert found.status_code == 200, found.text
    choice, rating, words = found.json()["results"]
    assert choice["counts"] == {"Good": 1, "Bad": 1} and rating["average"] == 2.5
    assert words["words"] == ["TEST answer"]
    assert api.get(f"{url}/results", headers=other).status_code == 404
    assert api.post(f"{url}/close", headers=other).status_code == 403
    assert api.get("/api/v1/staff/surveys", headers=other).json() == []
    assert api.get("/api/v1/staff/surveys", headers=parshad).json()[0]["answers"] == 2
    assert api.get("/api/v1/staff/surveys", headers=login(api, "worker721")).status_code == 403
    assert api.post(f"{url}/close", headers=parshad).status_code == 200
    assert api.get(f"/api/v1/public/surveys/{slug}").status_code == 404
    assert answer(api, slug, GOOD).status_code == 404


def test_survey_contact_only_with_consent_and_one_answer(api: TestClient) -> None:
    nigam = login(api, "nigam")
    made = make(api, nigam).json()
    contact = {"name": "TEST Contact", "mobile": "6955555555", "consent": True}
    refused = answer(api, made["slug"], GOOD, contact={**contact, "consent": False})
    assert refused.status_code == 422
    for rating in (5, 2):
        sent = answer(api, made["slug"], {**GOOD, "q2": rating}, contact=contact)
        assert sent.status_code == 201, sent.text
    saved = sql("SELECT answers FROM jnn.survey_responses WHERE survey_id = %s", made["id"])
    assert len(saved) == 1 and saved[0][0]["q2"] == 2
    results = api.get(f"/api/v1/staff/surveys/{made['id']}/results", headers=nigam).text
    assert "TEST Contact" not in results and "6955555555" not in results


def test_bad_surveys_are_refused(api: TestClient) -> None:
    nigam, parshad = login(api, "nigam"), login(api, "parshad72")
    now = datetime.now(UTC).isoformat()
    bad_surveys: list[dict[str, Any]] = [
        {"questions": []}, {"questions": [QUESTIONS[0]] * 2}, {"closes_at": now, "opens_at": now},
        {"questions": [{**QUESTIONS[0], "choices": ["One"]}]}, {"title": "x"},
        {"ward_id": ward_id(72), "zone_id": 1},
    ]  # fmt: skip
    for bad in bad_surveys:
        assert make(api, nigam, **bad).status_code == 422, bad
    assert make(api, parshad, zone_id=1).status_code == 403
    assert make(api, login(api, "worker721")).status_code == 403
    # A Parshad's survey always belongs to the own ward.
    made = make(api, parshad, ward_id=ward_id(44)).json()
    ward = sql("SELECT ward_id FROM jnn.surveys WHERE id = %s", made["id"])[0][0]
    assert ward == ward_id(72)


# ---------- daily export ----------
def test_daily_export(api: TestClient, urls: dict[str, str]) -> None:
    code = file_one(api)

    async def run() -> list[str]:
        engine = make_engine(urls["jnn_jobs"])
        try:
            await save_daily_exports(engine, storage)
            return await save_daily_exports(engine, storage)  # again: no second file
        finally:
            await engine.dispose()

    sql(
        "INSERT INTO jnn.ai_calls(direction, channel, recording_consent, transcript, duration_sec)"
        " VALUES ('INBOUND', 'WEBRTC', true, 'TEST secret words', 77)"
    )
    keys = asyncio.run(run())
    nigam = login(api, "nigam")
    files = api.get("/api/v1/staff/exports", headers=nigam).json()
    assert [f["kind"] for f in files] == ["calls", "tickets", "workers"]
    assert all(f["rows"] >= 1 for f in files)
    day = f"/api/v1/staff/exports/{files[0]['day']}"
    url = f"{day}/tickets"
    got = api.get(url, headers=nigam)
    assert got.status_code == 200 and got.content == storage.files[keys[0]]
    with zipfile.ZipFile(io.BytesIO(got.content)) as book:
        everything = b"".join(book.read(n) for n in book.namelist())
    assert code.encode() in everything
    for private in (b"TEST Citizen", b"6999999999", b"TEST street", b"TEST light"):
        assert private not in everything
    assert sql("SELECT count(*) FROM jnn.audit_log WHERE action = 'EXPORTED'")[0][0] == 1
    for kind in ("workers", "calls"):
        data = api.get(f"{day}/{kind}", headers=nigam).content
        with zipfile.ZipFile(io.BytesIO(data)) as book:
            words = b"".join(book.read(n) for n in book.namelist())
        assert b"TEST secret words" not in words and b"6999999999" not in words
    assert api.get(f"{day}/people", headers=nigam).status_code == 422
    parshad = login(api, "parshad72")
    assert api.get("/api/v1/staff/exports", headers=parshad).json() == []
    assert api.get(url, headers=parshad).status_code == 404
    assert api.get(url, headers=login(api, "worker721")).status_code == 403
    # Files older than 30 days are deleted.
    sql(
        "UPDATE jnn.export_files SET day = day - 31, object_key = 'exports/old-' || kind || '.xlsx'"
    )
    asyncio.run(run())
    assert sql("SELECT 1 FROM jnn.files_to_delete WHERE object_key = 'exports/old-calls.xlsx'")
