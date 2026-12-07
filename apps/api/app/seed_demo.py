"""MADE-UP complaints for showing the site to Nagar Nigam officers (JNN-044). Test data only.

Run after app.seed_jaipur: python -m app.seed_demo
It adds about 320 complaints from the last 60 days in many wards, in every state, with their
history, ratings and some late ones, and a few news items for wards 44 and 72. Each of those wards
gets one made-up worker, who cannot log in. Nobody gets an SMS.
Running it again changes nothing. Never on the live server.
"""

import os
import random
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid5

import psycopg
from sqlalchemy.engine import make_url

from app.config import Settings
from app.security import Vault, hash_password

COMPLAINTS = 320
DAYS = 60
SPACE = UUID("6f0c3d2e-1a44-4c72-9b0e-44720a0de0a0")  # makes the same keys every time

# Kinds of problem people report most, with made-up words in English or Hindi.
WORDS: dict[int, tuple[int, list[str]]] = {
    60: (
        14,
        [
            "Street light near the temple has not worked for 4 days.",
            "गली की स्ट्रीट लाइट रात भर बंद रहती है।",
            "Two poles in a row are dark; the lane is unsafe at night.",
        ],
    ),
    124: (8, ["LED light flickers all night.", "एलईडी लाइट दिन में भी जलती रहती है।"]),
    194: (5, ["Light on the main road is broken."]),
    112: (
        14,
        [
            "Garbage van did not come for three days.",
            "कचरा गाड़ी हफ़्ते में एक बार ही आती है।",
            "Garbage is thrown on the corner plot every day.",
        ],
    ),
    1: (
        12,
        [
            "Drain near the school is full and smells.",
            "सड़क पर कचरे का ढेर है, सफ़ाई नहीं हुई।",
            "Road is not swept for a week.",
        ],
    ),
    23: (10, ["Big pothole in front of house number 12.", "नाली टूटी हुई है, पानी सड़क पर आता है।"]),
    133: (9, ["Sewer is overflowing in the lane.", "सीवर का ढक्कन टूटा है, बच्चे गिर सकते हैं।"]),
    93: (7, ["Many stray dogs near the park bite people.", "बंदर छत पर आकर सामान तोड़ते हैं।"]),
    42: (5, ["Cows sit in the middle of the main road.", "आवारा पशु बाज़ार में घूमते रहते हैं।"]),
    47: (4, ["Park swings are broken.", "पार्क में घास बहुत बड़ी हो गई है।"]),
    81: (4, ["Shop has put goods on the footpath.", "ठेले वालों ने रास्ता बंद कर दिया है।"]),
    174: (4, ["Water collects in the plot; many mosquitoes.", "मच्छर बहुत हैं, फ़ॉगिंग करवाएँ।"]),
    184: (2, ["Building waste dumped on the roadside."]),
    189: (2, ["Public toilet near the bus stop is dirty and locked."]),
    35: (2, ["Dead dog on the road near the corner."]),
}
NAMES = [
    "Ramesh",
    "Sunita",
    "Mohan",
    "Kavita",
    "Anil",
    "Pooja",
    "Suresh",
    "Meena",
    "Vikram",
    "Asha",
    "Rajesh",
    "Neelam",
    "Deepak",
    "Rekha",
    "Manoj",
    "Seema",
    "Arjun",
    "Geeta",
    "Sanjay",
    "Priya",
]
FEEDBACK = [
    "Work done well, thank you.",
    "काम जल्दी हुआ, धन्यवाद।",
    "Good, but it took long.",
    None,
    None,
    None,
]
REFUSED = [
    "The light is still not working.",
    "कचरा अभी भी पड़ा है।",
    "Only half of the drain was cleaned.",
]
NEWS = [
    (
        -12,
        "Cleanliness drive",
        "सफ़ाई अभियान",
        "Lanes and drains of the ward were cleaned with the residents.",
    ),
    (
        -5,
        "New street lights",
        "नई स्ट्रीट लाइटें",
        "Twenty new LED lights were put up on the main road.",
    ),
    (6, "Ward meeting", "वार्ड बैठक", "Residents can meet the Parshad and tell their problems."),
]


