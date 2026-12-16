"""The learner ladder's paths, run end to end as a learner would follow them (Sprint 12)."""
import math
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def run_sketch(name: str, frames: int, change=None, each=None) -> dict:
    """Run an example's own source without a window: setup(), then world.update() for `frames` frames. `change`
    edits a line of its source (or several: a list of pairs), as the page asks the learner to."""
    os.environ.setdefault("FUNGROUND_HEADLESS", "1")
    source = (ROOT / "examples" / name).read_text(encoding="utf-8")
    for old, new in ([change] if isinstance(change, tuple) else change or []):
        assert old in source, f"the page's line {old!r} is not in {name}"
        source = source.replace(old, new)
    ns = {"__name__": "ladder"}
    exec(compile(source.rpartition("f.run()")[0], name, "exec"), ns)
    ns["setup"]()
    for _ in range(frames):
        ns["world"].update(1 / 60)
        if each is not None:
            each(ns)
    return ns


# ---- 30 minutes: change one value, see the effect (FP-82)

def bounces(value: float) -> list[float]:
    ns = run_sketch("21_change_one_value.py", 60 * 6, ("BOUNCE = 0.6 ", f"BOUNCE = {value} "),
                    each=lambda ns: ns["watch"]())
    return ns["heights"]


def test_thirty_minutes_changing_bounce_changes_how_high_it_comes_back():
    high, middle, low = bounces(0.9)[0], bounces(0.6)[0], bounces(0.3)[0]
    assert high > middle > low > 0                        # what the page tells the learner to look for
    assert high > 2 * middle and middle > 3 * low         # big enough to see at a glance


@pytest.mark.parametrize("value", [0.9, 0.6, 0.3])
def test_thirty_minutes_the_heights_follow_the_bounce_squared(value):
    # For the 3-hour rung: a bounce keeps `value` of the speed, so value² of the height (3 m to start).
    assert bounces(value)[0] == pytest.approx(3.0 * value ** 2, rel=0.1)


# ---- 3 hours: predict, run, explain (FP-83). Each tolerance is a line of world.assumptions(), or the formula's own.

def experiment(name: str, *changes: tuple[str, str]) -> dict:
    ns = run_sketch("22_predict_run_explain.py", 60 * 9, [('EXPERIMENT = "fall"', f'EXPERIMENT = "{name}"'),
                                                         *changes], each=lambda ns: ns["measure"]())
    assert ns["measured"] is not None, f"{name} measured nothing in 9 seconds"
    return ns


def says(ns: dict, words: str) -> bool:
    return any(words in line.text for line in ns["world"].assumptions())


def test_three_hours_a_fall_is_on_time_to_within_a_step():
    ns = experiment("fall")
    assert ns["predicted"] == pytest.approx(0.782, abs=0.001)                 # the page's worked answer
    assert abs(ns["measured"] - ns["predicted"]) <= ns["world"].step_size    # measured to the nearest step
    assert says(ns, "time moves in 60 steps a second")


def test_three_hours_a_small_swing_keeps_the_formulas_time_a_big_one_does_not():
    small, big = experiment("pendulum"), experiment("pendulum", ("ANGLE = 10 ", "ANGLE = 45 "))
    assert small["predicted"] == pytest.approx(2.84, abs=0.005)
    step = small["world"].step_size                                           # each crossing is timed to a step
    assert abs(small["measured"] - small["predicted"]) <= step
    assert big["measured"] > big["predicted"] * 1.03                         # the formula is for small swings
    theta = math.radians(45)
    assert abs(big["measured"] - big["predicted"] * (1 + theta ** 2 / 16)) <= step


def test_three_hours_the_ramp_is_slower_than_the_blocks_friction_says_and_the_world_says_why():
    ns = experiment("ramp")
    s, c = math.sin(math.radians(30)), math.cos(math.radians(30))
    assert ns["predicted"] == pytest.approx(3.20, abs=0.01)
    assert ns["measured"] < ns["predicted"] * 0.7                            # far enough off to need explaining
    assert says(ns, "share friction as \u221a(a \u00d7 b)")
    assert ns["measured"] == pytest.approx(9.8 * (s - math.sqrt(0.2 * 0.6) * c), rel=0.01)


def test_three_hours_a_block_with_enough_friction_does_not_speed_up():
    ns = experiment("ramp", ("BLOCK_FRICTION = 0.2 ", "BLOCK_FRICTION = 0.6 "))
    assert ns["predicted"] < 0 and ns["measured"] <= 0.001                   # tan 30° = 0.58 < 0.6: it holds


def test_three_hours_a_bounce_keeps_the_bounce_squared_of_the_height_and_smaller_steps_get_closer():
    coarse = experiment("bounce")
    fine = experiment("bounce", ("World(gravity=G, scale=SCALE)", "World(gravity=G, scale=SCALE, step_size=1 / 240)"))
    assert coarse["predicted"] == pytest.approx(1.08)
    assert coarse["measured"] == pytest.approx(1.08, rel=0.03)
    assert coarse["measured"] < fine["measured"] < 1.08 + 0.001              # the step line explains the rest
    assert says(fine, "time moves in 240 steps a second")


@pytest.mark.parametrize("name", ["fall", "pendulum", "ramp", "bounce"])
def test_three_hours_every_line_the_learner_reads_traces(name):
    from funground_physics.honest import traceable
    lines = experiment(name)["world"].assumptions()
    assert lines and all(traceable(line) == [] for line in lines)
