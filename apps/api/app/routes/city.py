"""The whole city for admins: wards, Parshads, goals. Also ward events and server health."""

import json
import secrets
from datetime import date, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, File, HTTPException, Path, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import session
from app.photos import MAX_BYTES
from app.routes.auth import mobile_or_422
from app.routes.public import Status, words
from app.routes.workspace import OPEN, WardFilter, audit, manager
from app.services import Services, ServicesDep, UserDep, client_ip

router = APIRouter(prefix="/api/v1", tags=["city"])
PhotoId = Annotated[str, Path(pattern=r"^[0-9a-f]{64}$")]
WardId = Annotated[int, Path(gt=0, lt=2**31)]
THIS_MONTH = "CAST(date_trunc('month', jnn.today_ist()) AS date)"
PHOTOS = (
    "ARRAY(SELECT substr(k, 8, 64) FROM unnest(e.photo_keys) WITH ORDINALITY AS x(k, n)"
    " ORDER BY x.n) AS photos"
)


class WardRow(BaseModel):
    id: int
    ward_no: int
    name: str
    zone: str
    parshad: str | None
    parshad_phone: str | None
    total: int
    open: int
    late: int
    sent_up: int
    closed: int
    closed_this_month: int
    goal: int | None
    avg_hours: float | None


class NewParshad(BaseModel):
    name: Annotated[str, words(2, 100)]
    mobile: Annotated[str, words(10, 20)]


class Goal(BaseModel):
    target: int = Field(ge=0, le=100_000)


class Profile(BaseModel):
    about: Annotated[str, words(0, 1000)]


class ProfileShown(Profile):
    photo: str | None
    covers: list[str] = []


MOST_COVERS = 4


class MapWard(BaseModel):
    ward_no: int
    zone_id: int
    name: str
    name_hi: str | None
    rings: list[list[tuple[float, float]]]


class WardMap(BaseModel):
    official: bool
    wards: list[MapWard]


class Event(BaseModel):
    id: UUID
    title: str
    description: str
    event_date: date
    photos: list[str]


class StaffEvent(Event):
    ward_no: int
    is_published: bool


class EventText(BaseModel):
    title: Annotated[str, words(3, 150)]
    description: Annotated[str, words(3, 3000)]
    event_date: date
    is_published: bool


class NewEvent(EventText):
    ward_id: int | None = Field(default=None, gt=0, lt=2**31)


class EventId(BaseModel):
    id: UUID


class Stats(BaseModel):
    total: int
    open: int
    closed: int
    avg_hours: float | None


class PublicWard(Stats):
    ward_no: int
    name: str
    name_hi: str | None
    zone: str
    zone_hi: str | None
    parshad: str | None
    about: str | None
    photo: str | None
    covers: list[str] = []
    events: list[Event]


class Health(BaseModel):
    database: str
    database_version: str
    alerts_waiting: int
    alerts_late: int
    alerts_failed: int
    privacy_requests: int
    privacy_oldest_days: int
    files_to_delete: int
    jobs_waiting: int
    jobs_failed: int
    last_job_at: datetime | None
    photo_storage: str
    calls_now: int
    calls_today: int
    calls_month: int
    filed_month: int
    broken_month: int
    minutes_month: int
    cost_month: float | None


async def admin(db: AsyncSession) -> None:
    if await manager(db) == "PARSHAD":
        raise HTTPException(403, "not_allowed")


