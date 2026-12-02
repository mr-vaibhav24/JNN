"""What every route needs: database, keys, photo storage and the code sender."""

import logging
from dataclasses import dataclass
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings
from app.database import Engines, session
from app.photos import MAX_BYTES, BadPhotoError, Point, Storage, clean_photo, object_key
from app.security import Vault

log = logging.getLogger("uvicorn.error")


class CodeSender(Protocol):
    async def send(self, mobile: str, code: str) -> None: ...


class LogSender:
    """Developer PC only: shows the code in the server window. Real SMS comes with JNN-024."""

    async def send(self, mobile: str, code: str) -> None:
        log.warning("TEST ONLY: login code for number ending %s is %s", mobile[-4:], code)


@dataclass(frozen=True)
class Services:
    settings: Settings
    engines: Engines
    vault: Vault
    storage: Storage | None
    sender: CodeSender | None

    async def limit(self, engine: AsyncEngine, kind: str, value: str, most: int, secs: int) -> None:
        """Saved at once, so a failed request also counts."""
        key = self.vault.keyed_hash(f"rate:{kind}", value).hex()
        async with session(engine) as db:
            allowed = (
                await db.execute(
                    text("SELECT jnn.rate_hit(:key, :most, :secs)"),
                    {"key": key, "most": most, "secs": secs},
                )
            ).scalar()
        if not allowed:
            raise HTTPException(429, "too_many_tries")

    async def save_photo(
        self, folder: str, owner: bytes, data: bytes
    ) -> tuple[str, int, Point | None]:
        if self.storage is None:
            raise HTTPException(503, "photos_not_available")
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "photo_too_big")
        try:
            clean, point = await run_in_threadpool(clean_photo, data)
        except BadPhotoError:
            raise HTTPException(422, "bad_photo") from None
        key = object_key(folder, owner, clean)
        try:
            await run_in_threadpool(self.storage.save, key, clean)
        except Exception:
            log.exception("photo storage failed")
            raise HTTPException(503, "photos_not_available") from None
        return key, len(clean), point


def get_services(request: Request) -> Services:
    services: Services | None = request.app.state.services
    if services is None:
        raise HTTPException(503, "not_ready")
    return services


ServicesDep = Annotated[Services, Depends(get_services)]
_bearer = HTTPBearer(auto_error=False)


def current_user(
    services: ServicesDep,
    login: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> UUID:
    user = services.vault.read_access_token(login.credentials) if login else None
    if user is None:
        raise HTTPException(401, "login_needed")
    return user


UserDep = Annotated[UUID, Depends(current_user)]


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
