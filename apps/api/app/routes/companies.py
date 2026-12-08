"""Outside companies for Neha's brain, ears or voice (JNN-069): Sarvam AI and Groq.

The owner's choice (8 December 2026): only on the test site, with made-up callers, until the Nagar
Nigam agrees. On the live site (JNN_ENVIRONMENT=production) they cannot be saved and Neha never gets
them. A key goes in once, is encrypted, and is never shown again.
"""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import session
from app.routes.public import Status
from app.services import Services, ServicesDep, UserDep

router = APIRouter(prefix="/api/v1", tags=["calls"])

Part = Literal["brain", "ears", "voice"]
Name = Literal["sarvam", "groq"]
MODEL = r"^[A-Za-z0-9._:/-]{0,80}$"
SPEAKER = r"^[A-Za-z0-9_-]{0,60}$"


class Company(BaseModel):
    """What the panel shows: never the key."""

    part: Part
    company: Name
    has_key: bool
    model: str
    speaker: str
    is_on: bool
    changed_at: datetime


class CompanyChange(BaseModel):
    key: SecretStr | None = Field(default=None, min_length=16, max_length=300)  # empty: keep it
    forget_key: bool = False
    model: str = Field(default="", pattern=MODEL)
    speaker: str = Field(default="", pattern=SPEAKER)
    is_on: bool = False


class CompanyForNeha(BaseModel):
    part: Part
    company: Name
    key: str
    model: str
    speaker: str


class Panel(BaseModel):
    allowed: bool  # false on the live site
    companies: list[Company]


def test_site(services: Services) -> bool:
    return services.settings.environment != "production"


@router.get("/dev/voice-companies")
async def panel(user: UserDep, services: ServicesDep) -> Panel:
    async with session(services.engines.app, user) as db:
        rows = await db.execute(text("SELECT * FROM jnn.dev_voice_companies()"))
        found = [Company.model_validate(dict(r._mapping)) for r in rows]
    return Panel(allowed=test_site(services), companies=found)


@router.post("/dev/voice-companies/{part}/{company}")
async def change(
    part: Annotated[Part, Path()],
    company: Annotated[Name, Path()],
    body: CompanyChange,
    user: UserDep,
    services: ServicesDep,
) -> Status:
    """Only a developer admin, only on the test site. Every change is in the activity list."""
    if not test_site(services):
        raise HTTPException(403, "test_site_only")
    if company == "groq" and part != "brain":
        raise HTTPException(422, "groq_thinks_only")
    key = body.key.get_secret_value().strip() if body.key else ""
    if not key.isascii() or any(c.isspace() for c in key):
        raise HTTPException(422, "bad_key")
    async with session(services.engines.app, user) as db:
        await db.execute(
            text(
                "SELECT jnn.set_voice_company(:part, :company, :key, :forget,"
                " :model, :speaker, :on)"
            ),
            {
                "part": part,
                "company": company,
                "key": services.vault.encrypt(key) if key else None,
                "forget": body.forget_key,
                "model": body.model,
                "speaker": body.speaker,
                "on": body.is_on,
            },
        )
    return Status(status="OK")


async def for_neha(db: AsyncSession, services: Services) -> list[CompanyForNeha]:
    """The companies switched on, with their keys. Nothing on the live site."""
    if not test_site(services):
        return []
    rows = await db.execute(text("SELECT * FROM jnn.neha_voice_companies()"))
    return [
        CompanyForNeha(
            part=r.part,
            company=r.company,
            key=services.vault.decrypt(r.key_enc),
            model=r.model,
            speaker=r.speaker,
        )
        for r in rows
    ]
