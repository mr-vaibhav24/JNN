"""The only three things Neha can do (RULES). Nothing else may ever be added to TOOLS."""

from typing import Any, Literal, Protocol
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

Language = Literal["en", "hi"]
Channel = Literal["WEBRTC", "PSTN"]  # the website, or the telephone


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class LookupWard(Strict):
    locality: str | None = Field(default=None, min_length=2, max_length=100)
    ward_no: int | None = Field(default=None, gt=0, lt=1000)


class NewTicket(Strict):
    name: str = Field(min_length=2, max_length=100)
    mobile: str = Field(pattern=r"^(\+91|0)?[6-9]\d{9}$")
    ward_id: int = Field(gt=0, lt=2**31)
    category: str = Field(pattern=r"^N\d{3}$")
    subcategory: str | None = Field(default=None, pattern=r"^N\d{3}_\d{1,4}$")
    description: str = Field(min_length=5, max_length=1000)
    address: str = Field(min_length=3, max_length=300)


class CheckStatus(Strict):
    ticket_code: str = Field(pattern=r"^JNN-\d{7,12}$")


TOOLS: dict[str, tuple[str, type[Strict]]] = {
    "lookup_ward_by_locality": ("Finds the ward of a locality or a ward number.", LookupWard),
    "create_guest_ticket": (
        "Prepares a complaint. The system reads it back and asks the caller. "
        "It is saved only after the caller says yes.",
        NewTicket,
    ),
    "check_ticket_status": ("Tells the status of one complaint number.", CheckStatus),
}


def tool_list() -> list[dict[str, Any]]:
    """The tools in the form that OpenAI-compatible model servers want."""
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": about,
                "parameters": args.model_json_schema(),
            },
        }
        for name, (about, args) in TOOLS.items()
    ]


def read_args(name: str, raw: str) -> Strict | None:
    """None if the tool does not exist or the values are wrong."""
    if name not in TOOLS:
        return None
    try:
        return TOOLS[name][1].model_validate_json(raw)
    except ValidationError:
        return None


class Ward(BaseModel):
    ward_id: int
    ward_no: int
    name: str | None = None


class Company(BaseModel):
    """An outside company switched on for this call (JNN-069), only on the test site."""

    part: Literal["brain", "ears", "voice"]
    company: Literal["sarvam", "groq"]
    key: str = Field(repr=False)  # never in an error or a log
    model: str = ""
    speaker: str = ""


class Started(BaseModel):
    """A new call, whether a new hearing model may be tried on it (JNN-056), and the outside
    companies switched on (JNN-069)."""

    id: UUID
    trial: bool = False
    companies: list[Company] = []


class CoreError(Exception):
    """Holds only a short code, never the caller's details."""


class Core(Protocol):
    async def start(
        self, ip: str, recording: bool, training: bool, channel: Channel
    ) -> Started: ...
    async def wards(self, args: LookupWard) -> list[Ward]: ...
    async def create(
        self, call: UUID, args: NewTicket, language: Language, channel: Channel
    ) -> str: ...
    async def status(self, code: str) -> dict[str, str] | None: ...
    async def finish(self, call: UUID, code: str | None, transcript: str, seconds: int) -> None: ...
    async def keep_sound(self, call: UUID, sound: bytes) -> None: ...


class HttpCore:
    """Talks to the core server's internal addresses."""

    def __init__(self, client: httpx.AsyncClient, url: str, key: str) -> None:
        self._client, self._url, self._key = client, f"{url}/internal/neha", key

    async def _post(self, path: str, body: dict[str, Any]) -> Any:
        try:
            answer = await self._client.post(
                self._url + path, json=body, headers={"Authorization": f"Bearer {self._key}"}
            )
        except httpx.HTTPError as error:
            raise CoreError(type(error).__name__) from None
        if not answer.is_success:
            raise CoreError(str(answer.status_code))
        return answer.json()

    async def start(self, ip: str, recording: bool, training: bool, channel: Channel) -> Started:
        body = {"ip": ip, "recording": recording, "training": training, "channel": channel}
        try:
            return Started.model_validate(await self._post("/calls", body))
        except ValidationError:
            raise CoreError("bad answer") from None

    async def wards(self, args: LookupWard) -> list[Ward]:
        found = await self._post("/ward", args.model_dump(exclude_none=True))
        return [Ward.model_validate(w) for w in found]

    async def create(
        self, call: UUID, args: NewTicket, language: Language, channel: Channel
    ) -> str:
        # The caller agreed on the page, or said yes on the telephone.
        body = {"call": str(call), "consent": True, "language": language, "channel": channel}
        body.update(args.model_dump())
        return str((await self._post("/tickets", body))["ticket_code"])

    async def status(self, code: str) -> dict[str, str] | None:
        try:
            found: dict[str, str] = await self._post("/status", {"ticket_code": code})
        except CoreError as error:
            if str(error) == "404":
                return None
            raise
        return found

    async def finish(self, call: UUID, code: str | None, transcript: str, seconds: int) -> None:
        body = {"ticket_code": code, "transcript": transcript[:40_000], "seconds": seconds}
        await self._post(f"/calls/{call}/finish", body)

    async def keep_sound(self, call: UUID, sound: bytes) -> None:
        try:
            answer = await self._client.post(
                f"{self._url}/calls/{call}/sound",
                content=sound,
                headers={"Authorization": f"Bearer {self._key}", "Content-Type": "audio/ogg"},
            )
        except httpx.HTTPError as error:
            raise CoreError(type(error).__name__) from None
        if not answer.is_success:
            raise CoreError(str(answer.status_code))
