"""Neha's calls.

/internal/neha is only for the voice service: it needs a shared key, and the public web server
does not pass it on. It offers exactly what Neha's three tools need, and nothing more.
"""

import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import session
from app.privacy import CONSENT_VERSION
from app.routes.auth import mobile_or_422
from app.routes.companies import CompanyForNeha, for_neha
from app.routes.public import Code, Receipt, Status, WardMatch, words
from app.routes.workspace import audit, manager
from app.services import Services, ServicesDep, UserDep


def voice_service(request: Request, services: ServicesDep) -> None:
    key = services.settings.neha_key
    given = request.headers.get("authorization", "").removeprefix("Bearer ")
    if key is None or not hmac.compare_digest(given.encode(), key.get_secret_value().encode()):
        raise HTTPException(401, "login_needed")


internal = APIRouter(prefix="/internal/neha", dependencies=[Depends(voice_service)])
router = APIRouter(prefix="/api/v1", tags=["calls"])


Channel = Literal["WEBRTC", "PSTN"]  # the website, or the telephone
MOST_SOUND = 8_000_000  # bytes: far more than ten minutes


class CallStart(BaseModel):
    ip: str = Field(max_length=64)  # on the telephone: the caller's number. Saved only as a hash.
    recording: bool
    training: bool
    channel: Channel = "WEBRTC"


class CallId(BaseModel):
    id: UUID
    # A new hearing model may be tried on this call (JNN-056); Neha decides how.
    trial: bool = False
    # Outside companies switched on for Neha (JNN-069). Always empty on the live site.
    companies: list[CompanyForNeha] = []


class Place(BaseModel):
    locality: Annotated[str, words(1, 100)] | None = None
    ward_no: int | None = Field(default=None, gt=0, lt=1000)


CODE = r"^[A-Z0-9_]{2,30}$"


class NehaTicket(BaseModel):
    call: UUID
    name: Annotated[str, words(2, 100)]
    mobile: Annotated[str, words(10, 20)]
    ward_id: int = Field(gt=0, lt=2**31)
    category: str = Field(pattern=CODE)
    subcategory: str | None = Field(default=None, pattern=CODE)
    description: Annotated[str, words(5, 2000)]
    address: Annotated[str, words(3, 300)]
    consent: Literal[True]
    language: Literal["en", "hi"]
    channel: Channel = "WEBRTC"


class CallEnd(BaseModel):
    ticket_code: str | None = Field(default=None, max_length=20)
    transcript: str = Field(max_length=40_000)
    seconds: int = Field(ge=0, le=7200)


class Sub(BaseModel):
    code: str
    name_en: str
    name_hi: str


class Category(Sub):
    subcategories: list[Sub] = []


class TicketState(BaseModel):
    status: str
    category_en: str
    category_hi: str


@internal.post("/calls")
async def start(body: CallStart, services: ServicesDep) -> CallId:
    public = services.engines.public
    await services.limit(public, "call-ip", body.ip, 10, 3600)
    async with session(public) as db:
        rows = await db.execute(text("SELECT name, is_on FROM jnn.public_switches()"))
        switches = {row.name: row.is_on for row in rows}
        if switches.get("neha") is False:
            raise HTTPException(503, "neha_off")
        found = await db.execute(
            text("SELECT jnn.call_start(:recording, :training, :channel)"),
            body.model_dump(include={"recording", "training", "channel"}),
        )
        call = found.scalar_one()
        companies = await for_neha(db, services)
        return CallId(id=call, trial=switches.get("hearing_trial", False), companies=companies)


@internal.get("/categories")
async def categories(services: ServicesDep) -> list[Category]:
    async with session(services.engines.public) as db:
        rows = await db.execute(
            text(
                "SELECT c.code, c.name_en, c.name_hi, p.code AS parent FROM jnn.categories c"
                " LEFT JOIN jnn.categories p ON p.id = c.parent_id"
                " WHERE c.level <= 2 AND c.is_active ORDER BY c.level, c.id"
            )
        )
        kinds: dict[str, Category] = {}
        for r in rows:
            if r.parent is None:
                kinds[r.code] = Category(code=r.code, name_en=r.name_en, name_hi=r.name_hi)
            elif r.parent in kinds:
                kinds[r.parent].subcategories.append(
                    Sub(code=r.code, name_en=r.name_en, name_hi=r.name_hi)
                )
        return list(kinds.values())


