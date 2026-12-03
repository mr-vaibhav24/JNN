"""Real SMS (MSG91) and WhatsApp (Meta). Off until their keys are set (JNN-024).

India needs every SMS text registered (DLT) before it can be sent. So each message has a fixed
text here, and the registered number of that text comes from the settings. Only the changing
parts are sent. docs/COMPANIES.md lists every text, and a test keeps the two the same.
WhatsApp is tried first. If it fails, the same news goes by SMS.
"""

import json
import logging
from typing import Any

import httpx

from app.alerts import Alert, AlertSender, LogAlertSender
from app.config import Settings

log = logging.getLogger("jnn.senders")
WHATSAPP = "https://graph.facebook.com/v23.0"
MSG91 = "https://control.msg91.com/api/v5/flow"
WAIT = httpx.Timeout(8, connect=4)  # both tries together stay below the 20 seconds an alert gets

# {code} is the complaint number and {link} is the citizen's secret link.
TEXTS = {
    "TICKET_CREATED": "JNN: शिकायत {code} दर्ज हो गई है।",
    "TASK_ASSIGNED": "JNN: आपको नया काम मिला है: {code}।",
    "TASK_CANCELLED": "JNN: काम {code} अब आपके पास नहीं है।",
    "REMINDER_1": "JNN: याद दिलाना: काम {code} पूरा करें।",
    "REMINDER_2": "JNN: दूसरी बार याद दिलाना: काम {code} तुरंत पूरा करें।",
    "ESCALATED": "JNN: शिकायत {code} समय पर पूरी नहीं हुई। कृपया कर्मचारी बदलें।",
    "SLA_BREACHED": "JNN: शिकायत {code} नगर निगम को भेजी गई है।",
    "NO_WORKER_AVAILABLE": "JNN: शिकायत {code} के लिए कोई कर्मचारी खाली नहीं है।",
    "APPROVAL_REQUEST": "JNN: शिकायत {code} का काम पूरा बताया गया है। देखें: {link}",
    "APPROVAL_REMINDER": "JNN: कृपया बताएँ, शिकायत {code} ठीक हुई? {link}",
    "TICKET_MERGED": "JNN: शिकायत {code} एक मिलती शिकायत से जोड़ दी गई है।",
}
CODE_TEXT = "JNN: आपका कोड {code} है। इसे किसी को न बताएँ।"
OTHER = "JNN: शिकायत {code} में नई जानकारी है।"


class SendError(Exception):
    """Holds only a short reason: never a phone number or a message."""


def values(alert: Alert) -> list[str]:
    """The changing parts of a text, in order: the complaint number, then the link if it has one."""
    found = [alert.ticket_code or ""]
    if "{link}" in TEXTS.get(alert.template, OTHER):
        if not alert.link:
            raise SendError("no link")
        found.append(alert.link)
    return found


async def post(client: httpx.AsyncClient, url: str, **request: Any) -> httpx.Response:
    try:
        answer = await client.post(url, **request)
    except httpx.HTTPError as error:
        raise SendError(type(error).__name__) from None
    if not answer.is_success:
        raise SendError(f"status {answer.status_code}")
    return answer


class WhatsApp:
    def __init__(self, client: httpx.AsyncClient, phone_id: str, key: str) -> None:
        self._client, self._url, self._key = client, f"{WHATSAPP}/{phone_id}/messages", key

    async def send(self, alert: Alert) -> None:
        """Uses a template approved by WhatsApp, named like jnn_reminder_1."""
        name = alert.template.lower() if alert.template in TEXTS else "other"
        parts = [{"type": "text", "text": v} for v in values(alert)]
        body = {
            "messaging_product": "whatsapp",
            "to": alert.phone.lstrip("+"),
            "type": "template",
            "template": {
                "name": f"jnn_{name}",
                "language": {"code": "hi"},
                "components": [{"type": "body", "parameters": parts}],
            },
        }
        await post(
            self._client, self._url, json=body, headers={"Authorization": f"Bearer {self._key}"}
        )


class Sms:
    """MSG91. It has no way to drop a repeat, so a text may very rarely arrive twice."""

    def __init__(self, client: httpx.AsyncClient, key: str, templates: dict[str, str]) -> None:
        self._client, self._key, self._templates = client, key, templates

    async def _send(self, phone: str, name: str, parts: list[str]) -> None:
        registered = self._templates.get(name)
        if not registered:
            raise SendError("text is not registered")
        person = {"mobiles": phone.lstrip("+")}
        person.update({f"VAR{n}": part for n, part in enumerate(parts, 1)})
        # Their link shortener stays off: our links are secret.
        body = {"template_id": registered, "short_url": "0", "recipients": [person]}
        answer = await post(self._client, MSG91, json=body, headers={"authkey": self._key})
        try:
            accepted = answer.json().get("type") == "success"
        except (ValueError, AttributeError):
            accepted = False
        if not accepted:
            raise SendError("refused")

    async def send(self, alert: Alert) -> None:
        name = alert.template if alert.template in TEXTS else "OTHER"
        await self._send(alert.phone, name, values(alert))

    async def send_code(self, mobile: str, code: str) -> None:
        await self._send(mobile, "CODE", [code])


class Both:
    def __init__(self, first: AlertSender, second: AlertSender) -> None:
        self._first, self._second = first, second

    async def send(self, alert: Alert) -> None:
        try:
            await self._first.send(alert)
        except SendError as error:
            log.warning("WhatsApp failed (%s); trying SMS", error)
            await self._second.send(alert)


class SmsCodes:
    """Login codes always go by SMS."""

    def __init__(self, sms: Sms) -> None:
        self._sms = sms

    async def send(self, mobile: str, code: str) -> None:
        try:
            await self._sms.send_code(mobile, code)
        except SendError as error:
            # The answer to the browser stays the same, so nobody learns which numbers are known.
            log.error("a login code was not sent: %s", error)


def make_sms(settings: Settings, client: httpx.AsyncClient) -> Sms | None:
    if not settings.sms_key:
        return None
    templates = json.loads(settings.sms_templates or "{}")
    if not isinstance(templates, dict):
        raise ValueError("JNN_SMS_TEMPLATES must be a JSON object")
    return Sms(client, settings.sms_key.get_secret_value(), templates)


def make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=WAIT, follow_redirects=False, trust_env=False)


def make_alert_sender(settings: Settings, client: httpx.AsyncClient) -> AlertSender | None:
    sms = make_sms(settings, client)
    whatsapp = None
    if settings.whatsapp_phone_id and settings.whatsapp_key:
        if not settings.whatsapp_phone_id.isdigit():
            raise ValueError("JNN_WHATSAPP_PHONE_ID must be a number")
        whatsapp = WhatsApp(
            client, settings.whatsapp_phone_id, settings.whatsapp_key.get_secret_value()
        )
    if whatsapp and sms:
        return Both(whatsapp, sms)
    if whatsapp or sms:
        return whatsapp or sms
    # A developer PC only writes to its log. A live server without keys keeps alerts waiting.
    return LogAlertSender() if settings.environment != "production" else None
