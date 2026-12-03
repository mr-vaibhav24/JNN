"""Understands numbers and yes/no as people say them in Hindi, Hinglish and English."""

import re
import unicodedata

# 0 to 99. Each word group: Devanagari first, then spellings in English letters.
NUMBERS = [
    "शून्य जीरो ज़ीरो shunya zero", "एक ek one", "दो do two", "तीन teen tin three",
    "चार char chaar four", "पांच पाँच paanch panch five", "छह छः छे chhah chah chhe che six",
    "सात saat sat seven", "आठ aath ath eight", "नौ nau no nine", "दस das dus ten",
    "ग्यारह gyarah gyara eleven", "बारह barah bara twelve", "तेरह terah thirteen",
    "चौदह chaudah fourteen", "पंद्रह पन्द्रह pandrah fifteen", "सोलह solah sixteen",
    "सत्रह satrah seventeen", "अठारह atharah athara eighteen", "उन्नीस unnis nineteen",
    "बीस bees bis twenty", "इक्कीस ikkis", "बाईस बाइस bais baees", "तेईस तेइस teis",
    "चौबीस chaubis", "पच्चीस pachis pacchis", "छब्बीस chhabbis chabbis", "सत्ताईस सत्ताइस sattais",
    "अट्ठाईस अठाईस अट्ठाइस atthais athais", "उनतीस untis unatis", "तीस tees thirty",
    "इकतीस इकत्तीस iktis ikattis", "बत्तीस battis", "तैंतीस taintis tentis", "चौंतीस chauntis",
    "पैंतीस paintis", "छत्तीस chhattis chattis", "सैंतीस saintis", "अड़तीस adtis artis",
    "उनतालीस untalis unchalis", "चालीस chalis forty", "इकतालीस iktalis", "बयालीस bayalis",
    "तैंतालीस taintalis", "चौवालीस चवालीस chauvalis chavalis", "पैंतालीस paintalis",
    "छियालीस chhiyalis chiyalis", "सैंतालीस saintalis", "अड़तालीस adtalis artalis",
    "उनचास unchas unanchas", "पचास pachas fifty", "इक्यावन ikyavan", "बावन bavan",
    "तिरपन तिरेपन tirpan", "चौवन chauvan", "पचपन pachpan", "छप्पन chhappan chappan",
    "सत्तावन sattavan", "अट्ठावन अठावन atthavan athavan", "उनसठ unsath", "साठ saath sixty",
    "इकसठ iksath", "बासठ basath", "तिरसठ तिरेसठ tirsath", "चौंसठ chaunsath", "पैंसठ painsath",
    "छियासठ chhiyasath chiyasath", "सड़सठ sadsath sarsath", "अड़सठ adsath arsath",
    "उनहत्तर unhattar unahattar", "सत्तर sattar seventy", "इकहत्तर ikhattar ikahattar",
    "बहत्तर bahattar bahetar bahatar", "तिहत्तर tihattar", "चौहत्तर chauhattar",
    "पचहत्तर pachhattar pachahattar", "छिहत्तर chhihattar chihattar", "सतहत्तर satahattar",
    "अठहत्तर athahattar", "उन्यासी उनासी unyasi unasi", "अस्सी assi eighty", "इक्यासी ikyasi",
    "बयासी bayasi", "तिरासी tirasi", "चौरासी chaurasi", "पचासी pachasi", "छियासी chhiyasi chiyasi",
    "सत्तासी satasi sattasi", "अट्ठासी अठासी atthasi athasi", "नवासी navasi", "नब्बे nabbe ninety",
    "इक्यानवे इक्यानबे ikyanve ikyanbe", "बानवे बानबे banve banbe", "तिरानवे tiranve",
    "चौरानवे chauranve", "पचानवे पंचानवे pachanve", "छियानवे chhiyanve", "सत्तानवे sattanve",
    "अट्ठानवे अठानवे atthanve", "निन्यानवे ninyanve",
]  # fmt: skip
REPEAT = {"double": 2, "डबल": 2, "triple": 3, "ट्रिपल": 3}
HUNDRED = {"सौ", "sau", "hundred"}
YES = (
    "हाँ हां हा जी सही ठीक बिल्कुल haan han ha ji sahi theek thik bilkul yes yeah yep ok okay correct right"
).split()
NO = "नहीं नही ना मत गलत ग़लत रुको nahi nahin na mat galat no nope not wrong stop cancel".split()


