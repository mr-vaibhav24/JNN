"""The official wards: the checks must find every kind of mistake. All wards here are made up."""

import copy
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from conftest import admin_url, fresh_database, plain

from app import import_wards


@pytest.fixture(scope="module")
def ready() -> None:
    fresh_database(with_seed=False)


@pytest.fixture
def db(ready: None) -> Iterator[psycopg.Connection[Any]]:
    with psycopg.connect(plain(admin_url())) as connection:
        yield connection
        connection.rollback()


def square(x: float, y: float, size: float = 0.01) -> dict[str, Any]:
    ring = [[x, y], [x + size, y], [x + size, y + size], [x, y + size], [x, y]]
    return {"type": "Polygon", "coordinates": [ring]}


def city() -> dict[str, Any]:
    """Nine wards, three in a row."""
    features = [
        {
            "type": "Feature",
            "properties": {
                "ward_no": n + 1, "name": f"Ward {n + 1}", "name_hi": f"वार्ड {n + 1}",
                "zone": "Z1" if n < 5 else "Z2",
            },
            "geometry": square(round(75.8 + (n % 3) * 0.01, 5), round(26.9 + (n // 3) * 0.01, 5)),
        }
        for n in range(9)
    ]  # fmt: skip
    return {"type": "FeatureCollection", "features": features}


def check(
    db: psycopg.Connection[Any],
    folder: Path,
    data: Any,
    *more: str,
    zones: str = "",
    places: str = "",
) -> import_wards.Report:
    wards, zone_file, place_file = folder / "w.geojson", folder / "z.csv", folder / "p.csv"
    wards.write_text(data if isinstance(data, str) else json.dumps(data), "utf-8")
    zone_file.write_text(zones or "code,name,name_hi\nZ1,One,एक\nZ2,Two,दो\n", "utf-8")
    args = [str(wards), str(zone_file), "--count", "9", *more]
    if places:
        place_file.write_text(places, "utf-8")
        args += ["--localities", str(place_file)]
    return import_wards.run(db, import_wards.parse(args))


LOAD = ("--load", "--source", "Made-up gazette no. 1", "--valid-from", "2026-01-01")


@pytest.mark.database
def test_a_good_file(db: psycopg.Connection[Any], tmp_path: Path) -> None:
    report = check(db, tmp_path, city())
    assert report.errors == [] and report.look == []


@pytest.mark.database
def test_loading(db: psycopg.Connection[Any], tmp_path: Path) -> None:
    places = "ward_no,name,name_hi\n3,Colony A,अ\n3,Colony A,अ\n"
    report = check(db, tmp_path, city(), *LOAD, places=places)
    assert report.errors == [] and len(report.look) == 1  # the colony is there twice
    found = db.execute(
        "SELECT count(*), count(DISTINCT zone_id), min(boundary_source) FROM jnn.wards"
    ).fetchone()
    assert found == (9, 2, "Made-up gazette no. 1")
    db.execute("SET LOCAL search_path = jnn, public")
    ward = db.execute("SELECT find_ward(ST_SetSRID(ST_MakePoint(75.825, 26.905), 4326))").fetchone()
    number = db.execute("SELECT ward_no FROM wards WHERE id = %s", ward).fetchone()
    assert number == (3,)
    rows = db.execute("SELECT ward_no, border FROM ward_map()").fetchall()
    assert len(rows) == 9 and json.loads(rows[0][1])["type"] in ("Polygon", "MultiPolygon")


@pytest.mark.database
def test_a_database_with_wards_is_never_changed(
    db: psycopg.Connection[Any], tmp_path: Path
) -> None:
    db.execute("INSERT INTO jnn.delimitations(name, valid_during) VALUES ('x', '[2020-01-01,)')")
    report = check(db, tmp_path, city(), *LOAD)
    assert "already has wards" in report.errors[0]


def change(number: int, **values: Any) -> dict[str, Any]:
    data = copy.deepcopy(city())
    feature = data["features"][number - 1]
    for key, value in values.items():
        if key == "geometry":
            feature["geometry"] = value
        else:
            feature["properties"][key] = value
    return data


def ring(*points: tuple[float, float]) -> dict[str, Any]:
    return {"type": "Polygon", "coordinates": [[list(p) for p in (*points, points[0])]]}


BOW = ring((75.8, 26.9), (75.81, 26.91), (75.81, 26.9), (75.8, 26.91))
TURNED = ring((26.9, 75.8), (26.91, 75.8), (26.91, 75.81))


@pytest.mark.database
@pytest.mark.parametrize(
    ("data", "words"),
    [
        (change(5, ward_no=4), "twice: [4]"), (change(5, ward_no=4), "missing wards: [5]"),
        (change(5, ward_no=10), "outside 1 to 9: [10]"),
        (change(5, ward_no=None), "no ward number"),
        (change(5, name=""), "ward 5: no name"), (change(5, name="TEST Ward"), "test data"),
        (change(5, zone="Z9"), "unknown zone"), (change(5, geometry=None), "no border"),
        (change(5, geometry={"type": "Point", "coordinates": [75.8, 26.9]}), "no border"),
        (change(5, geometry={"type": "Polygon", "coordinates": [[[75.8]]]}), "cannot be read"),
        (change(5, geometry=BOW), "wrong border"), (change(5, geometry=TURNED), "not near Jaipur"),
        (change(5, geometry=square(75.805, 26.91)), "wards 4 and 5 overlap"),
        ("{}", "not a GeoJSON"), ("words", "not a GeoJSON"), ('{"features": [5]}', "not a GeoJSON"),
    ],
)  # fmt: skip
def test_mistakes_in_the_borders(
    db: psycopg.Connection[Any], tmp_path: Path, data: Any, words: str
) -> None:
    report = check(db, tmp_path, data, *LOAD)
    assert any(words in e for e in report.errors), report.errors
    assert db.execute("SELECT count(*) FROM jnn.wards").fetchone() == (0,)


@pytest.mark.database
@pytest.mark.parametrize(
    ("more", "files", "words"),
    [
        (("--load",), {}, "--source"), (LOAD[:3], {}, "--valid-from"),
        ((*LOAD[:2], "NOT OFFICIAL map", *LOAD[3:]), {}, "only official"),
        ((), {"zones": "a,b\n1,2\n"}, "z.csv needs the columns"),
        ((), {"zones": "code,name\nZ1,One\nZ1,Two\nZ2,x\n"}, "own code"),
        ((), {"places": "ward_no,name\n10,Colony\n"}, "line 2"),
        ((), {"places": "ward_no,name\nx,Colony\n"}, "line 2"),
    ],
)  # fmt: skip
def test_mistakes_in_the_other_files(
    db: psycopg.Connection[Any],
    tmp_path: Path,
    more: tuple[str, ...],
    files: dict[str, str],
    words: str,
) -> None:
    report = check(db, tmp_path, city(), *more, **files)
    assert any(words in e for e in report.errors), report.errors


@pytest.mark.database
def test_things_to_look_at(db: psycopg.Connection[Any], tmp_path: Path) -> None:
    """A hole in the middle, a far piece and a tiny ward are not always wrong."""
    hole = check(db, tmp_path, change(5, geometry=square(75.95, 26.9)))
    assert hole.errors == []
    assert any("a hole between wards" in x for x in hole.look)
    assert any("2 separate pieces" in x for x in hole.look)
    db.rollback()
    tiny = check(db, tmp_path, change(9, geometry=square(75.82, 26.92, 0.0005)))
    assert any("ward 9: unusual size" in x for x in tiny.look)
