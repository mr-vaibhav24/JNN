"""Neha's service: one live connection for each call, from the website or the telephone.

The website sends {"type":"start",...} first, then {"type":"text","words":"..."} or raw sound.
The service answers with {"type":"say"|"card"|"heard"|"stop"|"end", ...}
and, with a voice, raw sound.
"""

import asyncio
import base64
import binascii
import contextlib
import copy
import hmac
import logging
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from functools import partial
from typing import Annotated, Any, Literal

import httpx
from fastapi import FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from agent.companies import Companies
from agent.compare import Comparison
from agent.hindi import phone_number
from agent.line import Heard, Key, Line, PhoneLine, Start, WebLine, phone_start
from agent.llm import ModelServer
from agent.neha import CATEGORIES, Brain, Conversation, FreeTalk, Guided, Model
from agent.record import Recorder
from agent.speech import SpeechError, SpeechServer, sentences
from agent.sure import HIGH, LOW, Limits, Signals
from agent.tools import Company, Core, CoreError, HttpCore, Language
from agent.trial import SHARE, Mode, Trial
from agent.turns import RATE, Ears, Listener, Loudness, Silero, Turns, Voice

log = logging.getLogger("uvicorn.error")
MOST_SECONDS = 600
MOST_AGAIN = 30  # pieces heard again after a call
AGAIN_SECONDS = 120
Second = Literal["off", "after", "live"]
START_SECONDS = 15


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JNN_", env_file="../../.env", extra="ignore")

    allowed_origins: list[str] = []
    core_url: str = "http://127.0.0.1:8000"
    neha_key: SecretStr | None = None
    neha_most_calls: int = Field(default=50, ge=1, le=1000)  # measured with scripts/neha_load.py
    llm_url: str = ""
    llm_model: str = ""
    llm_key: SecretStr | None = None
    # How long Neha waits for one answer from our own model. A computer without a graphics card
    # needs about 30 seconds for a 7B model (too slow for calls, but enough to compare it).
    llm_seconds: float = Field(default=20, gt=0, le=120)
    # Neha's hearing and speaking (apps/speech). Empty means callers type.
    speech_url: str = ""
    speech_key: SecretStr | None = None
    # Neha's natural voice (apps/voice, Indic Parler-TTS), with the same key. Empty: the speech
    # server's own voice (Kokoro).
    voice_url: str = ""
    # How sure Neha must be (JNN-054): below high she reads the detail back, below low she asks
    # again. Change them only after checking them against corrected calls (agent/sure.py).
    sure_high: float = Field(default=HIGH, ge=0, le=1)
    sure_low: float = Field(default=LOW, ge=0, le=1)
    # How many calls a hearing model on trial hears for real (JNN-056). At most 10 of 100.
    trial_share: float = Field(default=SHARE, ge=0, le=0.1)
    # How much the two listeners agree (JNN-053/054); the speech server needs a second listener
    # (JNN_SPEECH_TRIAL). "after": both hear each piece again after the call, only for the check
    # list, so nobody waits. "live": both hear every piece during the call and it goes into the
    # score; each answer waits for the slower one. "off": one listener.
    second_listener: Second = "after"
    vad_model: str = ""  # the Silero file; empty means she listens to loudness only
    # Telephone calls from Exotel. Empty means off. Exotel sends it as a password.
    phone_stream_key: SecretStr | None = None

    @field_validator("second_listener", mode="before")
    @classmethod
    def _old_switch(cls, value: object) -> object:
        """JNN_SECOND_LISTENER was true or false before "after" was added."""
        if isinstance(value, bool) or str(value).lower() in ("true", "false", "1", "0"):
            return "live" if str(value).lower() in ("true", "1") else "off"
        return value


