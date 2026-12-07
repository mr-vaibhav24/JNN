"""Charts, the activity list, deadlines and holidays. Also the public lists of news and times.

The database decides which wards a person may see. `ward` only narrows that further.
"""

from datetime import date, datetime, time
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import session
from app.routes.city import PHOTOS, admin
from app.routes.city import Event as PublicEvent
from app.routes.public import Status, words
from app.routes.workspace import OPEN, WardFilter, manager
from app.services import ServicesDep, UserDep, client_ip

router = APIRouter(prefix="/api/v1", tags=["office"])
Priority = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
INDIA = "AT TIME ZONE 'Asia/Kolkata'"


class Day(BaseModel):
    day: date
    filed: int
    closed: int


class Kind(BaseModel):
    id: int
    name_en: str
    name_hi: str
    total: int
    open: int
    late: int


class Step(BaseModel):
    ticket_code: str
    ward_no: int
    kind: str
    at: datetime


class Overview(BaseModel):
    days: list[Day]
    kinds: list[Kind]
    steps: list[Step]
    on_time: int
    closed: int
    rating: float | None
    ratings: int
    avg_hours: float | None


class Activity(BaseModel):
    id: int
    actor: str | None
    role: str | None
    action: str
    target_type: str | None
    target: str | None
    at: datetime


class Limit(BaseModel):
    category_id: int
    priority: Priority
    reminder1_min: int
    reminder2_min: int
    escalate_min: int
    nigam_min: int
    round_the_clock: bool


class LimitChange(BaseModel):
    category_id: int = Field(gt=0, lt=2**31)
    priority: Priority
    reminder1_min: int = Field(ge=30, le=43_200)
    reminder2_min: int = Field(ge=30, le=43_200)
    escalate_min: int = Field(ge=30, le=43_200)
    nigam_min: int = Field(ge=60, le=43_200)
    round_the_clock: bool


class Hours(BaseModel):
    weekday: int
    opens: time
    closes: time


class Holiday(BaseModel):
    day: date
    name: Annotated[str, words(2, 100)]


class HolidayDay(BaseModel):
    day: date


class Rules(BaseModel):
    limits: list[Limit]
    hours: list[Hours]
    holidays: list[Holiday]


class PublicTime(BaseModel):
    category_id: int
    hours: float
    round_the_clock: bool


class News(PublicEvent):
    ward_no: int


class PublicWardName(BaseModel):
    ward_no: int
    name: str
    name_hi: str | None
    zone: str
    zone_hi: str | None


# ---------- charts ----------
@router.get("/staff/overview")
async def overview(
    user: UserDep,
    services: ServicesDep,
    ward: WardFilter = None,
    days: Annotated[int, Query(ge=7, le=90)] = 30,
) -> Overview:
    values = {"ward": ward, "days": days}
    mine = "t.status <> 'DUPLICATE' AND (CAST(:ward AS int) IS NULL OR t.ward_id = :ward)"
    since = (
        "CAST(jnn.today_ist() - (CAST(:days AS int) - 1) AS timestamp) AT TIME ZONE 'Asia/Kolkata'"
    )
    async with session(services.engines.app, user) as db:
        await manager(db)
        chart = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                "SELECT d.day, coalesce(f.n, 0) AS filed, coalesce(c.n, 0) AS closed FROM"  # noqa: S608
                " (SELECT jnn.today_ist() - g AS day"
                "   FROM generate_series(0, CAST(:days AS int) - 1) g) d"
                f" LEFT JOIN (SELECT CAST(t.created_at {INDIA} AS date) AS day, count(*) AS n"
                f"   FROM jnn.tickets t WHERE {mine} AND t.created_at >= {since} GROUP BY 1) f"
                "   ON f.day = d.day"
                f" LEFT JOIN (SELECT CAST(t.closed_at {INDIA} AS date) AS day, count(*) AS n"
                f"   FROM jnn.tickets t WHERE {mine} AND t.closed_at >= {since} GROUP BY 1) c"
                "   ON c.day = d.day ORDER BY d.day"
            ),
            values,
        )
        kinds = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                "SELECT c.id, c.name_en, c.name_hi, count(*) AS total,"  # noqa: S608
                " count(*) FILTER (WHERE t.closed_at IS NULL) AS open,"
                f" count(*) FILTER (WHERE {OPEN} AND t.escalate_at < now()) AS late"
                " FROM jnn.tickets t JOIN jnn.categories c ON c.id = t.category_id"
                f" WHERE {mine} GROUP BY c.id ORDER BY total DESC, c.id"
            ),
            {"ward": ward},
        )
        steps = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                "SELECT t.ticket_code, w.ward_no, e.kind, e.created_at AS at"  # noqa: S608
                " FROM jnn.ticket_events e JOIN jnn.tickets t ON t.id = e.ticket_id"
                " JOIN jnn.wards w ON w.id = t.ward_id"
                f" WHERE {mine} ORDER BY e.id DESC LIMIT 12"
            ),
            {"ward": ward},
        )
        done = (
            await db.execute(
                # Only fixed words of our own are added.
                # nosemgrep: avoid-sqlalchemy-text
                text(
                    "SELECT count(*) AS closed,"  # noqa: S608
                    " count(*) FILTER (WHERE t.escalation_level = 0) AS on_time,"
                    " CAST(round(avg(extract(epoch FROM t.closed_at - t.created_at) / 3600), 1)"
                    "   AS float8) AS avg_hours,"
                    " CAST(round(avg(a.rating), 1) AS float8) AS rating, count(a.rating) AS ratings"
                    " FROM jnn.tickets t LEFT JOIN jnn.approval_requests a"
                    "   ON a.ticket_id = t.id AND a.decision = 'APPROVED'"
                    f" WHERE {mine} AND t.closed_at >= {since}"
                ),
                values,
            )
        ).one()
        return Overview(
            days=[Day(**r._mapping) for r in chart],
            kinds=[Kind(**r._mapping) for r in kinds],
            steps=[Step(**r._mapping) for r in steps],
            **done._mapping,
        )


