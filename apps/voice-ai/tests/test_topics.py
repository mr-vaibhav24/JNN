"""Neha's topics must use only codes of the official Nagar Nigam list."""

import json
from pathlib import Path

from agent import topics

OFFICIAL = Path(__file__).parents[2] / "api" / "app" / "data" / "nigam_categories.json"


def test_every_code_is_in_the_official_list() -> None:
    kinds = json.loads(OFFICIAL.read_text(encoding="utf-8"))["categories"]
    subs = {s["code"] for k in kinds for s in k["subcategories"]}
    for topic in topics.TOPICS:
        assert topic.category in {k["code"] for k in kinds}, topic.name
        assert topic.other is None or topic.other in subs, topic.name
        assert topic.other is None or topic.other.startswith(topic.category + "_"), topic.name
        assert topic.ask.keys() == {"hi", "en"}, topic.name
        for choice in topic.choices:
            assert choice.code in subs, choice.code


def test_the_more_exact_choice_wins() -> None:
    found = topics.match("kutta mar gaya hai")
    assert found is not None and found[1] is not None and found[1].code == "N101_10"
    found = topics.match("bahut kutte hain")
    assert found is not None and found[1] is not None and found[1].code == "N110_76"
    found = topics.match("safai karwani hai")
    assert found is not None and found[0].name == "cleaning" and found[1] is None
    assert topics.match("namaste") is None


def test_street_light_is_the_thing_not_the_whole_street() -> None:
    for said in ("street light रात भर बंद रहती है", "स्ट्रीट लाइट रात भर बंद रहती है"):
        found = topics.match(said)
        assert found is not None and found[1] is not None and found[1].code == "N148_225"
    found = topics.match("पूरी गली की लाइट बंद है")  # the whole lane
    assert found is not None and found[1] is not None and found[1].code == "N148_232"
