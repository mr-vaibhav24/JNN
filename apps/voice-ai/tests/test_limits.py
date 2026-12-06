"""Choosing Neha's two limits from pieces whose right words are known (JNN-054)."""

import json

import pytest

from agent.limits import ASK, GO, lowest, pairs, suggest
from agent.sure import Calibration, fit


def line(logprob: float, right: bool, words: tuple[float, ...] = (0.9,)) -> str:
    return json.dumps({
        "avg_logprob": logprob, "no_speech_prob": 0.0, "compression_ratio": 1.0,
        "words": list(words), "right": right,
    })  # fmt: skip


def test_lines_become_scores_and_rightness() -> None:
    found = pairs([line(-0.05, True), "", line(-2.0, False, (0.1,))])
    assert len(found) == 2
    assert found[0][0] > found[1][0] and found[0][1] is True and found[1][1] is False


def test_the_lowest_score_with_enough_right() -> None:
    calibration = Calibration((0.3, 0.6, 0.9), (0.2, 0.7, 0.95))
    assert lowest(calibration, GO) == pytest.approx(0.601)
    assert lowest(calibration, ASK) == pytest.approx(0.301)
    assert lowest(calibration, 0.1) == 0.0
    assert lowest(calibration, 0.99) == 1.0
    assert lowest(fit([]), GO) == 1.0


def test_limits_keep_wrong_pieces_from_going_on_unchecked() -> None:
    sure = [line(-0.02, True)] * 40 + [line(-0.02, False)] * 1
    middle = [line(-0.6, True, (0.6,))] * 14 + [line(-0.6, False, (0.6,))] * 6
    unsure = [line(-2.5, False, (0.1,))] * 15 + [line(-2.5, True, (0.1,))] * 5
    report = suggest(pairs(sure + middle + unsure))
    assert report.pieces == 81 and report.right == pytest.approx(59 / 81)
    assert report.go == pytest.approx(41 / 81)  # only the sure ones go on
    assert report.check == pytest.approx(20 / 81) and report.again == pytest.approx(20 / 81)
    assert report.wrong_go == pytest.approx(1 / 41)
    assert report.limits.low <= report.limits.high
    assert report.error_after <= report.error_before
    assert "JNN_SURE_HIGH=" in report.text() and "ask again 25%" in report.text()


def test_no_pieces_is_an_error() -> None:
    with pytest.raises(ValueError):
        suggest([])
