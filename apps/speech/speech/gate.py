"""Fixed test sounds and a gate before any new speech model (JNN-056).

Four fixed test sets live in apps/speech/testsets: clean Hindi, telephone, much Hindi-English
mixing, and place names. They are never used for training. Each row is made by Kokoro on this
computer from its "say" text, or (later) read from a recorded file that a person agreed to.
No real caller is in them.

    python -m speech.gate run whisper-small results-small.json     (hears all four sets)
    python -m speech.gate compare results-small.json results-turbo.json
    python -m speech.gate signals indic-conformer signals.jsonl   (for Neha's score, JNN-054)

A new model passes only if it is not worse on any set (a small tolerance) and better on at least
one. Wrong ward numbers, mobile numbers and place names count most.
"""

import json
import re
import sys
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import asdict, astuple, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from speech.mixed import english_letters
from speech.numbers import as_digits

if TYPE_CHECKING:
    from speech.ears import Hearing

SETS = ("clean_hindi", "telephone", "mixed", "places")
FOLDER = Path(__file__).parent.parent / "testsets"
METRICS = ("wer", "cer", "mer", "entity")
# How much worse is still "the same": small sets move a little by chance.
TOLERANCE = {"wer": 0.01, "cer": 0.01, "mer": 0.01, "entity": 0.0}
# How much a wrong word of each kind counts in the entity error rate.
WEIGHTS = {"ward": 3.0, "mobile": 3.0, "place": 3.0, "other": 1.0}
NUKTA, CHANDRABINDU, ANUSVARA = "़", "ँ", "ं"
NAMES = {"wer": "words", "cer": "letters", "mer": "matched words", "entity": "places and numbers"}


# ---------- counting mistakes ----------
def plain(text: str) -> str:
    """Lower case, no punctuation, one space between words.
    Two ways of writing the same Hindi sound count as one: हाँ and हां, ज़ and ज.
    An English word in Hindi letters counts as the English word: स्ट्रीट is street (JNN-053)."""
    text = unicodedata.normalize("NFD", text).lower()
    text = text.replace(NUKTA, "").replace(CHANDRABINDU, ANUSVARA)
    text = re.sub(r"[^\w\sऀ-ॿ]|[।॥]", " ", text)
    return english_letters(" ".join(unicodedata.normalize("NFC", text).split()))


@dataclass
class Edits:
    """How one text becomes another: kept, changed, removed and added pieces."""

    hits: int = 0
    changed: int = 0
    removed: int = 0
    added: int = 0

    def __add__(self, other: "Edits") -> "Edits":
        return Edits(*(a + b for a, b in zip(astuple(self), astuple(other), strict=True)))

    @property
    def wrong(self) -> int:
        return self.changed + self.removed + self.added


def align(wanted: list[str], heard: list[str]) -> Edits:
    """The fewest changes (Levenshtein), counted by kind."""
    rows = [[(j, 0, 0, 0, j) for j in range(len(heard) + 1)]]  # cost, hits, changed, removed, added
    for i, word in enumerate(wanted, 1):
        row = [(i, 0, 0, i, 0)]
        for j, other in enumerate(heard, 1):
            up, left, corner = rows[-1][j], row[j - 1], rows[-1][j - 1]
            same = word == other
            row.append(
                min(
                    (corner[0] + (not same), corner[1] + same, corner[2] + (not same), *corner[3:]),
                    (up[0] + 1, up[1], up[2], up[3] + 1, up[4]),
                    (left[0] + 1, left[1], left[2], left[3], left[4] + 1),
                )
            )
        rows.append(row)
    _, hits, changed, removed, added = rows[-1][-1]
    return Edits(hits, changed, removed, added)


def word_edits(wanted: str, heard: str) -> Edits:
    return align(plain(wanted).split(), plain(heard).split())


def letter_edits(wanted: str, heard: str) -> Edits:
    return align(list(plain(wanted).replace(" ", "")), list(plain(heard).replace(" ", "")))