@internal.post("/ward")
async def lookup_ward_by_locality(body: Place, services: ServicesDep) -> list[WardMatch]:
    async with session(services.engines.public) as db:
        if body.ward_no is not None:
            rows = await db.execute(
                text(
                    "SELECT w.id AS ward_id, w.ward_no, w.name FROM jnn.wards w"
                    " JOIN jnn.delimitations d ON d.id = w.delimitation_id"
                    " WHERE d.valid_during @> jnn.today_ist() AND w.ward_no = :no"
                ),
                {"no": body.ward_no},
            )
        else:
            rows = await db.execute(
                text("SELECT * FROM jnn.find_locality(:q)"), {"q": body.locality or ""}
            )
        return [WardMatch(**r._mapping) for r in rows]


@internal.post("/tickets")
async def create_guest_ticket(body: NehaTicket, services: ServicesDep) -> Receipt:
    public = services.engines.public
    mobile = mobile_or_422(body.mobile)
    await services.limit(public, "file-mobile", mobile, 10, 3600)
    async with session(public) as db:
        found = await db.execute(
            text(
                # The call is also the key, so one call makes one complaint, even after a retry.
                "SELECT jnn.submit_complaint(:call, :name, :enc, :hash, :ward,"
                " (SELECT id FROM jnn.categories WHERE code = :category AND level = 1),"
                " (SELECT s.id FROM jnn.categories s JOIN jnn.categories p ON p.id = s.parent_id"
                "  WHERE s.code = :subcategory AND p.code = :category AND s.level = 2),"
                " NULL, :description, NULL, :address, NULL, NULL,"
                " CAST(:source AS jnn.ticket_source), 'MEDIUM', false, :consent, :language)"
            ),
            {
                **body.model_dump(
                    include={"call", "name", "category", "subcategory", "description", "address"}
                ),
                "enc": services.vault.encrypt(mobile),
                "hash": services.vault.keyed_hash("mobile", mobile),
                "ward": body.ward_id,
                "consent": CONSENT_VERSION,
                "language": body.language,
                "source": "VOICE_AI_PSTN" if body.channel == "PSTN" else "VOICE_AI_WEB",
            },
        )
        return Receipt(ticket_code=found.scalar_one())


@internal.post("/status")
async def check_ticket_status(body: Code, services: ServicesDep) -> TicketState:
    """No name, worker, address or phone: anybody could say a complaint number."""
    async with session(services.engines.public) as db:
        row = (
            await db.execute(
                text("SELECT status, category_en, category_hi FROM jnn.track_details(:code)"),
                {"code": body.ticket_code},
            )
        ).first()
    if row is None:
        raise HTTPException(404, "not_found")
    return TicketState(**row._mapping)


@internal.post("/calls/{call}/finish")
async def finish(call: UUID, body: CallEnd, services: ServicesDep) -> Status:
    async with session(services.engines.public) as db:
        await db.execute(
            text("SELECT jnn.call_finish(:call, :code, :transcript, :seconds)"),
            {
                "call": call,
                "code": body.ticket_code,
                "transcript": body.transcript,
                "seconds": body.seconds,
            },
        )
    return Status(status="OK")


@internal.post("/calls/{call}/sound")
async def keep_sound(call: UUID, request: Request, services: ServicesDep) -> Status:
    """The database decides: only with consent, and only if a complaint was filed."""
    if services.storage is None:
        raise HTTPException(503, "photos_not_available")
    data = bytearray()
    async for piece in request.stream():
        data += piece
        if len(data) > MOST_SOUND:
            raise HTTPException(413, "too_big")
    if not data.startswith(b"OggS"):
        raise HTTPException(422, "bad_sound")
    key = f"calls/{secrets.token_hex(32)}.ogg"
    await run_in_threadpool(services.storage.save, key, bytes(data))
    async with session(services.engines.public) as db:
        found = await db.execute(
            text("SELECT jnn.call_sound(:call, :key)"), {"call": call, "key": key}
        )
        kept = bool(found.scalar_one())
    if not kept:
        await run_in_threadpool(services.storage.delete, key)
        raise HTTPException(409, "wrong_status")
    return Status(status="OK")


