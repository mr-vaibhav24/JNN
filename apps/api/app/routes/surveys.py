"""Surveys: staff make them, anybody answers them, staff see the counts."""

import json
import re
from collections import Counter
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Path, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text

from app.database import session
from app.privacy import CONSENT_VERSION
from app.routes.auth import mobile_or_422
from app.routes.public import Status, words
from app.routes.workspace import audit, manager
from app.services import ServicesDep, UserDep, client_ip

router = APIRouter(prefix="/api/v1", tags=["surveys"])
Slug = Annotated[str, Path(pattern=r"^[a-z0-9-]{3,60}$")]
Answer = str | int


class Question(BaseModel):
    id: str = Field(pattern=r"^q[0-9]{1,2}$")
    kind: Literal["CHOICE", "RATING", "TEXT"]
    text_en: Annotated[str, words(3, 300)]
    text_hi: Annotated[str, words(3, 300)]
    choices: list[Annotated[str, words(1, 100)]] = Field(default=[], max_length=10)
    required: bool = True

    @model_validator(mode="after")
    def choices_fit(self) -> "Question":
        if (self.kind == "CHOICE") != (len(set(self.choices)) >= 2):
            raise ValueError("only a choice question has choices, at least two")
        return self


class NewSurvey(BaseModel):
    title: Annotated[str, words(3, 150)]
    questions: list[Question] = Field(min_length=1, max_length=20)
    opens_at: datetime
    closes_at: datetime
    ward_id: int | None = Field(default=None, gt=0, lt=2**31)
    zone_id: int | None = Field(default=None, gt=0, lt=1000)

    @model_validator(mode="after")
    def sensible(self) -> "NewSurvey":
        if self.opens_at.tzinfo is None or self.closes_at.tzinfo is None:
            raise ValueError("times need a time zone")
        if self.opens_at >= self.closes_at or (self.ward_id and self.zone_id):
            raise ValueError("bad times or area")
        if len({q.id for q in self.questions}) != len(self.questions):
            raise ValueError("two questions have the same id")
        return self


class Survey(BaseModel):
    id: UUID
    slug: str
    title: str
    ward_no: int | None
    zone: str | None
    opens_at: datetime
    closes_at: datetime
    closed_at: datetime | None
    answers: int


class Made(BaseModel):
    id: UUID
    slug: str


class PublicSurvey(BaseModel):
    title: str
    questions: list[Question]
    ward_id: int | None
    zone_id: int | None


class SurveyWard(BaseModel):
    id: int
    ward_no: int
    name: str


class SurveyPage(PublicSurvey):
    wards: list[SurveyWard]


class Contact(BaseModel):
    name: Annotated[str, words(2, 100)]
    mobile: Annotated[str, words(10, 20)]
    colony: Annotated[str, words(0, 100)] | None = None
    consent: Literal[True]


class Response(BaseModel):
    ward_id: int = Field(gt=0, lt=2**31)
    answers: dict[str, Answer] = Field(max_length=20)
    contact: Contact | None = None
    language: Literal["en", "hi"]


class Result(BaseModel):
    question: Question
    total: int
    counts: dict[str, int]
    average: float | None
    words: list[str]


class Results(BaseModel):
    title: str
    answers: int
    results: list[Result]


def check_answers(questions: list[Question], answers: dict[str, Answer]) -> dict[str, Answer]:
    """Keeps only good answers to real questions. Anything else is refused."""
    if set(answers) - {q.id for q in questions}:
        raise HTTPException(422, "bad_answers")
    good: dict[str, Answer] = {}
    for q in questions:
        value = answers.get(q.id)
        if isinstance(value, str):
            value = value.strip()
        if value is None or value == "":
            if q.required:
                raise HTTPException(422, "bad_answers")
            continue
        ok = (
            (q.kind == "CHOICE" and value in q.choices)
            or (q.kind == "RATING" and type(value) is int and 1 <= value <= 5)
            or (q.kind == "TEXT" and isinstance(value, str) and len(value) <= 1000)
        )
        if not ok:
            raise HTTPException(422, "bad_answers")
        good[q.id] = value
    return good


def count(question: Question, values: list[Answer]) -> Result:
    numbers = [v for v in values if isinstance(v, int)]
    return Result(
        question=question,
        total=len(values),
        counts={} if question.kind == "TEXT" else dict(Counter(str(v) for v in values)),
        average=round(sum(numbers) / len(numbers), 2) if numbers else None,
        words=[str(v) for v in values[:100]] if question.kind == "TEXT" else [],
    )


def slug_for(title: str, unique: UUID) -> str:
    plain = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "survey"
    return f"{plain}-{unique.hex[:8]}"


def read_questions(saved: Any) -> list[Question]:
    found = json.loads(saved) if isinstance(saved, str) else saved
    return [Question.model_validate(q) for q in found]


# ---------- staff ----------
@router.get("/staff/surveys")
async def surveys(user: UserDep, services: ServicesDep) -> list[Survey]:
    async with session(services.engines.app, user) as db:
        await manager(db)
        rows = await db.execute(
            text(
                "SELECT s.id, s.slug, s.title, w.ward_no, z.name AS zone, s.opens_at, s.closes_at,"
                " s.closed_at, (SELECT count(*) FROM jnn.survey_responses r"
                "   WHERE r.survey_id = s.id) AS answers"
                " FROM jnn.surveys s LEFT JOIN jnn.wards w ON w.id = s.ward_id"
                " LEFT JOIN jnn.zones z ON z.id = s.zone_id ORDER BY s.opens_at DESC LIMIT 200"
            )
        )
        return [Survey(**r._mapping) for r in rows]


