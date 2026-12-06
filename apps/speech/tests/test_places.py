"""The careful fix for place names Whisper nearly heard right (JNN-053). No model is needed."""

import pytest

from speech.places import closest, distance, fix_places, key, places


@pytest.mark.parametrize(
    ("heard", "fixed"),
    [
        ("मालवी नगर में कचरा है।", "मालवीय नगर में कचरा है।"),
        ("वैसाली नगर, गली तीन", "वैशाली नगर, गली तीन"),
        ("मानसरोबर सेक्टर पांच", "मानसरोवर सेक्टर पांच"),
        ("(वैसाली नगर)", "(वैशाली नगर)"),
        ("civil line ke paas", "civil lines ke paas"),
        ("वैशालीनगर सेक्टर फोर", "वैशाली नगर सेक्टर फोर"),  # joined into one word
    ],
)
def test_a_nearly_right_place_is_written_as_on_the_list(heard: str, fixed: str) -> None:
    assert fix_places(heard) == fixed


@pytest.mark.parametrize(
    "said",
    [
        "मेरा नाम सुनीता है",
        "हमारे मुहल्ले में पानी नहीं आ रहा",
        "सोडाला में पानी भरा है",  # already right: the next word is not taken in
        "जौहरी बाजार",  # another spelling of the same sound stays as it was heard
        "हाँ जी",
        "",
    ],
)
def test_other_words_are_left_alone(said: str) -> None:
    assert fix_places(said) == said


def test_spelling_that_does_not_change_the_sound_is_the_same() -> None:
    assert key("जौहरी बाज़ार") == key("जौहरी बाजार")
    assert key("Civil Lines") == "civillines"


def test_distance_stops_early_when_far() -> None:
    assert distance("मालवीनगर", "मालवीयनगर", 2) == 1
    assert distance("abc", "xyzxyz", 1) == 2


def test_no_guess_when_two_places_are_as_close() -> None:
    assert closest("चांदपोल") is not None
    assert closest("तापनगर") is None  # starts with another letter than प्रताप नगर


def test_the_list_is_clean() -> None:
    found = places()
    assert len(found) >= 100
    assert len({p.key for p in found}) == len(found)
