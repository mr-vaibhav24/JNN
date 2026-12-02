"""Moving a ticket to the right ward, and joining duplicates."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import session
from app.routes.public import Status, words
from app.services import ServicesDep, UserDep

router = APIRouter(prefix="/api/v1/staff", tags=["moves"])


class MoveRequest(BaseModel):
    to_ward_id: int = Field(gt=0, lt=2**31)
    reason: Annotated[str, words(3, 500)]


class Move(BaseModel):
    id: int
    ticket_code: str
    category_en: str
    category_hi: str
    from_ward: int
    to_ward: int
    reason: str
    created_at: datetime


class MoveDecision(BaseModel):
    approve: bool


class MoveId(BaseModel):
    id: int


class Merge(BaseModel):
    main_id: UUID


class Candidate(BaseModel):
    id: UUID
    ticket_code: str
    status: str
    description: str
    address: str
    created_at: datetime


@router.post("/tickets/{ticket}/moves", status_code=201)
async def request_move(
    ticket: UUID, body: MoveRequest, user: UserDep, services: ServicesDep
) -> MoveId:
    async with session(services.engines.app, user) as db:
        made = (
            await db.execute(
                text("SELECT jnn.request_transfer(:id, :ward, :why)"),
                {"id": ticket, "ward": body.to_ward_id, "why": body.reason},
            )
        ).scalar_one()
    return MoveId(id=made)


@router.get("/moves")
async def moves(user: UserDep, services: ServicesDep) -> list[Move]:
    """Open requests. An admin sees all; a Parshad sees their own ward's."""
    async with session(services.engines.app, user) as db:
        rows = await db.execute(
            text(
                "SELECT m.id, t.ticket_code, c.name_en AS category_en, c.name_hi AS category_hi,"
                " f.ward_no AS from_ward, w.ward_no AS to_ward, m.reason, m.created_at"
                " FROM jnn.ticket_transfers m JOIN jnn.tickets t ON t.id = m.ticket_id"
                " JOIN jnn.categories c ON c.id = t.category_id"
                " JOIN jnn.wards f ON f.id = m.from_ward_id JOIN jnn.wards w ON w.id = m.to_ward_id"
                " WHERE m.state = 'REQUESTED' ORDER BY m.created_at LIMIT 200"
            )
        )
        return [Move(**r._mapping) for r in rows]


@router.post("/moves/{move}/decide")
async def decide_move(
    move: int, body: MoveDecision, user: UserDep, services: ServicesDep
) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(
            text("SELECT jnn.decide_transfer(:id, :ok)"), {"id": move, "ok": body.approve}
        )
    return Status(status="APPROVED" if body.approve else "REJECTED")


@router.get("/tickets/{ticket}/duplicates")
async def possible_duplicates(
    ticket: UUID, user: UserDep, services: ServicesDep
) -> list[Candidate]:
    """Open tickets in the same ward and category. A person decides; nothing joins by itself."""
    async with session(services.engines.app, user) as db:
        rows = await db.execute(
            text(
                "SELECT o.id, o.ticket_code, o.status, o.description, o.address, o.created_at"
                " FROM jnn.tickets t JOIN jnn.tickets o ON o.ward_id = t.ward_id"
                "  AND o.category_id = t.category_id AND o.id <> t.id AND o.closed_at IS NULL"
                " WHERE t.id = :id AND (jnn.ctx_admin() OR jnn.ctx_parshad_of(t.ward_id))"
                " ORDER BY ST_Distance(o.location, t.location) NULLS LAST, o.created_at LIMIT 20"
            ),
            {"id": ticket},
        )
        return [Candidate(**r._mapping) for r in rows]


@router.post("/tickets/{ticket}/merge")
async def merge(ticket: UUID, body: Merge, user: UserDep, services: ServicesDep) -> Status:
    """This ticket is joined to the main one. Its citizen is told."""
    async with session(services.engines.app, user) as db:
        await db.execute(
            text("SELECT jnn.merge_duplicate(:dup, :main)"), {"dup": ticket, "main": body.main_id}
        )
    return Status(status="DUPLICATE")
