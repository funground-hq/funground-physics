"""FP-113: the one-servo stand-in and its gaps. Simulation; real hardware not tested."""
import subprocess
import sys
from dataclasses import fields
from pathlib import Path

import pytest

from funground_physics.learn import Gaps, LinearPolicy, ServoStand, run_episode
from funground_physics.learn._servo_stand import EXACT

ROOT = Path(__file__).resolve().parent.parent
# a controller found by CEM (seed 0) on solids' parts (funground #60): it holds every start below
HOLDS = [-19.12, -2.12, 2.6, 0.06]


def still(observation):
    return [0.0]


def test_on_its_rocker_it_falls_unless_the_servo_balances_it():
    env = ServoStand()
    assert all(run_episode(env, still, seed=s) < env.max_steps for s in range(1, 11))
    policy = LinearPolicy.for_env(env, HOLDS)
    assert all(run_episode(env, policy, seed=s) == env.max_steps for s in range(1, 11))


def test_a_seed_gives_the_same_pushes_with_the_gaps_on_or_off():
    off, on = ServoStand(), ServoStand(gaps=Gaps())
    for seed in (1, 2, 3):
        off.reset(seed=seed)
        on.reset(seed=seed)
        assert off.pushes == on.pushes
        assert all(30 <= abs(p) <= 80 for p in off.pushes)


def test_each_seed_draws_its_own_stand_in_inside_the_ranges_and_the_same_one_again():
    env, gaps = ServoStand(gaps=Gaps()), Gaps()
    drawn = []
    for seed in (1, 2, 1):
        env.reset(seed=seed)
        drawn.append(dict(env.knobs))
        for f in fields(Gaps):
            value = getattr(gaps, f.name)
            if not isinstance(value, bool):
                assert value[0] <= env.knobs[f.name] <= value[1]
    assert drawn[0] == drawn[2] and drawn[0] != drawn[1]


def test_scale_zero_closes_every_gap_and_gives_the_exact_episode():
    closed = Gaps.scaled(0)
    env = ServoStand(gaps=closed)
    env.reset(seed=4)
    assert env.knobs == EXACT
    policy = LinearPolicy.for_env(env, HOLDS)
    for seed in (4, 5):
        a, b = ServoStand(), ServoStand(gaps=closed)
        assert run_episode(a, policy, seed=seed) == run_episode(b, policy, seed=seed)
        assert (a.body.angle, a.foot.angle) == (b.body.angle, b.foot.angle)
    half = Gaps.scaled(0.5)
    assert half.sensor_delay == (0.0, 0.01) and half.servo_speed == (0.85, 1.0)


def _one(**knobs):
    gaps = Gaps.scaled(0)
    gaps = Gaps(**{f.name: knobs.get(f.name, getattr(gaps, f.name)) for f in fields(Gaps)})
    env = ServoStand(gaps=gaps)
    env.reset(seed=1)
    return env


def test_a_late_sensor_reads_the_lean_of_earlier_steps():
    late = _one(sensor_delay=(0.025, 0.025))            # 6 physics steps of 1/240 s
    for _ in range(5):
        late.step([0.5])
    lean_read = late.observe()[0] * 30
    assert lean_read == pytest.approx(late._readings[-7][0], abs=1e-12)
    assert abs(lean_read - late.body.angle) > 0.1


def test_the_dead_band_ignores_small_changes_and_pulses_wait_for_the_next_frame():
    env = _one(dead_band=(1.0, 1.0))
    env.step([0.5 / 60])                                 # asks for 0.5°: inside the dead band
    assert env.servo.target == 0.0
    env.step([2.0 / 60])                                 # 2°: past it
    assert env.servo.target == pytest.approx(2.0)
    env = _one(pulses=True)
    sent = []
    for _ in range(24):                                  # 0.1 s of physics steps, one at a time
        env._physics_step([0.5])
        sent.append(env.servo.target)
    assert sent[-1] == 30.0
    pulses = [i for i in range(len(sent)) if (sent[i] != 0.0) != (i > 0 and sent[i - 1] != 0.0)]
    assert len(pulses) == 1                              # the target arrived on one pulse, not at once
    assert 0 <= pulses[0] < 5                            # within the 20 ms of a 50 Hz frame


def test_it_says_what_it_rests_on():
    env = ServoStand(gaps=Gaps())
    env.reset(seed=1)
    text = " ".join(line.text for line in env.lines())
    assert "simulation; real hardware not tested" in text
    assert "play is not modelled" in text and "a guess" in text and "SG90" in text


def test_the_comparison_tool_runs_and_says_it_is_simulation():
    out = subprocess.run([sys.executable, "tools/servo_stand_gaps.py", "--quick"], cwd=ROOT, capture_output=True,
                         text=True, check=True).stdout
    assert out.count("real hardware not tested") >= 2
    assert "Sign tests, two-sided" in out and "scale 0.5, gaps on against gaps off" in out


def test_a_drawn_scale_draws_the_gaps_size_per_episode_inside_the_full_ranges():
    from funground_physics.learn._servo_stand import EXACT
    env = ServoStand(gaps=Gaps.drawn_scale(0.0, 1.0))
    seen = []
    for seed in range(1, 9):
        env.reset(seed=seed)
        knobs = env.knobs
        env.reset(seed=seed)
        assert env.knobs == knobs                                     # the same seed, the same stand-in
        for name, (low, high) in ((n, getattr(Gaps(), n)) for n in ("servo_speed", "friction", "sensor_delay")):
            assert min(low, EXACT[name]) <= knobs[name] <= max(high, EXACT[name])
        seen.append(knobs["sensor_delay"])
    assert len(set(seen)) == len(seen)
