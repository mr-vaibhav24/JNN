"""Place names of Jaipur, and a careful fix for names that Whisper nearly heard right (JNN-053).

Whisper knows Hindi, but not every colony of Jaipur. It often writes a name with one sound wrong:
"मालवी नगर" for "मालवीय नगर". A group of one to three heard words is changed into a place on the
list only when it is very close to that place, starts with the same letter, and is not as close to
another place. Short words are never changed, so ordinary words stay as they were said.
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import cache
from pathlib import Path

LIST = Path(__file__).with_name("jaipur_places.txt")
LEAST = 5  # letters; shorter names are too easy to confuse with ordinary words
MOST_WRONG = 0.2  # at most this share of the letters may differ
LONGEST = 3  # words in one place name
PIECE = 4  # letters: an extra heard word must be this long to be a piece of the name, not "के"
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
EDGES = "।.,?!;:\"'()"


@dataclass(frozen=True)
class Place:
    name: str  # as it is written on the list
    key: str  # for comparing: no spaces, no dots, small letters
    words: int  # words in the name; Whisper may split one ("मुरली पुरा") or join two


def key(words: str) -> str:
    """Spelling differences that do not change the sound are removed: dots under letters (ज़/ज),
    ँ/ं, spaces and capitals."""
    text = unicodedata.normalize("NFD", words.lower())
    text = text.replace("़", "").replace("ँ", "ं")  # nukta; chandrabindu
    return re.sub(r"[\s\-.]", "", unicodedata.normalize("NFC", text))


@cache
def places() -> tuple[Place, ...]:
    found = []
    for line in LIST.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        for name in line.split("|"):
            name = name.strip()
            found.append(Place(name, key(name), len(name.split())))
    return tuple(found)


def distance(a: str, b: str, most: int) -> int:
    """Letters to change, add or remove to make a into b; more than most is given as most + 1."""
    if abs(len(a) - len(b)) > most:
        return most + 1
    before = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            now.append(min(before[j] + 1, now[j - 1] + 1, before[j - 1] + (x != y)))
        if min(now) > most:
            return most + 1
        before = now
    return min(before[-1], most + 1)


def closest(words: str) -> Place | None:
    """The one place these words nearly are, or None when there is none or more than one."""
    heard, size = key(words), len(words.split())
    hindi = bool(DEVANAGARI.search(heard))
    best: list[tuple[int, Place]] = []
    for place in places():
        if len(place.key) < LEAST or bool(DEVANAGARI.search(place.key)) != hindi:
            continue
        if place.key[0] != heard[:1] or size > place.words + 1:
            continue
        if size > place.words and len(key(words.split()[-1])) < PIECE:
            continue
        most = int(len(place.key) * MOST_WRONG)
        far = distance(heard, place.key, most)
        if far <= most:
            best.append((far, place))
    if not best:
        return None
    best.sort(key=lambda found: found[0])
    if len(best) > 1 and best[1][0] == best[0][0] and best[1][1].key != best[0][1].key:
        return None  # two places are just as close: do not guess
    return best[0][1]


def fix_places(text: str) -> str:
    """The heard text with nearly-right place names written as on the list."""
    words = text.split()
    out: list[str] = []
    at = 0
    while at < len(words):
        for size in range(min(LONGEST, len(words) - at), 0, -1):
            group = words[at : at + size]
            if any(w.rstrip(EDGES) != w for w in group[:-1]):
                continue  # a place name does not go past a full stop or comma
            bare = " ".join(group).strip(EDGES)
            if len(key(bare)) < LEAST:
                continue
            place = closest(bare)
            if place is None:
                continue
            if key(bare) == place.key and len(group) == place.words:
                out.extend(group)  # already right; "वैशालीनगर" is still split as on the list
            else:
                start = group[0][: len(group[0]) - len(group[0].lstrip(EDGES))]
                ending = group[-1][len(group[-1].rstrip(EDGES)) :]
                out.append(start + place.name + ending)
            at += size
            break
        else:
            out.append(words[at])
            at += 1
    return " ".join(out)
