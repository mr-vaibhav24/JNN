"""Checks and loads the OFFICIAL wards of Jaipur (JNN-041). How to use it: docs/WARDS.md

    python -m app.import_wards WARDS.geojson ZONES.csv            (only checks)
    python -m app.import_wards WARDS.geojson ZONES.csv --load --source "..." --valid-from 2026-07-29

Nothing is repaired silently: a wrong border would send complaints to the wrong ward.
"""

import argparse
import csv
import json
import os
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import psycopg
from sqlalchemy.engine import make_url

AROUND_JAIPUR = (75.3, 26.5, 76.3, 27.4)  # west, south, east, north
BIG_GAP = 100  # square metres: smaller gaps and overlaps come from drawing
Db = psycopg.Connection[Any]


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)  # must be fixed in the file
    look: list[str] = field(default_factory=list)  # a person must look at these on a map


@dataclass
class Fields:
    """What the official file calls its columns."""

    number: str = "ward_no"
    name: str = "name"
    name_hi: str = "name_hi"
    zone: str = "zone"


def rows_of(path: Path, wanted: set[str], report: Report) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = [
            {k: (v or "").strip() for k, v in row.items() if isinstance(k, str)}
            for row in csv.DictReader(file)
        ]
    if not rows or not wanted <= rows[0].keys():
        report.errors.append(f"{path.name} needs the columns {', '.join(sorted(wanted))}")
        return []
    return rows


def read_wards(path: Path, names: Fields, report: Report) -> list[dict[str, Any]]:
    wards = []
    try:
        features = json.loads(path.read_text("utf-8-sig"))["features"]
        for n, feature in enumerate(features, 1):
            values = feature["properties"]
            text = {
                key: str(values.get(column) or "").strip() for key, column in vars(names).items()
            }
            if not text["number"].removesuffix(".0").isdigit():
                report.errors.append(f"shape {n}: no ward number in column {names.number!r}")
                continue
            number = int(text["number"].removesuffix(".0"))
            kind = (feature.get("geometry") or {}).get("type")
            if kind not in ("Polygon", "MultiPolygon"):
                report.errors.append(f"ward {number}: it has no border")
                continue
            wards.append(
                {
                    "number": number,
                    "name": text["name"],
                    "name_hi": text["name_hi"] or None,
                    "zone": text["zone"],
                    "shape": json.dumps(feature["geometry"]),
                }
            )
    except (ValueError, KeyError, TypeError, AttributeError):
        report.errors.append(f"{path.name} is not a GeoJSON file of wards")
    return wards


def check_list(
    wards: list[dict[str, Any]], zones: list[dict[str, str]], count: int, report: Report
) -> None:
    numbers = [w["number"] for w in wards]
    if missing := sorted(set(range(1, count + 1)) - set(numbers)):
        report.errors.append(f"missing wards: {missing}")
    if extra := sorted(set(numbers) - set(range(1, count + 1))):
        report.errors.append(f"numbers outside 1 to {count}: {extra}")
    if twice := sorted({n for n in numbers if numbers.count(n) > 1}):
        report.errors.append(f"the same number twice: {twice}")
    codes = [z["code"] for z in zones]
    if len(set(codes)) != len(codes) or not all(z["code"] and z["name"] for z in zones):
        report.errors.append("every zone needs its own code and a name")
    for ward in wards:
        if not 2 <= len(ward["name"]) <= 100:
            report.errors.append(f"ward {ward['number']}: no name")
        if ward["zone"] not in codes:
            report.errors.append(f"ward {ward['number']}: unknown zone {ward['zone']!r}")
        if "test" in (ward["name"] + ward["zone"]).lower():
            report.errors.append(f"ward {ward['number']}: this looks like test data")
    if unused := sorted(set(codes) - {w["zone"] for w in wards}):
        report.look.append(f"zones without wards: {unused}")


def check_borders(db: Db, wards: list[dict[str, Any]], report: Report) -> None:
    db.execute(
        "CREATE TEMP TABLE new_wards(ward_no int, name text, name_hi text, zone text,"
        " shape geometry) ON COMMIT DROP"
    )
    for ward in wards:
        try:
            with db.transaction():
                db.execute(
                    "INSERT INTO new_wards VALUES (%(number)s, %(name)s, %(name_hi)s, %(zone)s,"
                    " ST_Multi(ST_SetSRID(ST_Force2D(ST_GeomFromGeoJSON(%(shape)s)), 4326)))",
                    ward,
                )
        except psycopg.Error:
            report.errors.append(f"ward {ward['number']}: the border cannot be read")
    db.execute("CREATE INDEX ON new_wards USING gist (shape)")
    for number, why in db.execute(
        "SELECT ward_no, ST_IsValidReason(shape) FROM new_wards"
        " WHERE NOT ST_IsValid(shape) ORDER BY 1"
    ):
        report.errors.append(f"ward {number}: wrong border ({why})")
    for (number,) in db.execute(
        "SELECT ward_no FROM new_wards"
        " WHERE NOT shape @ ST_MakeEnvelope(%s, %s, %s, %s, 4326) ORDER BY 1",
        AROUND_JAIPUR,
    ):
        report.errors.append(f"ward {number}: not near Jaipur (longitude must come first)")
    if report.errors:
        return  # areas mean nothing with wrong borders
    for one, two, size in db.execute(
        "SELECT * FROM (SELECT a.ward_no AS one, b.ward_no AS two,"
        " ST_Area(CAST(ST_Intersection(a.shape, b.shape) AS geography)) AS size"
        " FROM new_wards a JOIN new_wards b ON a.ward_no < b.ward_no AND a.shape && b.shape) x"
        " WHERE size > %s ORDER BY 1, 2",
        (BIG_GAP,),
    ):
        report.errors.append(f"wards {one} and {two} overlap: {size:,.0f} square metres")
    for size, x, y in db.execute(
        "SELECT size, ST_X(place), ST_Y(place) FROM (SELECT ST_Area(CAST(g AS geography)) AS size,"
        " ST_PointOnSurface(g) AS place FROM (SELECT ST_MakePolygon(ST_ExteriorRing((r).geom)) AS g"
        " FROM (SELECT ST_DumpRings((ST_Dump(shape)).geom) AS r"
        " FROM (SELECT ST_Union(shape) AS shape FROM new_wards) u) rings"
        " WHERE ((r).path)[1] > 0) holes) sized"
        " WHERE size > %s ORDER BY 1 DESC",
        (BIG_GAP,),
    ):
        report.look.append(f"a hole between wards: {size:,.0f} square metres at {y:.5f}, {x:.5f}")
    row = db.execute("SELECT ST_NumGeometries(ST_Multi(ST_Union(shape))) FROM new_wards").fetchone()
    if row and row[0] > 1:
        report.look.append(f"the city is in {row[0]} separate pieces")
    for number, size in db.execute(
        "SELECT ward_no, ST_Area(CAST(shape AS geography)) / 1000000 FROM new_wards"
        " WHERE ST_Area(CAST(shape AS geography)) NOT BETWEEN 50000 AND 100000000 ORDER BY 1"
    ):
        report.look.append(f"ward {number}: unusual size, {size:.2f} square kilometres")


