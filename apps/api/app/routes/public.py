from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field, StringConstraints, ValidationError, model_validator
from sqlalchemy import text

from app.database import session
from app.photos import MAX_BYTES, Point
from app.privacy import CONSENT_VERSION
from app.routes.auth import mobile_or_422
from app.security import token_hash
from app.services import ServicesDep, client_ip

router = APIRouter(prefix="/api/v1/public", tags=["public"])
POINT = "ST_SetSRID(ST_MakePoint(CAST(:lon AS float8), CAST(:lat AS float8)), 4326)"


def words(low: int, high: int) -> Any:
    return StringConstraints(strip_whitespace=True, min_length=low, max_length=high)


class Category(BaseModel):
    id: int
    parent_id: int | None
    name_en: str
    name_hi: str


class Ward(BaseModel):
    id: int
    ward_no: int
    name: str


class Catalog(BaseModel):
    categories: list[Category]
    wards: list[Ward]


class WardSearch(BaseModel):
    """Sent in the body, so a home location never appears in web logs."""

    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    colony: Annotated[str, words(2, 100)] | None = None

    @model_validator(mode="after")
    def one_way(self) -> "WardSearch":
        if (self.lat is None) != (self.lon is None) or (self.lat is None) == (self.colony is None):
            raise ValueError("send a location or a colony")
        return self


class WardMatch(BaseModel):
    ward_id: int
    ward_no: int
    name: str | None = None
    name_hi: str | None = None


class Complaint(BaseModel):
    key: UUID
    name: Annotated[str, words(2, 100)]
    mobile: Annotated[str, words(10, 20)]
    ward_id: int = Field(gt=0, lt=2**31)
    category_id: int = Field(gt=0, lt=2**31)
    subcategory1_id: int | None = Field(default=None, gt=0, lt=2**31)
    subcategory2_id: int | None = Field(default=None, gt=0, lt=2**31)
    description: Annotated[str, words(5, 2000)]
    colony: Annotated[str, words(0, 100)] | None = None
    address: Annotated[str, words(3, 300)]
    landmark: Annotated[str, words(0, 200)] | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    consent: Literal[True]
    directory: bool = False
    language: Literal["en", "hi"]


class Receipt(BaseModel):
    ticket_code: str


class Event(BaseModel):
    kind: str
    at: datetime


class Tracking(BaseModel):
    status: str
    ward_no: int
    category_en: str
    category_hi: str
    worker: str | None
    created_at: datetime
    events: list[Event]


class Link(BaseModel):
    token: str = Field(min_length=20, max_length=100)


class Decision(Link):
    approve: bool
    rating: int | None = Field(default=None, ge=1, le=5)
    feedback: Annotated[str, words(0, 1000)] | None = None


class ApprovalView(BaseModel):
    ticket_code: str
    status: str
    category_en: str
    category_hi: str
    decided: bool
    can_reopen: bool


class Status(BaseModel):
    status: str


@router.get("/catalog")
async def catalog(response: Response, services: ServicesDep) -> Catalog:
    # The same for everyone; a new category shows within 10 minutes.
    response.headers["Cache-Control"] = "public, max-age=600"
    async with session(services.engines.public) as db:
        categories = await db.execute(
            text(
                "SELECT id, parent_id, name_en, name_hi FROM jnn.categories"
                " WHERE is_active ORDER BY level, id"
            )
        )
        wards = await db.execute(
            text(
                "SELECT w.id, w.ward_no, w.name FROM jnn.wards w"
                " JOIN jnn.delimitations d ON d.id = w.delimitation_id"
                " WHERE d.valid_during @> jnn.today_ist() ORDER BY w.ward_no"
            )
        )
        return Catalog(
            categories=[Category(**r._mapping) for r in categories],
            wards=[Ward(**r._mapping) for r in wards],
        )


@router.post("/ward")
async def find_ward(body: WardSearch, request: Request, services: ServicesDep) -> list[WardMatch]:
    public = services.engines.public
    await services.limit(public, "ward-ip", client_ip(request), 120, 60)
    async with session(public) as db:
        if body.colony is not None:
            rows = await db.execute(text("SELECT * FROM jnn.find_locality(:q)"), {"q": body.colony})
        else:
            rows = await db.execute(
                # Only fixed words of our own are added.
                # nosemgrep: avoid-sqlalchemy-text
                text(
                    "SELECT id AS ward_id, ward_no, NULL AS name, NULL AS name_hi"  # noqa: S608
                    f" FROM jnn.wards WHERE id = jnn.find_ward({POINT})"
                ),
                {"lat": body.lat, "lon": body.lon},
            )
        return [WardMatch(**r._mapping) for r in rows]


