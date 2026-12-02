"""SMS and WhatsApp with a made-up company. Nothing is ever sent."""

import asyncio
import json
from typing import Any

import httpx
import pytest
from pydantic import SecretStr

from app.alerts import Alert, AlertSender, LogAlertSender
from app.config import Settings
from app.senders import TEXTS, Both, SendError, Sms, SmsCodes, WhatsApp, make_alert_sender

LINK = "https://example.com/approve/TEST"


def alert(template: str = "REMINDER_1", link: str | None = None) -> Alert:
    return Alert("key-1", template, "JNN-0000001", "+916999999999", link, {})


class Company:
    def __init__(self, whatsapp: int = 200, sms: int = 200) -> None:
        self.status = {"graph.facebook.com": whatsapp, "sms.example.com": sms}
        self.got: list[tuple[str, dict[str, Any], str]] = []
        self.client = httpx.AsyncClient(transport=httpx.MockTransport(self.answer))

    def answer(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        self.got.append((host, json.loads(request.content), request.headers["Authorization"]))
        if self.status[host] == 0:
            raise httpx.ConnectError("+916999999999 cannot be reached")
        return httpx.Response(self.status[host], text="+916999999999 refused")

    def sms(self, templates: dict[str, str] | None = None) -> Sms:
        names = {name: f"T-{name}" for name in (*TEXTS, "OTHER", "CODE")}
        url = "https://sms.example.com/send"
        return Sms(self.client, url, "test", "TESTJN", names if templates is None else templates)

    def both(self) -> Both:
        return Both(WhatsApp(self.client, "123", "test"), self.sms())


def run(sender: AlertSender, one: Alert) -> None:
    async def go() -> None:
        await sender.send(one)

    asyncio.run(go())


def test_whatsapp_first() -> None:
    company = Company()
    run(company.both(), alert("APPROVAL_REQUEST", LINK))
    ((host, body, key),) = company.got
    assert host == "graph.facebook.com" and key == "Bearer test"
    assert body["template"]["name"] == "jnn_approval_request"
    values = body["template"]["components"][0]["parameters"]
    assert [v["text"] for v in values] == ["JNN-0000001", LINK]


@pytest.mark.parametrize("failure", [0, 400, 429, 500])
def test_sms_when_whatsapp_fails(failure: int) -> None:
    company = Company(whatsapp=failure)
    run(company.both(), alert())
    body = company.got[1][1]
    assert body["template_id"] == "T-REMINDER_1" and body["reference"] == "key-1"
    assert "JNN-0000001" in body["text"]


@pytest.mark.parametrize("failure", [0, 302, 400, 500])
def test_errors_never_hold_a_phone_number(failure: int) -> None:
    company = Company(whatsapp=failure, sms=failure)
    with pytest.raises(SendError) as caught:
        run(company.both(), alert())
    assert "6999999999" not in str(caught.value) and caught.value.__cause__ is None


def test_every_text_can_be_made() -> None:
    company = Company()
    for name in (*TEXTS, "SOMETHING_NEW"):
        run(company.sms(), alert(name, LINK))
    assert len(company.got) == len(TEXTS) + 1
    assert not any("{" in body["text"] for _, body, _ in company.got)


def test_unregistered_or_incomplete_texts_are_not_sent() -> None:
    company = Company()
    with pytest.raises(SendError, match="not registered"):
        run(company.sms({}), alert())
    for sender in (company.sms(), WhatsApp(company.client, "1", "test")):
        with pytest.raises(SendError, match="no link"):
            run(sender, alert("APPROVAL_REQUEST"))
    assert company.got == []


def test_login_codes_go_by_sms_and_failures_stay_quiet() -> None:
    for status in (200, 500):
        company = Company(sms=status)
        asyncio.run(SmsCodes(company.sms()).send("+916999999999", "123456"))
        assert "123456" in company.got[0][1]["text"]


def settings(**values: Any) -> Settings:
    return Settings(**values)


def test_choosing_the_sender() -> None:
    client = Company().client
    sms = {"sms_url": "https://x.example", "sms_key": SecretStr("k"), "sms_header": "TESTJN"}
    whatsapp = {"whatsapp_phone_id": "1", "whatsapp_key": SecretStr("k")}
    assert isinstance(make_alert_sender(settings(environment="test"), client), LogAlertSender)
    assert isinstance(make_alert_sender(settings(**sms), client), Sms)
    assert isinstance(make_alert_sender(settings(**whatsapp), client), WhatsApp)
    assert isinstance(make_alert_sender(settings(**sms, **whatsapp), client), Both)
    for url in ("http://x.example", "https://a@x.example", "ftp://x"):
        with pytest.raises(ValueError, match="https"):
            make_alert_sender(settings(**{**sms, "sms_url": url}), client)
