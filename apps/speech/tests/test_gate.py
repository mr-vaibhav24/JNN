"""The fixed test sets and the gate (JNN-056). No model is needed."""

import json
from pathlib import Path

import pytest

from speech import gate
from speech.gate import Edits, Entity, Row, Scores


def test_counting_word_and_letter_mistakes() -> None:
    edits = gate.word_edits("वार्ड नंबर बहत्तर।", "वार्ड नबर बहत्तर है")
    assert edits == Edits(hits=2, changed=1, removed=0, added=1)
    assert gate.rate(edits) == pytest.approx(2 / 3)
    assert gate.match_rate(edits) == pytest.approx(2 / 4)
    assert gate.rate(gate.letter_edits("abc", "abd")) == pytest.approx(1 / 3)
    assert gate.rate(Edits()) == 0.0 and gate.rate(Edits(added=2)) == 1.0
    assert gate.match_rate(Edits()) == 0.0


def test_the_match_error_rate_is_never_above_one() -> None:
    edits = gate.word_edits("हाँ", "हाँ जी हाँ जी सही है")
    assert gate.rate(edits) == 5 and gate.match_rate(edits) < 1


def test_punctuation_and_case_do_not_count() -> None:
    assert gate.plain("Ward, number 72!  हाँ जी।") == "ward number 72 हां जी"
    assert gate.word_edits("Yes, that is correct.", "yes that is correct").wrong == 0
    assert gate.word_edits("हाँ, जौहरी बाज़ार", "हां जौहरी बाजार").wrong == 0


def test_places_and_numbers_count_most() -> None:
    ward = Entity("ward", ("72", "बहत्तर"))
    mobile = Entity("mobile", ("9876543210",))
    other = Entity("other", ("हाँ",))
    assert ward.found_in("वार्ड बहत्तर") and ward.found_in("ward 72.")
    assert not ward.found_in("ward 720") and not ward.found_in("ward 62")
    assert mobile.found_in("98765 43210") and not mobile.found_in("98765 43211")
    # A missed ward weighs 3, a missed "yes" 1.
    assert gate.entity_error([([ward, other], "वार्ड बासठ, हाँ")]) == pytest.approx(3 / 4)
    assert gate.entity_error([([ward, other], "वार्ड बहत्तर, ना")]) == pytest.approx(1 / 4)
    assert gate.entity_error([([], "anything")]) == 0.0


def test_scoring_a_set() -> None:
    rows = [Row("वार्ड नंबर बहत्तर", entities=(Entity("ward", ("72",)),)), Row("हाँ जी")]
    scores = gate.score_set(rows, ["वार्ड नंबर 72", "हाँ जी"])
    assert scores.wer == pytest.approx(1 / 5) and scores.entity == 0 and scores.rows == 2


def scores(wer: float, entity: float = 0.1) -> Scores:
    return Scores(wer=wer, cer=wer / 2, mer=wer, entity=entity, rows=8)


OLD = {name: scores(0.30) for name in gate.SETS}


def test_a_better_model_passes() -> None:
    new = {**OLD, "places": scores(0.20, entity=0.05)}
    verdict = gate.gate(OLD, new)
    assert verdict.passed and verdict.report.startswith("PASS")
    assert "places, words: 30.0% -> 20.0%" in verdict.report


def test_worse_anywhere_fails_even_if_better_elsewhere() -> None:
    new = {**OLD, "places": scores(0.10), "telephone": scores(0.35)}
    verdict = gate.gate(OLD, new)
    assert not verdict.passed and verdict.report.startswith("FAIL")
    assert any(w.startswith("telephone, words") for w in verdict.worse)


def test_one_more_wrong_place_fails() -> None:
    verdict = gate.gate(OLD, {**OLD, "mixed": scores(0.10, entity=0.11)})
    assert not verdict.passed and verdict.worse == ["mixed, places and numbers: 10.0% -> 11.0%"]


