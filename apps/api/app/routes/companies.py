"""Outside companies for Neha's brain, ears or voice (JNN-069): Sarvam AI and Groq.

The owner's choice (8 December 2026): only on the test site, with made-up callers, until the Nagar
Nigam agrees. On the live site (JNN_ENVIRONMENT=production) they cannot be saved and Neha never gets
them. A key goes in once, is encrypted, and is never shown again.
A developer admin can also compare every company that has a key with our own models: Neha's
service says 10 made-up complaints to each of them and measures them (agent/compare.py).
"""

from datetime import datetime
from typing import Annotated, Any, Literal

import httpx
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import session
from app.routes.public import Status
from app.routes.recordings import test_sounds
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


class Example(BaseModel):
    sentence: str
    got: str
    seconds: float
    tools: list[str] = []


class Row(BaseModel):
    part: Part
    sounds: Literal["computer", "owner"] = "computer"  # hearing: whose voice was heard
    who: Literal["ours", "sarvam", "groq"]
    name: str
    model: str = ""
    tried: int = 0
    failed: int = 0
    seconds: float | None = None
    wrong_words: float | None = None
    hindi: int | None = None
    own_tools: int | None = None
    note: str = ""
    examples: list[Example] = []


class Report(BaseModel):
    """Made-up sentences only, so what was heard and answered can be shown."""

    state: Literal["idle", "running", "done", "failed"]
    started_at: str | None = None
    finished_at: str | None = None
    sentences: int = 0
    rows: list[Row] = []
    note: str = ""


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


def neha_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=15, follow_redirects=False, trust_env=False)


async def ask_neha(services: Services, method: str, body: dict[str, Any] | None = None) -> Report:
    key = services.settings.neha_key
    if key is None:
        raise HTTPException(503, "neha_not_set_up")
    url = f"{services.settings.neha_url.rstrip('/')}/compare"
    headers = {"Authorization": f"Bearer {key.get_secret_value()}"}
    try:
        async with neha_client() as client:
            answer = await client.request(method, url, json=body, headers=headers)
        answer.raise_for_status()
        return Report.model_validate(answer.json())
    except (httpx.HTTPError, ValueError):  # never the keys in the error
        raise HTTPException(503, "neha_not_available") from None


@router.post("/dev/voice-companies/compare")
async def compare(user: UserDep, services: ServicesDep) -> Report:
    """Starts a comparison of every company with a key (switched on or not) with our own models.
    Only a developer admin, only on the test site; the activity list says it was started."""
    if not test_site(services):
        raise HTTPException(403, "test_site_only")
    async with session(services.engines.app, user) as db:
        rows = (await db.execute(text("SELECT * FROM jnn.dev_compare_companies()"))).all()
        recorded = await test_sounds(db)  # the owner's own voice, if recorded
    chosen = [
        CompanyForNeha(
            part=r.part,
            company=r.company,
            key=services.vault.decrypt(r.key_enc),
            model=r.model,
            speaker=r.speaker,
        ).model_dump()
        for r in rows
    ]
    body = {"companies": chosen, "recordings": [r.model_dump() for r in recorded]}
    return await ask_neha(services, "POST", body)


@router.get("/dev/voice-companies/compare")
async def compared(user: UserDep, services: ServicesDep) -> Report:
    """How the comparison is going, or the last one (kept until Neha restarts)."""
    if not test_site(services):
        raise HTTPException(403, "test_site_only")
    async with session(services.engines.app, user) as db:  # only a developer admin
        await db.execute(text("SELECT count(*) FROM jnn.dev_voice_companies()"))
    return await ask_neha(services, "GET")
