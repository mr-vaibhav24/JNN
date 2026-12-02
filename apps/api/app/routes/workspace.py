"""Dashboard, ticket details, workers, contact list and downloads for Parshads and admins.

The database decides which wards a person may see. `ward` only narrows that further.
"""

import csv
import io
from datetime import UTC, date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

import xlsxwriter
from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import session
from app.routes.auth import mobile_or_422
from app.routes.public import Status, words
from app.security import clean_mobile
from app.services import ServicesDep, UserDep

router = APIRouter(prefix="/api/v1/staff", tags=["workspace"])
WardFilter = Annotated[int | None, Query(gt=0, lt=2**31)]
OPEN = "t.status IN ('TODO','IN_PROGRESS','REOPENED')"


class Summary(BaseModel):
    total: int
    todo: int
    in_progress: int
    waiting: int
    closed: int
    delayed: int
    escalated: int
    needs_worker: int


class Event(BaseModel):
    kind: str
    note: str | None
    actor: str | None
    at: datetime


class Photo(BaseModel):
    id: UUID
    kind: str


class Detail(BaseModel):
    id: UUID
    worker_id: UUID | None
    worker: str | None
    feedback: str | None
    rating: int | None
    events: list[Event]
    photos: list[Photo]


class Contact(BaseModel):
    name: str
    mobile: str


class Assign(BaseModel):
    worker_id: UUID
    reason: Annotated[str, words(3, 500)]


class NewWorker(BaseModel):
    ward_id: int | None = Field(default=None, gt=0, lt=2**31)
    name: Annotated[str, words(2, 100)]
    mobile: Annotated[str, words(10, 20)]
    max_open: int = Field(default=20, ge=1, le=200)
    skills: list[int] = Field(max_length=100)


class WorkerChange(BaseModel):
    name: Annotated[str, words(2, 100)]
    available: bool
    active: bool
    max_open: int = Field(ge=1, le=200)
    skills: list[int] = Field(max_length=100)


class Worker(BaseModel):
    id: UUID
    name: str
    phone: str
    ward_no: int
    active: bool
    available: bool
    max_open: int
    skills: list[int]
    open: int
    closed: int
    late: int
    avg_hours: float | None
    avg_rating: float | None


class WorkerId(BaseModel):
    id: UUID


class DirectorySearch(BaseModel):
    """Sent in the body, so names and numbers never appear in web logs."""

    ward_id: int | None = Field(default=None, gt=0, lt=2**31)
    query: Annotated[str, words(0, 100)] = ""
    offset: int = Field(default=0, ge=0, le=100_000)


class Person(BaseModel):
    ward_no: int
    name: str
    mobile: str
    colony: str | None
    address: str | None
    complaints: int
    last_contacted_at: datetime | None


class Directory(BaseModel):
    total: int
    people: list[Person]


async def manager(db: AsyncSession) -> str:
    """Only Parshads and admins may continue."""
    role = (await db.execute(text("SELECT jnn.ctx_role()::text"))).scalar()
    if role not in ("PARSHAD", "NIGAM_ADMIN", "DEV_ADMIN"):
        raise HTTPException(403, "not_allowed")
    return str(role)


async def audit(db: AsyncSession, action: str, kind: str, target: str, details: str = "{}") -> None:
    await db.execute(
        text("SELECT jnn.write_audit(:action, :kind, :target, CAST(:details AS jsonb))"),
        {"action": action, "kind": kind, "target": target, "details": details},
    )


