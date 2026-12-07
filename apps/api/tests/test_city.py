"""City page, Parshads, goals, ward events, public pages and the developer health page."""

from collections.abc import Iterator
from typing import Any

import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from test_journey import FakeSender, FakeStorage, file_one, login, sql
from test_security import photo

from app.main import create_app

pytestmark = pytest.mark.database
sender = FakeSender()
storage = FakeStorage()
S = "/api/v1/staff"
P = "/api/v1/public"


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    with TestClient(create_app(make_settings(urls), storage, sender)) as client:
        yield client


def ward_id(number: int) -> int:
    return int(sql("SELECT id FROM jnn.wards WHERE ward_no = %s", number)[0][0])


def event(api: TestClient, who: dict[str, str], **changes: Any) -> Any:
    body = {
        "title": "TEST Event",
        "description": "TEST words",
        "event_date": "2026-12-01",
        "is_published": True,
        **changes,
    }
    return api.post(f"{S}/events", headers=who, json=body)


def code_login(api: TestClient, mobile: str) -> int:
    api.post("/api/v1/auth/code", json={"mobile": mobile, "purpose": "LOGIN"})
    body = {"mobile": mobile, "code": sender.sent[-1][1]}
    return int(api.post("/api/v1/auth/code/login", json=body).status_code)


def test_city_page_and_goals(api: TestClient) -> None:
    file_one(api)
    nigam, parshad = login(api, "nigam"), login(api, "parshad72")
    rows = api.get(f"{S}/city", headers=nigam)
    assert rows.status_code == 200, rows.text
    row = next(r for r in rows.json() if r["ward_no"] == 72)
    assert row["parshad"] and row["open"] == 1 and row["goal"] is None
    for who in (parshad, login(api, "worker721")):
        assert api.get(f"{S}/city", headers=who).status_code == 403
        url = f"{S}/wards/{ward_id(72)}"
        assert api.post(f"{url}/goal", headers=who, json={"target": 5}).status_code == 403
        new = {"name": "TEST X", "mobile": "6800000001"}
        assert api.post(f"{url}/parshad", headers=who, json=new).status_code == 403
        assert api.post(f"{url}/parshad/end", headers=who).status_code == 403
    url = f"{S}/wards/{ward_id(72)}/goal"
    for target in (5, 9):
        assert api.post(url, headers=nigam, json={"target": target}).status_code == 200
    rows = api.get(f"{S}/city", headers=nigam).json()
    assert next(r for r in rows if r["ward_no"] == 72)["goal"] == 9
    assert api.post(f"{S}/wards/999999/goal", headers=nigam, json={"target": 1}).status_code == 404


def test_profile_and_public_ward(api: TestClient) -> None:
    parshad = login(api, "parshad72")
    assert api.post(f"{S}/profile", headers=parshad, json={"about": "TEST about"}).is_success
    mine: dict[str, object] = {"about": "TEST about", "photo": None, "covers": []}
    assert api.get(f"{S}/profile", headers=parshad).json() == mine
    refused = api.post(f"{S}/profile", headers=login(api, "nigam"), json={"about": "x"})
    assert refused.status_code == 403
    api.cookies.clear()
    ward = api.get(f"{P}/wards/72")
    assert ward.status_code == 200, ward.text
    assert ward.json()["about"] == "TEST about" and ward.json()["total"] == 1
    assert "phone" not in ward.text and "+91" not in ward.text
    assert api.get(f"{P}/wards/9999").status_code == 404
    assert api.get(f"{P}/stats").json()["total"] == 1


