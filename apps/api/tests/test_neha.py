"""Neha's calls through the core server, on a real PostgreSQL with made-up calls."""

import base64
import io
import json
import wave
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from pydantic import SecretStr
from test_journey import FakeSender, FakeStorage, login, sql

from app.main import create_app
from app.routes.neha import hide_numbers

N = "/internal/neha"
KEY = {"Authorization": "Bearer " + "e" * 64}
storage = FakeStorage()


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    settings = make_settings(urls)
    settings.neha_key = SecretStr("e" * 64)
    with TestClient(create_app(settings, storage, FakeSender())) as client:
        yield client


def start(api: TestClient, recording: bool = True, training: bool = False, ip: str = "t") -> Any:
    body = {"ip": ip, "recording": recording, "training": training}
    answer = api.post(f"{N}/calls", headers=KEY, json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()["id"]


def ticket(api: TestClient, call: str, **changes: Any) -> Any:
    ward = api.post(f"{N}/ward", headers=KEY, json={"ward_no": 72}).json()[0]["ward_id"]
    body = {
        "call": call, "name": "TEST Caller", "mobile": "6988888888", "ward_id": ward,
        "category": "N148", "description": "TEST light is off", "address": "TEST street",
        "consent": True, "language": "hi", **changes,
    }  # fmt: skip
    return api.post(f"{N}/tickets", headers=KEY, json=body)


def finish(api: TestClient, call: str, code: str | None, words: str = "TEST words") -> Any:
    body = {"ticket_code": code, "transcript": words, "seconds": 30}
    return api.post(f"{N}/calls/{call}/finish", headers=KEY, json=body)


def whole_call(api: TestClient, training: bool = True, words: str = "TEST words") -> Any:
    call = start(api, training=training, ip=uuid4().hex)
    code = ticket(api, call).json()["ticket_code"]
    assert finish(api, call, code, words).status_code == 200
    return call, sql("SELECT id FROM jnn.tickets WHERE ticket_code = %s", code)[0][0]


def test_numbers_are_hidden() -> None:
    assert hide_numbers("call 98765 43210 ward 72") == "call ##### ##### ward 72"
    assert hide_numbers("नंबर ९८७६५४३२१०") == "नंबर ##########"


@pytest.mark.database
def test_the_key_is_needed(api: TestClient) -> None:
    for headers in ({}, {"Authorization": "Bearer x"}, login(api, "dev")):
        assert api.post(f"{N}/status", headers=headers, json={}).status_code == 401
        assert api.get(f"{N}/categories", headers=headers).status_code == 401


@pytest.mark.database
def test_without_a_key_setting_nobody_gets_in(urls: dict[str, str]) -> None:
    with TestClient(create_app(make_settings(urls), storage, FakeSender())) as client:
        for headers in ({}, KEY, {"Authorization": "Bearer "}):
            assert client.get(f"{N}/categories", headers=headers).status_code == 401


@pytest.mark.database
def test_one_call_makes_one_complaint(api: TestClient) -> None:
    call = start(api)
    first = ticket(api, call)
    assert first.status_code == 200, first.text
    assert ticket(api, call).json() == first.json()
    code = first.json()["ticket_code"]
    state = api.post(f"{N}/status", headers=KEY, json={"ticket_code": code}).json()
    assert state["status"] == "TODO" and set(state) == {"status", "category_en", "category_hi"}
    assert finish(api, call, code).status_code == 200
    assert finish(api, call, code).status_code == 409  # only once
    for bad in ({"category": "NOPE"}, {"ward_id": 999999}, {"consent": False}, {"mobile": "12"}):
        assert ticket(api, start(api, ip=uuid4().hex), **bad).status_code == 422, bad


@pytest.mark.database
def test_the_official_categories_come_with_their_subcategories(api: TestClient) -> None:
    kinds = {k["code"]: k for k in api.get(f"{N}/categories", headers=KEY).json()}
    assert len(kinds) == 34
    cleaning = {s["code"]: s["name_en"] for s in kinds["N101"]["subcategories"]}
    assert cleaning["N101_10"] == "Dog is dead"
    assert sum(len(k["subcategories"]) for k in kinds.values()) == 181


@pytest.mark.database
def test_a_subcategory_is_kept_only_under_its_own_category(api: TestClient) -> None:
    def sub_of(code: str) -> Any:
        return sql(
            "SELECT s.code FROM jnn.tickets t LEFT JOIN jnn.categories s"
            " ON s.id = t.subcategory1_id WHERE t.ticket_code = %s",
            code,
        )[0][0]

    right = ticket(api, start(api, ip=uuid4().hex), subcategory="N148_232").json()
    assert sub_of(right["ticket_code"]) == "N148_232"
    wrong = ticket(api, start(api, ip=uuid4().hex), subcategory="N101_10").json()
    assert sub_of(wrong["ticket_code"]) is None


@pytest.mark.database
def test_words_are_kept_only_with_consent_and_a_complaint(api: TestClient) -> None:
    def saved(call: str) -> Any:
        return sql("SELECT transcript, ticket_id FROM jnn.ai_calls WHERE id = %s", call)[0]

    call = start(api, recording=False, training=True)
    code = ticket(api, call).json()["ticket_code"]
    finish(api, call, code)
    assert saved(call)[0] is None and saved(call)[1] is not None
    assert not sql("SELECT 1 FROM jnn.ai_calls WHERE id = %s AND training_consent", call)
    call = start(api)
    finish(api, call, None)
    assert saved(call) == (None, None)
    call = start(api)  # somebody else's complaint number must not be linked
    finish(api, call, code)
    assert saved(call) == (None, None)


@pytest.mark.database
def test_calls_per_address_are_limited(api: TestClient) -> None:
    body = {"ip": "same", "recording": False, "training": False}
    answers = [api.post(f"{N}/calls", headers=KEY, json=body).status_code for _ in range(11)]
    assert answers[-1] == 429 and set(answers[:-1]) == {200}


@pytest.mark.database
def test_staff_read_calls_of_their_ward_only(api: TestClient) -> None:
    call, number = whole_call(api)
    url = f"/api/v1/staff/tickets/{number}/calls"
    parshad = login(api, "parshad72")
    assert api.get(url, headers=parshad).json()[0]["transcript"] == "TEST words"
    assert sql("SELECT 1 FROM jnn.audit_log WHERE action = 'CALL_READ'")
    assert api.get(url, headers=login(api, "parshad44")).json() == []
    assert api.get(url, headers=login(api, "worker721")).status_code == 403
    audio = f"/api/v1/staff/calls/{call}/audio"
    assert api.get(audio, headers=parshad).status_code == 404
    storage.files["calls/test.ogg"] = b"TEST sound"
    sql("UPDATE jnn.ai_calls SET audio_key = 'calls/test.ogg' WHERE id = %s", call)
    assert api.get(audio, headers=parshad).content == b"TEST sound"
    assert sql("SELECT 1 FROM jnn.audit_log WHERE action = 'CALL_HEARD'")
    assert api.get(audio, headers=login(api, "parshad44")).status_code == 404


@pytest.mark.database
def test_voice_lab(api: TestClient) -> None:
    good, number = whole_call(api, words="TEST call 9876543210")
    private, _ = whole_call(api, training=False)
    dev, nigam = login(api, "dev"), login(api, "nigam")
    for who in (nigam, login(api, "parshad72")):
        assert api.get("/api/v1/dev/calls", headers=who).status_code == 403
        assert api.post("/api/v1/dev/calls/export", headers=who).status_code == 403
    review = "REVIEW: unsure hearing, 2 turns, lowest 0.30"
    unsure, unsure_ticket = whole_call(
        api, words=f"TEST ward [?62]\nSECOND: TEST ward 52\n{review}"
    )
    listed = api.get("/api/v1/dev/calls", headers=dev).json()
    calls = {c["id"]: c for c in listed}
    assert calls[good]["transcript"] == "TEST call ##########" and private not in calls
    # Unsure calls come first on the check list (JNN-055).
    assert listed[0]["id"] == unsure and calls[unsure]["check"] == "unsure"
    assert "SECOND: TEST ward 52" in calls[unsure]["transcript"]  # only the voice lab sees it
    staff = api.get(f"/api/v1/staff/tickets/{unsure_ticket}/calls", headers=login(api, "parshad72"))
    assert staff.json()[0]["transcript"] == "TEST ward 62"  # no marks, notes or second words
    assert calls[good]["check"] in (None, "sample")
    assert calls[good]["has_audio"] is False
    storage.files["calls/lab.ogg"] = b"TEST lab sound"
    for one in (good, private):
        sql("UPDATE jnn.ai_calls SET audio_key = 'calls/lab.ogg' WHERE id = %s", one)
    heard = f"/api/v1/dev/calls/{good}/audio"
    assert api.get(heard, headers=dev).content == b"TEST lab sound"
    assert api.get(heard, headers=nigam).status_code == 403
    assert api.get(f"/api/v1/dev/calls/{private}/audio", headers=dev).status_code == 404
    assert sql("SELECT count(*) FROM jnn.audit_log WHERE action = 'LAB_HEARD'")[0][0] == 1
    body = {"transcript": "TEST right words 9876543210", "usable": True}
    refused = api.post(f"/api/v1/dev/calls/{private}/review", headers=dev, json=body)
    assert refused.status_code == 409
    url = f"/api/v1/dev/calls/{good}/review"
    assert api.post(url, headers=nigam, json=body).status_code == 403
    for _ in range(2):
        assert api.post(url, headers=dev, json=body).status_code == 200
    lines = api.post("/api/v1/dev/calls/export", headers=dev).text.splitlines()
    assert [json.loads(x)["correct"] for x in lines] == ["TEST right words ##########"]
    body = {"transcript": "TEST ward 72", "usable": True}
    assert api.post(f"/api/v1/dev/calls/{unsure}/review", headers=dev, json=body).status_code == 200
    lines = api.post("/api/v1/dev/calls/export", headers=dev).text.splitlines()
    assert json.loads(lines[-1])["heard"] == "TEST ward 62"  # no marks, notes or second words
    sql("SELECT jnn._erase_ticket(%s)", unsure_ticket)
    # Deleting the citizen's details also deletes the corrected copy.
    sql("SELECT jnn._erase_ticket(%s)", number)
    assert sql("SELECT count(*) FROM jnn.call_reviews WHERE call_id = %s", good)[0][0] == 0
    assert api.post("/api/v1/dev/calls/export", headers=dev).text == ""


# ---------- telephone calls and recordings ----------
OGG = b"OggS" + b"TEST sound"


def keep(api: TestClient, call: str, data: bytes = OGG, headers: dict[str, str] = KEY) -> int:
    answer = api.post(f"{N}/calls/{call}/sound", headers=headers, content=data)
    return int(answer.status_code)


def calls_saved() -> list[str]:
    return [k for k in storage.files if k.startswith("calls/")]


@pytest.mark.database
def test_the_sound_of_a_call_is_kept_with_consent(api: TestClient) -> None:
    call, filed = whole_call(api)
    before = len(calls_saved())
    assert keep(api, call) == 200
    assert keep(api, call) == 409  # only once
    assert len(calls_saved()) == before + 1
    parshad = login(api, "parshad72")
    (shown,) = api.get(f"/api/v1/staff/tickets/{filed}/calls", headers=parshad).json()
    assert shown["has_audio"] is True
    url = f"/api/v1/staff/calls/{call}/audio"
    heard = api.get(url, headers=parshad)
    assert heard.content == OGG and heard.headers["content-type"] == "audio/ogg"
    assert api.get(url, headers=login(api, "parshad44")).status_code == 404
    assert api.get(url, headers=login(api, "worker721")).status_code == 403


@pytest.mark.database
def test_sound_is_refused_without_consent_or_complaint(api: TestClient) -> None:
    before = len(calls_saved())
    no_consent = start(api, recording=False, ip=uuid4().hex)
    code = ticket(api, no_consent).json()["ticket_code"]
    assert finish(api, no_consent, code).status_code == 200
    no_complaint = start(api, ip=uuid4().hex)
    assert finish(api, no_complaint, None).status_code == 200
    not_ended = start(api, ip=uuid4().hex)
    ticket(api, not_ended)
    old, _ = whole_call(api)
    sql("UPDATE jnn.ai_calls SET ended_at = now() - interval '20 minutes' WHERE id = %s", old)
    for call in (no_consent, no_complaint, not_ended, old, str(uuid4())):
        assert keep(api, call) == 409
    good, _ = whole_call(api)
    for headers in ({}, {"Authorization": "Bearer x"}):
        assert keep(api, good, headers=headers) == 401
    assert keep(api, good, b"<html>") == 422 and keep(api, good, OGG + bytes(8_000_001)) == 413
    assert len(calls_saved()) == before
    with pytest.raises(Exception, match="wrong status"):
        sql("SELECT jnn.call_sound(%s, 'complaints/x.jpg')", good)


@pytest.mark.database
def test_a_telephone_call(api: TestClient) -> None:
    body = {"ip": "phone:6988888888", "recording": False, "training": False, "channel": "PSTN"}
    call = api.post(f"{N}/calls", headers=KEY, json=body).json()["id"]
    code = ticket(api, call, channel="PSTN").json()["ticket_code"]
    assert finish(api, call, code).status_code == 200
    row = sql(
        "SELECT c.channel, t.source::text, c.ticket_id = t.id, c.transcript FROM jnn.ai_calls c"
        " JOIN jnn.tickets t ON t.ticket_code = %s WHERE c.id = %s", code, call,
    )  # fmt: skip
    assert row == [("PSTN", "VOICE_AI_PSTN", True, None)]
    wrong = {**body, "channel": "FAX"}
    assert api.post(f"{N}/calls", headers=KEY, json=wrong).status_code == 422
    # A website call cannot claim a telephone complaint.
    other = start(api, ip=uuid4().hex)
    mixed = ticket(api, other, channel="PSTN").json()["ticket_code"]
    finish(api, other, mixed)
    assert sql("SELECT ticket_id FROM jnn.ai_calls WHERE id = %s", other) == [(None,)]
    for _ in range(10):
        last = api.post(f"{N}/calls", headers=KEY, json=body).status_code
    assert last == 429  # ten calls in one hour from one number


@pytest.mark.database
def test_a_developer_admin_can_switch_neha_off(api: TestClient) -> None:
    switch = "/api/v1/dev/switches/neha"
    assert api.get("/api/v1/public/switches").json() == {"hearing_trial": False, "neha": True}
    for name in ("nigam", "parshad72", "worker721"):
        assert api.post(switch, headers=login(api, name), json={"on": False}).status_code == 403
    dev = login(api, "dev")
    assert api.post(switch, headers=dev, json={"on": False}).status_code == 200
    assert api.get("/api/v1/public/switches").json()["neha"] is False
    body = {"ip": uuid4().hex, "recording": True, "training": False}
    off = api.post(f"{N}/calls", headers=KEY, json=body)
    assert (off.status_code, off.json()["detail"]) == (503, "neha_off")
    assert api.post(switch, headers=dev, json={"on": True}).status_code == 200
    assert api.post(switch, headers=dev, json={"on": True}).status_code == 200  # already on
    assert api.post(f"{N}/calls", headers=KEY, json=body).json()["trial"] is False
    trial = "/api/v1/dev/switches/hearing_trial"
    assert api.post(trial, headers=dev, json={"on": True}).status_code == 200
    assert api.post(f"{N}/calls", headers=KEY, json=body).json()["trial"] is True
    assert api.post(trial, headers=dev, json={"on": False}).status_code == 200
    unknown = api.post("/api/v1/dev/switches/nothing", headers=dev, json={"on": True})
    assert unknown.status_code == 409
    done = sql("SELECT action FROM jnn.audit_log WHERE target_type = 'switch' ORDER BY id")
    assert [a for (a,) in done] == ["SWITCH_OFF", "SWITCH_ON", "SWITCH_ON", "SWITCH_OFF"]


COMPANIES = "/api/v1/dev/voice-companies"
FAKE_KEY = "TEST-sarvam-key-" + "x" * 20  # made up


def test_outside_companies_for_neha_on_the_test_site_only(urls: dict[str, str]) -> None:
    sql("DELETE FROM jnn.rate_limits")
    settings = make_settings(urls)
    settings.neha_key = SecretStr("e" * 64)
    with TestClient(create_app(settings, storage, FakeSender())) as api:
        assert api.get(COMPANIES, headers=login(api, "nigam")).status_code == 403
        dev = login(api, "dev")
        shown = api.get(COMPANIES, headers=dev).json()
        assert shown["allowed"] is True
        assert {(c["part"], c["company"]) for c in shown["companies"]} == {
            ("brain", "groq"),
            ("brain", "sarvam"),
            ("ears", "sarvam"),
            ("voice", "sarvam"),
        }
        ears = f"{COMPANIES}/ears/sarvam"
        no_key = api.post(ears, headers=dev, json={"model": "saaras:v4", "is_on": True})
        assert no_key.status_code >= 400  # switched on only with a key
        body = {"key": FAKE_KEY, "model": "saaras:v4", "is_on": True}
        assert api.post(ears, headers=dev, json=body).status_code == 200
        groq_ears = api.post(f"{COMPANIES}/ears/groq", headers=dev, json=body)
        assert groq_ears.status_code == 422
        # The panel never shows the key, and neither does the activity list.
        text = api.get(COMPANIES, headers=dev).text
        assert FAKE_KEY not in text and '"has_key":true' in text
        logged = sql("SELECT details::text FROM jnn.audit_log WHERE target_type = 'voice_company'")
        assert logged and all(FAKE_KEY not in d for (d,) in logged)
        saved = sql("SELECT key_enc FROM jnn.voice_companies WHERE part = 'ears'")
        assert FAKE_KEY.encode() not in bytes(saved[0][0])
        # Neha gets it with the call.
        got = api.post(
            f"{N}/calls",
            headers=KEY,
            json={"ip": uuid4().hex, "recording": False, "training": False},
        ).json()["companies"]
        assert got == [
            {
                "part": "ears",
                "company": "sarvam",
                "key": FAKE_KEY,
                "model": "saaras:v4",
                "speaker": "",
            }
        ]
        # Groq on for thinking; then Sarvam on for thinking turns Groq off.
        groq = {"key": FAKE_KEY, "model": "llama-3.3-70b-versatile", "is_on": True}
        assert api.post(f"{COMPANIES}/brain/groq", headers=dev, json=groq).status_code == 200
        sarvam = {"key": FAKE_KEY, "model": "sarvam-105b-conversations", "is_on": True}
        assert api.post(f"{COMPANIES}/brain/sarvam", headers=dev, json=sarvam).status_code == 200
        on = [
            (c["part"], c["company"])
            for c in api.get(COMPANIES, headers=dev).json()["companies"]
            if c["is_on"]
        ]
        assert on == [("brain", "sarvam"), ("ears", "sarvam")]
        bad = api.post(ears, headers=dev, json={"key": "has space " + "x" * 20, "is_on": True})
        assert bad.status_code == 422
        forget = api.post(ears, headers=dev, json={"forget_key": True, "is_on": True})
        assert forget.status_code == 200
        sql("UPDATE jnn.voice_companies SET is_on = false")

    # The live site: nothing can be saved, and Neha gets nothing even if the table says on.
    sql(
        "UPDATE jnn.voice_companies SET key_enc = decode('00', 'hex'), is_on = true"
        " WHERE company = 'sarvam'"
    )
    settings.environment = "production"
    with TestClient(create_app(settings, storage, FakeSender())) as live:
        dev = login(live, "dev")
        assert live.get(COMPANIES, headers=dev).json()["allowed"] is False
        refused = live.post(f"{COMPANIES}/voice/sarvam", headers=dev, json=body)
        assert (refused.status_code, refused.json()["detail"]) == (403, "test_site_only")
        call = live.post(
            f"{N}/calls",
            headers=KEY,
            json={"ip": uuid4().hex, "recording": False, "training": False},
        )
        assert call.json()["companies"] == []
    sql("UPDATE jnn.voice_companies SET key_enc = NULL, is_on = false")
    sql("DELETE FROM jnn.test_recordings")


def test_comparing_companies_goes_through_neha(
    urls: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every company with a key goes to Neha's service, which compares them (JNN-069)."""
    import httpx

    from app.routes import companies

    sent: list[httpx.Request] = []
    report = {"state": "running", "sentences": 10, "rows": [], "note": ""}

    def neha(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(202 if request.method == "POST" else 200, json=report)

    monkeypatch.setattr(
        companies, "neha_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(neha))
    )
    sql("DELETE FROM jnn.rate_limits")
    settings = make_settings(urls)
    settings.neha_key = SecretStr("e" * 64)
    compare = f"{COMPANIES}/compare"
    with TestClient(create_app(settings, storage, FakeSender())) as api:
        assert api.post(compare, headers=login(api, "nigam")).status_code == 403
        assert api.get(compare, headers=login(api, "nigam")).status_code == 403
        dev = login(api, "dev")
        body = {"key": FAKE_KEY, "model": "llama-3.3-70b-versatile", "is_on": False}
        assert api.post(f"{COMPANIES}/brain/groq", headers=dev, json=body).status_code == 200
        recorded = wav(b"\x01\x00" * 16000)  # one second, made up
        saved = api.post(f"{RECORDINGS}/2", headers=dev, content=recorded)
        assert saved.status_code == 200
        said = {"said": "यार हमारे मोहल्ले में कचरा नहीं उठ रहा"}
        assert api.post(f"{RECORDINGS}/2/said", headers=dev, json=said).status_code == 200
        started = api.post(compare, headers=dev)
        assert started.status_code == 200 and started.json()["state"] == "running"
        assert api.get(compare, headers=dev).json()["sentences"] == 10
        # Switched off but with a key: still compared. The key goes only to Neha.
        assert str(sent[0].url) == "http://127.0.0.1:8001/compare"
        assert sent[0].headers["Authorization"] == "Bearer " + "e" * 64
        assert json.loads(sent[0].read())["companies"] == [
            {
                "part": "brain",
                "company": "groq",
                "key": FAKE_KEY,
                "model": "llama-3.3-70b-versatile",
                "speaker": "",
            }
        ]
        assert json.loads(sent[0].read())["recordings"] == [
            {
                "number": 2,
                "sound": base64.b64encode(b"\x01\x00" * 16000).decode(),
                "said": "यार हमारे मोहल्ले में कचरा नहीं उठ रहा",
            }
        ]
        assert sent[1].method == "GET"
        logged = sql("SELECT details::text FROM jnn.audit_log WHERE action = 'COMPARE'")
        assert logged and all(FAKE_KEY not in d for (d,) in logged)

        def down(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("no")

        monkeypatch.setattr(
            companies, "neha_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(down))
        )
        gone = api.get(compare, headers=dev)
        assert (gone.status_code, gone.json()["detail"]) == (503, "neha_not_available")

    settings.environment = "production"
    with TestClient(create_app(settings, storage, FakeSender())) as live:
        refused = live.post(compare, headers=login(live, "dev"))
        assert (refused.status_code, refused.json()["detail"]) == (403, "test_site_only")
    sql("UPDATE jnn.voice_companies SET key_enc = NULL, is_on = false")
    sql("DELETE FROM jnn.test_recordings")


RECORDINGS = "/api/v1/dev/test-recordings"


def wav(sound: bytes, rate: int = 16000, channels: int = 1) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(channels)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(sound)
    return out.getvalue()


def test_the_owner_records_the_test_sentences(urls: dict[str, str]) -> None:
    """The owner's own voice for the 10 made-up sentences (JNN-029, 069), test site only."""
    sql("DELETE FROM jnn.rate_limits")
    sql("DELETE FROM jnn.test_recordings")
    settings = make_settings(urls)
    one_second = b"\x02\x00" * 16000
    with TestClient(create_app(settings, storage, FakeSender())) as api:
        nigam = login(api, "nigam")
        assert (
            api.post(f"{RECORDINGS}/1", headers=nigam, content=wav(one_second)).status_code == 403
        )
        assert api.get(RECORDINGS, headers=nigam).status_code == 403
        dev = login(api, "dev")
        for wrong in (wav(one_second, rate=44100), wav(one_second * 2, channels=2), b"RIFF..."):
            answer = api.post(f"{RECORDINGS}/1", headers=dev, content=wrong)
            assert (answer.status_code, answer.json()["detail"]) == (422, "wrong_sound")
        too_long = api.post(f"{RECORDINGS}/1", headers=dev, content=wav(one_second * 21))
        assert too_long.status_code in (413, 422)
        assert api.post(f"{RECORDINGS}/11", headers=dev, content=wav(one_second)).status_code == 422
        assert api.post(f"{RECORDINGS}/1", headers=dev, content=wav(one_second)).status_code == 200
        again = api.post(f"{RECORDINGS}/1", headers=dev, content=wav(one_second[:16000]))
        assert again.status_code == 200  # replaces the first one
        shown = api.get(RECORDINGS, headers=dev).json()
        assert [(r["number"], r["seconds"], r["said"]) for r in shown] == [(1, 0.5, None)]
        # What the owner really said; empty means as written; recording again clears it
        said = {"said": "  भैया मेरी गली की लाइट बंद है "}
        assert api.post(f"{RECORDINGS}/1/said", headers=dev, json=said).status_code == 200
        assert api.get(RECORDINGS, headers=dev).json()[0]["said"] == "भैया मेरी गली की लाइट बंद है"
        assert api.post(f"{RECORDINGS}/3/said", headers=dev, json=said).status_code == 404
        too_long = api.post(f"{RECORDINGS}/1/said", headers=dev, json={"said": "क" * 301})
        assert too_long.status_code == 422
        assert api.post(f"{RECORDINGS}/1/said", headers=nigam, json=said).status_code == 403
        assert api.post(f"{RECORDINGS}/1/said", headers=dev, json={"said": " "}).status_code == 200
        assert api.get(RECORDINGS, headers=dev).json()[0]["said"] is None
        assert api.post(f"{RECORDINGS}/1/said", headers=dev, json=said).status_code == 200
        assert api.post(f"{RECORDINGS}/1", headers=dev, content=wav(one_second[:16000])).is_success
        assert api.get(RECORDINGS, headers=dev).json()[0]["said"] is None
        heard = api.get(f"{RECORDINGS}/1/audio", headers=dev)
        assert heard.headers["content-type"] == "audio/wav"
        assert heard.content == wav(one_second[:16000])
        assert api.get(f"{RECORDINGS}/3/audio", headers=dev).status_code == 404
        assert api.post(f"{RECORDINGS}/1/remove", headers=dev).status_code == 200
        assert api.get(RECORDINGS, headers=dev).json() == []
        logged = sql("SELECT action FROM jnn.audit_log WHERE target_type = 'test_recording'")
        assert {a for (a,) in logged} == {"RECORD", "DELETE", "UPDATE"}

    settings.environment = "production"
    with TestClient(create_app(settings, storage, FakeSender())) as live:
        refused = live.post(f"{RECORDINGS}/1", headers=login(live, "dev"), content=wav(one_second))
        assert (refused.status_code, refused.json()["detail"]) == (403, "test_site_only")