# ---------- who did what ----------
@router.get("/staff/activity")
async def activity(
    user: UserDep,
    services: ServicesDep,
    action: Annotated[str | None, Query(pattern="^[A-Z_]{1,40}$")] = None,
    before: Annotated[int | None, Query(gt=0, lt=2**63)] = None,
) -> list[Activity]:
    """For admins. The details column is left out, so no words of people are shown here."""
    async with session(services.engines.app, user) as db:
        await admin(db)
        rows = await db.execute(
            text(
                "SELECT a.id, u.full_name AS actor, u.role::text AS role, a.action,"
                " a.target_type, coalesce(t.ticket_code, p.full_name, 'W' || w.ward_no,"
                "   CASE WHEN a.target_type IN ('day','data_type') THEN a.target_id END) AS target,"
                " a.created_at AS at"
                " FROM jnn.audit_log a LEFT JOIN jnn.users u ON u.id = a.actor_id"
                " LEFT JOIN jnn.tickets t ON a.target_type = 'ticket'"
                "   AND t.id::text = a.target_id"
                " LEFT JOIN jnn.users p ON a.target_type = 'user' AND p.id::text = a.target_id"
                " LEFT JOIN jnn.wards w ON a.target_type = 'ward' AND w.id::text = a.target_id"
                " WHERE (CAST(:action AS text) IS NULL OR a.action = :action)"
                " AND (CAST(:before AS bigint) IS NULL OR a.id < :before)"
                " ORDER BY a.id DESC LIMIT 50"
            ),
            {"action": action, "before": before},
        )
        return [Activity(**r._mapping) for r in rows]


# ---------- deadlines and holidays ----------
@router.get("/staff/rules")
async def rules(user: UserDep, services: ServicesDep) -> Rules:
    async with session(services.engines.app, user) as db:
        await manager(db)
        limits = await db.execute(text("SELECT * FROM jnn.time_limits()"))
        hours = await db.execute(text("SELECT * FROM jnn.office_hours()"))
        days = await db.execute(text("SELECT * FROM jnn.office_holidays()"))
        return Rules(
            limits=[Limit(**r._mapping) for r in limits],
            hours=[Hours(**r._mapping) for r in hours],
            holidays=[Holiday(**r._mapping) for r in days],
        )


@router.post("/staff/rules/limit")
async def set_limit(body: LimitChange, user: UserDep, services: ServicesDep) -> Status:
    """For new work only. Work that is already running keeps its deadline."""
    async with session(services.engines.app, user) as db:
        await db.execute(
            text(
                "SELECT jnn.set_time_limit(:category_id, CAST(:priority AS jnn.ticket_priority),"
                " :reminder1_min, :reminder2_min, :escalate_min, :nigam_min, :round_the_clock)"
            ),
            body.model_dump(),
        )
    return Status(status="OK")


@router.post("/staff/rules/holiday")
async def set_holiday(body: Holiday, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.set_holiday(:day, :name)"), body.model_dump())
    return Status(status="OK")


@router.post("/staff/rules/holiday/remove")
async def drop_holiday(body: HolidayDay, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.drop_holiday(:day)"), {"day": body.day})
    return Status(status="OK")


# ---------- for everyone ----------
@router.get("/public/times")
async def times(request: Request, services: ServicesDep) -> list[PublicTime]:
    """The planned time of every problem type, for a normal complaint."""
    await services.limit(services.engines.public, "city-ip", client_ip(request), 240, 60)
    async with session(services.engines.public) as db:
        rows = await db.execute(
            text(
                "SELECT category_id, escalate_min / 60.0 AS hours, round_the_clock"
                " FROM jnn.time_limits() WHERE priority = 'MEDIUM'"
            )
        )
        return [PublicTime(**r._mapping) for r in rows]


@router.get("/public/wards")
async def ward_names(
    request: Request, response: Response, services: ServicesDep
) -> list[PublicWardName]:
    await services.limit(services.engines.public, "city-ip", client_ip(request), 240, 60)
    response.headers["Cache-Control"] = "public, max-age=3600"  # the same for everyone
    async with session(services.engines.public) as db:
        rows = await db.execute(
            text(
                "SELECT w.ward_no, w.name, w.name_hi, z.name AS zone, z.name_hi AS zone_hi"
                " FROM jnn.wards w JOIN jnn.zones z ON z.id = w.zone_id"
                " JOIN jnn.delimitations d ON d.id = w.delimitation_id"
                " WHERE d.valid_during @> jnn.today_ist() ORDER BY w.ward_no"
            )
        )
        return [PublicWardName(**r._mapping) for r in rows]


@router.get("/public/events")
async def news(
    request: Request,
    services: ServicesDep,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> list[News]:
    """The database shows only published events to this account."""
    await services.limit(services.engines.public, "city-ip", client_ip(request), 240, 60)
    async with session(services.engines.public) as db:
        rows = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                "SELECT e.id, e.title, e.description, e.event_date, w.ward_no,"  # noqa: S608
                f" {PHOTOS} FROM jnn.ward_events e JOIN jnn.wards w ON w.id = e.ward_id"
                " WHERE e.is_published ORDER BY e.event_date DESC, e.id LIMIT 12 OFFSET :offset"
            ),
            {"offset": offset},
        )
        return [News(**r._mapping) for r in rows]
