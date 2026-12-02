import secrets
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import text

from app.database import session
from app.security import check_password, clean_mobile, new_token, token_hash
from app.services import Services, ServicesDep, UserDep, client_ip

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
COOKIE = "jnn_refresh"
COOKIE_PATH = "/api/v1/auth"
Purpose = Literal["LOGIN", "TRACK", "ERASE"]


class PasswordLogin(BaseModel):
    login: str = Field(min_length=3, max_length=200)
    password: SecretStr = Field(min_length=8, max_length=200)


class CodeRequest(BaseModel):
    mobile: str = Field(max_length=20)
    purpose: Purpose


class CodeCheck(BaseModel):
    mobile: str = Field(max_length=20)
    code: str = Field(pattern=r"^[0-9]{6}$")


class AccessToken(BaseModel):
    access_token: str


class PrivacyRequest(CodeCheck):
    action: Literal["LEAVE_DIRECTORY", "ERASE", "ERASE_NOW"]


class PrivacyAnswer(BaseModel):
    status: Literal["DONE", "REQUESTED", "NOTHING_SAVED"]


class Sent(BaseModel):
    sent: bool = True


class Me(BaseModel):
    id: UUID
    role: str
    full_name: str
    ward_no: int | None


class MyTicket(BaseModel):
    ticket_code: str
    status: str


def mobile_or_422(value: str) -> str:
    mobile = clean_mobile(value)
    if mobile is None:
        raise HTTPException(422, "bad_mobile")
    return mobile


def set_cookie(services: Services, response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=7 * 24 * 3600,
        path=COOKIE_PATH,
        httponly=True,
        secure=services.settings.environment == "production",
        samesite="strict",
    )


async def start_session(services: Services, response: Response, user: UUID) -> AccessToken:
    token = new_token()
    async with session(services.engines.auth) as db:
        await db.execute(
            text("SELECT jnn.session_create(:user, :hash)"),
            {"user": user, "hash": token_hash(token)},
        )
    set_cookie(services, response, token)
    return AccessToken(access_token=services.vault.access_token(user))


@router.post("/password")
async def password_login(
    body: PasswordLogin, request: Request, response: Response, services: ServicesDep
) -> AccessToken:
    auth = services.engines.auth
    login = clean_mobile(body.login) or body.login.strip().lower()
    await services.limit(auth, "login-ip", client_ip(request), 30, 900)
    await services.limit(auth, "login", login, 10, 900)
    async with session(auth) as db:
        row = (
            await db.execute(text("SELECT * FROM jnn.auth_find(:login)"), {"login": login})
        ).first()
    saved = row.password_hash if row else None
    ok = await run_in_threadpool(check_password, saved, body.password.get_secret_value())
    if row is None or not ok:
        raise HTTPException(401, "wrong_login")
    return await start_session(services, response, row.id)


def code_hash(services: Services, mobile: str, purpose: str, code: str) -> bytes:
    return services.vault.keyed_hash(f"otp:{purpose}", f"{mobile}:{code}")


@router.post("/code")
async def send_code(body: CodeRequest, request: Request, services: ServicesDep) -> Sent:
    """Always gives the same answer, so nobody can find out which numbers are known."""
    if services.sender is None:
        raise HTTPException(503, "sms_not_available")
    auth = services.engines.auth
    mobile = mobile_or_422(body.mobile)
    await services.limit(auth, "code-ip", client_ip(request), 20, 900)
    code = f"{secrets.randbelow(1_000_000):06d}"
    async with session(auth) as db:
        row = (
            await db.execute(text("SELECT * FROM jnn.auth_find(:login)"), {"login": mobile})
        ).first()
        made = (
            await db.execute(
                text("SELECT jnn.otp_create(:mobile, :purpose, :code)"),
                {
                    "mobile": services.vault.keyed_hash("mobile", mobile),
                    "purpose": body.purpose,
                    "code": code_hash(services, mobile, body.purpose, code),
                },
            )
        ).scalar()
    if made is None:
        raise HTTPException(429, "too_many_tries")
    if body.purpose in ("TRACK", "ERASE") or (
        row is not None and row.role in ("PARSHAD", "WORKER")
    ):
        await services.sender.send(mobile, code)
    return Sent()