class Service:
    def __init__(
        self,
        core: Core | None,
        model: Model | None = None,
        ears: Ears | None = None,
        voice: Voice | None = None,
        origins: list[str] | None = None,
        most_calls: int = 50,
        listener: Callable[[], Listener] = Loudness,
        phone_key: str = "",
        limits: Limits | None = None,
        trial: Trial | None = None,
        second_listener: Second = "off",
        companies: Companies | None = None,
    ) -> None:
        self.core, self.model, self.ears, self.voice = core, model, ears, voice
        self.companies = companies
        self.second_listener = second_listener
        self.origins = origins or []
        self.most_calls = most_calls
        self.listener = listener
        self.phone_key = phone_key
        self.limits = limits or Limits()
        self.trial = trial or Trial()
        self.calls = 0

    def trial_mode(self, switched_on: bool) -> Mode:
        """Only our own speech server can have a model on trial."""
        return self.trial.mode(switched_on and isinstance(self.ears, SpeechServer))

    def for_call(self, chosen: list[Company]) -> "Service":
        """This call with the outside companies switched on (JNN-069, test site only)."""
        if not chosen or self.companies is None:
            return self
        call = copy.copy(self)
        call.model = self.companies.brain(chosen) or self.model
        call.ears = self.companies.ears(chosen) or self.ears
        call.voice = self.companies.voice(chosen) or self.voice
        if call.ears is not self.ears:
            call.second_listener = "off"  # the second listener belongs to our speech server
        return call

    def brain(self) -> Brain:
        if self.model is None:
            return Guided()
        return FreeTalk(self.model, CATEGORIES)

    @property
    def busy(self) -> bool:
        return self.core is None or self.calls >= self.most_calls


async def listen(
    ears: Ears, sound: bytes, language: Language, trial: bool = False, both: bool = False
) -> tuple[str, Signals | None]:
    """The words, and how sure the ears were, if they can say (JNN-054)."""
    if isinstance(ears, SpeechServer):
        return await ears.listen(sound, language, "trial" if trial else "both" if both else "main")
    return await ears.hear(sound, language), None


