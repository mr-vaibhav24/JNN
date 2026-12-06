"""Numbers in words and in digits count as the same when two listeners are compared (JNN-054).

One listener writes "वार्ड बासठ", the other "वार्ड 62"; one writes a mobile number in words,
the other in digits. Every number becomes its digits, one digit per word, so "बासठ" and "62"
agree, and a wrong digit in a long number counts once for each wrong digit.
"""

HINDI = [
    "शून्य", "एक", "दो", "तीन", "चार", "पांच पाँच", "छह छः छे", "सात", "आठ", "नौ",
    "दस", "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह पन्द्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस",
    "बीस", "इक्कीस", "बाईस बाइस", "तेईस तेइस", "चौबीस", "पच्चीस", "छब्बीस", "सत्ताईस सत्ताइस",
    "अट्ठाईस अठाईस अट्ठाइस", "उनतीस", "तीस", "इकतीस इकत्तीस", "बत्तीस", "तैंतीस", "चौंतीस",
    "पैंतीस", "छत्तीस", "सैंतीस", "अड़तीस", "उनतालीस", "चालीस", "इकतालीस", "बयालीस",
    "तैंतालीस", "चौवालीस चवालीस", "पैंतालीस", "छियालीस", "सैंतालीस", "अड़तालीस",
    "उनचास", "पचास", "इक्यावन", "बावन", "तिरपन तिरेपन", "चौवन", "पचपन", "छप्पन",
    "सत्तावन", "अट्ठावन अठावन", "उनसठ", "साठ", "इकसठ", "बासठ", "तिरसठ तिरेसठ", "चौंसठ",
    "पैंसठ", "छियासठ", "सड़सठ", "अड़सठ", "उनहत्तर", "सत्तर", "इकहत्तर", "बहत्तर", "तिहत्तर",
    "चौहत्तर", "पचहत्तर", "छिहत्तर", "सतहत्तर", "अठहत्तर", "उन्यासी उनासी", "अस्सी", "इक्यासी",
    "बयासी", "तिरासी", "चौरासी", "पचासी", "छियासी", "सत्तासी", "अट्ठासी अठासी", "नवासी",
    "नब्बे", "इक्यानवे इक्यानबे", "बानवे बानबे", "तिरानवे", "चौरानवे", "पचानवे पंचानवे",
    "छियानवे", "सत्तानवे", "अट्ठानवे अठानवे", "निन्यानवे",
]  # fmt: skip
ONES = "zero one two three four five six seven eight nine".split()
TEENS = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
REPEAT = {"double": 2, "triple": 3}


def _key(word: str) -> str:
    """The word as gate.plain leaves it: English words in Hindi letters become English."""
    from speech.gate import plain  # gate uses this module; import here to avoid a loop

    return plain(word)


def _values() -> dict[str, int]:
    found = {_key(w): n for n, words in enumerate(HINDI) for w in words.split()}
    found |= {w: n for n, w in enumerate(ONES)} | {w: 10 + n for n, w in enumerate(TEENS)}
    found |= {w: 20 + 10 * n for n, w in enumerate(TENS)}
    return found


_VALUES: dict[str, int] | None = None


def value(word: str) -> str | None:
    """The digits of one word that is a number ("बासठ", "62", "sixty"), else None."""
    global _VALUES
    if _VALUES is None:
        _VALUES = _values()
    if word.isdigit():
        return "".join(str(int(c)) for c in word)  # Hindi digits ६२ too
    found = _VALUES.get(word)
    return None if found is None else str(found)


def as_digits(words: list[str]) -> list[str]:
    """Words, with every number as single digits: "seventy two" and "बहत्तर" are 7 2,
    "double nine" is 9 9. Expects words already through gate.plain."""
    out: list[str] = []
    times, tens = 1, False
    for word in words:
        if word in REPEAT:
            times = REPEAT[word]
            continue
        digits = value(word)
        if digits is None:
            out += ["double" if times == 2 else "triple"] if times > 1 else []
            out.append(word)
            times, tens = 1, False
            continue
        if tens and len(digits) == 1 and digits != "0":  # "seventy two": 70 then 2 is 72
            out[-1] = digits
        else:
            out += list(digits * times)
        tens = word in TENS
        times = 1
    out += ["double" if times == 2 else "triple"] if times > 1 else []
    return out