# ---------- staff: calls of one complaint (JNN-034) ----------
class Call(BaseModel):
    id: UUID
    at: datetime
    seconds: int | None
    transcript: str | None
    has_audio: bool


@router.get("/staff/tickets/{ticket}/calls")
async def ticket_calls(ticket: UUID, user: UserDep, services: ServicesDep) -> list[Call]:
    """The database shows a Parshad only the own ward. Every reading is recorded."""
    async with session(services.engines.app, user) as db:
        await manager(db)
        rows = await db.execute(
            text(
                "SELECT id, created_at AS at, duration_sec AS seconds, transcript,"
                " audio_key IS NOT NULL AS has_audio FROM jnn.ai_calls"
                " WHERE ticket_id = :ticket ORDER BY created_at"
            ),
            {"ticket": ticket},
        )
        calls = [Call(**r._mapping) for r in rows]
        for c in calls:
            c.transcript = unmarked(c.transcript) if c.transcript else c.transcript
        if any(c.transcript for c in calls):
            await audit(db, "CALL_READ", "ticket", str(ticket))
    return calls


async def sound(services: Services, key: str) -> Response:
    if services.storage is None:
        raise HTTPException(503, "photos_not_available")
    data = await run_in_threadpool(services.storage.load, key)
    if data is None:
        raise HTTPException(404, "not_found")
    return Response(data, media_type="audio/ogg")


@router.get("/staff/calls/{call}/audio")
async def call_audio(call: UUID, user: UserDep, services: ServicesDep) -> Response:
    async with session(services.engines.app, user) as db:
        await manager(db)
        key = (
            await db.execute(
                text("SELECT audio_key FROM jnn.ai_calls WHERE id = :call"), {"call": call}
            )
        ).scalar()
        if key is None:
            raise HTTPException(404, "not_found")
        await audit(db, "CALL_HEARD", "call", str(call))
    return await sound(services, str(key))


# ---------- developers: training data (JNN-035) ----------
class LabCall(BaseModel):
    id: UUID
    at: datetime
    # Unsure words are marked [?word]; "SECOND: ..." follows a caller line the second listener
    # heard differently; the last line may be "REVIEW: ...".
    transcript: str
    corrected: str | None
    usable: bool | None
    has_audio: bool
    # Why a person should check it (JNN-055): Neha was unsure, or a random sure call.
    check: Literal["unsure", "sample"] | None = None


class Review(BaseModel):
    transcript: Annotated[str, words(1, 40_000)]
    usable: bool


LONG_NUMBER = re.compile(r"\d(?:[\s.-]?\d){4,}")  # also matches Hindi digits


def hide_numbers(words: str) -> str:
    """Phone and complaint numbers are not needed for training."""
    return LONG_NUMBER.sub(lambda m: re.sub(r"\d", "#", m.group()), words)


# ---------- the check list for unsure calls (JNN-055) ----------
UNSURE_MARK = re.compile(r"\[\?([^\]\s]+)\]")  # Neha writes a word she was unsure of as [?word]
SAMPLE = 3  # of 100 sure calls, also checked by a person, to see what the score misses


NOTES = ("REVIEW:", "SECOND:")  # Neha's note, and what the second listener heard (JNN-053)


def unmarked(transcript: str) -> str:
    """The words as heard: without [?] marks, Neha's REVIEW line and the second listener's words.
    For training and for staff; only the voice lab shows the marks and notes."""
    lines = [x for x in transcript.splitlines() if not x.startswith(NOTES)]
    return UNSURE_MARK.sub(r"\1", "\n".join(lines))


