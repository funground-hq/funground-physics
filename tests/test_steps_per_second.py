"""FP-106 (SIM-5): the steps-per-second tool measures what it says, quickly (the numbers are in RESULTS.md)."""
import importlib.util

from test_ladder import ROOT

spec = importlib.util.spec_from_file_location("steps_per_second", ROOT / "tools" / "steps_per_second.py")
sps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sps)


def test_counting_does_not_change_what_the_learner_learns():
    from funground_physics.learn import Balance, cross_entropy
    size = dict(generations=2, population=4, elite=2)
    plain = cross_entropy(Balance(), **size).weights
    env = sps.counted(Balance())
    assert cross_entropy(env, **size).weights == plain and env.steps_taken > 0


def test_a_measure_gives_a_rate_for_each_task_and_a_table(monkeypatch):
    monkeypatch.setitem(sps.SIZES, "balance", {"stepping": 200, "training": dict(generations=1, population=3, elite=1)})
    result = sps.measure(runs=1, mujoco=False)
    rates = result["tasks"]["balance"]
    assert rates["stepping"]["median"] > 0 and rates["training"]["median"] > 0 and rates["frame_skip"] == 2
    assert "| balance | training |" in sps.table(result, "here")
