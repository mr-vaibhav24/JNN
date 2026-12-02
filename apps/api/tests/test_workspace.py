"""Dashboard, workers, contact list, downloads, and opening another ward."""

from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from test_journey import FakeSender, FakeStorage, do_the_work, file_one, login, sql, ticket_row

from app.main import create_app

pytestmark = pytest.mark.database
sender = FakeSender()
S = "/api/v1/staff"


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    with TestClient(create_app(make_settings(urls), FakeStorage(), sender)) as client:
        yield client


def ward_id(number: int) -> int:
    return int(sql("SELECT id FROM jnn.wards WHERE ward_no = %s", number)[0][0])


def user_id(name: str) -> str:
    return str(sql("SELECT id FROM jnn.users WHERE email = %s", f"{name}@example.com")[0][0])


def light() -> int:
    return int(sql("SELECT id FROM jnn.categories WHERE code = 'LIGHT'")[0][0])


def audits(action: str) -> int:
    return int(sql("SELECT count(*) FROM jnn.audit_log WHERE action = %s", action)[0][0])


def new_worker(api: TestClient, who: dict[str, str], mobile: str, **changes: Any) -> Any:
    # Has no skills, so the other tests' tickets are not given to this worker.
    body = {"name": "TEST New", "mobile": mobile, "skills": [], **changes}
    return api.post(f"{S}/workers", headers=who, json=body)


def test_numbers_are_for_the_own_ward(api: TestClient) -> None:
    parshad, other, nigam = (login(api, n) for n in ("parshad72", "parshad44", "nigam"))
    code = file_one(api)
    file_one(api, ward=44)
    ticket = ticket_row(code)[0]
    sql("UPDATE jnn.tickets SET escalate_at = now() - interval '1 hour' WHERE id = %s", ticket)
    mine = api.get(f"{S}/summary", headers=parshad).json()
    assert (mine["total"], mine["todo"], mine["delayed"]) == (1, 1, 1)
    assert api.get(f"{S}/summary", headers=other).json()["delayed"] == 0
    assert api.get(f"{S}/summary", headers=nigam).json()["total"] == 2
    ward = {"ward": ward_id(44)}
    assert api.get(f"{S}/summary", headers=nigam, params=ward).json()["total"] == 1
    # Asking for another ward never opens it.
    assert api.get(f"{S}/summary", headers=parshad, params=ward).json()["total"] == 0
    assert api.get(f"{S}/tickets", headers=parshad, params=ward).json() == []
    late = api.get(f"{S}/tickets", headers=nigam, params={"late": True}).json()
    assert [t["ticket_code"] for t in late] == [code]
    found = api.get(f"{S}/tickets", headers=parshad, params={"code": code[-5:]}).json()
    assert [t["ticket_code"] for t in found] == [code]
    assert api.get(f"{S}/tickets", headers=parshad, params={"code": "%"}).status_code == 422
    assert api.get(f"{S}/tickets", headers=parshad, params={"status": "CLOSED"}).json() == []


def test_detail_photos_and_contact(api: TestClient) -> None:
    code = file_one(api)
    ticket = ticket_row(code)[0]
    do_the_work(api, code)
    parshad, other = login(api, "parshad72"), login(api, "parshad44")
    worker = login(api, ticket_row(code)[2].split("@")[0])
    body = api.get(f"{S}/tickets/{ticket}/detail", headers=parshad).json()
    assert [e["kind"] for e in body["events"]] == ["CREATED", "ASSIGNED", "STARTED", "FINISHED"]
    picture = f"{S}/photos/{body['photos'][0]['id']}"
    shown = api.get(picture, headers=parshad)
    assert shown.headers["content-type"] == "image/jpeg" and shown.content[:2] == b"\xff\xd8"
    for who in (other, {}):
        assert api.get(picture, headers=who).status_code in (401, 404)
    assert api.get(f"{S}/tickets/{ticket}/detail", headers=other).status_code == 404
    before = audits("CONTACT_VIEWED")
    seen = api.post(f"{S}/tickets/{ticket}/contact", headers=parshad)
    assert seen.json() == {"name": "TEST Citizen", "mobile": "+916999999999"}
    assert audits("CONTACT_VIEWED") == before + 1
    assert api.post(f"{S}/tickets/{ticket}/contact", headers=other).status_code == 404
    assert api.post(f"{S}/tickets/{ticket}/contact", headers=worker).status_code == 403
    assert audits("CONTACT_VIEWED") == before + 1


