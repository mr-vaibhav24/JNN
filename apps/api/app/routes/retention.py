"""Keep-times. Nothing is cleared until a Nagar Nigam admin sets one."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import session
from app.services import ServicesDep, UserDep

router = APIRouter(prefix="/api/v1/staff/keep-times", tags=["privacy"])


class KeepTime(BaseModel):
    data_type: Literal["CLOSED_TICKETS", "DIRECTORY", "CALLS", "NOTIFICATIONS"]
    keep_days: int = Field(ge=30, le=36500)


@router.get("")
async def keep_times(user: UserDep, services: ServicesDep) -> list[KeepTime]:
    async with session(services.engines.app, user) as db:
        rows = await db.execute(text("SELECT * FROM jnn.get_retention()"))
        return [KeepTime(**r._mapping) for r in rows]


@router.post("")
async def set_keep_time(body: KeepTime, user: UserDep, services: ServicesDep) -> KeepTime:
    async with session(services.engines.app, user) as db:
        await db.execute(
            text("SELECT jnn.set_retention(:type, :days)"),
            {"type": body.data_type, "days": body.keep_days},
        )
    return body