@router.get("/summary")
async def summary(user: UserDep, services: ServicesDep, ward: WardFilter = None) -> Summary:
    async with session(services.engines.app, user) as db:
        row = (
            await db.execute(
                # Only fixed words of our own are added.
                # nosemgrep: avoid-sqlalchemy-text
                text(
                    "SELECT count(*) AS total,"  # noqa: S608
                    " count(*) FILTER (WHERE t.status IN ('TODO','REOPENED')) AS todo,"
                    " count(*) FILTER (WHERE t.status = 'IN_PROGRESS') AS in_progress,"
                    " count(*) FILTER (WHERE t.status = 'PENDING_APPROVAL') AS waiting,"
                    " count(*) FILTER (WHERE t.status IN ('CLOSED','AUTO_CLOSED')) AS closed,"
                    f" count(*) FILTER (WHERE {OPEN} AND t.escalate_at < now()) AS delayed,"
                    f" count(*) FILTER (WHERE {OPEN} AND t.escalation_level > 0) AS escalated,"
                    f" count(*) FILTER (WHERE {OPEN} AND t.worker_id IS NULL) AS needs_worker"
                    " FROM jnn.tickets t WHERE t.status <> 'DUPLICATE'"
                    " AND (CAST(:ward AS int) IS NULL OR t.ward_id = :ward)"
                ),
                {"ward": ward},
            )
        ).one()
    return Summary(**row._mapping)


@router.get("/tickets/{ticket}/detail")
async def detail(ticket: UUID, user: UserDep, services: ServicesDep) -> Detail:
    async with session(services.engines.app, user) as db:
        await manager(db)
        row = (
            await db.execute(
                text(
                    "SELECT t.id, t.worker_id, u.full_name AS worker, a.feedback, a.rating"
                    " FROM jnn.tickets t LEFT JOIN jnn.users u ON u.id = t.worker_id"
                    " LEFT JOIN LATERAL (SELECT r.feedback, r.rating FROM jnn.approval_requests r"
                    "   WHERE r.ticket_id = t.id AND r.decided_at IS NOT NULL"
                    "   ORDER BY r.decided_at DESC LIMIT 1) a ON true WHERE t.id = :id"
                ),
                {"id": ticket},
            )
        ).first()
        if row is None:
            raise HTTPException(404, "not_found")
        events = await db.execute(
            text(
                "SELECT e.kind, e.note, u.full_name AS actor, e.created_at AS at"
                " FROM jnn.ticket_events e LEFT JOIN jnn.users u ON u.id = e.actor_id"
                " WHERE e.ticket_id = :id ORDER BY e.id"
            ),
            {"id": ticket},
        )
        photos = await db.execute(
            text(
                "SELECT id, kind FROM jnn.attachments WHERE ticket_id = :id"
                " AND kind <> 'VOICE_NOTE' ORDER BY created_at"
            ),
            {"id": ticket},
        )
        return Detail(
            **row._mapping,
            events=[Event(**e._mapping) for e in events],
            photos=[Photo(**p._mapping) for p in photos],
        )


@router.get("/photos/{photo}")
async def photo_file(photo: UUID, user: UserDep, services: ServicesDep) -> Response:
    async with session(services.engines.app, user) as db:
        key = (
            await db.execute(
                text("SELECT object_key FROM jnn.attachments WHERE id = :id"), {"id": photo}
            )
        ).scalar()
    if key is None:
        raise HTTPException(404, "not_found")
    if services.storage is None:
        raise HTTPException(503, "photos_not_available")
    data = await run_in_threadpool(services.storage.load, str(key))
    if data is None:
        raise HTTPException(404, "not_found")
    return Response(data, media_type="image/jpeg")


@router.post("/tickets/{ticket}/contact")
async def contact(ticket: UUID, user: UserDep, services: ServicesDep) -> Contact:
    """The citizen's name and phone. Every look is recorded."""
    async with session(services.engines.app, user) as db:
        await manager(db)
        row = (
            await db.execute(
                text(
                    "SELECT c.full_name, c.mobile_enc FROM jnn.tickets t"
                    " JOIN jnn.citizens c ON c.id = t.citizen_id"
                    " WHERE t.id = :id AND c.erased_at IS NULL AND t.erased_at IS NULL"
                ),
                {"id": ticket},
            )
        ).first()
        if row is None:
            raise HTTPException(404, "not_found")
        await audit(db, "CONTACT_VIEWED", "ticket", str(ticket))
    return Contact(name=row.full_name, mobile=services.vault.decrypt(bytes(row.mobile_enc)))