def test_assigning(api: TestClient) -> None:
    code = file_one(api)
    ticket, _, email = ticket_row(code)
    other = "worker722" if email.startswith("worker721") else "worker721"
    url = f"{S}/tickets/{ticket}/assign"
    body = {"worker_id": user_id(other), "reason": "TEST reason"}
    assert api.post(url, headers=login(api, "parshad44"), json=body).status_code == 403
    assert api.post(url, headers=login(api, other), json=body).status_code == 403
    parshad = login(api, "parshad72")
    far = api.post(url, headers=parshad, json={**body, "worker_id": user_id("worker441")})
    assert (far.status_code, far.json()["detail"]) == (422, "bad_worker")
    assert api.post(url, headers=parshad, json=body).status_code == 200
    assert ticket_row(code)[2] == f"{other}@example.com"
    do_the_work(api, code)
    assert api.post(url, headers=parshad, json=body).status_code == 409


def test_parshad_manages_only_own_workers(api: TestClient) -> None:
    parshad, nigam = login(api, "parshad72"), login(api, "nigam")
    made = new_worker(api, parshad, "6700000001")
    assert made.status_code == 201, made.text
    worker = made.json()["id"]
    used = new_worker(api, parshad, "6700000001")
    assert (used.status_code, used.json()["detail"]) == (409, "phone_used")
    assert new_worker(api, parshad, "6700000002", ward_id=ward_id(44)).status_code == 403
    assert new_worker(api, nigam, "6700000003").status_code == 422  # an admin must name the ward
    assert new_worker(api, nigam, "6700000003", ward_id=ward_id(44)).status_code == 201
    assert new_worker(api, parshad, "6700000004", skills=[999999]).status_code == 422
    assert new_worker(api, login(api, "worker721"), "6700000005").status_code == 403
    assert new_worker(api, parshad, "12345").status_code == 422
    listed = api.get(f"{S}/workers", headers=parshad).json()
    assert worker in [w["id"] for w in listed] and {w["ward_no"] for w in listed} == {72}
    assert api.get(f"{S}/workers", headers=login(api, "worker721")).status_code == 403
    change = {"name": "X Y", "available": True, "active": True, "max_open": 5, "skills": [light()]}
    for who in (login(api, "parshad44"), login(api, "worker722")):
        assert api.post(f"{S}/workers/{worker}", headers=who, json=change).status_code == 403
    admin = f"{S}/workers/{user_id('nigam')}"
    assert api.post(admin, headers=parshad, json=change).status_code == 403
    assert api.post(f"{S}/workers/{worker}", headers=parshad, json=change).status_code == 200
    changed = next(w for w in api.get(f"{S}/workers", headers=parshad).json() if w["id"] == worker)
    assert (changed["name"], changed["max_open"], changed["skills"]) == ("X Y", 5, [light()])
    off = {**change, "available": False, "skills": []}
    assert api.post(f"{S}/workers/{worker}", headers=parshad, json=off).status_code == 200
    # The new worker can log in with a code.
    api.post("/api/v1/auth/code", json={"mobile": "6700000001", "purpose": "LOGIN"})
    body = {"mobile": "6700000001", "code": sender.sent[-1][1]}
    assert api.post("/api/v1/auth/code/login", json=body).status_code == 200


