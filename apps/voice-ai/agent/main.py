"""Neha's service: one live connection for each call.

The page sends {"type":"start",...} first, then {"type":"text","words":"..."} or raw sound.
The service answers with {"type":"say"|"card"|"heard"|"stop"|"end", ...}
and, with a voice, raw sound.
"""

import asyncio
import contextlib
import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated, Any, Literal

import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, SecretStr, TypeAdapter, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from agent.hindi import CATEGORY_WORDS
from agent.llm import ModelServer
from agent.neha import Brain, Conversation, FreeTalk, Guided, Model
from agent.tools import Core, CoreError, HttpCore, Language
from agent.turns import Ears, Turns, Voice

log = logging.getLogger("uvicorn.error")
MOST_SECONDS = 600
START_SECONDS = 15
MOST_SOUND = 32_000  # bytes in one message: one second


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JNN_", env_file="../../.env", extra="ignore")

    allowed_origins: list[str] = []
    core_url: str = "http://127.0.0.1:8000"
    neha_key: SecretStr | None = None
    neha_most_calls: int = Field(default=50, ge=1, le=1000)  # measured with scripts/neha_load.py
    llm_url: str = ""
    llm_model: str = ""
    llm_key: SecretStr | None = None


class Start(BaseModel):
    type: Literal["start"]
    consent: Literal[True]  # the complaint details may be used
    recording: bool
    training: bool
    language: Language


class Text(BaseModel):
    type: Literal["text"]
    words: str = Field(max_length=2000)


class Stop(BaseModel):
    type: Literal["stop"]


MESSAGE: TypeAdapter[Text | Stop] = TypeAdapter(Annotated[Text | Stop, Field(discriminator="type")])


class Service:
    def __init__(
        self,
        core: Core | None,
        model: Model | None = None,
        ears: Ears | None = None,
        voice: Voice | None = None,
        origins: list[str] | None = None,
        most_calls: int = 50,
    ) -> None:
        self.core, self.model, self.ears, self.voice = core, model, ears, voice
        self.origins = origins or []
        self.most_calls = most_calls
        self.calls = 0

    def brain(self) -> Brain:
        if self.model is None:
            return Guided()
        return FreeTalk(self.model, {code: code.lower() for code in CATEGORY_WORDS})


class Call:
    """One call. Turns are handled one after another; new speech stops Neha's voice."""

    def __init__(self, socket: WebSocket, service: Service, talk: Conversation) -> None:
        self._socket, self._service, self._talk = socket, service, talk
        self._turns = Turns()
        self._work: asyncio.Queue[str | bytes] = asyncio.Queue(20)
        self._speaking: asyncio.Task[None] | None = None

    async def say(self, words: str) -> None:
        await self._socket.send_json({"type": "say", "words": words})
        await self._socket.send_json({"type": "card", **asdict(self._talk.card)})
        if self._service.voice is not None:
            await self._quiet()
            self._speaking = asyncio.create_task(self._speak(words))

    async def _speak(self, words: str) -> None:
        if self._service.voice is not None:
            sound = await self._service.voice.speak(words)
            for at in range(0, len(sound), MOST_SOUND):
                await self._socket.send_bytes(sound[at : at + MOST_SOUND])

    async def _quiet(self) -> None:
        if self._speaking is not None:
            self._speaking.cancel()
            await asyncio.gather(self._speaking, return_exceptions=True)
            self._speaking = None

    async def listen(self) -> None:
        """Reads what the page sends, until it stops."""
        while True:
            message = await self._socket.receive()
            if message["type"] == "websocket.disconnect":
                return
            if sound := message.get("bytes"):
                if self._service.ears is None or len(sound) > MOST_SOUND:
                    continue
                before = self._turns.speaking
                done = self._turns.add(sound)
                if self._turns.speaking and not before:  # the caller interrupts
                    await self._quiet()
                    await self._socket.send_json({"type": "stop"})
                for turn in done:
                    self._put(turn)
                continue
            try:
                got = MESSAGE.validate_json(message.get("text") or "")
            except ValidationError:
                continue
            if isinstance(got, Stop):
                return
            self._put(got.words)

    def _put(self, item: str | bytes) -> None:
        with contextlib.suppress(asyncio.QueueFull):
            self._work.put_nowait(item)

    async def answer(self) -> None:
        while True:
            item = await self._work.get()
            if isinstance(item, bytes):
                if self._service.ears is None:
                    continue
                item = await self._service.ears.hear(item)
                await self._socket.send_json({"type": "heard", "words": item})
            await self.say(await self._talk.hear(item))
            if self._talk.over:
                return

    async def close(self) -> None:
        await self._quiet()


async def run_call(socket: WebSocket, service: Service) -> None:
    await socket.accept()
    if socket.headers.get("origin") not in service.origins:
        await socket.close(4403)
        return
    if service.core is None or service.calls >= service.most_calls:
        await socket.close(1013)
        return
    service.calls += 1
    try:
        try:
            first = await asyncio.wait_for(socket.receive_text(), START_SECONDS)
            start = Start.model_validate_json(first)
        except (ValidationError, TimeoutError, KeyError):
            await socket.close(4400)
            return
        ip = socket.client.host if socket.client else "unknown"
        try:
            call = await service.core.start(ip, start.recording, start.training)
        except CoreError as error:
            await socket.close(4429 if str(error) == "429" else 1013)
            return
        await _talk(
            socket, service, Conversation(service.core, call, start.language, service.brain())
        )
    except WebSocketDisconnect:
        return
    finally:
        service.calls -= 1


async def _talk(socket: WebSocket, service: Service, talk: Conversation) -> None:
    core = service.core
    if core is None:
        return
    began = time.monotonic()
    call = Call(socket, service, talk)
    try:
        await socket.send_json({"type": "ready", "sound": service.ears is not None})
        await call.say(talk.hello())
        tasks = [asyncio.create_task(call.listen()), asyncio.create_task(call.answer())]
        try:
            done, _ = await asyncio.wait(
                tasks, timeout=MOST_SECONDS, return_when=asyncio.FIRST_COMPLETED
            )
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        for task in done:
            error = task.exception()
            if error is not None:
                log.warning("a call broke: %s", type(error).__name__)
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await socket.send_json({"type": "end"})
            await socket.close()
    finally:
        await call.close()
        seconds = int(time.monotonic() - began)
        try:
            await core.finish(talk.call, talk.card.code, talk.transcript(), seconds)
        except CoreError as error:
            log.warning("a call was not saved: %s", error)


def create_app(service: Service | None = None) -> FastAPI:
    settings = Settings()
    client = httpx.AsyncClient(timeout=20, follow_redirects=False, trust_env=False)
    if service is None:
        key = settings.neha_key.get_secret_value() if settings.neha_key else ""
        core = HttpCore(client, settings.core_url.rstrip("/"), key) if key else None
        model = None
        if settings.llm_url and settings.llm_model:
            llm_key = settings.llm_key.get_secret_value() if settings.llm_key else ""
            model = ModelServer(client, settings.llm_url, settings.llm_model, llm_key)
        # Speech in and out come with JNN-029. Until then callers type.
        service = Service(
            core, model, origins=settings.allowed_origins, most_calls=settings.neha_most_calls
        )
    running = service

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await client.aclose()

    application = FastAPI(
        title="Neha voice service",
        version="0.2.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    @application.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok"}

    @application.websocket("/voice/call")
    async def call(socket: WebSocket) -> None:
        await run_call(socket, running)

    return application


app = create_app()