# ---------- wards and Parshads ----------
@router.get("/staff/city")
async def city(user: UserDep, services: ServicesDep) -> list[WardRow]:
    async with session(services.engines.app, user) as db:
        await admin(db)
        rows = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                "SELECT w.id, w.ward_no, w.name, z.name AS zone, u.full_name AS parshad,"  # noqa: S608
                " u.phone AS parshad_phone, g.target_resolved AS goal,"
                " coalesce(x.total, 0) AS total, coalesce(x.open, 0) AS open,"
                " coalesce(x.late, 0) AS late, coalesce(x.sent_up, 0) AS sent_up,"
                " coalesce(x.closed, 0) AS closed,"
                " coalesce(x.month, 0) AS closed_this_month, x.avg_hours"
                " FROM jnn.wards w JOIN jnn.delimitations d ON d.id = w.delimitation_id"
                " JOIN jnn.zones z ON z.id = w.zone_id"
                " LEFT JOIN jnn.parshad_terms t ON t.ward_id = w.id"
                "   AND t.during @> jnn.today_ist()"
                " LEFT JOIN jnn.users u ON u.id = t.user_id AND u.is_active"
                f" LEFT JOIN jnn.ward_goals g ON g.ward_id = w.id AND g.month = {THIS_MONTH}"
                " LEFT JOIN (SELECT t.ward_id, count(*) AS total,"
                "   count(*) FILTER (WHERE t.closed_at IS NULL) AS open,"
                f"   count(*) FILTER (WHERE {OPEN} AND t.escalate_at < now()) AS late,"
                f"   count(*) FILTER (WHERE {OPEN} AND t.escalation_level = 2) AS sent_up,"
                "   count(*) FILTER (WHERE t.closed_at IS NOT NULL) AS closed,"
                "   count(*) FILTER (WHERE CAST(t.closed_at AT TIME ZONE 'Asia/Kolkata' AS date)"
                f"     >= {THIS_MONTH}) AS month,"
                "   CAST(round(avg(extract(epoch FROM t.closed_at - t.created_at) / 3600), 1)"
                "     AS float8) AS avg_hours"
                "   FROM jnn.tickets t WHERE t.status <> 'DUPLICATE' GROUP BY 1"
                " ) x ON x.ward_id = w.id"
                " WHERE d.valid_during @> jnn.today_ist() ORDER BY w.ward_no"
            )
        )
        return [WardRow(**r._mapping) for r in rows]


@router.post("/staff/wards/{ward}/parshad")
async def set_parshad(
    ward: WardId, body: NewParshad, user: UserDep, services: ServicesDep
) -> Status:
    """The old Parshad, if any, loses access at once."""
    async with session(services.engines.app, user) as db:
        await db.execute(
            text("SELECT jnn.set_parshad(:ward, :name, :phone)"),
            {"ward": ward, "name": body.name, "phone": mobile_or_422(body.mobile)},
        )
    return Status(status="OK")


@router.post("/staff/wards/{ward}/parshad/end")
async def end_parshad(ward: WardId, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.end_parshad(:ward)"), {"ward": ward})
    return Status(status="OK")


@router.post("/staff/wards/{ward}/goal")
async def set_goal(ward: WardId, body: Goal, user: UserDep, services: ServicesDep) -> Status:
    """How many complaints the ward should close this month."""
    async with session(services.engines.app, user) as db:
        await admin(db)
        known = (
            await db.execute(text("SELECT 1 FROM jnn.wards WHERE id = :id"), {"id": ward})
        ).scalar()
        if known is None:
            raise HTTPException(404, "not_found")
        await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                "INSERT INTO jnn.ward_goals(ward_id, month, target_resolved)"  # noqa: S608
                f" VALUES (:ward, {THIS_MONTH}, :target) ON CONFLICT (ward_id, month)"
                " DO UPDATE SET target_resolved = EXCLUDED.target_resolved"
            ),
            {"ward": ward, "target": body.target},
        )
        await audit(db, "GOAL_SET", "ward", str(ward), f'{{"target": {body.target}}}')
    return Status(status="OK")


# ---------- a Parshad's public page ----------
@router.get("/staff/profile")
async def profile(user: UserDep, services: ServicesDep) -> ProfileShown:
    async with session(services.engines.app, user) as db:
        await manager(db)
        row = (
            await db.execute(
                text(
                    "SELECT t.profile ->> 'about' AS about, t.profile ->> 'photo' AS photo,"
                    " ARRAY(SELECT jsonb_array_elements_text("
                    "coalesce(t.profile -> 'covers', '[]')))"
                    " AS covers FROM jnn.parshad_terms t"
                    " WHERE t.user_id = jnn.ctx_user() AND t.during @> jnn.today_ist()"
                )
            )
        ).first()
    if row is None:
        return ProfileShown(about="", photo=None)
    covers = [c for c in map(photo_id, row.covers) if c]
    return ProfileShown(about=row.about or "", photo=photo_id(row.photo), covers=covers)