def test_events_stay_in_the_ward(api: TestClient) -> None:
    parshad, other = login(api, "parshad72"), login(api, "parshad44")
    made = event(api, parshad, is_published=False)
    assert made.status_code == 201, made.text
    url = f"{S}/events/{made.json()['id']}"
    assert event(api, parshad, ward_id=ward_id(44)).status_code == 403
    assert event(api, login(api, "nigam")).status_code == 422
    assert event(api, login(api, "worker721")).status_code == 403
    text = {"title": "TEST New", "description": "TEST words", "event_date": "2026-12-02"}
    change = {**text, "is_published": True}
    for action, body in ((url, change), (f"{url}/delete", None)):
        assert api.post(action, headers=other, json=body).status_code == 404
    one = {"photo": ("a.jpg", photo(), "image/jpeg")}
    assert api.post(f"{url}/photos", headers=other, files=one).status_code == 404
    added = api.post(f"{url}/photos", headers=parshad, files=one)
    assert added.status_code == 201, added.text
    assert api.get(f"{S}/events", headers=other).json() == []
    shown = api.get(f"{S}/events", headers=parshad).json()[0]
    file = f"{shown['id']}/photos/{shown['photos'][0]}"
    # A draft is private.
    assert api.get(f"{P}/wards/72").json()["events"] == []
    assert api.get(f"{P}/events/{file}").status_code == 404
    assert api.get(f"{S}/events/{file}", headers=other).status_code == 404
    assert api.get(f"{S}/events/{file}", headers=parshad).status_code == 200
    assert api.post(url, headers=parshad, json=change).status_code == 200
    assert api.get(f"{P}/wards/72").json()["events"][0]["title"] == "TEST New"
    assert api.get(f"{P}/events/{file}").content[:2] == b"\xff\xd8"
    # A deleted photo waits for the job that clears storage.
    assert api.post(f"{S}/events/{file}/delete", headers=parshad).status_code == 200
    key = f"events/{shown['photos'][0]}.jpg"
    assert sql("SELECT count(*) FROM jnn.files_to_delete WHERE object_key = %s", key)[0][0] == 1
    assert api.get(f"{P}/events/{file}").status_code == 404
    for _ in range(6):
        assert api.post(f"{url}/photos", headers=parshad, files=one).status_code == 201
    many = api.post(f"{url}/photos", headers=parshad, files=one)
    assert (many.status_code, many.json()["detail"]) == (422, "too_many_photos")
    assert api.post(f"{url}/delete", headers=parshad).status_code == 200
    assert sql("SELECT count(*) FROM jnn.files_to_delete")[0][0] == 7


def test_a_complaint_photo_can_never_be_public(api: TestClient) -> None:
    made = event(api, login(api, "parshad72")).json()["id"]
    for key in (f"complaints/{'a' * 64}.jpg", "events/../x.jpg"):
        with pytest.raises(Exception, match="not allowed"):
            sql("UPDATE jnn.ward_events SET photo_keys = ARRAY[%s] WHERE id = %s", key, made)


def test_parshad_photo(api: TestClient) -> None:
    parshad, url = login(api, "parshad72"), f"{S}/profile/photo"
    one = {"photo": ("a.jpg", photo(gps=True), "image/jpeg")}
    for name in ("nigam", "worker721"):
        assert api.post(url, headers=login(api, name), files=one).status_code == 403
        assert api.post(f"{url}/delete", headers=login(api, name)).status_code == 403
    wrong = {"photo": ("a.jpg", b"<svg/>", "image/jpeg")}
    assert api.post(url, headers=parshad, files=wrong).status_code == 422
    assert api.get(f"{P}/wards/72").json()["photo"] is None
    assert api.post(url, headers=parshad, files=one).status_code == 201
    first = api.get(f"{P}/wards/72").json()["photo"]
    shown = api.get(f"{P}/wards/72/photo/{first}")
    assert shown.content[:2] == b"\xff\xd8" and b"SECRET-CAMERA" not in shown.content
    for wrong_place in (f"{P}/wards/44/photo/{first}", f"{P}/wards/72/photo/{'a' * 64}"):
        assert api.get(wrong_place).status_code == 404
    assert api.post(url, headers=parshad, files=one).status_code == 201  # a new one
    second = api.get(f"{P}/wards/72").json()["photo"]
    assert second != first and api.get(f"{P}/wards/72/photo/{first}").status_code == 404
    assert api.get(f"{S}/profile", headers=parshad).json()["photo"] == second
    assert api.post(f"{url}/delete", headers=parshad).status_code == 200
    assert api.get(f"{P}/wards/72/photo/{second}").status_code == 404
    gone = sql("SELECT object_key FROM jnn.files_to_delete WHERE object_key LIKE 'parshads/%'")
    assert {k for (k,) in gone} == {f"parshads/{first}.jpg", f"parshads/{second}.jpg"}
    sql("DELETE FROM jnn.files_to_delete WHERE object_key LIKE 'parshads/%'")