def rate(edits: Edits) -> float:
    """Word or letter error rate: mistakes per wanted piece."""
    wanted = edits.hits + edits.changed + edits.removed
    return edits.wrong / wanted if wanted else float(edits.added > 0)


def match_rate(edits: Edits) -> float:
    """Match error rate: like the error rate, but never above 1."""
    total = edits.hits + edits.wrong
    return edits.wrong / total if total else 0.0


def agreement(one: str, other: str) -> float:
    """How much two listeners agree, 0 to 1 (JNN-054). "street light" and "स्ट्रीट लाइट" agree,
    and so do "बासठ" and "62": numbers are compared digit by digit, however they were written."""
    return 1.0 - match_rate(align(as_digits(plain(one).split()), as_digits(plain(other).split())))


@dataclass(frozen=True)
class Entity:
    """A word that must be heard right: a ward number, a mobile number or a place name."""

    kind: str
    forms: tuple[str, ...]  # any of these written forms counts, e.g. "72" and "बहत्तर"

    def found_in(self, heard: str) -> bool:
        said = f" {plain(heard)} "
        digits = re.sub(r"\D", "", heard)
        for form in self.forms:
            if f" {plain(form)} " in said:
                return True
            if self.kind == "mobile" and form.isdigit() and form in digits:  # "98765 43210"
                return True
        return False


def entity_error(rows: Iterable[tuple[list[Entity], str]]) -> float:
    """The weighted share of entities that were not heard right."""
    missed = total = 0.0
    for entities, heard in rows:
        for entity in entities:
            weight = WEIGHTS.get(entity.kind, WEIGHTS["other"])
            total += weight
            missed += 0 if entity.found_in(heard) else weight
    return missed / total if total else 0.0


# ---------- the test sets ----------
@dataclass(frozen=True)
class Row:
    text: str  # what is really said
    say: str = ""  # for Kokoro; empty means a recorded file
    audio: str = ""  # a file next to the set, only with the speaker's consent
    voice: str = "hf_alpha"
    language: str = "hi"
    phone: bool = False  # sent through a telephone line (8 kHz and hiss)
    entities: tuple[Entity, ...] = ()


def read_set(path: Path) -> list[Row]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        entities = tuple(Entity(e["kind"], tuple(e["forms"])) for e in raw.pop("entities", []))
        rows.append(Row(**raw, entities=entities))
    return rows


@dataclass
class Scores:
    wer: float
    cer: float
    mer: float
    entity: float
    rows: int


def score_set(rows: list[Row], heard: list[str]) -> Scores:
    words = sum((word_edits(r.text, h) for r, h in zip(rows, heard, strict=True)), Edits())
    letters = sum((letter_edits(r.text, h) for r, h in zip(rows, heard, strict=True)), Edits())
    entities = entity_error((list(r.entities), h) for r, h in zip(rows, heard, strict=True))
    return Scores(rate(words), rate(letters), match_rate(words), entities, len(rows))


# ---------- the gate ----------
@dataclass
class Verdict:
    passed: bool
    report: str
    worse: list[str] = field(default_factory=list)
    better: list[str] = field(default_factory=list)


def gate(old: dict[str, Scores], new: dict[str, Scores]) -> Verdict:
    """The new model passes only if it is nowhere worse and somewhere better."""
    worse, better, lines = [], [], []
    for name in sorted(old):
        if name not in new:
            worse.append(f"{name}: not tested")
            continue
        for metric in METRICS:
            before, after = getattr(old[name], metric), getattr(new[name], metric)
            what = f"{name}, {NAMES[metric]}: {before:.1%} -> {after:.1%}"
            if after > before + TOLERANCE[metric] + 1e-9:
                worse.append(what)
            elif after < before - TOLERANCE[metric] - 1e-9:
                better.append(what)
    passed = not worse and bool(better)
    if passed:
        lines.append("PASS: the new model is not worse on any test set and is better here:")
    elif worse:
        lines.append("FAIL: the new model is worse here, so it may not be used:")
    else:
        lines.append(
            "FAIL: the new model is better on no test set, so there is no reason to change."
        )
    lines += [f"  - {w}" for w in (better if passed else worse)]
    if passed or worse:
        lines.append("Wrong ward numbers, mobile numbers and place names count three times.")
    return Verdict(passed, "\n".join(lines), worse, better)