def photo_id(key: str | None) -> str | None:
    """The name of a Parshad's photo without its folder."""
    return key.removeprefix("parshads/").removesuffix(".jpg") if key else None


@router.post("/staff/profile")
async def set_profile(body: Profile, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.set_profile(:about)"), {"about": body.about})
    return Status(status="OK")


@router.post("/staff/profile/photo", status_code=201)
async def set_parshad_photo(
    photo: Annotated[UploadFile, File()], user: UserDep, services: ServicesDep
) -> Status:
    """Everyone can see it on the ward page. The old one is deleted from storage."""
    async with session(services.engines.app, user) as db:
        if await manager(db) != "PARSHAD":
            raise HTTPException(403, "not_allowed")
    content = await photo.read(MAX_BYTES + 1)
    key, _, _ = await services.save_photo("parshads", secrets.token_bytes(16), content)
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.set_parshad_photo(:key)"), {"key": key})
    return Status(status="OK")


@router.post("/staff/profile/photo/delete")
async def drop_parshad_photo(user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.set_parshad_photo(NULL)"))
    return Status(status="OK")


async def my_covers(db: AsyncSession) -> list[str]:
    found = await db.execute(
        text(
            "SELECT ARRAY(SELECT jsonb_array_elements_text(coalesce(profile -> 'covers', '[]')))"
            " FROM jnn.parshad_terms WHERE user_id = jnn.ctx_user() AND during @> jnn.today_ist()"
        )
    )
    return list(found.scalar() or [])


@router.post("/staff/profile/covers", status_code=201)
async def add_cover(
    photo: Annotated[UploadFile, File()], user: UserDep, services: ServicesDep
) -> Status:
    """A cover picture for the ward's own page. Everyone can see it."""
    async with session(services.engines.app, user) as db:
        if await manager(db) != "PARSHAD":
            raise HTTPException(403, "not_allowed")
        if len(await my_covers(db)) >= MOST_COVERS:
            raise HTTPException(422, "too_many_photos")
    content = await photo.read(MAX_BYTES + 1)
    key, _, _ = await services.save_photo("parshads", secrets.token_bytes(16), content)
    async with session(services.engines.app, user) as db:
        keys = [*await my_covers(db), key][-MOST_COVERS:]
        await db.execute(text("SELECT jnn.set_parshad_covers(:keys)"), {"keys": keys})
    return Status(status="OK")


@router.post("/staff/profile/covers/{photo}/delete")
async def drop_cover(photo: PhotoId, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        keys = await my_covers(db)
        if f"parshads/{photo}.jpg" not in keys:
            raise HTTPException(404, "not_found")
        keys.remove(f"parshads/{photo}.jpg")
        await db.execute(text("SELECT jnn.set_parshad_covers(:keys)"), {"keys": keys})
    return Status(status="OK")


@router.get("/staff/events")
async def events(user: UserDep, services: ServicesDep, ward: WardFilter = None) -> list[StaffEvent]:
    async with session(services.engines.app, user) as db:
        await manager(db)
        rows = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                f"SELECT e.id, e.title, e.description, e.event_date, {PHOTOS}, w.ward_no,"  # noqa: S608
                " e.is_published FROM jnn.ward_events e JOIN jnn.wards w ON w.id = e.ward_id"
                " WHERE CAST(:ward AS int) IS NULL OR e.ward_id = :ward"
                " ORDER BY e.event_date DESC, e.id LIMIT 200"
            ),
            {"ward": ward},
        )
        return [StaffEvent(**r._mapping) for r in rows]


@router.post("/staff/events", status_code=201)
async def add_event(body: NewEvent, user: UserDep, services: ServicesDep) -> EventId:
    async with session(services.engines.app, user) as db:
        if await manager(db) != "PARSHAD" and body.ward_id is None:
            raise HTTPException(422, "bad_ward")
        made = (
            await db.execute(
                text(
                    "INSERT INTO jnn.ward_events"
                    "(ward_id, created_by, title, description, event_date, is_published)"
                    " VALUES (coalesce(CAST(:ward AS int), jnn.ctx_ward()), jnn.ctx_user(),"
                    " :title, :description, :event_date, :is_published) RETURNING id"
                ),
                {"ward": body.ward_id, **body.model_dump(exclude={"ward_id"})},
            )
        ).scalar_one()
        await audit(db, "EVENT_ADDED", "event", str(made))
    return EventId(id=made)


async def one_changed(db: AsyncSession, query: str, values: dict[str, object]) -> None:
    """The database hides other wards' events, so they count as not found."""
    if (await db.execute(text(query), values)).first() is None:
        raise HTTPException(404, "not_found")


@router.post("/staff/events/{event}")
async def change_event(
    event: UUID, body: EventText, user: UserDep, services: ServicesDep
) -> EventId:
    async with session(services.engines.app, user) as db:
        await manager(db)
        await one_changed(
            db,
            "UPDATE jnn.ward_events SET title = :title, description = :description,"
            " event_date = :event_date, is_published = :is_published WHERE id = :id RETURNING id",
            {"id": event, **body.model_dump()},
        )
        await audit(db, "EVENT_CHANGED", "event", str(event))
    return EventId(id=event)


@router.post("/staff/events/{event}/delete")
async def delete_event(event: UUID, user: UserDep, services: ServicesDep) -> Status:
    """Its photos are deleted from storage by the privacy job."""
    async with session(services.engines.app, user) as db:
        await manager(db)
        await one_changed(
            db, "DELETE FROM jnn.ward_events WHERE id = :id RETURNING id", {"id": event}
        )
        await audit(db, "EVENT_DELETED", "event", str(event))
    return Status(status="OK")


@router.post("/staff/events/{event}/photos", status_code=201)
async def add_photo(
    event: UUID, photo: Annotated[UploadFile, File()], user: UserDep, services: ServicesDep
) -> EventId:
    async with session(services.engines.app, user) as db:
        await manager(db)
        await one_changed(db, "SELECT id FROM jnn.ward_events WHERE id = :id", {"id": event})
    content = await photo.read(MAX_BYTES + 1)
    # A new random name each time, so a file that waits to be deleted is never used again.
    key, _, _ = await services.save_photo("events", secrets.token_bytes(16), content)
    async with session(services.engines.app, user) as db:
        await one_changed(
            db,
            "UPDATE jnn.ward_events SET photo_keys = array_append(photo_keys, :key)"
            " WHERE id = :id RETURNING id",
            {"id": event, "key": key},
        )
        await audit(db, "EVENT_CHANGED", "event", str(event))
    return EventId(id=event)


@router.post("/staff/events/{event}/photos/{photo}/delete")
async def delete_photo(
    event: UUID, photo: PhotoId, user: UserDep, services: ServicesDep
) -> EventId:
    async with session(services.engines.app, user) as db:
        await manager(db)
        await one_changed(
            db,
            "UPDATE jnn.ward_events SET photo_keys = array_remove(photo_keys, :key)"
            " WHERE id = :id AND :key = ANY(photo_keys) RETURNING id",
            {"id": event, "key": f"events/{photo}.jpg"},
        )
        await audit(db, "EVENT_CHANGED", "event", str(event))
    return EventId(id=event)


async def send_photo(db: AsyncSession, services: Services, event: UUID, photo: str) -> Response:
    key = f"events/{photo}.jpg"
    await one_changed(
        db,
        "SELECT id FROM jnn.ward_events WHERE id = :id AND :key = ANY(photo_keys)",
        {"id": event, "key": key},
    )
    return await picture(services, key)


async def picture(services: Services, key: str) -> Response:
    if services.storage is None:
        raise HTTPException(503, "photos_not_available")
    data = await run_in_threadpool(services.storage.load, key)
    if data is None:
        raise HTTPException(404, "not_found")
    return Response(data, media_type="image/jpeg")


@router.get("/staff/events/{event}/photos/{photo}")
async def staff_photo(
    event: UUID, photo: PhotoId, user: UserDep, services: ServicesDep
) -> Response:
    async with session(services.engines.app, user) as db:
        await manager(db)
        return await send_photo(db, services, event, photo)


# ---------- for everyone ----------
@router.get("/public/stats")
async def stats(request: Request, services: ServicesDep) -> Stats:
    await services.limit(services.engines.public, "city-ip", client_ip(request), 240, 60)
    async with session(services.engines.public) as db:
        row = (await db.execute(text("SELECT * FROM jnn.public_stats()"))).one()
    return Stats(**row._mapping)


@router.get("/public/wards/{number}")
async def public_ward(
    number: Annotated[int, Path(gt=0, lt=10_000)], request: Request, services: ServicesDep
) -> PublicWard:
    await services.limit(services.engines.public, "city-ip", client_ip(request), 240, 60)
    async with session(services.engines.public) as db:
        row = (await db.execute(text("SELECT * FROM jnn.public_ward(:no)"), {"no": number})).first()
        if row is None:
            raise HTTPException(404, "not_found")
        rows = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                f"SELECT e.id, e.title, e.description, e.event_date, {PHOTOS}"  # noqa: S608
                " FROM jnn.ward_events e WHERE e.ward_id = :id AND e.is_published"
                " ORDER BY e.event_date DESC, e.id LIMIT 30"
            ),
            {"id": row.id},
        )
        photo = await db.execute(text("SELECT jnn.parshad_photo(:no)"), {"no": number})
        covers = await db.execute(text("SELECT jnn.parshad_covers(:no)"), {"no": number})
        return PublicWard(
            **row._mapping,
            photo=photo_id(photo.scalar()),
            covers=[c for c in map(photo_id, covers.scalar() or []) if c],
            events=[Event(**e._mapping) for e in rows],
        )


