"""Prepares corrected calls for training (JNN-035).

Run from apps/voice-ai:  python -m agent.training jnn-training.jsonl out
It writes out/train.jsonl and out/check.jsonl and prints how many words were heard wrongly.
The same call always lands in the same file, so a check never uses words the model has learned.
The files hold people's words: keep them on our own computer and never in Git.
"""

import hashlib
import json
import sys
from collections.abc import Iterable
from pathlib import Path

CHECK_PERCENT = 10
Pair = tuple[str, str]  # what was heard, what is correct


def read(lines: Iterable[str]) -> list[Pair]:
    """Empty lines and repeats are left out."""
    pairs: dict[Pair, None] = {}
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        heard, correct = (" ".join(str(row[k]).split()) for k in ("heard", "correct"))
        if correct:
            pairs[heard, correct] = None
    return list(pairs)


def for_checking(correct: str) -> bool:
    return hashlib.sha256(correct.encode()).digest()[0] * 100 < CHECK_PERCENT * 256


def word_errors(heard: str, correct: str) -> int:
    """The fewest words to add, remove or change."""
    a, b = heard.split(), correct.split()
    row = list(range(len(b) + 1))
    for i, word in enumerate(a, 1):
        before, row[0] = row[0], i
        for j, other in enumerate(b, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (word != other))
    return row[-1]


def error_rate(pairs: list[Pair]) -> float:
    total = sum(len(correct.split()) for _, correct in pairs)
    return sum(word_errors(h, c) for h, c in pairs) / total if total else 0.0


def write(path: Path, pairs: list[Pair]) -> None:
    rows = [json.dumps({"heard": h, "correct": c}, ensure_ascii=False) for h, c in pairs]
    path.write_text("".join(f"{row}\n" for row in rows), encoding="utf-8", newline="\n")


def main(source: str, target: str) -> None:
    pairs = read(Path(source).read_text(encoding="utf-8").split("\n"))
    out = Path(target)
    out.mkdir(parents=True, exist_ok=True)
    train = [p for p in pairs if not for_checking(p[1])]
    check = [p for p in pairs if for_checking(p[1])]
    write(out / "train.jsonl", train)
    write(out / "check.jsonl", check)
    print(f"{len(train)} calls for training, {len(check)} for checking")
    print(f"words heard wrongly: {error_rate(pairs):.1%}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("python -m agent.training <downloaded file> <output folder>")
    main(sys.argv[1], sys.argv[2])
