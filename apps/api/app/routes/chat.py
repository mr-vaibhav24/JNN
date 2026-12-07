"""Staff chat. Messages are read and written over normal requests.

The live connection carries only the id of a chat that has news, never any words.
"""

import asyncio
import contextlib
import logging
import uuid
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

import asyncpg  # type: ignore[import-untyped]
from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import session
from app.routes.public import words
from app.services import Services, ServicesDep, UserDep

router = APIRouter(prefix="/api/v1/staff/chat", tags=["chat"])
log = logging.getLogger("uvicorn.error")
LOGIN_SECONDS = 10
LIVE_SECONDS = 14 * 60  # shorter than the login token, so a removed person cannot stay
MOST_PER_PERSON = 5
VOICE_BYTES = 2 * 1024 * 1024  # two minutes of speech is far less


def voice_kind(data: bytes) -> str | None:
    """What browsers record. The file's first bytes say what it is, not its name."""
    if data.startswith(bytes.fromhex("1a45dfa3")):
        return "webm"
    if data.startswith(b"OggS"):
        return "ogg"
    if data[4:8] == b"ftyp":
        return "m4a"
    return None


VOICE_TYPES = {"webm": "audio/webm", "ogg": "audio/ogg", "m4a": "audio/mp4"}


class Person(BaseModel):
    id: UUID
    name: str
    role: str
    ward_no: int | None


class Thread(BaseModel):
    id: UUID
    kind: str
    title: str
    can_post: bool
    last_at: datetime
    last_id: int
    unread: int


class Message(BaseModel):
    id: int
    sender: str
    mine: bool
    body: str
    at: datetime
    voice_seconds: int | None = None


class NewMessage(BaseModel):
    body: Annotated[str, words(1, 4000)]


class Notice(NewMessage):
    title: Annotated[str, words(3, 100)]
    audience: Literal["PARSHAD", "WORKER", "ALL"]


class Read(BaseModel):
    to: int


class ThreadId(BaseModel):
    id: UUID


class MessageId(BaseModel):
    id: int


async def one(db: AsyncSession, query: str, values: dict[str, Any]) -> Any:
    return (await db.execute(text(query), values)).scalar_one()


async def post_limit(services: Services, user: UUID) -> None:
    await services.limit(services.engines.auth, "chat", str(user), 60, 60)


@router.get("/people")
async def people(user: UserDep, services: ServicesDep) -> list[Person]:
    async with session(services.engines.app, user) as db:
        rows = await db.execute(text("SELECT * FROM jnn.chat_people() LIMIT 5000"))
        return [Person(**r._mapping) for r in rows]


@router.get("/threads")
async def threads(user: UserDep, services: ServicesDep) -> list[Thread]:
    async with session(services.engines.app, user) as db:
        rows = await db.execute(text("SELECT * FROM jnn.chat_threads()"))
        return [Thread(**r._mapping) for r in rows]


@router.post("/people/{person}")
async def open_direct(person: UUID, user: UserDep, services: ServicesDep) -> ThreadId:
    async with session(services.engines.app, user) as db:
        return ThreadId(id=await one(db, "SELECT jnn.chat_open(:id)", {"id": person}))


@router.post("/tickets/{ticket}")
async def open_ticket(ticket: UUID, user: UserDep, services: ServicesDep) -> ThreadId:
    async with session(services.engines.app, user) as db:
        return ThreadId(id=await one(db, "SELECT jnn.chat_open_ticket(:id)", {"id": ticket}))


@router.post("/notices", status_code=201)
async def notice(body: Notice, user: UserDep, services: ServicesDep) -> ThreadId:
    await post_limit(services, user)
    async with session(services.engines.app, user) as db:
        query = "SELECT jnn.chat_notice(:title, :body, :audience)"
        return ThreadId(id=await one(db, query, body.model_dump()))


@router.get("/threads/{thread}/messages")
async def messages(
    thread: UUID,
    user: UserDep,
    services: ServicesDep,
    before: Annotated[int | None, Query(gt=0)] = None,
) -> list[Message]:
    async with session(services.engines.app, user) as db:
        rows = await db.execute(
            text("SELECT * FROM jnn.chat_messages(:id, CAST(:before AS bigint))"),
            {"id": thread, "before": before},
        )
        return [Message(**r._mapping) for r in rows]


@router.post("/threads/{thread}/messages", status_code=201)
async def post(thread: UUID, body: NewMessage, user: UserDep, services: ServicesDep) -> MessageId:
    await post_limit(services, user)
    async with session(services.engines.app, user) as db:
        query = "SELECT jnn.chat_post(:id, :body)"
        return MessageId(id=await one(db, query, {"id": thread, "body": body.body}))


