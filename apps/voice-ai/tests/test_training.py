import json
from pathlib import Path

import pytest

from agent import training


@pytest.mark.parametrize(
    ("heard", "correct", "errors"),
    [
        ("light band hai", "light band hai", 0),
        ("light band", "light band hai", 1),
        ("lite band hai", "light band hai", 1),
        ("light light band hai", "light band hai", 1),
        ("", "नाली जाम", 2),
        ("a b", "", 2),
    ],
)
def test_word_errors(heard: str, correct: str, errors: int) -> None:
    assert training.word_errors(heard, correct) == errors


def test_repeats_and_empty_lines_are_left_out() -> None:
    line = json.dumps({"heard": " a  b ", "correct": "a c"})
    empty = json.dumps({"heard": "a", "correct": " "})
    pairs = training.read([line, "", line, empty])
    assert pairs == [("a b", "a c")]
    assert training.error_rate(pairs) == 0.5 and training.error_rate([]) == 0


def test_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "in.jsonl"
    rows = [{"heard": f"TEST {n}", "correct": f"TEST  {n}"} for n in range(300)]
    source.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    training.main(str(source), str(tmp_path / "out"))
    found = {
        name: (tmp_path / "out" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
        for name in ("train", "check")
    }
    assert len(found["train"]) + len(found["check"]) == 300
    assert 10 <= len(found["check"]) <= 60  # about one in ten
    assert not set(found["train"]) & set(found["check"])
    assert "words heard wrongly: 0.0%" in capsys.readouterr().out
