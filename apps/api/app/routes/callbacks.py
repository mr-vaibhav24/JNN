"""A citizen asks for a call (JNN-032). Until a phone company is chosen, staff call by hand."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import session
from app.routes.auth import mobile_or_422
from app.routes.public import Status, words
from app.routes.workspace import WardFilter, manager
from app.services import ServicesDep, UserDep, client_ip

router = APIRouter(prefix="/api/v1", tags=["call-backs"])


class Ask(BaseModel):
    name: Annotated[str, words(2, 100)]
    mobile: Annotated[str, words(10, 20)]
    ward_id: int = Field(gt=0, lt=2**31)
    consent: Literal[True]
    language: Literal["en", "hi"]


class CallBack(BaseModel):
    id: UUID
    ward_no: int
    name: str
    language: str
    tries: int
    created_at: datetime


class Number(BaseModel):
    mobile: str


class Result(BaseModel):
    reached: bool


@router.post("/public/callbacks", status_code=201)
async def ask(body: Ask, request: Request, services: ServicesDep) -> Status:
    public = services.engines.public
    mobile = mobile_or_422(body.mobile)
    await services.limit(public, "callback-ip", client_ip(request), 20, 3600)
    await services.limit(public, "callback-mobile", mobile, 3, 86400)
    async with session(public) as db:
        await db.execute(
            text("SELECT jnn.callback_ask(:name, :enc, :hash, :ward, :language)"),
            {
                "name": body.name,
                "enc": services.vault.encrypt(mobile),
                "hash": services.vault.keyed_hash("mobile", mobile),
                "ward": body.ward_id,
                "language": body.language,
            },
        )
    return Status(status="OK")


@router.get("/staff/callbacks")
async def waiting(user: UserDep, services: ServicesDep, ward: WardFilter = None) -> list[CallBack]:
    async with session(services.engines.app, user) as db:
        await manager(db)
        rows = await db.execute(
            text(
                "SELECT c.id, w.ward_no, c.name, c.language, c.tries, c.created_at"
                " FROM jnn.callbacks c JOIN jnn.wards w ON w.id = c.ward_id"
                " WHERE (CAST(:ward AS int) IS NULL OR c.ward_id = :ward)"
                " ORDER BY c.tries, c.created_at LIMIT 200"
            ),
            {"ward": ward},
        )
        return [CallBack(**r._mapping) for r in rows]


@router.post("/staff/callbacks/{item}/number")
async def number(item: UUID, user: UserDep, services: ServicesDep) -> Number:
    """Every look is recorded."""
    async with session(services.engines.app, user) as db:
        await manager(db)
        found = await db.execute(text("SELECT jnn.callback_number(:id)"), {"id": item})
        secret = bytes(found.scalar_one())
    return Number(mobile=services.vault.decrypt(secret))


@router.post("/staff/callbacks/{item}/result")
async def result(item: UUID, body: Result, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await manager(db)
        await db.execute(
            text("SELECT jnn.callback_done(:id, :reached)"), {"id": item, "reached": body.reached}
        )
    return Status(status="OK")