def load(
    db: Db,
    zones: list[dict[str, str]],
    places: list[dict[str, str]],
    source: str,
    valid_from: date,
    report: Report,
) -> None:
    """Only into a database without wards. A later redrawing needs a plan for open complaints."""
    db.execute("SET LOCAL search_path = jnn, public")
    if db.execute("SELECT 1 FROM delimitations LIMIT 1").fetchone():
        report.errors.append("this database already has wards; use an empty database")
        return
    for n, zone in enumerate(zones, 1):
        db.execute(
            "INSERT INTO zones VALUES (%s, %s, %s, %s)",
            (n, zone["code"], zone["name"], zone.get("name_hi") or None),
        )
    db.execute(
        "INSERT INTO delimitations(name, valid_during) VALUES (%s, daterange(%s, NULL))",
        (source, valid_from),
    )
    db.execute(
        "INSERT INTO wards(delimitation_id, ward_no, zone_id, name, name_hi, boundary,"
        " boundary_source) SELECT (SELECT id FROM delimitations), n.ward_no, z.id, n.name,"
        " n.name_hi, n.shape, %s FROM new_wards n JOIN zones z ON z.code = n.zone",
        (source,),
    )
    for place in places:
        done = db.execute(
            "INSERT INTO localities(ward_id, name, name_hi) SELECT id, %s, %s FROM wards"
            " WHERE ward_no = %s ON CONFLICT DO NOTHING RETURNING 1",
            (place["name"], place.get("name_hi") or None, int(place["ward_no"])),
        ).fetchone()
        if done is None:
            report.look.append(f"colony not loaded: {place['name']} (ward {place['ward_no']})")


def check_places(places: list[dict[str, str]], count: int, report: Report) -> None:
    for n, place in enumerate(places, 2):
        number = place["ward_no"]
        if not (number.isdigit() and 1 <= int(number) <= count and len(place["name"]) >= 2):
            report.errors.append(f"colonies, line {n}: no name, or not a ward number")


def parse(args: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.import_wards")
    parser.add_argument("wards", type=Path, help="GeoJSON file")
    parser.add_argument("zones", type=Path, help="CSV file: code,name,name_hi")
    parser.add_argument("--localities", type=Path, help="CSV file: ward_no,name,name_hi")
    parser.add_argument("--count", type=int, default=150)
    for name, column in vars(Fields()).items():
        parser.add_argument(f"--{name.replace('_', '-')}-column", default=column)
    parser.add_argument("--load", action="store_true")
    parser.add_argument("--source", default="", help="for example the gazette and its number")
    parser.add_argument("--valid-from", type=date.fromisoformat)
    return parser.parse_args(args)


def run(db: Db, options: argparse.Namespace) -> Report:
    report = Report()
    names = Fields(*(getattr(options, f"{name}_column") for name in vars(Fields())))
    wards = read_wards(options.wards, names, report)
    zones = rows_of(options.zones, {"code", "name"}, report)
    places = rows_of(options.localities, {"ward_no", "name"}, report) if options.localities else []
    check_list(wards, zones, options.count, report)
    check_places(places, options.count, report)
    if options.load and (len(options.source) < 10 or options.valid_from is None):
        report.errors.append("--source (10 letters or more) and --valid-from are needed to load")
    if "not official" in options.source.lower():
        report.errors.append("only official borders may be loaded with this command")
    check_borders(db, wards, report)
    if options.load and not report.errors:
        load(db, zones, places, options.source, options.valid_from, report)
    return report


def main() -> None:
    options = parse(sys.argv[1:])
    url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False)) as db:
        report = run(db, options)
        for words in report.errors:
            print("WRONG:", words)
        for words in report.look:
            print("LOOK: ", words)
        if report.errors:
            db.rollback()
            raise SystemExit("Nothing was loaded.")
        if options.load:
            db.commit()
            print("The official wards are loaded.")
        else:
            db.rollback()
            print("The file has no errors. Nothing was loaded; add --load to load it.")


if __name__ == "__main__":
    main()