class Call:
    """One call. Turns are handled one after another; new speech stops Neha's voice."""

    def __init__(
        self,
        line: Line,
        service: Service,
        talk: Conversation,
        recorder: Recorder | None = None,
        trial: Mode = "off",
    ) -> None:
        self._line, self._service, self._talk = line, service, talk
        self._recorder = recorder
        self._trial = trial
        self._comparing: set[asyncio.Task[None]] = set()
        self._turns = Turns(service.listener())
        self._work: asyncio.Queue[Heard] = asyncio.Queue(20)
        self._speaking: asyncio.Task[None] | None = None
        self._silent_at = 0.0  # when the caller has heard everything
        self._pieces: list[tuple[bytes, int]] = []  # sound and its CALLER line, heard again later

    async def say(self, words: str) -> None:
        await self._line.say(words, self._talk.card)
        if self._service.voice is not None:
            await self._hush()
            self._speaking = asyncio.create_task(self._speak(words))

    async def _speak(self, words: str) -> None:
        voice = self._service.voice
        if voice is None:
            return
        for sentence in sentences(words):
            try:
                sound = await voice.speak(sentence, self._talk.language)
            except SpeechError as error:  # the words are still on the page
                log.warning("Neha could not speak: %s", error)
                return
            self._silent_at = max(self._silent_at, time.monotonic()) + len(sound) / 2 / RATE
            if self._recorder:
                self._recorder.neha(sound)
            await self._line.sound(sound)

    async def _hush(self) -> None:
        if self._speaking is not None:
            self._speaking.cancel()
            await asyncio.gather(self._speaking, return_exceptions=True)
            self._speaking = None

    async def listen(self) -> None:
        """Reads what the caller sends, until the call stops."""
        while (got := await self._line.next()) is not None:
            if not isinstance(got, bytes):
                self._put(got)
                continue
            if self._service.ears is None:
                continue
            if self._recorder:
                self._recorder.caller(got)
            before = self._turns.speaking
            done = self._turns.add(got)
            if self._turns.speaking and not before:  # the caller interrupts
                await self._hush()
                self._silent_at = 0.0
                if self._recorder:
                    self._recorder.quiet()
                await self._line.quiet()
            for turn in done:
                self._put(turn)

    def _put(self, item: Heard) -> None:
        with contextlib.suppress(asyncio.QueueFull):
            self._work.put_nowait(item)

    async def _hear(self, item: Heard) -> str | None:
        """What Neha answers."""
        if isinstance(item, Key):
            return await self._talk.press(item.digit)
        signals, sound = None, None
        if isinstance(item, bytes):
            if self._service.ears is None:
                return None
            try:
                sound = item
                item, signals = await self._listen(self._service.ears, sound)
            except SpeechError as error:
                log.warning("Neha could not hear: %s", error)
                return self._talk.text("again")
            if self._trial == "shadow":
                task = asyncio.create_task(self._compare(sound, item))
                self._comparing.add(task)
                task.add_done_callback(self._comparing.discard)
            if not item.strip():
                return None  # noise, not words
            await self._line.heard(item)
        at = len(self._talk.lines)
        answer = await self._talk.hear(item, signals)
        caller = self._talk.lines[at][0] == "CALLER" if len(self._talk.lines) > at else False
        if sound is not None and caller and self._service.second_listener == "after":
            self._pieces.append((sound, at))
        return answer

    def _no_second(self, error: SpeechError) -> None:
        if "422" in str(error):  # the speech server has no second listener
            self._service.second_listener = "off"
            log.warning("no second listener on the speech server; Neha uses one")

    async def hear_again(self) -> None:
        """After the call, both listeners hear each piece again (JNN-054). How much they agree
        and what the second one heard go to the check list. The caller has hung up."""
        ears, found = self._service.ears, []
        for sound, at in self._pieces[:MOST_AGAIN]:
            if ears is None or self._service.second_listener != "after":
                return
            try:
                _, signals = await listen(ears, sound, self._talk.language, both=True)
            except SpeechError as error:
                self._no_second(error)
                break
            if signals is not None and signals.listeners_agree is not None:
                found.append((at, signals.listeners_agree, signals.second_words))
        for at, agree, second in reversed(found):  # from the end, so the places stay right
            self._talk.heard_again(at, agree, second)

    async def _listen(self, ears: Ears, sound: bytes) -> tuple[str, Signals | None]:
        if self._trial == "live" and not self._service.trial.stopped:
            try:
                return await listen(ears, sound, self._talk.language, trial=True)
            except SpeechError:  # the usual model takes over at once
                self._service.trial.failed += 1
        if self._service.second_listener == "live":
            try:
                return await listen(ears, sound, self._talk.language, both=True)
            except SpeechError as error:  # the usual one alone
                self._no_second(error)
        return await listen(ears, sound, self._talk.language)

    async def _compare(self, sound: bytes, heard: str) -> None:
        """The trial model hears the same piece, only to compare. The caller does not wait."""
        ears = self._service.ears
        if ears is None:
            return
        try:
            tried, _ = await listen(ears, sound, self._talk.language, trial=True)
        except SpeechError:
            self._service.trial.failed += 1
            return
        self._service.trial.compare(heard, tried)

    async def answer(self) -> None:
        while True:
            words = await self._hear(await self._work.get())
            if words is not None:
                await self.say(words)
            if self._talk.over:
                await self._last_words()
                return

    async def _last_words(self) -> None:
        """The line must not close while Neha is still speaking."""
        if self._speaking is not None:
            await asyncio.gather(self._speaking, return_exceptions=True)
            await asyncio.sleep(min(max(self._silent_at - time.monotonic(), 0), 30))

    async def close(self) -> None:
        await self._hush()
        for task in self._comparing:
            task.cancel()
        await asyncio.gather(*self._comparing, return_exceptions=True)