def plain(word: str) -> str:
    """The same key for different spellings of one word."""
    word = word.lower().strip(".,!?।:;\"'()")
    if word.isascii():
        for old, new in (("ee", "i"), ("oo", "u"), ("w", "v"), ("z", "j"), ("ph", "f")):
            word = word.replace(old, new)
        word = re.sub(r"([a-z])\1+", r"\1", word)
        return word
    # Speech models write बहत्तर also as बहत्र or बहत्तरे.
    word = unicodedata.normalize("NFD", word).replace("\u093c", "").replace("ँ", "ं")
    word = re.sub(r"[नम]्(?=[क-ह])", "ं", word).replace("्", "")
    word = re.sub(r"([क-ह])\1+", r"\1", word)
    return word[:-1] if len(word) > 4 and word.endswith("े") else word


VALUES = {plain(w): n for n, words in enumerate(NUMBERS) for w in words.split()}
# Only inside a phone number: these are also normal words.
IN_PHONE = {plain(w): n for w, n in (
    ("साथ", 7), ("सात", 7), ("आट", 8), ("आठ", 8), ("नव", 9), ("नो", 9), ("न", 9), ("छेह", 6), ("चहे", 6), ("छे", 6),
    ("शुन्य", 0), ("शून्या", 0), ("शूनिया", 0), ("ओ", 0), ("एक", 1), ("इक", 1), ("चर", 4), ("पाज", 5),
)}  # fmt: skip
VALUES.update({plain(w): n for w, n in (("saath", 60), ("sath", 60), ("saat", 7))})
# Sounds that speech models mix up, and signs that they add or drop.
ALIKE = str.maketrans("खघछझटठडढथधफभष", "कगचजततददतदपबश", "ािीुूेैोौंँः्ृॉॅआअइईउऊएऐओऔ़")


def sounds(word: str) -> str:
    """Only the hard sounds of a Hindi word: शूनिये and शून्य are the same."""
    word = unicodedata.normalize("NFD", word.strip(".,!?।:;\"'()"))
    return "" if word.isascii() else re.sub(r"(.)\1+", r"\1", word.translate(ALIKE))


def by_sound(numbers: range) -> dict[str, int]:
    """Words of one sound only (दो, नौ) are left out: too many other words sound like them."""
    found: dict[str, set[int]] = {}
    for n in numbers:
        for word in NUMBERS[n].split():
            if len(key := sounds(word)) > 1:
                found.setdefault(key, set()).add(n)
    return {key: values.pop() for key, values in found.items() if len(values) == 1}


DIGIT_SOUNDS, NUMBER_SOUNDS = by_sound(range(10)), by_sound(range(100))
NUMBER_SOUNDS.update({sounds(w): -1 for w in ("वार्ड", "नंबर", "नम्बर", "नहीं")})  # not numbers


def digits(text: str) -> str:
    """Changes Hindi digits to 0-9."""
    return "".join(str(int(c)) if c.isdigit() and not c.isascii() else c for c in text)


TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
ONES = "one two three four five six seven eight nine".split()


def split(text: str) -> list[str]:
    """The words, with English "seventy two" and "seventy-two" as 72."""
    out: list[str] = []
    before = ""
    for word in re.sub(r"[-,]", " ", digits(text)).split():
        bare = word.lower().strip(".,!?")
        if before in TENS and bare in ONES:
            out[-1] = str(20 + 10 * TENS.index(before) + ONES.index(bare) + 1)
        else:
            out.append(word)
        before = bare
    return out


def number_words(text: str) -> list[int]:
    """Every number in the text, in order."""
    found: list[int] = []
    for word in split(text):
        if re.fullmatch(r"\+?\d+[.,।]?", word):
            found.append(int(re.sub(r"\D", "", word)))
        elif plain(word) in VALUES:
            found.append(VALUES[plain(word)])
    return found


