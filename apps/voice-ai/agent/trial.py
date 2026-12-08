"""Trying a new hearing model on real calls, safely (JNN-056).

A developer admin turns on the switch "hearing_trial", and the speech server has a trial model
(JNN_SPEECH_TRIAL). Then for each call:
- "live" (5 of 100 calls): the trial model hears the caller and Neha answers what it heard.
- "shadow" (the other calls): the usual model hears, and the trial model hears the same sound
  in the background, only to compare. The caller never notices.
If the two differ too much, an alert is written in the log and no more live calls are given to
the trial model until Neha is restarted. The switch turns everything off at once.
Only counts are kept, never the caller's words.
"""

import logging
import re
import secrets
from collections import deque
from dataclasses import dataclass, field
from typing import Literal

log = logging.getLogger("uvicorn.error")
Mode = Literal["off", "shadow", "live"]
SHARE = 0.05  # how many calls the trial model hears for real
WINDOW = 50  # the last pieces of speech that are compared
ALERT = 0.35  # more than this share of different words is a sudden change
LEAST = 20  # pieces needed before an alert can come


def words(text: str) -> list[str]:
    """Without punctuation, the Hindi full stop (।) too."""
    return re.sub(r"[^\w\sऀ-ॿ]|[।॥]", " ", text.lower()).split()


def difference(main: str, trial: str) -> float:
    """The share of words that differ: 0 is the same, 1 is all different."""
    a, b = words(main), words(trial)
    if not a and not b:
        return 0.0
    # Edit distance over words, kept small: each piece is one short sentence.
    before = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            now.append(min(before[j] + 1, now[j - 1] + 1, before[j - 1] + (x != y)))
        before = now
    return min(1.0, before[-1] / max(len(a), len(b)))


@dataclass
class Trial:
    share: float = SHARE
    compared: deque[float] = field(default_factory=lambda: deque(maxlen=WINDOW))
    stopped: bool = False  # after an alert: no more live calls until a restart
    live_calls: int = 0
    shadow_calls: int = 0
    failed: int = 0

    def mode(self, switched_on: bool, roll: float | None = None) -> Mode:
        if not switched_on:
            return "off"
        roll = secrets.randbelow(10_000) / 10_000 if roll is None else roll
        if not self.stopped and roll < self.share:
            self.live_calls += 1
            return "live"
        self.shadow_calls += 1
        return "shadow"

    def compare(self, main: str, trial: str) -> None:
        self.compared.append(difference(main, trial))
        if not self.stopped and self.alert:
            self.stopped = True
            log.warning(
                "ALERT hearing trial: %.0f%% of words differ from the usual model; "
                "no more live calls for it until a restart",
                self.differ * 100,
            )

    @property
    def differ(self) -> float:
        return sum(self.compared) / len(self.compared) if self.compared else 0.0

    @property
    def alert(self) -> bool:
        return len(self.compared) >= LEAST and self.differ > ALERT

    def report(self) -> dict[str, float | int | bool]:
        """Only counts, for the developer page."""
        return {
            "live_calls": self.live_calls,
            "shadow_calls": self.shadow_calls,
            "compared": len(self.compared),
            "differ": round(self.differ, 3),
            "alert": self.alert,
            "stopped": self.stopped,
            "failed": self.failed,
        }