async def web_call(socket: WebSocket, service: Service) -> None:
    await socket.accept()
    if socket.headers.get("origin") not in service.origins:
        await socket.close(4403)
        return
    core = service.core
    if core is None or service.busy:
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
            started = await core.start(ip, start.recording, start.training, "WEBRTC")
        except CoreError as error:
            await socket.close(4429 if str(error) == "429" else 1013)
            return
        this = service.for_call(started.companies)
        talk = Conversation(core, started.id, start.language, this.brain(), limits=this.limits)
        keep = start.recording and this.ears is not None
        recorder = Recorder() if keep else None
        await _talk(WebLine(socket), this, talk, recorder, this.trial_mode(started.trial))
    except WebSocketDisconnect:
        return
    finally:
        service.calls -= 1


def from_exotel(header: str, key: str) -> bool:
    """Exotel sends the name and password of the address that we gave it."""
    try:
        given = base64.b64decode(header.removeprefix("Basic "), validate=True)
    except (binascii.Error, ValueError):
        return False
    return bool(key) and hmac.compare_digest(given, f"exotel:{key}".encode())


async def phone_call(socket: WebSocket, service: Service) -> None:
    """A telephone call. Neha must be able to hear and speak."""
    core = service.core
    if not from_exotel(socket.headers.get("authorization", ""), service.phone_key):
        await socket.close(4403)
        return
    await socket.accept()
    if core is None or service.busy or service.ears is None or service.voice is None:
        await socket.close(1013)
        return
    service.calls += 1
    try:
        try:
            async with asyncio.timeout(START_SECONDS):
                while (message := await socket.receive_json()).get("event") != "start":
                    pass
            start = phone_start(message)
        except (TimeoutError, ValueError, KeyError, TypeError, AttributeError):
            await socket.close(4400)
            return
        number = phone_number(start.caller)
        # A hidden number has no own limit; the limit for all calls still holds.
        who = number or start.call
        try:
            started = await core.start(f"phone:{who}"[:64], False, False, "PSTN")
        except CoreError as error:
            await socket.close(4429 if str(error) == "429" else 1013)
            return
        this = service.for_call(started.companies)
        talk = Conversation(core, started.id, "hi", this.brain(), agreed=False, caller=number)
        talk.limits = this.limits
        talk.channel = "PSTN"
        await _talk(PhoneLine(socket, start), this, talk, None, this.trial_mode(started.trial))
    except WebSocketDisconnect:
        return
    finally:
        service.calls -= 1


async def _talk(
    line: Line,
    service: Service,
    talk: Conversation,
    recorder: Recorder | None,
    trial: Mode = "off",
) -> None:
    began = time.monotonic()
    call = Call(line, service, talk, recorder, trial)
    try:
        await line.ready(service.ears is not None)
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
        await line.end()
    finally:
        await call.close()
        seconds = int(time.monotonic() - began)
        try:
            await asyncio.wait_for(call.hear_again(), AGAIN_SECONDS)
        except Exception as error:  # the call itself must still be saved
            log.warning("the call was not heard again: %s", type(error).__name__)
        await _save(talk, recorder, seconds)


async def _save(talk: Conversation, recorder: Recorder | None, seconds: int) -> None:
    try:
        await talk.core.finish(talk.call, talk.card.code, talk.transcript(), seconds)
        if recorder is not None and talk.card.code:
            sound = await asyncio.to_thread(recorder.pack)
            if sound:
                await talk.core.keep_sound(talk.call, sound)
    except CoreError as error:
        log.warning("a call was not saved: %s", error)
    except Exception as error:  # the call itself went well
        log.warning("the sound of a call was not saved: %s", type(error).__name__)


class TestSound(BaseModel):
    number: int = Field(ge=1, le=10)
    sound: str = Field(max_length=900_000)  # base64 of at most 20 seconds of 16 kHz sound
    said: str | None = Field(default=None, max_length=300)  # what the owner really said


class CompareStart(BaseModel):
    """The companies with a key, from the core server (JNN-069, test site only)."""

    companies: list[Company] = Field(default=[], max_length=10)
    recordings: list[TestSound] = Field(default=[], max_length=10)  # the owner's own voice