@router.post("/threads/{thread}/voice", status_code=201)
async def post_voice(
    thread: UUID,
    user: UserDep,
    services: ServicesDep,
    seconds: Annotated[int, Form(ge=1, le=120)],
    voice: Annotated[UploadFile, File()],
) -> MessageId:
    """A voice note. Kept like a photo; only people who may read the chat can hear it."""
    await post_limit(services, user)
    if services.storage is None:
        raise HTTPException(503, "voice_not_available")
    data = await voice.read(VOICE_BYTES + 1)
    if len(data) > VOICE_BYTES:
        raise HTTPException(413, "voice_too_big")
    end = voice_kind(data)
    if end is None or len(data) < 100:
        raise HTTPException(422, "bad_voice")
    key = f"voice/{uuid.uuid4()}.{end}"
    try:
        await run_in_threadpool(services.storage.save, key, data)
    except Exception:
        log.exception("voice note storage failed")
        raise HTTPException(503, "voice_not_available") from None
    try:
        async with session(services.engines.app, user) as db:
            query = "SELECT jnn.chat_post_voice(:id, :key, :seconds)"
            values = {"id": thread, "key": key, "seconds": seconds}
            return MessageId(id=await one(db, query, values))
    except BaseException:
        await run_in_threadpool(services.storage.delete, key)  # not allowed: nothing is kept
        raise


@router.get("/messages/{message}/voice")
async def hear_voice(message: int, user: UserDep, services: ServicesDep) -> Response:
    async with session(services.engines.app, user) as db:
        key = (
            await db.execute(text("SELECT jnn.chat_voice(:id)"), {"id": message})
        ).scalar_one_or_none()
    if key is None or services.storage is None:
        raise HTTPException(404, "not_found")
    data = await run_in_threadpool(services.storage.load, key)
    if data is None:
        raise HTTPException(404, "not_found")
    kind = VOICE_TYPES[key.rsplit(".", 1)[1]]
    return Response(data, media_type=kind, headers={"Cache-Control": "private, max-age=3600"})


@router.post("/threads/{thread}/read")
async def read(thread: UUID, body: Read, user: UserDep, services: ServicesDep) -> ThreadId:
    async with session(services.engines.app, user) as db:
        await db.execute(text("SELECT jnn.chat_read(:id, :to)"), {"id": thread, "to": body.to})
    return ThreadId(id=thread)


class Hub:
    """Keeps the open live connections, and hears about news from the database."""

    def __init__(self) -> None:
        self.people: dict[str, set[asyncio.Queue[str]]] = {}

    def heard(self, payload: str) -> None:
        thread, _, who = payload.partition(" ")
        wanted = self.people if who == "*" else who.split(",")
        for person in list(wanted):
            for queue in self.people.get(person, ()):
                with contextlib.suppress(asyncio.QueueFull):  # a slow reader looks again later
                    queue.put_nowait(thread)

    async def listen(self, url: URL) -> None:
        """Runs until the server stops. After a broken connection it starts again."""
        address = url.set(drivername="postgresql").render_as_string(hide_password=False)
        while True:
            connection, lost = None, asyncio.Event()
            try:
                connection = await asyncpg.connect(address)
                connection.add_termination_listener(lambda *_, lost=lost: lost.set())
                await connection.add_listener("jnn_chat", lambda *a: self.heard(str(a[3])))
                await lost.wait()
            except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError) as error:
                log.warning("live chat is not connected: %s", type(error).__name__)
            finally:
                if connection is not None and not connection.is_closed():
                    await connection.close(timeout=5)
            await asyncio.sleep(3)


@router.websocket("/live")
async def live(socket: WebSocket) -> None:
    """The first message must be the login token. Addresses are saved in logs; messages are not."""
    services: Services | None = socket.app.state.services
    hub: Hub = socket.app.state.hub
    await socket.accept()
    if services is None:
        await socket.close(1013)
        return
    try:
        token = await asyncio.wait_for(socket.receive_text(), LOGIN_SECONDS)
    except (TimeoutError, WebSocketDisconnect, KeyError):
        with contextlib.suppress(RuntimeError):
            await socket.close(4401)
        return
    user = services.vault.read_access_token(token)
    if user is not None:
        async with session(services.engines.app, user) as db:
            if (await db.execute(text("SELECT jnn.ctx_role()::text"))).scalar() is None:
                user = None
    if user is None or len(hub.people.get(str(user), ())) >= MOST_PER_PERSON:
        await socket.close(4401)
        return
    queue: asyncio.Queue[str] = asyncio.Queue(100)
    hub.people.setdefault(str(user), set()).add(queue)

    async def send() -> None:
        await socket.send_text("ready")
        while True:
            await socket.send_text(await queue.get())

    async def gone() -> None:
        while True:
            await socket.receive_text()

    tasks = [asyncio.create_task(send()), asyncio.create_task(gone())]
    try:
        await asyncio.wait(tasks, timeout=LIVE_SECONDS, return_when=asyncio.FIRST_COMPLETED)
    finally:
        mine = hub.people[str(user)]  # first, because the waiting below may be stopped
        mine.discard(queue)
        if not mine:
            del hub.people[str(user)]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        with contextlib.suppress(RuntimeError):
            await socket.close()
