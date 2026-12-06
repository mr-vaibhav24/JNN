"""The writing rule for mixed Hindi and English (JNN-053).

The rule: Hindi words in Hindi letters, English words in English letters.
"मेरे घर के पास street light तीन दिन से off है".

Whisper often writes an English word in Hindi letters, as it sounds ("स्ट्रीट लाइट"). That is the
same word, so it must not count as a mistake. This table knows the English words that callers use
most in complaints, with the ways Whisper writes them. `english_letters` writes them in English
letters, so both ways of writing compare as one. Only whole words from the table are changed.
"""

import unicodedata

# English word: the ways it is written in Hindi letters.
WORDS: dict[str, tuple[str, ...]] = {
    "address": ("एड्रेस", "एड्रैस", "ऐड्रेस"),
    "cancel": ("कैंसल", "कैंसिल"),
    "cattle": ("कैटल",),
    "check": ("चेक", "चैक"),
    "colony": ("कॉलोनी", "कालोनी", "कोलोनी"),
    "complaint": ("कंप्लेंट", "कम्प्लेंट", "कंप्लेन", "कम्प्लेन", "कंप्लेंट्स"),
    "correct": ("करेक्ट", "कररेक्ट", "करैक्ट"),
    "days": ("डेज़", "डेज", "डेस"),
    "dead": ("डेड",),
    "dirty": ("डर्टी",),
    "dog": ("डॉग", "डोग"),
    "double": ("डबल",),
    "drain": ("ड्रेन",),
    "eight": ("एट",),
    "eighty": ("एटी", "ऐटी"),
    "encroachment": ("एनक्रोचमेंट", "इनक्रोचमेंट"),
    "fifty": ("फ़िफ़्टी", "फिफ्टी"),
    "five": ("फ़ाइव", "फाइव"),
    "fix": ("फ़िक्स", "फिक्स"),
    "fogging": ("फॉगिंग", "फोगिंग"),
    "forty": ("फ़ोर्टी", "फोर्टी", "फॉर्टी"),
    "four": ("फ़ोर", "फोर", "फॉर"),
    "garbage": ("गार्बेज", "गारबेज", "गार्बेज़"),
    "grass": ("ग्रास",),
    "handpump": ("हैंडपंप", "हैंडपम्प", "हेंडपंप"),
    "house": ("हाउस",),
    "hundred": ("हंड्रेड", "हन्ड्रेड", "हंड्रड"),
    "light": ("लाइट", "लाईट"),
    "main": ("मेन", "मैन"),
    "mobile": ("मोबाइल", "मोबाईल"),
    "mosquito": ("मॉस्किटो", "मोस्किटो", "मस्किटो"),
    "nine": ("नाइन",),
    "ninety": ("नाइंटी", "नाइनटी"),
    "no": ("नो",),
    "number": ("नंबर", "नम्बर"),
    "off": ("ऑफ़", "ऑफ", "आफ"),
    "okay": ("ओके", "ओक़े"),
    "one": ("वन",),
    "overflow": ("ओवरफ़्लो", "ओवरफ्लो"),
    "park": ("पार्क",),
    "pickup": ("पिकअप", "पिक-अप"),
    "please": ("प्लीज़", "प्लीज"),
    "pothole": ("पॉटहोल", "पोटहोल", "पॉथोल"),
    "public": ("पब्लिक",),
    "register": ("रजिस्टर", "रेजिस्टर"),
    "right": ("राइट", "राईट"),
    "road": ("रोड",),
    "sector": ("सेक्टर",),
    "seven": ("सेवन",),
    "seventy": ("सेवंटी", "सेवेंटी", "सेवनटी"),
    "sewer": ("सीवर",),
    "shop": ("शॉप", "शोप"),
    "six": ("सिक्स",),
    "sixty": ("सिक्सटी", "सिक्स्टी"),
    "stop": ("स्टॉप", "स्टोप"),
    "stray": ("स्ट्रे",),
    "street": ("स्ट्रीट",),
    "supply": ("सप्लाई", "सप्लाय"),
    "tax": ("टैक्स",),
    "ten": ("टेन",),
    "thank": ("थैंक", "थेंक"),
    "thirty": ("थर्टी",),
    "three": ("थ्री",),
    "toilet": ("टॉयलेट", "टोयलेट", "टॉयलट"),
    "triple": ("ट्रिपल",),
    "twelve": ("ट्वेल्व", "ट्वेल्भ"),
    "twenty": ("ट्वेंटी", "ट्वेन्टी"),
    "two": ("टू",),
    "ward": ("वार्ड",),
    "water": ("वॉटर", "वाटर"),
    "week": ("वीक",),
    "wrong": ("रॉन्ग", "रोंग", "रांग"),
    "yes": ("यस", "येस"),
    "you": ("यू",),
    "zero": ("ज़ीरो", "जीरो"),
}


def sound_key(word: str) -> str:
    """ज़ and ज, ँ and ं are written differently but sound the same."""
    text = unicodedata.normalize("NFD", word).replace("़", "").replace("ँ", "ं")
    return unicodedata.normalize("NFC", text)


ENGLISH: dict[str, str] = {sound_key(h): e for e, hindi in WORDS.items() for h in hindi}


EDGES = "।.,?!;:\"'()"


def english_words(text: str) -> str:
    """Like english_letters, for text as a listener writes it: punctuation and spaces are kept.
    IndicConformer writes every English word in Hindi letters; Neha understands "yes" and
    "seventy two" in English letters (JNN-053)."""
    out = []
    for word in text.split(" "):
        core = word.strip(EDGES)
        english = ENGLISH.get(sound_key(core)) if core else None
        out.append(word.replace(core, english, 1) if english else word)
    return " ".join(out)


def english_letters(text: str) -> str:
    """English words from the table, written in English letters. Other words stay as they are.
    Expects words without punctuation, one space between them."""
    return " ".join(ENGLISH.get(sound_key(word), word) for word in text.split())
