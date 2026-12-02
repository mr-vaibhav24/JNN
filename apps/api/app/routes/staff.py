from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import text

from app.database import session
from app.photos import MAX_BYTES
from app.routes.public import POINT, Status
from app.security import new_token, token_hash
from app.services import ServicesDep, UserDep

router = APIRouter(prefix="/api/v1/staff", tags=["staff"])


class Ticket(BaseModel):
    id: UUID
    ticket_code: str
    status: str
    priority: str
    ward_no: int
    category_en: str
    category_hi: str
    description: str
    colony: str | None
    address: str
    landmark: str | None
    lat: float | None
    lon: float | None
    escalate_at: datetime | None
    escalation_level: int
    created_at: datetime
    has_after_photo: bool


@router.get("/tickets")
async def tickets(user: UserDep, services: ServicesDep) -> list[Ticket]:
    """The database returns only what this person may see. Open work comes first."""
    async with session(services.engines.app, user) as db:
        rows = await db.execute(
            text(
                "SELECT t.id, t.ticket_code, t.status, t.priority, w.ward_no,"
                " c.name_en AS category_en, c.name_hi AS category_hi, t.description, t.colony,"
                " t.address, t.landmark, ST_Y(t.location) AS lat, ST_X(t.location) AS lon,"
                " t.escalate_at, t.escalation_level, t.created_at,"
                " EXISTS (SELECT FROM jnn.attachments a WHERE a.ticket_id = t.id"
                "   AND a.kind = 'AFTER' AND a.uploaded_by = jnn.ctx_user()"
                "   AND a.created_at > coalesce((SELECT max(r.decided_at)"
                "     FROM jnn.approval_requests r WHERE r.ticket_id = t.id), '-infinity'))"
                "   AS has_after_photo"
                " FROM jnn.tickets t JOIN jnn.wards w ON w.id = t.ward_id"
                " JOIN jnn.categories c ON c.id = t.category_id"
                " ORDER BY t.closed_at IS NOT NULL, t.escalate_at, t.created_at DESC LIMIT 100"
            )
        )
        return [Ticket(**r._mapping) for r in rows]


@router.post("/tickets/{ticket}/start")
async def start(ticket: UUID, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.worker_start(:id)"), {"id": ticket})
    return Status(status="IN_PROGRESS")


@router.post("/tickets/{ticket}/photos", status_code=201)
async def add_photo(
    ticket: UUID,
    user: UserDep,
    services: ServicesDep,
    kind: Annotated[Literal["BEFORE", "AFTER"], Form()],
    lat: Annotated[float, Form(ge=-90, le=90)],
    lon: Annotated[float, Form(ge=-180, le=180)],
    photo: Annotated[UploadFile, File()],
) -> Status:
    app = services.engines.app
    mine = text(
        "SELECT status FROM jnn.tickets"
        " WHERE id = :id AND worker_id = jnn.ctx_user() AND status = 'IN_PROGRESS'"
    )
    async with session(app, user) as db:
        allowed = (await db.execute(mine, {"id": ticket})).scalar()
    if allowed is None:
        raise HTTPException(403, "not_allowed")
    content = await photo.read(MAX_BYTES + 1)
    # A random part: a second repair may use a similar photo.
    owner = ticket.bytes + user.bytes + new_token().encode()
    key, size, _ = await services.save_photo("work", owner, content)
    async with session(app, user) as db:
        await db.execute(
            text(
                "INSERT INTO jnn.attachments"  # noqa: S608
                " (ticket_id, kind, object_key, mime_type, size_bytes, location, uploaded_by)"
                f" VALUES (:ticket, :kind, :object, 'image/jpeg', :size, {POINT}, :user)"
            ),
            {
                "ticket": ticket,
                "kind": kind,
                "object": key,
                "size": size,
                "lat": lat,
                "lon": lon,
                "user": user,
            },
        )
    return Status(status="IN_PROGRESS")


@router.post("/tickets/{ticket}/finish")
async def finish(ticket: UUID, user: UserDep, services: ServicesDep) -> Status:
    nonce = new_token()
    link = services.vault.link_token(nonce)
    async with session(services.engines.app, user) as db:
        await db.execute(
            text("SELECT jnn.worker_submit(:id, :hash, :nonce)"),
            {"id": ticket, "hash": token_hash(link), "nonce": nonce},
        )
    return Status(status="PENDING_APPROVAL")