@router.post("/tickets/{ticket}/assign")
async def assign(ticket: UUID, body: Assign, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(
            text("SELECT jnn.reassign_worker(:id, :worker, :why)"),
            {"id": ticket, "worker": body.worker_id, "why": body.reason},
        )
    return Status(status="TODO")


@router.get("/workers")
async def workers(user: UserDep, services: ServicesDep, ward: WardFilter = None) -> list[Worker]:
    async with session(services.engines.app, user) as db:
        await manager(db)
        rows = await db.execute(
            # Only fixed words of our own are added.
            # nosemgrep: avoid-sqlalchemy-text
            text(
                "SELECT u.id, u.full_name AS name, u.phone, w.ward_no, u.is_active AS active,"  # noqa: S608
                " p.is_available AS available, p.max_open,"
                " ARRAY(SELECT s.category_id FROM jnn.worker_skills s WHERE s.user_id = u.id"
                "   ORDER BY 1) AS skills, coalesce(x.open, 0) AS open,"
                " coalesce(x.closed, 0) AS closed, coalesce(x.late, 0) AS late,"
                " CAST(x.avg_hours AS float8) AS avg_hours, CAST(r.avg AS float8) AS avg_rating"
                " FROM jnn.worker_profiles p JOIN jnn.users u ON u.id = p.user_id"
                " JOIN jnn.wards w ON w.id = p.ward_id"
                " LEFT JOIN (SELECT t.worker_id,"
                f"   count(*) FILTER (WHERE {OPEN}) AS open,"
                "   count(*) FILTER (WHERE t.status IN ('CLOSED','AUTO_CLOSED')) AS closed,"
                f"   count(*) FILTER (WHERE {OPEN} AND t.escalate_at < now()) AS late,"
                "   round(avg(extract(epoch FROM t.closed_at - t.created_at) / 3600)"
                "     FILTER (WHERE t.status IN ('CLOSED','AUTO_CLOSED')), 1) AS avg_hours"
                "   FROM jnn.tickets t GROUP BY 1) x ON x.worker_id = u.id"
                " LEFT JOIN (SELECT t.worker_id, round(avg(a.rating), 1) AS avg"
                "   FROM jnn.approval_requests a JOIN jnn.tickets t ON t.id = a.ticket_id"
                "   WHERE a.rating IS NOT NULL GROUP BY 1) r ON r.worker_id = u.id"
                " WHERE u.role = 'WORKER' AND (CAST(:ward AS int) IS NULL OR p.ward_id = :ward)"
                " ORDER BY u.is_active DESC, w.ward_no, u.full_name LIMIT 5000"
            ),
            {"ward": ward},
        )
        return [Worker(**r._mapping) for r in rows]


@router.post("/workers", status_code=201)
async def add_worker(body: NewWorker, user: UserDep, services: ServicesDep) -> WorkerId:
    async with session(services.engines.app, user) as db:
        made = (
            await db.execute(
                text(
                    "SELECT jnn.create_worker(:ward, :name, :phone, CAST(:most AS smallint),"
                    " CAST(:skills AS int[]))"
                ),
                {
                    "ward": body.ward_id,
                    "name": body.name,
                    "phone": mobile_or_422(body.mobile),
                    "most": body.max_open,
                    "skills": body.skills,
                },
            )
        ).scalar_one()
    return WorkerId(id=made)


@router.post("/workers/{worker}")
async def change_worker(
    worker: UUID, body: WorkerChange, user: UserDep, services: ServicesDep
) -> WorkerId:
    async with session(services.engines.app, user) as db:
        await db.execute(
            text(
                "SELECT jnn.update_worker(:id, :name, :available, CAST(:most AS smallint),"
                " CAST(:skills AS int[]), :active)"
            ),
            {
                "id": worker,
                "name": body.name,
                "available": body.available,
                "most": body.max_open,
                "skills": body.skills,
                "active": body.active,
            },
        )
    return WorkerId(id=worker)


@router.post("/directory")
async def directory(body: DirectorySearch, user: UserDep, services: ServicesDep) -> Directory:
    """People who agreed to be in the ward's contact list. Every search is recorded."""
    mobile = clean_mobile(body.query)
    values: dict[str, Any] = {
        "ward": body.ward_id,
        "text": body.query.lower(),
        "hash": services.vault.keyed_hash("mobile", mobile) if mobile else None,
        "offset": body.offset,
    }
    source = (
        " FROM jnn.directory_entries d JOIN jnn.citizens c ON c.id = d.citizen_id"
        " JOIN jnn.wards w ON w.id = d.ward_id WHERE c.erased_at IS NULL"
        " AND (CAST(:ward AS int) IS NULL OR d.ward_id = :ward)"
        " AND (CASE WHEN CAST(:hash AS bytea) IS NOT NULL THEN c.mobile_hash = :hash"
        "  ELSE position(CAST(:text AS text) IN lower(concat_ws(' ', c.full_name, d.colony))) > 0"
        "  END)"
    )
    async with session(services.engines.app, user) as db:
        await manager(db)
        # Only fixed words of our own are added.
        # nosemgrep: avoid-sqlalchemy-text
        total = (await db.execute(text(f"SELECT count(*){source}"), values)).scalar_one()  # noqa: S608
        rows = (
            await db.execute(
                # Only fixed words of our own are added.
                # nosemgrep: avoid-sqlalchemy-text
                text(
                    "SELECT w.ward_no, c.full_name, c.mobile_enc, d.colony, d.address,"  # noqa: S608
                    " d.last_contacted_at, (SELECT count(*) FROM jnn.tickets t"
                    "   WHERE t.citizen_id = c.id AND t.ward_id = d.ward_id) AS complaints"
                    f"{source} ORDER BY w.ward_no, c.full_name, c.id LIMIT 50 OFFSET :offset"
                ),
                values,
            )
        ).all()
        target = str(body.ward_id) if body.ward_id else "own or all"
        await audit(db, "DIRECTORY_VIEWED", "ward", target, f'{{"people": {len(rows)}}}')
    people = [
        Person(
            ward_no=r.ward_no,
            name=r.full_name,
            mobile=services.vault.decrypt(bytes(r.mobile_enc)),
            colony=r.colony,
            address=r.address,
            complaints=r.complaints,
            last_contacted_at=r.last_contacted_at,
        )
        for r in rows
    ]
    return Directory(total=total, people=people)


@router.post("/wards/{ward}/open")
async def open_ward(ward: int, user: UserDep, services: ServicesDep) -> Status:
    """An admin opens one ward's workspace. This is recorded."""
    async with session(services.engines.app, user) as db:
        if await manager(db) == "PARSHAD":
            raise HTTPException(403, "not_allowed")
        known = (
            await db.execute(text("SELECT 1 FROM jnn.wards WHERE id = :id"), {"id": ward})
        ).scalar()
        if known is None:
            raise HTTPException(404, "not_found")
        await audit(db, "WARD_OPENED", "ward", str(ward))
    return Status(status="OK")


# ---------- downloads ----------
Cell = str | int | float | None


def safe_cell(value: Any) -> Cell:
    """Excel runs text that starts with these signs, so a mark is put in front."""
    if value is None or isinstance(value, (int, float)):
        return value
    if isinstance(value, datetime):
        return value.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")
    plain = str(value)
    return f"'{plain}" if plain.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else plain


def as_csv(head: list[str], rows: list[list[Cell]]) -> bytes:
    out = io.StringIO(newline="")
    csv.writer(out).writerows([head, *rows])
    return out.getvalue().encode("utf-8-sig")  # so that Excel shows Hindi correctly


def as_xlsx(head: list[str], rows: list[list[Cell]]) -> bytes:
    out = io.BytesIO()
    options = {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False}
    with xlsxwriter.Workbook(out, options) as book:
        sheet = book.add_worksheet("JNN")
        for number, row in enumerate([head, *rows]):
            sheet.write_row(number, 0, row)
        sheet.freeze_panes(1, 0)
    return out.getvalue()


EXPORTS = {
    # No name, phone, address or description: a file is easily passed on.
    "tickets": (
        "SELECT t.ticket_code, w.ward_no, c.name_en AS category, t.status, t.priority, t.colony,"
        " u.full_name AS worker, t.reminder_count, t.escalation_level, t.reopen_count,"
        " t.created_at, t.escalate_at AS deadline, t.closed_at,"
        " (SELECT r.rating FROM jnn.approval_requests r WHERE r.ticket_id = t.id"
        "   AND r.rating IS NOT NULL ORDER BY r.decided_at DESC LIMIT 1) AS rating"
        " FROM jnn.tickets t JOIN jnn.wards w ON w.id = t.ward_id"
        " JOIN jnn.categories c ON c.id = t.category_id LEFT JOIN jnn.users u ON u.id = t.worker_id"
        " WHERE (CAST(:ward AS int) IS NULL OR t.ward_id = :ward)"
        " ORDER BY t.created_at DESC LIMIT 50000"
    ),
    "workers": (
        "SELECT u.full_name AS worker, w.ward_no, u.is_active AS active,"  # noqa: S608
        f" count(t.id) FILTER (WHERE {OPEN}) AS open,"
        " count(t.id) FILTER (WHERE t.status IN ('CLOSED','AUTO_CLOSED')) AS closed,"
        f" count(t.id) FILTER (WHERE {OPEN} AND t.escalate_at < now()) AS late,"
        " CAST(round(avg(extract(epoch FROM t.closed_at - t.created_at) / 3600)"
        "   FILTER (WHERE t.status IN ('CLOSED','AUTO_CLOSED')), 1) AS float8) AS avg_hours"
        " FROM jnn.worker_profiles p JOIN jnn.users u ON u.id = p.user_id"
        " JOIN jnn.wards w ON w.id = p.ward_id LEFT JOIN jnn.tickets t ON t.worker_id = u.id"
        " WHERE (CAST(:ward AS int) IS NULL OR p.ward_id = :ward)"
        " GROUP BY u.id, u.full_name, w.ward_no, u.is_active ORDER BY w.ward_no, u.full_name"
    ),
}


@router.get("/export/{kind}.{ending}")
async def export(
    kind: Literal["tickets", "workers"],
    ending: Literal["csv", "xlsx"],
    user: UserDep,
    services: ServicesDep,
    ward: WardFilter = None,
) -> Response:
    async with session(services.engines.app, user) as db:
        await manager(db)
        result = await db.execute(text(EXPORTS[kind]), {"ward": ward})
        head = list(result.keys())
        rows = [[safe_cell(v) for v in row] for row in result]
        await audit(db, "EXPORTED", "file", kind, f'{{"rows": {len(rows)}}}')
    data = await run_in_threadpool(as_csv if ending == "csv" else as_xlsx, head, rows)
    media = {
        "csv": "text/csv; charset=utf-8",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }[ending]
    return Response(
        data,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="jnn-{kind}.{ending}"'},
    )


class ExportFile(BaseModel):
    day: date
    kind: str
    rows: int


@router.get("/exports")
async def daily_files(user: UserDep, services: ServicesDep) -> list[ExportFile]:
    """The files made every night. Only admins see them."""
    async with session(services.engines.app, user) as db:
        await manager(db)
        rows = await db.execute(
            text("SELECT day, kind, rows FROM jnn.export_files ORDER BY day DESC, kind")
        )
        return [ExportFile(**r._mapping) for r in rows]


@router.get("/exports/{day}/{kind}")
async def daily_file(
    day: date, kind: Literal["tickets", "workers", "calls"], user: UserDep, services: ServicesDep
) -> Response:
    async with session(services.engines.app, user) as db:
        await manager(db)
        key = (
            await db.execute(
                text("SELECT object_key FROM jnn.export_files WHERE day = :day AND kind = :kind"),
                {"day": day, "kind": kind},
            )
        ).scalar()
        if key is None:
            raise HTTPException(404, "not_found")
        await audit(db, "EXPORTED", "file", str(key))
    if services.storage is None:
        raise HTTPException(503, "photos_not_available")
    data = await run_in_threadpool(services.storage.load, str(key))
    if data is None:
        raise HTTPException(404, "not_found")
    return Response(
        data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="jnn-{kind}-{day}.xlsx"'},
    )