# asked, decision, decided, stars, words
Approval = tuple[datetime, str | None, datetime | None, int | None, str | None]


@dataclass
class Policy:
    priority: str
    reminder1: int
    reminder2: int
    escalate: int
    nigam: int


def chance(rng: random.Random, table: list[tuple[str, int]]) -> str:
    return rng.choices([k for k, _ in table], [w for _, w in table])[0]


def state(rng: random.Random, age_days: float) -> str:
    if age_days > 10:
        table = [
            ("CLOSED", 86),
            ("AUTO_CLOSED", 8),
            ("REOPENED", 2),
            ("IN_PROGRESS", 2),
            ("TODO", 2),
        ]
    elif age_days > 3:
        table = [("CLOSED", 65), ("PENDING_APPROVAL", 12), ("IN_PROGRESS", 15), ("TODO", 8)]
    else:
        table = [("TODO", 45), ("IN_PROGRESS", 35), ("PENDING_APPROVAL", 10), ("CLOSED", 10)]
    return chance(rng, table)


def main() -> None:  # noqa: PLR0915 - one story from start to end is easier to read
    if os.environ.get("JNN_ENVIRONMENT") not in ("development", "test"):
        raise SystemExit("Made-up complaints are only for development or test.")
    vault = Vault(Settings())
    rng = random.Random(2026)  # noqa: S311 - made-up data, the same story every time
    now = datetime.now(UTC)
    url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False)) as db:
        db.execute("SET search_path = jnn, public")
        if db.execute(
            "SELECT 1 FROM tickets WHERE idempotency_key = %s", (uuid5(SPACE, "0"),)
        ).fetchone():
            print("The made-up complaints are already there. Nothing was changed.")
            return
        wards: dict[int, int] = dict(db.execute("SELECT ward_no, id FROM wards").fetchall())
        if not wards:
            raise SystemExit("Run python -m app.seed_jaipur first.")
        workers: dict[int, list[Any]] = {}
        for ward_no, user in db.execute(
            "SELECT w.ward_no, p.user_id FROM worker_profiles p"
            " JOIN wards w ON w.id = p.ward_id ORDER BY 2"
        ):
            workers.setdefault(ward_no, []).append(user)
        parshads: dict[int, Any] = dict(
            db.execute(
                "SELECT w.ward_no, p.user_id FROM parshad_terms p JOIN wards w ON w.id = p.ward_id"
            ).fetchall()
        )
        policies: dict[int, list[Policy]] = {}
        for category, *rest in db.execute(
            "SELECT category_id, priority::text, reminder1_min, reminder2_min, escalate_min,"
            " nigam_after_escalation_min FROM sla_policies ORDER BY 1, 2"
        ):
            policies.setdefault(category, []).append(Policy(*rest))
        kinds = [k for k in WORDS if k in policies]

        citizens = []
        for n in range(120):
            mobile = f"+91600003{n:04d}"  # made up, like every test number
            row = db.execute(
                "INSERT INTO citizens(full_name, mobile_enc, mobile_hash, created_at)"
                " VALUES (%s, %s, %s, %s) ON CONFLICT (mobile_hash)"
                " DO UPDATE SET full_name = citizens.full_name"
                " RETURNING id",
                (
                    f"TEST {NAMES[n % len(NAMES)]} {n}",
                    vault.encrypt(mobile),
                    vault.keyed_hash("mobile", mobile),
                    now - timedelta(days=DAYS + 1),
                ),
            ).fetchone()
            assert row is not None  # noqa: S101
            db.execute(
                "INSERT INTO consents(citizen_id, purpose, notice_version, language, channel,"
                " given_at)"
                " VALUES (%s, 'COMPLAINT', 'demo', 'en', 'WEB_GUEST', %s)",
                (row[0], now - timedelta(days=DAYS + 1)),
            )
            citizens.append(row[0])

        # Wards 44 and 72 have a Parshad and workers, so they get the most; the rest are spread out.
        # Each of the others gets one made-up worker, who cannot log in.
        busy = [44, 72]
        others = rng.sample([w for w in wards if w not in busy], 60)
        locked = hash_password(secrets.token_urlsafe(32))
        for ward_no in others:
            if ward_no in workers:
                continue
            row = db.execute(
                "INSERT INTO users(role, full_name, phone, email, password_hash)"
                " VALUES ('WORKER', %s, %s, %s, %s) RETURNING id",
                (
                    f"TEST Worker {ward_no}",
                    f"+91600004{ward_no:03d}1",
                    f"demo-worker{ward_no}@example.com",
                    locked,
                ),
            ).fetchone()
            assert row is not None  # noqa: S101
            db.execute(
                "INSERT INTO worker_profiles(user_id, ward_id) VALUES (%s, %s)",
                (row[0], wards[ward_no]),
            )
            workers[ward_no] = [row[0]]
        # Added in time order at the end, as they would have happened.
        events: list[tuple[Any, ...]] = []
        for n in range(COMPLAINTS):
            ward_no = busy[n % 2] if n % 5 < 2 else rng.choice(others)
            kind = rng.choices(kinds, [WORDS[k][0] for k in kinds])[0]
            policy = rng.choice(policies[kind])
            age = DAYS * rng.random() ** 1.15  # a few more of them lately
            created = now - timedelta(days=age)
            status = state(rng, age)
            worker = rng.choice(workers[ward_no])
            if status == "TODO" and rng.random() < 0.1:
                worker = None  # every worker of the ward was busy: it waits for one
            minutes = timedelta(minutes=1)
            reminder1 = created + policy.reminder1 * minutes
            reminder2 = created + policy.reminder2 * minutes
            escalate = created + policy.escalate * minutes
            nigam = escalate + policy.nigam * minutes
            closed = None
            log: list[tuple[datetime, str, str | None, str | None, Any, str, str | None]] = [
                (created, "CREATED", None, "TODO", None, "CITIZEN", None)
            ]
            later = created + timedelta(minutes=1)
            log.append(
                (later, "ASSIGNED", None, None, None, "SYSTEM", None)
                if worker
                else (later, "NO_WORKER", None, None, None, "SYSTEM", "no available worker")
            )
            span = now - created
            if status in ("CLOSED", "AUTO_CLOSED", "PENDING_APPROVAL", "REOPENED"):
                finished = created + span * rng.uniform(0.15, 0.6)
            else:
                finished = None
            ends = finished or now
            late_steps = [
                (reminder1, "REMINDER_1"),
                (reminder2, "REMINDER_2"),
                (escalate, "ESCALATED_PARSHAD"),
                (nigam, "SLA_BREACHED"),
            ]
            reached = [(at, k) for at, k in late_steps if at < ends]
            log += [(at, k, None, None, None, "SYSTEM", None) for at, k in reached]
            level = sum(1 for _, k in reached if k in ("ESCALATED_PARSHAD", "SLA_BREACHED"))
            if worker and status != "TODO":
                started = created + (ends - created) * rng.uniform(0.05, 0.4)
                log.append((started, "STARTED", "TODO", "IN_PROGRESS", worker, "WORKER", None))
            approval: Approval | None = None
            if finished:
                log.append(
                    (
                        finished,
                        "FINISHED",
                        "IN_PROGRESS",
                        "PENDING_APPROVAL",
                        worker,
                        "WORKER",
                        None,
                    )
                )
                decided = min(finished + timedelta(hours=rng.uniform(1, 30)), now - minutes)
                if status == "CLOSED":
                    closed = decided
                    rating = int(chance(rng, [("5", 45), ("4", 30), ("3", 15), ("2", 6), ("1", 4)]))
                    approval = (finished, "APPROVED", decided, rating, rng.choice(FEEDBACK))
                    log.append(
                        (
                            decided,
                            "APPROVED",
                            "PENDING_APPROVAL",
                            "CLOSED",
                            None,
                            "CITIZEN",
                            approval[4],
                        )
                    )
                elif status == "AUTO_CLOSED":
                    closed = finished + timedelta(hours=72)
                    approval = (finished, "NO_RESPONSE", closed, None, None)
                    log.append(
                        (
                            closed,
                            "AUTO_CLOSED",
                            "PENDING_APPROVAL",
                            "AUTO_CLOSED",
                            None,
                            "SYSTEM",
                            None,
                        )
                    )
                elif status == "REOPENED":
                    why = rng.choice(REFUSED)
                    approval = (finished, "REJECTED", decided, None, why)
                    log.append(
                        (decided, "REOPENED", "PENDING_APPROVAL", "REOPENED", None, "CITIZEN", why)
                    )
                else:
                    approval = (finished, None, None, None, None)
            if closed and closed > now:
                closed = now - minutes
            words = rng.choice(WORDS[kind][1])
            ticket = db.execute(
                "INSERT INTO tickets(idempotency_key, ward_id, citizen_id, worker_id, category_id,"
                " source, priority, status, description, colony, address, landmark, location,"
                " needs_worker, reopen_count, reminder_count, escalation_level, reminder1_at,"
                " reminder2_at, escalate_at, nigam_at, created_at, updated_at, closed_at)"
                " SELECT %s, w.id, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,"
                "  (ST_Dump(ST_GeneratePoints(w.boundary, 1, %s))).geom,"
                "  %s, %s, %s, %s, %s, %s, %s, %s,"
                "  %s, %s, %s FROM wards w WHERE w.id = %s RETURNING id",
                (
                    uuid5(SPACE, str(n)),
                    citizens[n % len(citizens)],
                    worker,
                    kind,
                    chance(
                        rng,
                        [
                            ("WEB_GUEST", 70),
                            ("VOICE_AI_WEB", 15),
                            ("VOICE_AI_PSTN", 10),
                            ("STAFF", 5),
                        ],
                    ),
                    policy.priority,
                    status,
                    words,
                    f"TEST Colony {ward_no}",
                    f"House {rng.randint(1, 240)}, Lane {rng.randint(1, 12)}",
                    rng.choice([None, "Near the temple", "Opposite the school", "Behind the park"]),
                    n + 1,
                    worker is None and status == "TODO",
                    int(status == "REOPENED"),
                    min(2, sum(1 for _, k in reached if k.startswith("REMINDER"))),
                    level,
                    reminder1,
                    reminder2,
                    escalate,
                    nigam if level else None,
                    created,
                    closed or ends,
                    closed,
                    wards[ward_no],
                ),
            ).fetchone()
            assert ticket is not None  # noqa: S101
            if approval:
                asked, decision, decided_at, stars, feedback = approval
                db.execute(
                    "INSERT INTO approval_requests(ticket_id, token_hash, created_at, remind_at,"
                    " auto_close_at, decision, decided_at, rating, feedback)"
                    " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (
                        ticket[0],
                        rng.randbytes(32),
                        asked,
                        asked + timedelta(hours=24),
                        asked + timedelta(hours=72),
                        decision,
                        decided_at,
                        stars,
                        feedback,
                    ),
                )
            events += [(at, ticket[0], *rest) for at, *rest in log]

        events.sort(key=lambda e: e[0])
        with db.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO ticket_events(created_at, ticket_id, kind, from_status, to_status,"
                " actor_id, actor_kind, note) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                events,
            )
        for ward_no in busy:
            for days, title, title_hi, text in NEWS:
                db.execute(
                    "INSERT INTO ward_events(ward_id, created_by, title, description, event_date,"
                    " is_published)"
                    " VALUES (%s, %s, %s, %s, %s, true)",
                    (
                        wards[ward_no],
                        parshads[ward_no],
                        f"{title} / {title_hi}",
                        f"TEST: {text}",
                        (now + timedelta(days=days)).date(),
                    ),
                )
    print(f"{COMPLAINTS} made-up complaints are ready, with their history and ratings.")


if __name__ == "__main__":
    main()
