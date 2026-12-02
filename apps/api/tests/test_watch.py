from datetime import UTC, datetime
from pathlib import Path

import httpx

from app.watch import TIMES, Watch, answers, backup_age


def test_says_once_when_broken_and_once_when_fixed() -> None:
    said: list[str] = []
    state: list[str | None] = [None]
    watch = Watch({"main server": lambda: state[0]}, said.append)
    watch.round()
    state[0] = "answer 503"
    for _ in range(TIMES - 1):
        watch.round()
    assert said == []  # one short break is not an alarm
    for _ in range(5):
        watch.round()
    assert said == ["JNN PROBLEM: main server: answer 503"]
    state[0] = None
    watch.round()
    watch.round()
    assert said[1:] == ["JNN: main server works again"]


def test_answers() -> None:
    def server(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/off":
            raise httpx.ConnectError("no")
        return httpx.Response(200 if request.url.path == "/ok" else 503)

    client = httpx.Client(transport=httpx.MockTransport(server), base_url="http://x")
    assert answers(client, "/ok")() is None
    assert answers(client, "/bad")() == "answer 503"
    assert answers(client, "/off")() == "ConnectError"


def test_backup_age(tmp_path: Path) -> None:
    check = backup_age(tmp_path, lambda: datetime(2026, 12, 3, 4, tzinfo=UTC))
    assert check() == "there is no backup"
    (tmp_path / "half-made").mkdir()
    (tmp_path / "20261201-020000").mkdir()
    assert check() == "the newest is from 01 Dec 02:00"
    (tmp_path / "20261202-210000").mkdir()
    assert check() is None
