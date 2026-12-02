import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.database import UnsafeAccountError, make_engines

log = logging.getLogger(__name__)


def create_app(settings: Settings) -> FastAPI:
    engines = make_engines(settings)
    if engines is None and settings.environment == "production":
        log.warning("no database is set up")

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
        yield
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
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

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