def test_ward_cover_pictures(api: TestClient) -> None:
    parshad, url = login(api, "parshad72"), f"{S}/profile/covers"
    one = {"photo": ("a.jpg", photo(gps=True), "image/jpeg")}
    for name in ("nigam", "worker721"):
        assert api.post(url, headers=login(api, name), files=one).status_code == 403
    for _ in range(4):
        assert api.post(url, headers=parshad, files=one).status_code == 201
    many = api.post(url, headers=parshad, files=one)
    assert (many.status_code, many.json()["detail"]) == (422, "too_many_photos")
    covers = api.get(f"{P}/wards/72").json()["covers"]
    assert len(covers) == 4 and api.get(f"{S}/profile", headers=parshad).json()["covers"] == covers
    shown = api.get(f"{P}/wards/72/covers/{covers[0]}")
    assert shown.content[:2] == b"\xff\xd8" and b"SECRET-CAMERA" not in shown.content
    for wrong_place in (f"{P}/wards/44/covers/{covers[0]}", f"{P}/wards/72/covers/{'a' * 64}"):
        assert api.get(wrong_place).status_code == 404
    assert api.post(f"{url}/{covers[0]}/delete", headers=login(api, "parshad44")).status_code == 404
    for cover in covers:
        assert api.post(f"{url}/{cover}/delete", headers=parshad).status_code == 200
    assert api.post(f"{url}/{covers[0]}/delete", headers=parshad).status_code == 404
    assert api.get(f"{P}/wards/72").json()["covers"] == []
    assert api.get(f"{P}/wards/72/covers/{covers[0]}").status_code == 404
    gone = sql("SELECT object_key FROM jnn.files_to_delete WHERE object_key LIKE 'parshads/%'")
    assert {k for (k,) in gone} == {f"parshads/{c}.jpg" for c in covers}
    sql("DELETE FROM jnn.files_to_delete WHERE object_key LIKE 'parshads/%'")
    with pytest.raises(Exception, match="not allowed"):  # only a Parshad, through the server
        sql("SELECT jnn.set_parshad_covers(ARRAY['complaints/x.jpg'])")


def test_public_lists_may_be_kept(api: TestClient) -> None:
    """The same for everyone, so a slow phone may keep them; anything with a login never."""
    assert api.get(f"{P}/wards").headers["cache-control"] == "public, max-age=3600"
    assert api.get(f"{P}/catalog").headers["cache-control"] == "public, max-age=600"
    assert api.get(f"{P}/stats").headers["cache-control"] == "no-store"


def test_ward_map(api: TestClient) -> None:
    answer = api.get(f"{P}/map")
    assert answer.status_code == 200, answer.text
    data = answer.json()
    assert data["official"] is False and len(data["wards"]) == 150
    assert "max-age" in answer.headers["cache-control"]
    one = data["wards"][71]
    assert one["ward_no"] == 72 and len(one["rings"]) == 1 and len(one["rings"][0]) == 5
    assert 75 < one["rings"][0][0][0] < 77 and 26 < one["rings"][0][0][1] < 28


def test_changing_the_parshad(api: TestClient) -> None:
    nigam = login(api, "nigam")
    old = login(api, "parshad44")
    cookie = api.cookies["jnn_refresh"]
    url = f"{S}/wards/{ward_id(44)}/parshad"
    one = {"photo": ("a.jpg", photo(), "image/jpeg")}
    assert api.post(f"{S}/profile/photo", headers=old, files=one).status_code == 201
    face = api.get(f"{P}/wards/44").json()["photo"]
    for phone in ("6000000002", "+916000000001"):  # an admin's phone
        used = api.post(url, headers=nigam, json={"name": "TEST New", "mobile": phone})
        assert (used.status_code, used.json()["detail"]) == (409, "phone_used")
    body = {"name": "TEST New", "mobile": "6800000044"}
    done = api.post(url, headers=nigam, json=body)
    assert done.status_code == 200, done.text
    # The old Parshad is out at once, and so is the photo.
    assert api.get(f"{P}/wards/44").json()["photo"] is None
    assert api.get(f"{P}/wards/44/photo/{face}").status_code == 404
    key = f"parshads/{face}.jpg"
    assert sql("SELECT count(*) FROM jnn.files_to_delete WHERE object_key = %s", key)[0][0] == 1
    sql("DELETE FROM jnn.files_to_delete WHERE object_key = %s", key)
    assert api.get(f"{S}/tickets", headers=old).json() in ([], {"detail": "not_allowed"})
    assert api.get(f"{S}/workers", headers=old).status_code == 403
    api.cookies.clear()
    again = api.post("/api/v1/auth/refresh", headers={"Cookie": f"jnn_refresh={cookie}"})
    assert again.status_code == 401
    assert code_login(api, "6800000044") == 200
    assert api.get(f"{P}/wards/44").json()["parshad"] == "TEST New"
    # The same person cannot hold two wards. A wrong name can be corrected.
    far = api.post(f"{S}/wards/{ward_id(72)}/parshad", headers=nigam, json=body)
    assert (far.status_code, far.json()["detail"]) == (409, "phone_used")
    assert api.post(url, headers=nigam, json={**body, "name": "TEST Right"}).is_success
    assert api.get(f"{P}/wards/44").json()["parshad"] == "TEST Right"
    assert api.post(f"{url}/end", headers=nigam).status_code == 200
    assert api.get(f"{P}/wards/44").json()["parshad"] is None
    assert code_login(api, "6800000044") == 401
    assert api.post(url, headers=nigam, json=body).status_code == 200  # comes back
    assert code_login(api, "6800000044") == 200
    assert sql("SELECT count(*) FROM jnn.audit_log WHERE action = 'PARSHAD_ADDED'")[0][0] == 2
    assert api.post(f"{S}/wards/999999/parshad", headers=nigam, json=body).status_code == 422