@router.get("/public/wards/{number}/photo/{photo}")
async def public_parshad_photo(
    number: Annotated[int, Path(gt=0, lt=10_000)], photo: PhotoId, services: ServicesDep
) -> Response:
    """Only the photo that the ward page shows now."""
    async with session(services.engines.public) as db:
        key = (await db.execute(text("SELECT jnn.parshad_photo(:no)"), {"no": number})).scalar()
    if key != f"parshads/{photo}.jpg":
        raise HTTPException(404, "not_found")
    return await picture(services, key)


@router.get("/public/wards/{number}/covers/{photo}")
async def public_cover(
    number: Annotated[int, Path(gt=0, lt=10_000)], photo: PhotoId, services: ServicesDep
) -> Response:
    """Only the cover pictures that the ward page shows now."""
    async with session(services.engines.public) as db:
        keys = (await db.execute(text("SELECT jnn.parshad_covers(:no)"), {"no": number})).scalar()
    key = f"parshads/{photo}.jpg"
    if key not in (keys or []):
        raise HTTPException(404, "not_found")
    return await picture(services, key)


@router.get("/public/map")
async def ward_map(request: Request, response: Response, services: ServicesDep) -> WardMap:
    """The borders of all wards, made simpler, only for drawing."""
    await services.limit(services.engines.public, "city-ip", client_ip(request), 240, 60)
    async with session(services.engines.public) as db:
        rows = (await db.execute(text("SELECT * FROM jnn.ward_map()"))).all()
    response.headers["Cache-Control"] = "public, max-age=3600"
    return WardMap(
        official=bool(rows) and not any("not official" in (r.source or "").lower() for r in rows),
        wards=[
            MapWard(
                ward_no=r.ward_no,
                zone_id=r.zone_id,
                name=r.name,
                name_hi=r.name_hi,
                rings=rings(json.loads(r.border)),
            )
            for r in rows
        ],
    )


