"""Watches the live server and says when something breaks and when it works again (JNN-037).

Run:  python -m app.watch
With JNN_WATCH_ALERT_URL set, the words go there as JSON {"text": "..."}. Otherwise only the log has
them. They never hold anything about a person.
"""

import os
import shutil
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

EVERY = 60  # seconds
LEAST_FREE = 0.10
OLDEST_BACKUP = timedelta(hours=26)
STAMP = "%Y%m%d-%H%M%S"
TIMES = 3  # wrong this many times in a row before we say so

Check = Callable[[], str | None]  # the problem, or None


def answers(client: httpx.Client, url: str) -> Check:
    def check() -> str | None:
        try:
            status = client.get(url).status_code
        except httpx.HTTPError as error:
            return type(error).__name__
        return None if status == 200 else f"answer {status}"

    return check


def space() -> str | None:
    disk = shutil.disk_usage("/")
    free = disk.free / disk.total
    return None if free >= LEAST_FREE else f"only {free:.0%} free"


def backup_age(folder: Path, now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> Check:
    def check() -> str | None:
        newest = None
        for entry in folder.iterdir():
            try:
                made = datetime.strptime(entry.name, STAMP).replace(tzinfo=UTC)
            except ValueError:
                continue
            newest = max(made, newest or made)
        if newest is None:
            return "there is no backup"
        return (
            None if now() - newest <= OLDEST_BACKUP else f"the newest is from {newest:%d %b %H:%M}"
        )

    return check


class Watch:
    def __init__(self, checks: dict[str, Check], say: Callable[[str], None]) -> None:
        self._checks, self._say = checks, say
        self._wrong = dict.fromkeys(checks, 0)

    def round(self) -> None:
        for name, check in self._checks.items():
            try:
                problem = check()
            except OSError as error:
                problem = type(error).__name__
            if problem is None:
                if self._wrong[name] >= TIMES:
                    self._say(f"JNN: {name} works again")
                self._wrong[name] = 0
                continue
            self._wrong[name] += 1
            if self._wrong[name] == TIMES:
                self._say(f"JNN PROBLEM: {name}: {problem}")


def main() -> None:
    client = httpx.Client(timeout=10, trust_env=False)
    alert_url = os.environ.get("JNN_WATCH_ALERT_URL", "")

    def say(words: str) -> None:
        print(words, file=sys.stderr, flush=True)
        if alert_url:
            try:
                client.post(alert_url, json={"text": words}).raise_for_status()
            except httpx.HTTPError as error:
                # Not the address: it may hold a secret.
                print("the alert was not sent:", type(error).__name__, file=sys.stderr, flush=True)

    checks: dict[str, Check] = {
        "main server": answers(client, "http://127.0.0.1:8000/ready"),
        "Neha": answers(client, "http://127.0.0.1:8001/health"),
        "disk": space,
    }
    if site := os.environ.get("JNN_WATCH_SITE"):
        checks["website and its certificate"] = answers(client, site)
    if folder := os.environ.get("JNN_WATCH_BACKUPS"):
        checks["backup"] = backup_age(Path(folder))
    watch = Watch(checks, say)
    while True:
        watch.round()
        time.sleep(EVERY)


if __name__ == "__main__":
    main()