def test_removed_worker_loses_access_and_work(api: TestClient) -> None:
    code = file_one(api)
    email = ticket_row(code)[2]
    name = email.split("@")[0]
    login(api, name)
    cookie = api.cookies["jnn_refresh"]
    parshad = login(api, "parshad72")
    change = {"name": "TEST Gone", "available": True, "max_open": 20, "skills": [light()]}
    url = f"{S}/workers/{user_id(name)}"
    off = api.post(url, headers=parshad, json={**change, "active": False})
    assert off.status_code == 200, off.text
    assert ticket_row(code)[2] not in (None, email)  # given to the other worker
    waiting = sql(
        "SELECT count(*) FROM jnn.tickets t JOIN jnn.users u ON u.id = t.worker_id"
        " WHERE u.email = %s AND t.status IN ('TODO','IN_PROGRESS','REOPENED')",
        email,
    )
    assert waiting[0][0] == 0
    api.cookies.clear()
    again = api.post("/api/v1/auth/refresh", headers={"Cookie": f"jnn_refresh={cookie}"})
    assert again.status_code == 401
    assert api.post(url, headers=parshad, json={**change, "active": True}).status_code == 200


def test_contact_list_stays_in_the_ward(api: TestClient) -> None:
    file_one(api, mobile="6711111111", name="TEST Asha", directory=True, colony="TEST Nagar")
    file_one(api, ward=44, mobile="6722222222", name="TEST Ravi", directory=True)
    file_one(api, mobile="6733333333", name="TEST Hidden")  # did not agree

    def names(who: str, **body: Any) -> list[str]:
        answer = api.post(f"{S}/directory", headers=login(api, who), json=body)
        assert answer.status_code == 200, answer.text
        return [p["name"] for p in answer.json()["people"]]

    before = audits("DIRECTORY_VIEWED")
    assert names("parshad72") == ["TEST Asha"]
    assert names("parshad44") == ["TEST Ravi"]
    assert names("parshad72", ward_id=ward_id(44)) == []
    assert names("parshad72", query="6722222222") == []
    assert names("parshad72", query="asha") == ["TEST Asha"]
    assert names("parshad72", query="nagar") == ["TEST Asha"]
    assert names("parshad72", query="%") == []
    assert names("nigam") == ["TEST Ravi", "TEST Asha"]
    assert names("nigam", query="+91 67111 11111") == ["TEST Asha"]
    assert audits("DIRECTORY_VIEWED") == before + 9
    answer = api.post(f"{S}/directory", headers=login(api, "worker721"), json={})
    assert answer.status_code == 403
    saved = sql("SELECT string_agg(details::text, '') FROM jnn.audit_log")[0][0]
    assert "6711111111" not in saved and "asha" not in saved.lower()


def test_opening_a_ward_is_recorded(api: TestClient) -> None:
    before = audits("WARD_OPENED")
    url = f"{S}/wards/{ward_id(72)}/open"
    assert api.post(url, headers=login(api, "parshad72")).status_code == 403
    assert api.post(url, headers=login(api, "worker721")).status_code == 403
    assert audits("WARD_OPENED") == before
    assert api.post(url, headers=login(api, "nigam")).status_code == 200
    assert audits("WARD_OPENED") == before + 1
    assert api.post(f"{S}/wards/999999/open", headers=login(api, "nigam")).status_code == 404


def test_downloads(api: TestClient) -> None:
    code = file_one(api, colony="=1+1", address="PRIVATE STREET", name="PRIVATE NAME")
    for kind in ("tickets", "workers"):
        for ending in ("csv", "xlsx"):
            url = f"{S}/export/{kind}.{ending}"
            mine = api.get(url, headers=login(api, "parshad72"))
            assert mine.status_code == 200, mine.text
            assert api.get(url, headers=login(api, "worker721")).status_code == 403
            assert api.get(url).status_code == 401
    text = api.get(f"{S}/export/tickets.csv", headers=login(api, "parshad72")).text
    assert code in text and "'=1+1" in text
    for private in ("PRIVATE", "6999999999"):
        assert private not in text
    other = api.get(f"{S}/export/tickets.csv", headers=login(api, "parshad44")).text
    assert code not in other
    assert api.get(f"{S}/export/users.csv", headers=login(api, "nigam")).status_code == 422


def test_unknown_ticket(api: TestClient) -> None:
    nigam = login(api, "nigam")
    assert api.get(f"{S}/tickets/{uuid4()}/detail", headers=nigam).status_code == 404
    assert api.get(f"{S}/photos/{uuid4()}", headers=nigam).status_code == 404