def ward_number(text: str) -> int | None:
    """ "ward bahetar" is 72, "वार्ड एक सौ पाँच" is 105. None if it is not clear."""
    words = split(text)
    said_ward = any(plain(w) in ("ward", "vard", "वारड", "वॉरड") for w in words)
    total, seen = 0, False
    for n, word in enumerate(words):
        key = plain(word)
        if key in {plain(h) for h in HUNDRED} and (seen or n == 0):
            total, seen = max(total, 1) * 100, True
            continue
        value = int(key) if key.isascii() and key.isdigit() else VALUES.get(key)
        if value is None and said_ward:  # without "ward" it may be the name of a place
            value = NUMBER_SOUNDS.get(sounds(word))
        if value is None or value < 0:
            continue
        # "no 72" and "number 72" say number first; "no" alone is not a ward.
        if key in ("no", "do", "ek") and not seen and n + 1 < len(words):
            follows = plain(words[n + 1])
            if follows.isdigit() or (follows in VALUES and follows not in ("sau",)):
                continue
        if seen and total % 100 != 0:
            return None
        total, seen = total + value, True
    return total if seen and 0 < total < 1000 else None


def phone_number(text: str) -> str | None:
    """A mobile number said in digits, pairs or words: "nau aath double saat ..."."""
    out, repeat = "", 1
    for word in split(text):
        key = plain(word)
        if key in REPEAT:
            repeat = REPEAT[key]
            continue
        if re.fullmatch(r"\+?\d+", key):
            part = key.lstrip("+")
        elif key in IN_PHONE or key in VALUES:
            part = str(IN_PHONE.get(key, VALUES.get(key)))
        elif sounds(word) in DIGIT_SOUNDS:
            part = str(DIGIT_SOUNDS[sounds(word)])
        else:
            continue
        out += part * repeat
        repeat = 1
    if len(out) == 12 and out.startswith("91"):
        out = out[2:]
    elif len(out) == 11 and out.startswith("0"):
        out = out[1:]
    return out if re.fullmatch(r"[6-9]\d{9}", out) else None


def yes_or_no(text: str) -> bool | None:
    """None if it is not clear. A "no" anywhere wins, so nothing is done by mistake."""
    words = {plain(w) for w in text.split()}
    if words & {plain(w) for w in NO}:
        return False
    return True if words & {plain(w) for w in YES} else None


def ticket_code(text: str) -> str | None:
    found = re.search(r"(?:jnn)[\s-]*(\d{7,12})\b", digits(text), re.IGNORECASE)
    return f"JNN-{found.group(1)}" if found else None


def spoken(code: str) -> str:
    """Reads a complaint number digit by digit."""
    return " ".join(c for c in code if c.isalnum())


CATEGORY_WORDS = {
    "LIGHT": "light लाइट bijli बिजली bulb बल्ब pole खंभा khamba streetlight lamp",
    "GARBAGE": "garbage कचरा kachra kooda कूड़ा kuda trash waste गंदगी gandagi",
    "DRAIN": "drain नाली nali sewer सीवर gutter नाला nala chamber चैंबर",
    "ROAD": "road सड़क sadak gaddha गड्ढा gaddhe गड्ढे pothole",
    "WATER": "water पानी pani paani leakage pipeline नल nal",
    "DEAD": "dead मरा मृत mara mari",
    "ANIMAL": "animal dog कुत्ता kutta kutte कुत्ते cow गाय gaay bandar बंदर cattle",
    "PARK": "park पार्क garden बगीचा",
    "TOILET": "toilet शौचालय shauchalay",
    "ENCROACH": "encroachment अतिक्रमण atikraman kabja कब्जा",
    "TREE": "tree पेड़ ped branch",
    "MOSQUITO": "mosquito mosquitoes मच्छर machhar machar fogging",
}


def category(text: str) -> str | None:
    words = {w.lower().strip(".,!?।") for w in text.split()}
    for code, names in CATEGORY_WORDS.items():
        if words & set(names.split()):
            return code
    return None