# ---------- running a model ----------
Hear = Callable[[Row], str]
Listen = Callable[[Row], "Hearing"]


def run(hear: Hear, folder: Path = FOLDER) -> dict[str, Scores]:
    results = {}
    for name in SETS:
        rows = read_set(folder / f"{name}.jsonl")
        results[name] = score_set(rows, [hear(row) for row in rows])
    return results


def model_listen(ears: str) -> Listen:  # pragma: no cover - needs the models
    from speech.ears import make_ears
    from speech.measure import phone_line
    from speech.settings import Settings
    from speech.voice import Kokoro
    from speech.wav import read

    settings = Settings()
    voice, listener = Kokoro(settings), make_ears(settings, ears)

    def listen(row: Row) -> "Hearing":
        if row.say:
            sound = voice.speak(row.say, row.voice)
        else:
            sound = read((FOLDER / row.audio).read_bytes())
        if row.phone:
            sound = phone_line(sound, len(row.text))
        return listener.listen(sound, "en" if row.language == "en" else "hi")

    return listen


def model_ears(ears: str) -> Hear:  # pragma: no cover - needs the models
    listen = model_listen(ears)
    return lambda row: listen(row).text


# ---------- data for Neha's score (JNN-054) ----------
VOICES = ("hf_alpha", "hf_beta")


def heard_right(row: Row, heard: str) -> bool:
    """What Neha needs: every ward, mobile number and place, or else nearly every word."""
    if row.entities:
        return all(entity.found_in(heard) for entity in row.entities)
    return match_rate(word_edits(row.text, heard)) <= 0.2


def variants(rows: Iterable[Row]) -> Iterable[Row]:
    """Each made-up row in both Hindi voices, as it is and through a telephone line."""
    for row in rows:
        if not row.say or row.language == "en":
            yield row
            continue
        for voice in VOICES:
            for phone in sorted({row.phone, True}):
                yield Row(row.text, row.say, row.audio, voice, row.language, phone, row.entities)


def signal_rows(listen: Listen, folder: Path = FOLDER) -> Iterable[dict[str, object]]:
    """How sure the listener was, and whether it was right. No words are kept."""
    for name in SETS:
        for row in variants(read_set(folder / f"{name}.jsonl")):
            heard = listen(row)
            yield {
                "set": name, "voice": row.voice, "phone": row.phone,
                "avg_logprob": heard.avg_logprob, "no_speech_prob": heard.no_speech_prob,
                "compression_ratio": heard.compression_ratio,
                "words": [round(chance, 4) for _, chance in heard.words],
                "right": heard_right(row, heard.text),
            }  # fmt: skip


def load(path: str) -> dict[str, Scores]:
    return {k: Scores(**v) for k, v in json.loads(Path(path).read_text(encoding="utf-8")).items()}


def main(args: list[str]) -> int:  # pragma: no cover - a command
    if len(args) == 3 and args[0] == "run":
        results = run(model_ears(args[1]))
        Path(args[2]).write_text(json.dumps({k: asdict(v) for k, v in results.items()}, indent=1))
        for name, s in results.items():
            print(f"{name}: words {s.wer:.1%}, letters {s.cer:.1%}, places/numbers {s.entity:.1%}")
        return 0
    if len(args) == 3 and args[0] == "signals":
        with Path(args[2]).open("w", encoding="utf-8") as out:
            for found in signal_rows(model_listen(args[1])):
                out.write(json.dumps(found) + "\n")
        return 0
    if len(args) == 3 and args[0] == "compare":
        verdict = gate(load(args[1]), load(args[2]))
        print(verdict.report)
        return 0 if verdict.passed else 1
    print(__doc__)
    return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main(sys.argv[1:]))
