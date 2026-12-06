"""Suggests JNN_SURE_HIGH and JNN_SURE_LOW from pieces whose right words are known (JNN-054).

    python -m agent.limits signals.jsonl

Each line says how sure the ears were (avg_logprob, no_speech_prob, compression_ratio, words)
and whether they were right. `python -m speech.gate signals` makes it from the fixed test sets;
later it comes from calls that people corrected (JNN-055). No words are needed.
"""

import json
import math
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from agent.sure import Calibration, Limits, Pair, Signals, calibration_error, fit, score

GO = 0.9  # without reading back, at least 9 of 10 must be right
ASK = 0.5  # below this, fewer than half are right: ask once more


def pairs(lines: Iterable[str]) -> list[Pair]:
    found = []
    for line in lines:
        if not line.strip():
            continue
        raw = json.loads(line)
        signals = Signals(
            float(raw["avg_logprob"]),
            float(raw["no_speech_prob"]),
            float(raw["compression_ratio"]),
            tuple(float(w) for w in raw.get("words", [])),
        )
        found.append((score(signals), bool(raw["right"])))
    return found


def lowest(calibration: Calibration, chance: float) -> float:
    """The smallest raw score from which the real chance is at least `chance`. 1 if never."""
    for at, value in enumerate(calibration.values):
        if value >= chance:
            if at == 0:
                return 0.0
            below = calibration.tops[at - 1]
            return min(math.floor(below * 1000) / 1000 + 0.001, 1.0)  # just above the step below
    return 1.0


@dataclass(frozen=True)
class Report:
    limits: Limits
    pieces: int
    right: float  # the share heard right
    error_before: float  # calibration error of the raw score
    error_after: float  # after fit()
    go: float  # shares of pieces that would go on, be read back, be asked again
    check: float
    again: float
    wrong_go: float  # of the pieces that go on without reading back, the share heard wrong

    def text(self) -> str:
        return "\n".join([
            f"{self.pieces} pieces, {self.right:.0%} heard right",
            f"score off by {self.error_before:.2f} before fitting, {self.error_after:.2f} after",
            f"JNN_SURE_HIGH={self.limits.high}  JNN_SURE_LOW={self.limits.low}",
            f"go on {self.go:.0%}, read back {self.check:.0%}, ask again {self.again:.0%}",
            f"wrong but not read back: {self.wrong_go:.0%} of those that go on",
        ])  # fmt: skip


def suggest(found: Sequence[Pair]) -> Report:
    if not found:
        raise ValueError("no pieces")
    calibration = fit(found)
    high = lowest(calibration, GO)
    limits = Limits(high, min(lowest(calibration, ASK), high))
    steps = [limits.step(raw) for raw, _ in found]
    going = [right for (_, right), step in zip(found, steps, strict=True) if step == "go"]
    return Report(
        limits,
        len(found),
        sum(right for _, right in found) / len(found),
        calibration_error(found),
        calibration_error([(calibration(raw), right) for raw, right in found]),
        steps.count("go") / len(found),
        steps.count("check") / len(found),
        steps.count("again") / len(found),
        going.count(False) / len(going) if going else 0.0,
    )


def main(args: list[str]) -> int:  # pragma: no cover - a command
    if len(args) != 1:
        print(__doc__)
        return 2
    print(suggest(pairs(Path(args[0]).read_text(encoding="utf-8").splitlines())).text())
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main(sys.argv[1:]))
