"""TEST data for developers. Wards and people are NOT official: they come with JNN-041.
The complaint categories are the official list of the Nagar Nigam portal.

Run after migrations: python -m app.seed_jaipur
Running it again changes nothing.
"""

import json
import os
from pathlib import Path
from typing import Any

import psycopg
from sqlalchemy.engine import make_url

from app.security import hash_password

ZONES = 13
WARDS = 150

# The official categories of the Nagar Nigam portal (read on 6 Dec 2026). Not TEST data.
NIGAM_LIST = Path(__file__).parent / "data" / "nigam_categories.json"


def nigam_categories() -> list[dict[str, Any]]:
    data: dict[str, Any] = json.loads(NIGAM_LIST.read_text(encoding="utf-8"))
    return list(data["categories"])


# priority: reminder 1, reminder 2, escalate (minutes). Placeholders until the Nigam decides.
DEADLINES = {
    "LOW": (960, 1920, 2880),
    "MEDIUM": (480, 960, 1440),
    "HIGH": (240, 480, 720),
    "CRITICAL": (60, 120, 180),
}


def main() -> None:
    if os.environ.get("JNN_ENVIRONMENT") not in ("development", "test"):
        raise SystemExit("Test data is only for development or test.")
    password = os.environ.get("JNN_DEMO_PASSWORD", "")
    if len(password) < 20:
        raise SystemExit("JNN_DEMO_PASSWORD is not set")
    url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False)) as db:
        db.execute("SET search_path = jnn, public")
        if db.execute("SELECT 1 FROM delimitations LIMIT 1").fetchone():
            print("This database already has wards. Nothing was changed.")
            return
        for n in range(1, ZONES + 1):
            db.execute(
                "INSERT INTO zones VALUES (%s, %s, %s, %s)",
                (n, f"TEST-{n}", f"TEST Zone {n}", f"परीक्षण ज़ोन {n}"),
            )
        db.execute(
            "INSERT INTO delimitations(name, valid_during)"
            " VALUES ('TEST DATA - NOT OFFICIAL', '[2020-01-01,)')"
        )
        # 15 x 10 made-up squares. They are not the real ward borders.
        db.execute(
            "INSERT INTO wards(delimitation_id, ward_no, zone_id, name, name_hi, boundary,"
            " boundary_source) SELECT (SELECT id FROM delimitations), n, (n - 1) %% %s + 1,"
            " 'TEST Ward ' || n, 'परीक्षण वार्ड ' || n, ST_Multi(ST_MakeEnvelope("
            " 75.70 + ((n-1) %% 15) * 0.02, 26.80 + ((n-1) / 15) * 0.02,"
            " 75.72 + ((n-1) %% 15) * 0.02, 26.82 + ((n-1) / 15) * 0.02, 4326)),"
            " 'TEST squares, not official' FROM generate_series(1, %s) n",
            (ZONES, WARDS),
        )
        db.execute(
            "INSERT INTO localities(ward_id, name, name_hi)"
            " SELECT id, 'TEST Colony ' || ward_no, 'परीक्षण कॉलोनी ' || ward_no FROM wards"
        )
        for day in range(1, 7):  # Monday to Saturday
            db.execute("INSERT INTO working_hours VALUES (%s, '09:30', '18:00')", (day,))
        for kind in nigam_categories():
            row = db.execute(
                "INSERT INTO categories(level, code, name_en, name_hi)"
                " VALUES (1, %s, %s, %s) RETURNING id",
                (kind["code"], kind["en"], kind["hi"]),
            ).fetchone()
            assert row is not None  # noqa: S101 RETURNING always gives a row
            for sub in kind["subcategories"]:
                db.execute(
                    "INSERT INTO categories(parent_id, level, code, name_en, name_hi)"
                    " VALUES (%s, 2, %s, %s, %s)",
                    (row[0], sub["code"], sub["en"], sub["hi"]),
                )
            for priority, (first, second, escalate) in DEADLINES.items():
                db.execute(
                    "INSERT INTO sla_policies(category_id, priority, reminder1_min,"
                    " reminder2_min, escalate_min, round_the_clock)"
                    " VALUES (%s, %s, %s, %s, %s, %s)",
                    (row[0], priority, first, second, escalate, kind["round_the_clock"]),
                )

        hashed = hash_password(password)

        def add(role: str, name: str, phone: str, email: str) -> object:
            row = db.execute(
                "INSERT INTO users(role, full_name, phone, email, password_hash)"
                " VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (role, f"TEST {name}", phone, f"{email}@example.com", hashed),
            ).fetchone()
            assert row is not None  # noqa: S101
            return row[0]

        # The numbers start with 6000000: made up, and no SMS is ever sent in development.
        add("DEV_ADMIN", "Developer", "+916000000001", "dev")
        add("NIGAM_ADMIN", "Nigam Admin", "+916000000002", "nigam")
        for ward in (44, 72):
            parshad = add("PARSHAD", f"Parshad {ward}", f"+916000001{ward:03d}", f"parshad{ward}")
            db.execute(
                "INSERT INTO parshad_terms(user_id, ward_id, during)"
                " SELECT %s, id, '[2020-01-01,)' FROM wards WHERE ward_no = %s",
                (parshad, ward),
            )
            for n in (1, 2):
                worker = add(
                    "WORKER", f"Worker {ward}-{n}", f"+91600002{ward:03d}{n}", f"worker{ward}{n}"
                )
                db.execute(
                    "INSERT INTO worker_profiles(user_id, ward_id)"
                    " SELECT %s, id FROM wards WHERE ward_no = %s",
                    (worker, ward),
                )
                db.execute(
                    "INSERT INTO worker_skills SELECT %s, id FROM categories WHERE level = 1",
                    (worker,),
                )
    print("Test data is ready. Accounts: dev, nigam, parshad72, worker721 (all @example.com).")


if __name__ == "__main__":
    main()