def to_check(call: UUID, transcript: str) -> Literal["unsure", "sample"] | None:
    """Unsure calls always; and the same random 3 of 100 sure calls, chosen by the call's id."""
    if any(x.startswith("REVIEW:") for x in transcript.splitlines()) or UNSURE_MARK.search(
        transcript
    ):
        return "unsure"
    lot = int.from_bytes(hashlib.sha256(call.bytes).digest()[:4], "big") % 100
    return "sample" if lot < SAMPLE else None


async def developer(db: AsyncSession) -> None:
    role = (await db.execute(text("SELECT jnn.ctx_role()::text"))).scalar()
    if role != "DEV_ADMIN":
        raise HTTPException(403, "not_allowed")


async def lab_rows(db: AsyncSession) -> list[Any]:
    """Only calls whose caller said yes to training."""
    rows = await db.execute(
        text(
            "SELECT c.id, c.created_at AS at, c.transcript, r.transcript AS corrected, r.usable,"
            " c.audio_key IS NOT NULL AS has_audio"
            " FROM jnn.ai_calls c LEFT JOIN jnn.call_reviews r ON r.call_id = c.id"
            " WHERE c.training_consent AND c.transcript IS NOT NULL"
            " ORDER BY r.call_id IS NOT NULL, strpos(c.transcript, 'REVIEW:') > 0 DESC,"
            " c.created_at LIMIT 200"
        )
    )
    return list(rows)


@router.get("/dev/calls")
async def lab(user: UserDep, services: ServicesDep) -> list[LabCall]:
    async with session(services.engines.app, user) as db:
        await developer(db)
        rows = await lab_rows(db)
        await audit(db, "LAB_OPENED", "calls", str(len(rows)))
    calls = [
        LabCall(
            id=r.id,
            at=r.at,
            transcript=hide_numbers(r.transcript),
            corrected=r.corrected,
            usable=r.usable,
            has_audio=r.has_audio,
            check=to_check(r.id, r.transcript),
        )
        for r in rows
    ]
    order = {"unsure": 0, "sample": 1, None: 2}  # not checked yet first, then the check list
    return sorted(calls, key=lambda c: (c.usable is not None, order[c.check]))


@router.get("/dev/calls/{call}/audio")
async def lab_audio(call: UUID, user: UserDep, services: ServicesDep) -> Response:
    """Only when the caller said yes to training."""
    async with session(services.engines.app, user) as db:
        await developer(db)
        key = (
            await db.execute(
                text("SELECT audio_key FROM jnn.ai_calls WHERE id = :call AND training_consent"),
                {"call": call},
            )
        ).scalar()
        if key is None:
            raise HTTPException(404, "not_found")
        await audit(db, "LAB_HEARD", "call", str(call))
    return await sound(services, str(key))


@router.post("/dev/calls/{call}/review")
async def review(call: UUID, body: Review, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await developer(db)
        await db.execute(
            text("SELECT jnn.lab_review(:call, :words, :usable)"),
            {"call": call, "words": hide_numbers(body.transcript), "usable": body.usable},
        )
    return Status(status="OK")


@router.post("/dev/calls/export")
async def lab_export(user: UserDep, services: ServicesDep) -> PlainTextResponse:
    """Corrected calls, one JSON object on each line. No names of citizens are added."""
    async with session(services.engines.app, user) as db:
        await developer(db)
        rows = await db.execute(
            text(
                "SELECT c.transcript, r.transcript AS corrected FROM jnn.call_reviews r"
                " JOIN jnn.ai_calls c ON c.id = r.call_id"
                " WHERE r.usable AND c.training_consent AND c.transcript IS NOT NULL"
                " ORDER BY r.reviewed_at LIMIT 10000"
            )
        )
        lines = [
            json.dumps(
                {"heard": hide_numbers(unmarked(r.transcript)), "correct": r.corrected},
                ensure_ascii=False,
            )
            for r in rows
        ]
        await audit(db, "LAB_EXPORTED", "calls", str(len(lines)))
    return PlainTextResponse("\n".join(lines) + ("\n" if lines else ""))
