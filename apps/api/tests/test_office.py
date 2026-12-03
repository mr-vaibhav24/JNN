"""Charts, the activity list, deadlines, holidays and the public lists."""

from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from conftest import fresh_database, make_settings
from fastapi.testclient import TestClient
from test_city import P, S, event, ward_id
from test_journey import FakeSender, FakeStorage, file_one, login, sql

from app.main import create_app

pytestmark = pytest.mark.database


@pytest.fixture(scope="module")
def urls() -> dict[str, str]:
    return fresh_database(with_seed=True)


@pytest.fixture
def api(urls: dict[str, str]) -> Iterator[TestClient]:
    sql("DELETE FROM jnn.rate_limits")
    with TestClient(create_app(make_settings(urls), FakeStorage(), FakeSender())) as client:
        yield client


def limit(**changes: Any) -> dict[str, Any]:
    category = sql("SELECT min(id) FROM jnn.categories WHERE level = 1")[0][0]
    return {
        "category_id": category,
        "priority": "MEDIUM",
        "reminder1_min": 60,
        "reminder2_min": 120,
        "escalate_min": 180,
        "nigam_min": 600,
        "round_the_clock": True,
        **changes,
    }


def test_charts_stay_in_the_ward(api: TestClient) -> None:
    code = file_one(api)
    mine = api.get(f"{S}/overview", headers=login(api, "parshad72"))
    assert mine.status_code == 200, mine.text
    shown = mine.json()
    assert len(shown["days"]) == 30 and shown["days"][-1]["filed"] == 1
    assert shown["kinds"][0]["open"] == 1 and shown["closed"] == 0
    assert shown["steps"][0]["ticket_code"] == code
    other = api.get(f"{S}/overview?days=7", headers=login(api, "parshad44")).json()
    assert len(other["days"]) == 7 and other["kinds"] == [] and other["steps"] == []
    asked = api.get(f"{S}/overview?ward={ward_id(72)}", headers=login(api, "parshad44"))
    assert asked.json()["kinds"] == []
    nigam = login(api, "nigam")
    assert api.get(f"{S}/overview?ward={ward_id(44)}", headers=nigam).json()["kinds"] == []
    assert api.get(f"{S}/overview?days=90", headers=nigam).json()["kinds"][0]["total"] == 1
    assert api.get(f"{S}/overview?days=9999", headers=nigam).status_code == 422
    assert api.get(f"{S}/overview", headers=login(api, "worker721")).status_code == 403


def test_activity_is_for_admins(api: TestClient) -> None:
    for name in ("parshad72", "worker721"):
        assert api.get(f"{S}/activity", headers=login(api, name)).status_code == 403
    nigam = login(api, "nigam")
    all_rows = api.get(f"{S}/activity", headers=nigam)
    assert all_rows.status_code == 200, all_rows.text
    first = all_rows.json()[0]
    assert first["action"] == "LOGIN" and first["actor"] and "+91" not in all_rows.text
    older = api.get(f"{S}/activity?before={first['id']}", headers=nigam).json()
    assert all(r["id"] < first["id"] for r in older)
    assert api.get(f"{S}/activity?action=GOAL_SET", headers=nigam).json() == []


def test_deadlines_and_holidays(api: TestClient) -> None:
    nigam, parshad = login(api, "nigam"), login(api, "parshad72")
    rules = api.get(f"{S}/rules", headers=parshad)
    assert rules.status_code == 200, rules.text
    assert len(rules.json()["hours"]) == 6 and rules.json()["limits"]
    assert api.get(f"{S}/rules", headers=login(api, "worker721")).status_code == 403
    soon = str(date.today() + timedelta(days=20))
    free = {"day": soon, "name": "TEST Holiday"}
    for who in (parshad, login(api, "dev"), login(api, "worker721")):
        assert api.post(f"{S}/rules/limit", headers=who, json=limit()).status_code == 403
        assert api.post(f"{S}/rules/holiday", headers=who, json=free).status_code == 403
        assert api.post(f"{S}/rules/holiday/remove", headers=who, json=free).status_code == 403
    for wrong in ({"reminder1_min": 500}, {"category_id": 999999}, {"escalate_min": 100}):
        answer = api.post(f"{S}/rules/limit", headers=nigam, json=limit(**wrong))
        assert answer.status_code == 422, answer.text
    assert api.post(f"{S}/rules/limit", headers=nigam, json=limit()).status_code == 200
    # A new complaint gets the new deadline.
    code = file_one(api, category_id=limit()["category_id"])
    minutes = sql(
        "SELECT extract(epoch FROM escalate_at - created_at) / 60 FROM jnn.tickets"
        " WHERE ticket_code = %s",
        code,
    )[0][0]
    assert 179 <= float(minutes) <= 181
    public = api.get(f"{P}/times").json()
    assert {"category_id": limit()["category_id"], "hours": 3.0, "round_the_clock": True} in public
    assert api.post(f"{S}/rules/holiday", headers=nigam, json=free).status_code == 200
    assert api.get(f"{S}/rules", headers=nigam).json()["holidays"] == [free]
    past = {"day": str(date.today() - timedelta(days=3)), "name": "TEST Past"}
    assert api.post(f"{S}/rules/holiday", headers=nigam, json=past).status_code == 422
    body = {"day": soon}
    assert api.post(f"{S}/rules/holiday/remove", headers=nigam, json=body).status_code == 200
    assert api.get(f"{S}/rules", headers=nigam).json()["holidays"] == []
    named = {r["action"] for r in api.get(f"{S}/activity", headers=nigam).json()}
    assert {"TIME_LIMIT_SET", "HOLIDAY_SET", "HOLIDAY_REMOVED"} <= named


def test_public_lists(api: TestClient) -> None:
    parshad = login(api, "parshad72")
    event(api, parshad, title="TEST Draft", is_published=False)
    event(api, parshad, title="TEST Public")
    api.cookies.clear()
    wards = api.get(f"{P}/wards").json()
    assert len(wards) == 150 and wards[71]["ward_no"] == 72 and wards[71]["zone"]
    shown = api.get(f"{P}/events")
    assert [(e["title"], e["ward_no"]) for e in shown.json()] == [("TEST Public", 72)]
    assert api.get(f"{P}/events?offset=12").json() == []