def rings(border: dict[str, Any]) -> list[list[tuple[float, float]]]:
    """All outlines of one ward, also of its holes."""
    parts = border["coordinates"]
    if border["type"] == "Polygon":
        parts = [parts]
    return [[(x, y) for x, y in ring] for part in parts for ring in part]


@router.get("/public/events/{event}/photos/{photo}")
async def public_photo(event: UUID, photo: PhotoId, services: ServicesDep) -> Response:
    """The database shows only published events to this account."""
    async with session(services.engines.public) as db:
        return await send_photo(db, services, event, photo)


# ---------- switches, like Neha on or off ----------
class Switch(BaseModel):
    on: bool


@router.get("/public/switches")
async def switches(request: Request, response: Response, services: ServicesDep) -> dict[str, bool]:
    """The website hides what is switched off."""
    await services.limit(services.engines.public, "city-ip", client_ip(request), 240, 60)
    async with session(services.engines.public) as db:
        rows = await db.execute(text("SELECT name, is_on FROM jnn.public_switches()"))
    response.headers["Cache-Control"] = "public, max-age=30"
    return {r.name: r.is_on for r in rows}


@router.post("/dev/switches/{name}")
async def set_switch(
    name: Annotated[str, Path(pattern=r"^[a-z_]{2,40}$")],
    body: Switch,
    user: UserDep,
    services: ServicesDep,
) -> Status:
    """Only a developer admin. Every change is in the activity list."""
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.set_switch(:name, :on)"), {"name": name, "on": body.on})
    return Status(status="OK")


