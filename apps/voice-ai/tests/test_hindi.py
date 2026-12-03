import pytest

from agent import hindi


@pytest.mark.parametrize(
    ("words", "number"),
    [
        ("bahetar", 72), ("बहत्तर", 72), ("ward bahattar", 72), ("वार्ड नंबर ७२", 72),
        ("ward no 72", 72), ("mera ward chavalis hai", 44), ("एक सौ पाँच", 105),
        ("ek sau pachas", 150), ("sau", 100), ("do", 2), ("ward 9", 9), ("seventy", 70),
        ("Malviya Nagar", None), ("", None), ("72 ya 73", None), ("0", None), ("5000", None),
    ],
)  # fmt: skip
def test_ward_numbers(words: str, number: int | None) -> None:
    assert hindi.ward_number(words) == number


@pytest.mark.parametrize(
    ("words", "phone"),
    [
        ("9876543210", "9876543210"), ("98765 43210", "9876543210"),
        ("९८७६५४३२१०", "9876543210"), ("+91 98765 43210", "9876543210"),
        ("mera number 09876543210 hai", "9876543210"),
        ("nau aath saat chhe paanch char teen do ek zero", "9876543210"),
        ("नौ आठ सात छह पाँच चार तीन दो एक शून्य", "9876543210"),
        ("double nau triple saat nau nau nau nau nau", "9977799999"),
        ("98 76 54 32 10", "9876543210"), ("अट्ठानवे छिहत्तर चौवन बत्तीस दस", "9876543210"),
        ("12345", None), ("1234567890", None), ("hello", None), ("987654321012", None),
    ],
)  # fmt: skip
def test_phone_numbers(words: str, phone: str | None) -> None:
    assert hindi.phone_number(words) == phone


def test_every_number_word_has_one_meaning() -> None:
    assert len(hindi.NUMBERS) == 100
    for number, words in enumerate(hindi.NUMBERS):
        # The first word is Devanagari and always exact.
        assert hindi.VALUES[hindi.plain(words.split()[0])] == number


@pytest.mark.parametrize(
    ("words", "answer"),
    [
        ("haan ji", True), ("हाँ", True), ("Yes.", True), ("सही है", True), ("nahi", False),
        ("नहीं, गलत है", False), ("haan nahi", False), ("yes no", False), ("pata", None),
        ("कल", None), ("ok do it", True), ("not yes", False),
    ],
)  # fmt: skip
def test_yes_and_no(words: str, answer: bool | None) -> None:
    assert hindi.yes_or_no(words) is answer


def test_codes_and_categories() -> None:
    assert hindi.ticket_code("status of jnn 0000012 please") == "JNN-0000012"
    assert hindi.ticket_code("JNN-००००१२३") == "JNN-0000123"
    assert hindi.ticket_code("0000012") is None
    assert hindi.spoken("JNN-0000012").endswith("0 0 0 0 0 1 2")
    assert hindi.category("gali ki light band hai") == "LIGHT"
    assert hindi.category("कुत्ता मरा पड़ा है") == "DEAD"
    assert hindi.category("namaste") is None


def test_every_spelling_means_one_number() -> None:
    seen: dict[str, int] = {}
    for number, words in enumerate(hindi.NUMBERS):
        for word in words.split():
            if not word.isascii():
                assert seen.setdefault(hindi.plain(word), number) == number, word


@pytest.mark.parametrize("words", ["वार्ड बहत्तर", "वार्ड नंबर बहत्र।", "वार्ड बहत्तरे", "वाल्ड बहतर।"])
def test_spellings_of_speech_models(words: str) -> None:
    assert hindi.ward_number(words) == 72


@pytest.mark.parametrize(
    "words",
    [
        "नौ आठ सात छह पाँच चार तीन दो एक शून्य", "नव, आठ, साथ, छेह, पान्च, चार, तीन, दो, एक, शून्य।",
        "9, 8, 7, 6, 5, 4, 3, 2, 1, 0", "98765 43210",
        "नो, आठ, साथ, छेह, पांच, चार, तीन, दो, एक, शून्य।",
    ],
)  # fmt: skip
def test_phone_numbers_of_speech_models(words: str) -> None:
    assert hindi.phone_number(words) == "9876543210"


@pytest.mark.parametrize(
    ("words", "said"),
    [
        ("हां जी, सही है।", True),
        ("हाँ", True),
        ("नहीं, यह गलत है।", False),
        ("नही", False),
        ("पता", None),
    ],
)
def test_yes_and_no_of_speech_models(words: str, said: bool | None) -> None:
    assert hindi.yes_or_no(words) is said
