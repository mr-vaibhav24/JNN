"""How sure Neha is that she heard the caller right (JNN-054).

One score from 0 to 1 for each thing the caller says. It is made from:
- the ears' own certainty (Whisper's avg_logprob, no_speech_prob, compression_ratio, word chances),
- whether a spoken locality name was found in the list of places,
- later: whether two listeners wrote the same words (JNN-053; not used yet).

The weights below are a first guess. When enough calls are checked by people (JNN-055),
fit() learns what a score really means, so that 0.8 is right about 8 times in 10.
Pure Python: no model and no network.
"""

import bisect
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Literal

from agent.tools import Language

# All weights in one place. A positive weight makes Neha surer.
WEIGHTS: dict[str, float] = {
    "start": 2.0,
    "logprob": 2.0,  # times avg_logprob (0 sure, -1 a guess)
    "no_speech": -2.0,  # times the chance that nobody spoke
    "repeats": -2.0,  # times how much the words repeat beyond REPEATS
    "weakest_word": 2.0,  # times (chance of the least sure word - 0.5)
    "place_found": 1.0,  # a spoken locality name is in the list
    "place_missing": -1.5,  # a place was looked up and not found
    "listeners_agree": 3.0,  # times (agreement - 0.5); unused until JNN-053
}
REPEATS = 2.4  # the same limit as the speech server's
UNSURE_WORD = 0.5  # a word heard with a smaller chance is marked [?word] in the transcript
DISAGREE = 0.5  # two listeners agreeing less than this: a person checks the call (JNN-055)

# The two limits. They can be changed with JNN_SURE_HIGH and JNN_SURE_LOW.
HIGH = 0.8
LOW = 0.5

Step = Literal["go", "check", "again"]

# What Neha says when she reads one detail back. The complaint itself is still read back in full.
CHECK: dict[Language, dict[str, str]] = {
    "hi": {
        "ward": "मैंने सुना: वार्ड {ward}। सही है? हाँ या नहीं बोलें।",
        "mobile": "मैंने सुना: मोबाइल {mobile}। सही है? हाँ या नहीं बोलें।",
        "yes_no": "कृपया हाँ या नहीं बोलें।",
    },
    "en": {
        "ward": "I heard ward {ward}. Is that right? Yes or no?",
        "mobile": "I heard mobile {mobile}. Is that right? Yes or no?",
        "yes_no": "Please say yes or no.",
    },
}


@dataclass(frozen=True)
class Signals:
    """What the ears say about their own words."""

    avg_logprob: float = 0.0
    no_speech_prob: float = 0.0
    compression_ratio: float = 1.0
    words: tuple[float, ...] = ()  # each word's chance, 0..1
    listeners_agree: float | None = None  # 0..1, from a second listener (JNN-053)
    unsure_words: tuple[str, ...] = ()  # words the ears were not sure of, marked for the check list
    second_words: str | None = None  # what the second listener heard, for the check list


@dataclass(frozen=True)
class Limits:
    high: float = HIGH
    low: float = LOW

    def step(self, score: float | None) -> Step:
        """go: carry on. check: read the key detail back. again: ask once more."""
        if score is None or score >= self.high:
            return "go"
        return "check" if score >= self.low else "again"


def score(signals: Signals, place: bool | None = None) -> float:
    """0 to 1. place: True found in the list, False looked up and not found, None not a place."""
    w = WEIGHTS
    z = w["start"]
    z += w["logprob"] * max(min(signals.avg_logprob, 0.0), -3.0)
    z += w["no_speech"] * min(max(signals.no_speech_prob, 0.0), 1.0)
    z += w["repeats"] * max(signals.compression_ratio - REPEATS, 0.0)
    if signals.words:
        z += w["weakest_word"] * (min(signals.words) - 0.5)
    if place is not None:
        z += w["place_found"] if place else w["place_missing"]
    if signals.listeners_agree is not None:
        z += w["listeners_agree"] * (signals.listeners_agree - 0.5)
    return 1 / (1 + math.exp(-z))


# ---------- checking the score against calls that people corrected ----------
Pair = tuple[float, bool]  # the score, and whether the words were really right


@dataclass(frozen=True)
class Calibration:
    """Changes a raw score into the real chance of being right. Made by fit()."""

    tops: tuple[float, ...] = ()  # the highest raw score of each step
    values: tuple[float, ...] = ()  # the chance of being right in that step

    def __call__(self, raw: float) -> float:
        if not self.tops:
            return raw
        at = bisect.bisect_left(self.tops, raw)
        return self.values[min(at, len(self.values) - 1)]


def fit(pairs: Iterable[Pair]) -> Calibration:
    """Isotonic fit (pool adjacent violators): a higher score never means a lower chance."""
    groups: list[list[float]] = []  # [score, right, count]; the same score is always one step
    for raw, right in sorted(pairs):
        if groups and groups[-1][0] == raw:
            groups[-1][1] += float(right)
            groups[-1][2] += 1.0
        else:
            groups.append([raw, float(right), 1.0])
    blocks: list[list[float]] = []  # [top score, right, count]
    for group in groups:
        blocks.append(group)
        while len(blocks) > 1 and blocks[-2][1] / blocks[-2][2] >= blocks[-1][1] / blocks[-1][2]:
            top, ok, n = blocks.pop()
            blocks[-1] = [top, blocks[-1][1] + ok, blocks[-1][2] + n]
    return Calibration(tuple(b[0] for b in blocks), tuple(b[1] / b[2] for b in blocks))


def calibration_error(pairs: Sequence[Pair], bins: int = 10) -> float:
    """Expected calibration error: how far the scores are from the real chance, 0 is perfect."""
    if not pairs:
        return 0.0
    groups: list[list[Pair]] = [[] for _ in range(bins)]
    for raw, right in pairs:
        groups[min(int(raw * bins), bins - 1)].append((raw, right))
    total = 0.0
    for group in groups:
        if group:
            said = sum(raw for raw, _ in group) / len(group)
            real = sum(right for _, right in group) / len(group)
            total += len(group) * abs(said - real)
    return total / len(pairs)


@dataclass
class Doubts:
    """How sure Neha was during one call. Kept with the transcript, never alone."""

    lowest: float | None = None
    unsure_turns: int = 0  # turns asked again because of a low score
    review: bool = False  # a person should check this call (JNN-055)
    scores: list[float] = field(default_factory=list)
    least_agree: float | None = None  # how little the two listeners agreed (JNN-053)

    def note(self, value: float) -> None:
        self.scores.append(value)
        self.lowest = value if self.lowest is None else min(self.lowest, value)

    def agree(self, value: float) -> None:
        self.least_agree = value if self.least_agree is None else min(self.least_agree, value)
        self.review = self.review or value < DISAGREE

    def line(self) -> str | None:
        """The last line of the transcript, read by the check list. None if all was clear."""
        if not self.review:
            return None
        said = [f"REVIEW: unsure hearing, {self.unsure_turns} turns"]
        if self.lowest is not None:
            said.append(f"lowest {self.lowest:.2f}")
        if self.least_agree is not None and self.least_agree < DISAGREE:
            said.append(f"listeners agree {self.least_agree:.2f}")
        return ", ".join(said)


def marked(words: str, unsure: Iterable[str]) -> str:
    """The caller's words with unsure words marked, so the checker sees them: "वार्ड [?बासठ]"."""
    doubt = {w.strip(".,?!।").lower() for w in unsure if w.strip(".,?!।")}
    if not doubt:
        return words
    return " ".join(f"[?{w}]" if w.strip(".,?!।").lower() in doubt else w for w in words.split())