def test_health_is_for_developers(api: TestClient) -> None:
    for name in ("nigam", "parshad72", "worker721"):
        assert api.get("/api/v1/dev/health", headers=login(api, name)).status_code == 403
    answer = api.get("/api/v1/dev/health", headers=login(api, "dev"))
    assert answer.status_code == 200, answer.text
    assert answer.json()["database"] == "up" and answer.json()["photo_storage"] == "up"
    assert answer.json()["files_to_delete"] == 7
    assert answer.json()["cost_month"] is None
    sql(
        "INSERT INTO jnn.ai_calls(direction, channel, duration_sec, ended_at, created_at)"
        " VALUES ('INBOUND', 'WEBRTC', 61, now(), now()),"
        " ('INBOUND', 'WEBRTC', NULL, NULL, now() - interval '20 minutes'),"
        " ('INBOUND', 'WEBRTC', 600, now(), now() - interval '31 days')"
    )
    after = api.get("/api/v1/dev/health", headers=login(api, "dev")).json()
    for name, more in (("calls_month", 2), ("broken_month", 1), ("calls_now", 0)):
        assert after[name] == answer.json()[name] + more, name
    assert after["minutes_month"] - answer.json()["minutes_month"] in (1, 2)


def test_ready_to_launch_shows_what_is_missing(api: TestClient) -> None:
    assert api.get("/api/v1/dev/launch", headers=login(api, "nigam")).status_code == 403
    answer = api.get("/api/v1/dev/launch", headers=login(api, "dev"))
    assert answer.status_code == 200, answer.text
    items = {i["name"]: i for i in answer.json()}
    assert not items["Live settings"]["done"]  # a test server
    assert not items["Official wards"]["done"]
    assert items["Official wards"]["detail"] == "150 test wards: never on the live server."
    assert items["Complaint categories"]["done"]
    assert items["Parshads"]["detail"].endswith("of 150 wards have a Parshad.")
    assert not items["Parshads"]["done"] and not items["Workers"]["done"]
    assert items["Photo storage"]["done"]
    assert all(i["guide"].startswith("docs/") for i in items.values())


OPEN_TO_ALL = {
    "/health", "/ready",
    "/api/v1/auth/password", "/api/v1/auth/code", "/api/v1/auth/code/login",
    "/api/v1/auth/code/tickets", "/api/v1/auth/code/privacy", "/api/v1/auth/refresh",
    "/api/v1/auth/logout",
}  # fmt: skip


def test_every_other_address_needs_a_login(api: TestClient) -> None:
    """A new address that forgets the login check fails here (JNN-036)."""
    checked = 0
    for path, methods in api.get("/openapi.json").json()["paths"].items():
        if path in OPEN_TO_ALL or path.startswith(f"{P}/"):
            continue
        parts = [
            "1" if x in ("{ward}", "{number}") else
            "tickets.csv" if x == "{kind}.{ending}" else
            "00000000-0000-0000-0000-000000000000" if x.startswith("{") else x
            for x in path.split("/")
        ]  # fmt: skip
        for method in methods:
            for headers in ({}, {"Authorization": "Bearer wrong"}):
                answer = api.request(method, "/".join(parts), headers=headers)
                assert answer.status_code == 401, f"{method} {path}: {answer.status_code}"
                checked += 1
    assert checked > 50
