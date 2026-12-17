"""FP-104 (the portfolio's SIM-21): learning in stages against learning the hard stage directly (tools/stages.py,
a few minutes). These pin the stages and the rule for moving on, not the comparison: DD-013 gives its numbers."""
import importlib.util

import pytest

from test_ladder import ROOT

pytest.importorskip("funground")

from funground_physics.honest import traceable  # noqa: E402

spec = importlib.util.spec_from_file_location("stages", ROOT / "tools" / "stages.py")
stages = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stages)


def start_lean(stage, seed):
    return stages.Staged(stage).reset(seed=seed)[0][2] * 30          # degrees


def test_stage_1_leans_up_to_3_degrees_and_stage_2_further():
    first = [abs(start_lean(1, s)) for s in range(1, 41)]
    second = [abs(start_lean(2, s)) for s in range(1, 41)]
    assert max(first) <= 3 and max(second) <= 12 and max(second) > 3


def test_only_stage_3_kicks_the_pole_and_by_240_degrees_a_second():
    def spin_change(stage):
        env = stages.Staged(stage)
        env.reset(seed=5)
        for _ in range(60):
            env.step(1)
        before = env.pole.spin
        env.act(1)                                                   # the first physics step of agent step 60
        return env.pole.spin - before

    assert spin_change(2) == pytest.approx(0, abs=1)
    assert abs(spin_change(3)) == pytest.approx(240, abs=1)


def test_in_stages_moves_on_only_at_the_threshold_and_plays_as_many_episodes_as_directly(monkeypatch):
    monkeypatch.setattr(stages, "GENERATIONS", 4)
    monkeypatch.setattr(stages, "POPULATION", 6)
    monkeypatch.setattr(stages, "ELITE", 2)
    monkeypatch.setattr(stages, "EPISODES", 1)
    _, log, played = stages.train("in stages", 0)
    _, direct, played_directly = stages.train("directly", 0)
    assert played == played_directly
    assert all(moved == (score >= stages.THRESHOLD and stage < 3) for _, stage, score, moved in log)
    assert [stage for _, stage, _, _ in direct] == [3] * 4
    stage = 1
    for _, played_stage, _, moved in log:                             # each generation plays the stage it was given
        assert played_stage == stage
        stage += moved


def test_the_stage_log_and_the_sign_test():
    rows = stages.stage_log([(0, 1, 500.0, True), (1, 2, 250.0, False)])
    assert rows[0].endswith("≥ 475: on to the next stage") and "stage 2  best 250.0" in rows[1]
    assert stages.two_sided(14, 2) == pytest.approx(0.0042, abs=1e-4)      # DD-013's follow-up
    assert stages.two_sided(3, 3) == 1.0