def test_a_small_change_is_the_same_and_the_same_is_not_enough() -> None:
    verdict = gate.gate(OLD, {name: scores(0.305) for name in gate.SETS})
    assert not verdict.passed and not verdict.worse and "better on no test set" in verdict.report


def test_a_missing_set_fails() -> None:
    new = {name: scores(0.1) for name in gate.SETS if name != "telephone"}
    assert gate.gate(OLD, new).worse == ["telephone: not tested"]


def test_the_four_fixed_sets_are_ready() -> None:
    for name in gate.SETS:
        rows = gate.read_set(gate.FOLDER / f"{name}.jsonl")
        assert len(rows) >= 20 and all(r.text and (r.say or r.audio) for r in rows)
        voices = ("hf_alpha", "hf_beta", "af_heart")
        assert all(r.voice in voices and r.language in ("hi", "en") for r in rows)
        assert all(e.kind in gate.WEIGHTS for r in rows for e in r.entities)
    phone = gate.read_set(gate.FOLDER / "telephone.jsonl")
    assert all(r.phone for r in phone)
    assert all(r.entities for r in gate.read_set(gate.FOLDER / "places.jsonl"))


def test_running_with_made_up_ears(tmp_path: Path) -> None:
    for name in gate.SETS:
        line = {"text": "हाँ जी", "say": "हाँ जी", "entities": [{"kind": "other", "forms": ["हाँ"]}]}
        (tmp_path / f"{name}.jsonl").write_text(json.dumps(line) + "\n\n", encoding="utf-8")
    results = gate.run(lambda row: row.text, tmp_path)
    assert set(results) == set(gate.SETS) and all(s.wer == 0 for s in results.values())
    saved = tmp_path / "r.json"
    saved.write_text(json.dumps({k: v.__dict__ for k, v in results.items()}), encoding="utf-8")
    assert gate.load(str(saved)) == results


def test_an_english_word_in_hindi_letters_is_the_same_word() -> None:
    assert gate.plain("स्ट्रीट लाइट ऑफ़ है।") == "street light off है"
    edits = gate.word_edits("मेरे घर के पास street light off है", "मेरे घर के पास स्ट्रीट लाइट ऑफ है")
    assert edits.wrong == 0


def test_data_for_nehas_score_keeps_no_words(tmp_path: Path) -> None:
    from speech.ears import Hearing

    ward = Entity("ward", ("72", "बहत्तर"))
    rows = [
        {"text": "वार्ड नंबर बहत्तर", "say": "वार्ड नंबर बहत्तर", "entities": [asdict_entity(ward)]},
        {"text": "पानी नहीं आ रहा है", "say": "पानी नहीं आ रहा है", "phone": True},
        {"text": "hello", "say": "hello", "language": "en"},
    ]
    for name in gate.SETS:
        (tmp_path / f"{name}.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8"
        )

    def listen(row: Row) -> Hearing:
        heard = "वार्ड नंबर 72" if row.voice == "hf_alpha" else "वार्ड नंबर बासठ"
        if not row.entities:
            heard = row.text
        return Hearing(heard, avg_logprob=-0.2, words=[("वार्ड", 0.9), ("72", 0.61234)])

    found = list(gate.signal_rows(listen, tmp_path))
    # Hindi: two voices, clear and by telephone (a telephone row only by telephone); English once
    assert len(found) == 4 * (4 + 2 + 1)
    first = found[0]
    assert first["right"] is True and first["words"] == [0.9, 0.6123] and first["phone"] is False
    assert [f["right"] for f in found[:4]] == [True, True, False, False]  # बासठ is not 72
    assert all("text" not in f and "heard" not in f for f in found)
    assert gate.heard_right(Row("पानी दो दिन से नहीं आ रहा", "x"), "पानी दो दिन से नई आ रहा") is True
    assert gate.heard_right(Row("पानी नहीं आ रहा", "x"), "खाना") is False


def asdict_entity(entity: Entity) -> dict[str, object]:
    return {"kind": entity.kind, "forms": list(entity.forms)}