# ---------- developers ----------
@router.get("/dev/health")
async def dev_health(user: UserDep, services: ServicesDep) -> Health:
    """Numbers only. Nothing about any person."""
    async with session(services.engines.app, user) as db:
        role = (await db.execute(text("SELECT jnn.ctx_role()::text"))).scalar()
    if role != "DEV_ADMIN":
        raise HTTPException(403, "not_allowed")
    try:
        await services.engines.check()
        accounts = "up"
    except Exception:
        accounts = "down"
    async with session(services.engines.jobs) as db:
        row = (
            await db.execute(
                text(
                    "SELECT current_setting('server_version') AS database_version,"
                    " a.waiting AS alerts_waiting, a.late AS alerts_late,"
                    " a.failed AS alerts_failed, p.requests AS privacy_requests,"
                    " p.oldest_days AS privacy_oldest_days, p.files AS files_to_delete,"
                    " (SELECT count(*) FROM jobs.procrastinate_jobs"
                    "   WHERE status IN ('todo','doing')) AS jobs_waiting,"
                    " (SELECT count(*) FROM jobs.procrastinate_jobs WHERE status = 'failed')"
                    "   AS jobs_failed,"
                    " (SELECT max(at) FROM jobs.procrastinate_events WHERE type = 'succeeded')"
                    "   AS last_job_at,"
                    " n.calls_now, n.calls_today, n.calls_month, n.filed_month, n.broken_month,"
                    " CAST(ceil(n.seconds_month / 60.0) AS int) AS minutes_month"
                    " FROM jnn.alerts_status() a, jnn.privacy_status() p, jnn.neha_status() n"
                )
            )
        ).one()
    cost = services.settings.neha_minute_cost
    return Health(
        **row._mapping,
        cost_month=None if cost is None else round(row.minutes_month * cost, 2),
        database=accounts,
        photo_storage="up" if await storage_works(services) else "down",
    )


class LaunchItem(BaseModel):
    name: str
    done: bool
    detail: str
    guide: str