async def code_is_right(
    services: Services, request: Request, body: CodeCheck, purpose: Purpose
) -> str:
    auth = services.engines.auth
    mobile = mobile_or_422(body.mobile)
    await services.limit(auth, "check-ip", client_ip(request), 40, 900)
    async with session(auth) as db:
        ok = (
            await db.execute(
                text("SELECT jnn.otp_check(:mobile, :purpose, :code)"),
                {
                    "mobile": services.vault.keyed_hash("mobile", mobile),
                    "purpose": purpose,
                    "code": code_hash(services, mobile, purpose, body.code),
                },
            )
        ).scalar()
    if not ok:
        raise HTTPException(401, "wrong_code")
    return mobile


@router.post("/code/login")
async def code_login(
    body: CodeCheck, request: Request, response: Response, services: ServicesDep
) -> AccessToken:
    """Parshads and workers. Admins must use a password."""
    mobile = await code_is_right(services, request, body, "LOGIN")
    async with session(services.engines.auth) as db:
        row = (
            await db.execute(text("SELECT * FROM jnn.auth_find(:login)"), {"login": mobile})
        ).first()
    if row is None or row.role not in ("PARSHAD", "WORKER"):
        raise HTTPException(401, "wrong_code")
    return await start_session(services, response, row.id)


@router.post("/code/tickets")
async def my_tickets(body: CodeCheck, request: Request, services: ServicesDep) -> list[MyTicket]:
    """A citizen sees their own complaint numbers after a correct code."""
    mobile = await code_is_right(services, request, body, "TRACK")
    async with session(services.engines.auth) as db:
        rows = await db.execute(
            text("SELECT * FROM jnn.tickets_of_mobile(:mobile)"),
            {"mobile": services.vault.keyed_hash("mobile", mobile)},
        )
        return [MyTicket(ticket_code=r.ticket_code, status=r.status) for r in rows]


@router.post("/code/privacy")
async def privacy(body: PrivacyRequest, request: Request, services: ServicesDep) -> PrivacyAnswer:
    """A citizen leaves the contact list, or asks for their details to be deleted."""
    mobile = await code_is_right(services, request, body, "ERASE")
    values: dict[str, object] = {"mobile": services.vault.keyed_hash("mobile", mobile)}
    if body.action == "LEAVE_DIRECTORY":
        query = "SELECT jnn.privacy_leave_directory(:mobile)"
    else:
        query = "SELECT jnn.privacy_ask_erase(:mobile, :now)"
        values["now"] = body.action == "ERASE_NOW"
    async with session(services.engines.auth) as db:
        known = (await db.execute(text(query), values)).scalar()
    if not known:
        return PrivacyAnswer(status="NOTHING_SAVED")
    return PrivacyAnswer(status="DONE" if body.action == "LEAVE_DIRECTORY" else "REQUESTED")


@router.post("/refresh")
async def refresh(
    response: Response,
    services: ServicesDep,
    jnn_refresh: Annotated[str | None, Cookie()] = None,
) -> AccessToken:
    if not jnn_refresh:
        raise HTTPException(401, "login_needed")
    token = new_token()
    async with session(services.engines.auth) as db:
        user = (
            await db.execute(
                text("SELECT jnn.session_rotate(:old, :new)"),
                {"old": token_hash(jnn_refresh), "new": token_hash(token)},
            )
        ).scalar()
    if user is None:
        raise HTTPException(401, "login_needed")
    set_cookie(services, response, token)
    return AccessToken(access_token=services.vault.access_token(user))


@router.post("/logout", status_code=204)
async def logout(
    response: Response,
    services: ServicesDep,
    jnn_refresh: Annotated[str | None, Cookie()] = None,
) -> None:
    if jnn_refresh:
        async with session(services.engines.auth) as db:
            await db.execute(
                text("SELECT jnn.session_end(:hash)"), {"hash": token_hash(jnn_refresh)}
            )
    response.delete_cookie(COOKIE, path=COOKIE_PATH)


@router.get("/me")
async def me(user: UserDep, services: ServicesDep) -> Me:
    async with session(services.engines.app, user) as db:
        row = (
            await db.execute(
                text(
                    "SELECT u.id, u.role, u.full_name, w.ward_no FROM jnn.users u"
                    " LEFT JOIN jnn.wards w ON w.id = jnn.ctx_ward()"
                    " WHERE u.id = jnn.ctx_user() AND u.is_active"
                )
            )
        ).first()
    if row is None:
        raise HTTPException(401, "login_needed")
    return Me(id=row.id, role=row.role, full_name=row.full_name, ward_no=row.ward_no)
