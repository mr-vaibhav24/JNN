"""The rules every server needs: the Nigam's complaint categories, deadlines, working hours
and keep-times.

Not test data. The live server runs it after every update (infra/docker-compose.live.yml).
It only fills an empty list, so running it again changes nothing, and nothing an admin changed.
Run after migrations: python -m app.load_rules
"""

import json
import os
from pathlib import Path
from typing import Any

import psycopg
from sqlalchemy.engine import make_url

# The official categories of the Nagar Nigam portal (read on 6 Dec 2026).
NIGAM_LIST = Path(__file__).parent / "data" / "nigam_categories.json"

# priority: reminder 1, reminder 2, escalate (minutes). Placeholders until the Nigam decides.
DEADLINES = {
    "LOW": (960, 1920, 2880),
    "MEDIUM": (480, 960, 1440),
    "HIGH": (240, 480, 720),
    "CRITICAL": (60, 120, 180),
}
# Monday to Saturday, 9:30 to 18:00. Deadlines count only these hours, unless round the clock.
WORKING_DAYS = range(1, 7)
# How long personal details are kept, chosen by the owner (8 December 2026): complaints and the
# contact list 3 years, calls and messages 1 year. An admin can change them on "Data keeping".
KEEP_DAYS = {"CLOSED_TICKETS": 1095, "DIRECTORY": 1095, "CALLS": 365, "NOTIFICATIONS": 365}
KEEP_APPROVED_BY = "owner, 8 December 2026"


def nigam_categories() -> list[dict[str, Any]]:
    data: dict[str, Any] = json.loads(NIGAM_LIST.read_text(encoding="utf-8"))
    return list(data["categories"])


def load(db: psycopg.Connection[Any]) -> str:
    db.execute("SET search_path = jnn, public")
    said = []
    if not db.execute("SELECT 1 FROM working_hours LIMIT 1").fetchone():
        for day in WORKING_DAYS:
            db.execute("INSERT INTO working_hours VALUES (%s, '09:30', '18:00')", (day,))
        said.append("working hours")
    if not db.execute("SELECT 1 FROM categories LIMIT 1").fetchone():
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
        said.append("categories and deadlines")
    if not db.execute("SELECT 1 FROM retention_policies LIMIT 1").fetchone():
        for data_type, days in KEEP_DAYS.items():
            db.execute(
                "INSERT INTO retention_policies(data_type, keep_days, approved_by)"
                " VALUES (%s, %s, %s)",
                (data_type, days, KEEP_APPROVED_BY),
            )
        said.append("keep-times")
    return f"Added {' and '.join(said)}." if said else "The rules are already there."


def main() -> None:
    url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False)) as db:
        print(load(db))


if __name__ == "__main__":
    main()