@router.get("/dev/launch")
async def dev_launch(user: UserDep, services: ServicesDep) -> list[LaunchItem]:
    """What the server still needs before citizens use it (docs/LIVE.md). Counts only."""
    async with session(services.engines.app, user) as db:
        role = (await db.execute(text("SELECT jnn.ctx_role()::text"))).scalar()
        if role != "DEV_ADMIN":
            raise HTTPException(403, "not_allowed")
        row = (
            await db.execute(
                text(
                    "WITH now_wards AS (SELECT w.id, w.boundary_source FROM jnn.wards w"
                    "   JOIN jnn.delimitations d ON d.id = w.delimitation_id"
                    "   WHERE d.valid_during @> jnn.today_ist())"
                    " SELECT (SELECT count(*) FROM now_wards) AS wards,"
                    " (SELECT count(*) FROM now_wards"
                    "   WHERE boundary_source ILIKE '%not official%') AS test_wards,"
                    " (SELECT count(DISTINCT t.ward_id) FROM jnn.parshad_terms t"
                    "   JOIN now_wards n ON n.id = t.ward_id"
                    "   WHERE t.during @> jnn.today_ist()) AS with_parshad,"
                    " (SELECT count(DISTINCT p.ward_id) FROM jnn.worker_profiles p"
                    "   JOIN now_wards n ON n.id = p.ward_id) AS with_workers,"
                    " (SELECT count(*) FROM jnn.categories WHERE is_active AND level = 1)"
                    "   AS categories,"
                    " (SELECT count(*) FROM jnn.get_retention()) AS keep_times"
                )
            )
        ).one()
    s = services.settings
    wards = row.wards
    photos = await storage_works(services)
    phone = all((s.phone_account, s.phone_key, s.phone_token, s.phone_number, s.phone_flow))
    return [
        LaunchItem(
            name="Live settings",
            done=s.environment == "production",
            detail=f"This server runs as {s.environment}.",
            guide="docs/LIVE.md, step 5",
        ),
        LaunchItem(
            name="Official wards",
            done=wards > 0 and row.test_wards == 0,
            detail="No wards yet."
            if wards == 0
            else f"{wards} test wards: never on the live server."
            if row.test_wards
            else f"{wards} official wards.",
            guide="docs/WARDS.md",
        ),
        LaunchItem(
            name="Complaint categories",
            done=row.categories > 0,
            detail=f"{row.categories} categories.",
            guide="docs/LIVE.md, step 5",
        ),
        LaunchItem(
            name="Parshads",
            done=wards > 0 and row.with_parshad == wards,
            detail=f"{row.with_parshad} of {wards} wards have a Parshad.",
            guide="docs/LIVE.md, step 8",
        ),
        LaunchItem(
            name="Workers",
            done=wards > 0 and row.with_workers == wards,
            detail=f"{row.with_workers} of {wards} wards have a worker.",
            guide="docs/LIVE.md, step 8",
        ),
        LaunchItem(
            name="Data keeping",
            done=row.keep_times > 0,
            detail="Saved." if row.keep_times else "Press Save on the page Data keeping.",
            guide="docs/LIVE.md, step 7",
        ),
        LaunchItem(
            name="Photo storage",
            done=photos,
            detail="Photos can be saved and read."
            if photos
            else "The photo store does not answer.",
            guide="docs/LIVE.md, step 5",
        ),
        LaunchItem(
            name="SMS (MSG91)",
            done=s.sms_key is not None,
            detail="Login codes and messages to citizens.",
            guide="docs/COMPANIES.md, section 1",
        ),
        LaunchItem(
            name="WhatsApp (Meta)",
            done=s.whatsapp_key is not None and bool(s.whatsapp_phone_id),
            detail="Messages to citizens.",
            guide="docs/COMPANIES.md, section 2",
        ),
        LaunchItem(
            name="Reminder calls (Exotel)",
            done=phone,
            detail="Neha calls late workers and Parshads.",
            guide="docs/COMPANIES.md, section 3",
        ),
    ]


async def storage_works(services: Services) -> bool:
    if services.storage is None:
        return False
    try:
        await run_in_threadpool(services.storage.load, "health/none.jpg")
    except Exception:
        return False
    return True
