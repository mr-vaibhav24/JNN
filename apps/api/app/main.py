import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

from app.config import Settings
from app.database import UnsafeAccountError, make_engines
from app.photos import S3Storage, Storage
from app.routes import (
    auth,
    callbacks,
    chat,
    city,
    companies,
    moves,
    neha,
    office,
    public,
    recordings,
    retention,
    staff,
    surveys,
    workspace,
)
from app.security import Vault
from app.senders import SmsCodes, make_client, make_sms
from app.services import CodeSender, LogSender, Services

log = logging.getLogger("uvicorn.error")
MAX_BODY = 16 * 1024 * 1024  # three photos and the form

# Messages raised by the database functions, and the answer the website gets.
DB_ERRORS = {
    "not allowed": (403, "not_allowed"),
    "row-level security": (403, "not_allowed"),
    "wrong status": (409, "wrong_status"),
    "after photo needed": (409, "after_photo_needed"),
    "move already requested": (409, "already_requested"),
    "no open request": (409, "wrong_status"),
    "cannot merge": (409, "cannot_merge"),
    "reason needed": (422, "reason_needed"),
    "invalid link": (404, "not_found"),
    "link already used": (409, "link_used"),
    "key already used": (409, "key_used"),
    "ward is not current": (422, "bad_ward"),
    "bad category": (422, "bad_category"),
    "worker is not in this ward": (422, "bad_worker"),
    "phone already used": (409, "phone_used"),
    "bad sub-category": (422, "bad_category"),
    "conflicting key value violates exclusion": (409, "wrong_status"),
    "survey is closed": (404, "not_found"),
    "bad time limit": (422, "bad_time"),
    "bad day": (422, "bad_day"),
    "too many holidays": (422, "bad_day"),
    "too many photos": (422, "too_many_photos"),
}


def create_app(
    settings: Settings, storage: Storage | None = None, sender: CodeSender | None = None
) -> FastAPI:
    engines = make_engines(settings)
    services = None
    client = make_client()
    if engines is not None:
        if sender is None and (sms := make_sms(settings, client)):
            sender = SmsCodes(sms)
        if storage is None and settings.s3_endpoint:
            storage = S3Storage(settings)
        if sender is None and settings.environment != "production":
            sender = LogSender()
        services = Services(settings, engines, Vault(settings), storage, sender)
    elif settings.environment == "production":
        log.warning("no database is set up")

    hub = chat.Hub()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if engines is not None:
            try:
                await engines.check()
            except UnsafeAccountError:
                await engines.close()
                raise  # never run with a too-powerful account
            except Exception:
                # The database may start later. /ready checks the accounts again.
                log.warning("the database is not ready yet")
        live = asyncio.create_task(hub.listen(engines.app.url)) if engines else None
        yield
        if live is not None:
            live.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await live
        await client.aclose()
        if engines is not None:
            await engines.close()

    # API docs are hidden in production.
    is_production = settings.environment == "production"
    application = FastAPI(
        title="JNN core API",
        version="0.1.0",
        docs_url=None if is_production else "/docs",
        redoc_url=None,
        openapi_url=None if is_production else "/openapi.json",
        lifespan=lifespan,
    )
    application.state.services = services
    application.state.hub = hub

    @application.middleware("http")
    async def limits(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        length = request.headers.get("content-length")
        if "transfer-encoding" in request.headers and length is None:
            return JSONResponse({"detail": "length_needed"}, 411)
        if length and (not length.isdigit() or int(length) > MAX_BODY):
            return JSONResponse({"detail": "too_big"}, 413)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @application.exception_handler(DBAPIError)
    async def database_error(_: Request, error: DBAPIError) -> JSONResponse:
        message = str(error.orig)
        for part, (status, answer) in DB_ERRORS.items():
            if part in message:
                return JSONResponse({"detail": answer}, status)
        log.error("database error: %s", type(error.orig).__name__)  # no private data in logs
        return JSONResponse({"detail": "server_error"}, 500)

    application.include_router(auth.router)
    application.include_router(public.router)
    application.include_router(staff.router)
    application.include_router(moves.router)
    application.include_router(retention.router)
    application.include_router(workspace.router)
    application.include_router(city.router)
    application.include_router(office.router)
    application.include_router(chat.router)
    application.include_router(surveys.router)
    application.include_router(callbacks.router)
    application.include_router(neha.router)
    application.include_router(companies.router)
    application.include_router(recordings.router)
    application.include_router(neha.internal)

    @application.get("/health")
    async def health() -> dict[str, str]:
        """The server is running."""
        return {"status": "ok"}

    @application.get("/ready")
    async def ready(response: Response) -> dict[str, str]:
        """The server is running and its database accounts are correct."""
        if engines is not None:
            try:
                await engines.check()
                return {"status": "ok"}
            except Exception:
                log.warning("database check failed")
        response.status_code = 503
        return {"status": "not_ready"}

    return application


app = create_app(Settings())
