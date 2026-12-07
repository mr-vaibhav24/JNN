"""How Neha says each sentence. Indic Parler-TTS takes a plain description of the voice, so the
same speaker can sound curious when she asks, gentle when she says sorry and glad when the work
is done, as a person does on the phone. Only fixed words of our own go into the description."""

import re

BASE = (
    "{speaker} speaks in a warm, friendly and natural voice at a moderate pace, like a helpful"
    " person on a phone call, {mood}. The recording is very clear and close, with no background"
    " noise."
)
SORRY = re.compile(r"माफ़|माफ|क्षमा|ओह|परेशानी|sorry|trouble", re.IGNORECASE)
GLAD = re.compile(r"धन्यवाद|बढ़िया|शुक्रिया|नमस्ते|thank|hello|good day", re.IGNORECASE)


def mood(sentence: str) -> str:
    """The feeling for one sentence, from its words alone."""
    digits = sum(c.isdigit() for c in sentence)
    if digits >= 4 or re.search(r"(\b\w\b\s+){4,}", sentence):
        return "slowly and very clearly, as if reading out a number"  # a number must be heard right
    if SORRY.search(sentence):
        return "soft, caring and a little apologetic"
    if sentence.rstrip().endswith("?"):
        return "with a gently rising, attentive and curious tone"
    if GLAD.search(sentence):
        return "cheerful and pleased"
    return "calm and reassuring"


def describe(sentence: str, speaker: str) -> str:
    return BASE.format(speaker=speaker, mood=mood(sentence))
