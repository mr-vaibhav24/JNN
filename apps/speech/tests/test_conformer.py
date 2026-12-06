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
