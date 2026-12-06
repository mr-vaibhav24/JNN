"""The second listener, IndicConformer (JNN-053). The model itself is not needed here."""

import pytest
from pydantic import ValidationError

from speech.conformer import join
from speech.settings import Settings


def test_pieces_are_joined_into_words_as_sure_as_their_least_sure_piece() -> None:
    pieces = [("▁वार्ड", 0.9), ("▁बा", 0.8), ("सठ", 0.3), ("▁", 0.99), ("में", 0.7)]
    assert join(pieces) == [("वार्ड", 0.9), ("बासठ", 0.3), ("में", 0.7)]


def test_no_pieces_no_words() -> None:
    assert join([]) == []
    assert join([("▁", 0.9)]) == []


def test_it_can_be_chosen_as_main_or_trial_listener() -> None:
    chosen = Settings(_env_file=None, speech_ears="indic-conformer", speech_trial="indic-conformer")  # type: ignore[call-arg]
    assert chosen.speech_ears == chosen.speech_trial == "indic-conformer"
    with pytest.raises(ValidationError):
        Settings(_env_file=None, speech_ears="some-other-model")  # type: ignore[call-arg, arg-type]


def test_english_words_are_written_in_english_letters_with_punctuation_kept() -> None:
    from speech.mixed import english_words

    assert english_words("यस, करेक्ट है।") == "yes, correct है।"
    said = "वार्ड नंबर सेवेंटी टू में स्ट्रीट लाइट ऑफ है।"
    assert english_words(said) == "ward number seventy two में street light off है।"
    assert english_words("हाँ जी") == "हाँ जी"


def test_a_long_english_word_heard_with_one_sound_different_is_still_found() -> None:
    from speech.mixed import english_words, to_english

    assert to_english("इंक्रोचमेंट") == "encroachment"  # not in the table: one sound different
    assert to_english("पठोल") == "pothole" and to_english("कैतल") == "cattle"  # in the table
    heard = english_words("road पर बड़ा पठोल है, इंक्रोचमेंट भी।")
    assert heard == "road पर बड़ा pothole है, encroachment भी।"


def test_hindi_words_and_places_are_never_made_english() -> None:
    import re
    from pathlib import Path

    from speech.mixed import ENGLISH, sound_key, to_english

    for word in ("क़त्ल", "पतला", "समस्या", "शिकायत", "सुरक्षित", "त्रिपोलिया", "स्त्री", "ग्रेन"):
        assert to_english(word) is None, word
    root = Path(__file__).parents[1]
    words = set(re.findall(r"[ऀ-ॿ]+", (root / "speech" / "jaipur_places.txt").read_text("utf-8")))
    for path in (root / "testsets").glob("*.jsonl"):
        words |= set(re.findall(r"[ऀ-ॿ]+", path.read_text("utf-8")))
    guessed = {w: to_english(w) for w in words if to_english(w) and sound_key(w) not in ENGLISH}
    assert guessed == {}