def create_app(service: Service | None = None, compare_key: str | None = None) -> FastAPI:
    settings = Settings()
    if compare_key is None:  # the core server's key for Neha, the same in both directions
        compare_key = settings.neha_key.get_secret_value() if settings.neha_key else ""
    client = httpx.AsyncClient(timeout=20, follow_redirects=False, trust_env=False)
    if service is None:
        key = settings.neha_key.get_secret_value() if settings.neha_key else ""
        core = HttpCore(client, settings.core_url.rstrip("/"), key) if key else None
        model = None
        if settings.llm_url and settings.llm_model:
            llm_key = settings.llm_key.get_secret_value() if settings.llm_key else ""
            model = ModelServer(
                client, settings.llm_url, settings.llm_model, llm_key, seconds=settings.llm_seconds
            )
        speech = voice = None  # without them, callers type and read
        if settings.speech_url and settings.speech_key:
            speech = voice = SpeechServer(
                client, settings.speech_url, settings.speech_key.get_secret_value()
            )
            if settings.voice_url:
                voice = SpeechServer(
                    client, settings.voice_url, settings.speech_key.get_secret_value()
                )
        listener: Callable[[], Listener] = Loudness
        if settings.vad_model:
            model_file = Silero.load(settings.vad_model)
            listener = partial(Silero, model_file)
        phone_key = (
            settings.phone_stream_key.get_secret_value() if settings.phone_stream_key else ""
        )
        if phone_key and len(phone_key) < 32:
            raise ValueError("JNN_PHONE_STREAM_KEY is too short")
        if settings.sure_low > settings.sure_high:
            raise ValueError("JNN_SURE_LOW must not be above JNN_SURE_HIGH")
        limits = Limits(settings.sure_high, settings.sure_low)
        service = Service(
            core, model, speech, voice, settings.allowed_origins, settings.neha_most_calls,
            listener, phone_key, limits, Trial(settings.trial_share), settings.second_listener,
            Companies(client),
        )  # fmt: skip
    running = service
    comparison = Comparison(service.ears, service.voice, service.model, service.companies)

    def from_core(authorization: str | None) -> None:
        wanted = f"Bearer {compare_key}".encode()
        if not compare_key or not hmac.compare_digest((authorization or "").encode(), wanted):
            raise HTTPException(401, "wrong key")

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        ready = None
        if isinstance(running.voice, SpeechServer):
            ready = asyncio.create_task(running.voice.prepare())
        yield
        await comparison.stop()
        if ready is not None:
            ready.cancel()
            await asyncio.gather(ready, return_exceptions=True)
        await client.aclose()

    application = FastAPI(
        title="Neha voice service",
        version="0.3.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    @application.get("/health")
    async def health() -> dict[str, Any]:
        # Only counts about the hearing trial, never what callers said.
        return {"status": "ok", "trial": running.trial.report()}

    @application.post("/compare", status_code=202)
    async def compare_start(
        body: CompareStart, authorization: Annotated[str | None, Header()] = None
    ) -> dict[str, Any]:
        """Starts comparing the companies with our own models, unless it is running already."""
        from_core(authorization)
        try:
            recorded = {r.number: base64.b64decode(r.sound, validate=True) for r in body.recordings}
        except binascii.Error:
            raise HTTPException(422, "bad sound") from None
        said = {r.number: r.said for r in body.recordings if r.said}
        started = comparison.start(body.companies, recorded, said)
        return {"started": started, **comparison.report.as_dict()}

    @application.get("/compare")
    async def compare_report(
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, Any]:
        from_core(authorization)
        return comparison.report.as_dict()

    @application.websocket("/voice/call")
    async def call(socket: WebSocket) -> None:
        await web_call(socket, running)

    @application.websocket("/voice/phone")
    async def phone(socket: WebSocket) -> None:
        await phone_call(socket, running)

    return application


app = create_app()
