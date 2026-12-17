"""FP-103 (the portfolio's SIM-11): the same task four ways, compared fairly (tools/four_ways.py, about a minute).
These pin the pieces and a few starts, not the whole run: DD-012 gives its numbers."""
import importlib.util
import sys

import pytest

from test_ladder import ROOT

pytest.importorskip("funground")

from funground_physics.honest import traceable  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
spec = importlib.util.spec_from_file_location("four_ways", ROOT / "tools" / "four_ways.py")
four = importlib.util.module_from_spec(spec)
spec.loader.exec_module(four)


def test_the_test_starts_are_unseen_by_tuning_and_training():
    assert set(four.TEST).isdisjoint(four.TUNE)
    assert max(four.TEST) < 1000                     # cross_entropy trains on 1000 onwards and checks on 1500 onwards


def test_pid_balances_a_start_and_survives_a_kick_on_off_and_the_model_of_a_person_do_not():
    assert four.score(four.pid(4, 0.25), 1) == (500, 70)
    assert four.lasts(four.on_off(0), 1) == 120
    assert four.lasts(four.by_hand, 1) == 17
    assert four.lasts(four.nothing, 1) == 39               # doing nothing lasts longer than the model of a person


def test_a_start_that_barely_leans_stays_up_whatever_you_do():
    """Seed 9 leans 0.22°: doing nothing lasts the whole episode. Time alone cannot score it; the kick test can."""
    assert four.lasts(four.nothing, 9) == four.LIMIT
    assert four.score(four.nothing, 9) == (four.LIMIT, 0)


def test_the_sign_test_and_its_lines():
    assert four.sign_test(6, 0) == pytest.approx(1 / 64)
    assert four.sign_test(3, 3) == pytest.approx(42 / 64)
    assert four.P == pytest.approx(0.05 / 6)
    line = four.difference_line("PID", "learned", 35, 0, 2.9e-11)
    assert "p below 0.001" in line.text and traceable(line) == []
    result = four.result_line("PID", [(500, 70), (500, 80), (250, 0)], 1455)
    assert result.text.startswith("PID: on the same 3 unseen starts it kept the pole up 13.9 s on average")
    assert traceable(result) == []