@router.post("/staff/surveys", status_code=201)
async def make(body: NewSurvey, user: UserDep, services: ServicesDep) -> Made:
    async with session(services.engines.app, user) as db:
        parshad = await manager(db) == "PARSHAD"
        if parshad and body.zone_id:
            raise HTTPException(403, "not_allowed")
        row = (
            await db.execute(text("SELECT gen_random_uuid() AS id, jnn.ctx_ward() AS ward"))
        ).one()
        slug = slug_for(body.title, row.id)
        await db.execute(
            text(
                "INSERT INTO jnn.surveys"
                "(id, slug, title, ward_id, zone_id, questions, opens_at, closes_at, created_by)"
                " VALUES (:id, :slug, :title, :ward, :zone, CAST(:questions AS jsonb),"
                " :opens, :closes, jnn.ctx_user())"
            ),
            {
                "id": row.id,
                "slug": slug,
                "title": body.title,
                "ward": row.ward if parshad else body.ward_id,
                "zone": body.zone_id,
                "questions": json.dumps([q.model_dump() for q in body.questions]),
                "opens": body.opens_at,
                "closes": body.closes_at,
            },
        )
        await audit(db, "SURVEY_MADE", "survey", str(row.id))
    return Made(id=row.id, slug=slug)


@router.post("/staff/surveys/{survey}/close")
async def close(survey: UUID, user: UserDep, services: ServicesDep) -> Status:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.survey_close(:id)"), {"id": survey})
    return Status(status="OK")


@router.get("/staff/surveys/{survey}/results")
async def results(survey: UUID, user: UserDep, services: ServicesDep) -> Results:
    """Counts only. Who gave an answer is never shown."""
    async with session(services.engines.app, user) as db:
        await manager(db)
        row = (
            await db.execute(
                text("SELECT title, questions FROM jnn.surveys WHERE id = :id"), {"id": survey}
            )
        ).first()
        if row is None:
            raise HTTPException(404, "not_found")
        saved = await db.execute(
            text(
                "SELECT answers FROM jnn.survey_responses WHERE survey_id = :id"
                " ORDER BY created_at DESC LIMIT 100000"
            ),
            {"id": survey},
        )
        answers = [json.loads(a) if isinstance(a, str) else a for (a,) in saved]
    questions = read_questions(row.questions)
    return Results(
        title=row.title,
        answers=len(answers),
        results=[count(q, [a[q.id] for a in answers if q.id in a]) for q in questions],
    )


# ---------- for everyone ----------
@router.get("/public/surveys/{slug}")
async def show(slug: Slug, request: Request, services: ServicesDep) -> SurveyPage:
    public = services.engines.public
    await services.limit(public, "survey-ip", client_ip(request), 120, 60)
    async with session(public) as db:
        row = (
            await db.execute(
                text(
                    "SELECT title, questions, ward_id, zone_id FROM jnn.surveys WHERE slug = :slug"
                ),
                {"slug": slug},
            )
        ).first()
        if row is None:
            raise HTTPException(404, "not_found")
        wards = await db.execute(
            text(
                "SELECT w.id, w.ward_no, w.name FROM jnn.wards w"
                " JOIN jnn.delimitations d ON d.id = w.delimitation_id"
                " WHERE d.valid_during @> jnn.today_ist()"
                " AND (CAST(:ward AS int) IS NULL OR w.id = :ward)"
                " AND (CAST(:zone AS int) IS NULL OR w.zone_id = :zone) ORDER BY w.ward_no"
            ),
            {"ward": row.ward_id, "zone": row.zone_id},
        )
        return SurveyPage(
            title=row.title,
            questions=read_questions(row.questions),
            ward_id=row.ward_id,
            zone_id=row.zone_id,
            wards=[SurveyWard(**w._mapping) for w in wards],
        )


@router.post("/public/surveys/{slug}", status_code=201)
async def answer(slug: Slug, body: Response, request: Request, services: ServicesDep) -> Status:
    public = services.engines.public
    await services.limit(public, "survey-answer-ip", client_ip(request), 30, 3600)
    contact, mobile = body.contact, None
    if contact:
        mobile = mobile_or_422(contact.mobile)
        await services.limit(public, "survey-mobile", mobile, 10, 3600)
    async with session(public) as db:
        questions = (
            await db.execute(
                text("SELECT questions FROM jnn.surveys WHERE slug = :slug"), {"slug": slug}
            )
        ).scalar()
        if questions is None:
            raise HTTPException(404, "not_found")
        good = check_answers(read_questions(questions), body.answers)
        await db.execute(
            text(
                "SELECT jnn.survey_answer(:slug, :ward, CAST(:answers AS jsonb), :name, :enc,"
                " :hash, :colony, :consent, :language)"
            ),
            {
                "consent": CONSENT_VERSION,
                "slug": slug,
                "ward": body.ward_id,
                "answers": json.dumps(good),
                "name": contact.name if contact else None,
                "enc": services.vault.encrypt(mobile) if mobile else None,
                "hash": services.vault.keyed_hash("mobile", mobile) if mobile else None,
                "colony": contact.colony if contact else None,
                "language": body.language,
            },
        )
    return Status(status="OK")