@router.post("/complaints", status_code=201)
async def submit(
    request: Request,
    services: ServicesDep,
    data: Annotated[str, Form(max_length=20_000)],
    photos: Annotated[list[UploadFile], File()] = [],  # noqa: B006
) -> Receipt:
    try:
        body = Complaint.model_validate_json(data)
    except ValidationError as error:
        fields = [".".join(map(str, e["loc"])) for e in error.errors()]
        raise HTTPException(422, {"error": "bad_fields", "fields": fields}) from None
    if len(photos) > 3:
        raise HTTPException(422, "too_many_photos")
    public = services.engines.public
    mobile = mobile_or_422(body.mobile)
    # Many phones in India share one internet address, so the per-phone limit is the strict one.
    await services.limit(public, "file-ip", client_ip(request), 60, 3600)
    await services.limit(public, "file-mobile", mobile, 10, 3600)

    mobile_hash = services.vault.keyed_hash("mobile", mobile)
    saved: list[tuple[str, int, Point | None]] = []
    for photo in photos:
        content = await photo.read(MAX_BYTES + 1)
        owner = body.key.bytes + mobile_hash
        saved.append(await services.save_photo("complaints", owner, content))

    async with session(public) as db:
        code = (
            await db.execute(
                # Only fixed words of our own are added.
                # nosemgrep: avoid-sqlalchemy-text
                text(
                    "SELECT jnn.submit_complaint(:key, :name, :enc, :hash, :ward, :cat, :sub1,"  # noqa: S608
                    f" :sub2, :description, :colony, :address, :landmark, {POINT},"
                    " 'WEB_GUEST', 'MEDIUM', :directory, :consent, :language)"
                ),
                {
                    "consent": CONSENT_VERSION,
                    "key": body.key,
                    "name": body.name,
                    "enc": services.vault.encrypt(mobile),
                    "hash": mobile_hash,
                    "ward": body.ward_id,
                    "cat": body.category_id,
                    "sub1": body.subcategory1_id,
                    "sub2": body.subcategory2_id,
                    "description": body.description,
                    "colony": body.colony,
                    "address": body.address,
                    "landmark": body.landmark,
                    "lat": body.lat,
                    "lon": body.lon,
                    "directory": body.directory,
                    "language": body.language,
                },
            )
        ).scalar_one()
        for key, size, point in saved:
            await db.execute(
                # Only fixed words of our own are added.
                # nosemgrep: avoid-sqlalchemy-text
                text(
                    "SELECT jnn.attach_guest_photo(:key, :hash, :object, 'image/jpeg', :size,"
                    f" {POINT})"
                ),
                {
                    "key": body.key,
                    "hash": mobile_hash,
                    "object": key,
                    "size": size,
                    "lat": point[0] if point else None,
                    "lon": point[1] if point else None,
                },
            )
    return Receipt(ticket_code=code)


class Code(BaseModel):
    ticket_code: str = Field(pattern=r"^JNN-[0-9]{7,12}$")


@router.post("/track")
async def track(body: Code, request: Request, services: ServicesDep) -> Tracking:
    public = services.engines.public
    await services.limit(public, "track-ip", client_ip(request), 60, 60)
    async with session(public) as db:
        row = (
            await db.execute(
                text("SELECT * FROM jnn.track_details(:code)"), {"code": body.ticket_code}
            )
        ).first()
    if row is None:
        raise HTTPException(404, "not_found")
    return Tracking(**row._mapping)


@router.post("/approval/view")
async def approval_view(body: Link, request: Request, services: ServicesDep) -> ApprovalView:
    """Only looks. Opening the link changes nothing."""
    public = services.engines.public
    await services.limit(public, "approval-ip", client_ip(request), 60, 60)
    async with session(public) as db:
        row = (
            await db.execute(
                text("SELECT * FROM jnn.approval_view(:hash)"), {"hash": token_hash(body.token)}
            )
        ).first()
    if row is None:
        raise HTTPException(404, "not_found")
    return ApprovalView(
        ticket_code=row.ticket_code,
        status=row.status,
        category_en=row.category_en,
        category_hi=row.category_hi,
        decided=row.decision is not None or row.status != "PENDING_APPROVAL",
        can_reopen=row.can_reopen,
    )


@router.post("/approval/decide")
async def approval_decide(body: Decision, request: Request, services: ServicesDep) -> Status:
    public = services.engines.public
    await services.limit(public, "approval-ip", client_ip(request), 60, 60)
    if body.approve and body.rating is None:
        raise HTTPException(422, "rating_needed")
    if not body.approve and not body.feedback:
        raise HTTPException(422, "reason_needed")
    async with session(public) as db:
        status = (
            await db.execute(
                text("SELECT jnn.citizen_decide(:hash, :ok, CAST(:rating AS smallint), :feedback)"),
                {
                    "hash": token_hash(body.token),
                    "ok": body.approve,
                    "rating": body.rating,
                    "feedback": body.feedback,
                },
            )
        ).scalar_one()
    return Status(status=status)
