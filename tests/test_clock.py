"""FP-77: the clock both worlds share (funground_physics/_clock.py), as maintainer decision Q3 settles it."""
import pytest

from funground_physics import World
from funground_physics._clock import MAX_STEPS_PER_UPDATE


@pytest.fixture(params=["2d", "3d"])
def world(request):
    if request.param == "2d":
        w = World()
        w.ball(100, 100, 20)
        return w
    three = pytest.importorskip("funground_physics.three")  # 3D needs numpy: without it the 3D half skips
    w = three.World()
    w.ball((0, 0, 1), 0.2)
    return w


def test_time_is_steps_times_the_step_size(world):
    for _ in range(600):
        world.update(1 / 60)
    assert world.steps == 600
    assert world.time == 600 * (1 / 60) == 10.0          # a running sum would say 10.000000000000076


def test_the_cap_comes_before_stepping_and_dropped_seconds_counts_the_rest(world):
    h = world.step_size
    assert world.update(1.0) == MAX_STEPS_PER_UPDATE      # a one-second stall catches up 8 steps, no more
    assert world.dropped_seconds == pytest.approx(1.0 - MAX_STEPS_PER_UPDATE * h)
    assert world.update(1 / 60) == 1                      # nothing left over: the cap applied before stepping
    world.reset()
    assert world.dropped_seconds == 0 and world.time == 0


def test_three_thirds_of_a_step_make_a_step(world):
    steps = sum(world.update(world.step_size / 3) for _ in range(3))
    assert steps == 1                                     # the 1e-9 s tolerance


def test_pause_empties_the_accumulator_and_draws_the_latest_step(world):
    world.update(world.step_size * 1.5)                   # half a step waits
    assert world._waiting > 0 and world._alpha < 1
    world.running = False
    assert world.update(1.0) == 0
    assert world._waiting == 0 and world._alpha == 1.0
    assert world.dropped_seconds == 0                     # paused time is not dropped time
    world.step()                                          # one step by hand, still paused
    assert world.steps == 2
    world.running = True
    assert world.update(world.step_size * 0.5) == 0       # nothing was carried over the pause


def test_changing_the_step_size_keeps_the_time(world):
    for _ in range(60):
        world.update(1 / 60)
    world.step_size = 1 / 120
    assert world.time == pytest.approx(1.0)
    for _ in range(120):
        world.step()
    assert world.time == pytest.approx(2.0) and world.steps == 180
    with pytest.raises(ValueError):
        world.step_size = 0


def test_restore_puts_the_clock_back(world):
    for _ in range(30):
        world.update(1 / 60)
    saved = world.snapshot()
    for _ in range(30):
        world.update(1 / 60)
    world.restore(saved)
    assert world.steps == 30 and world.time == 0.5
    world.update(1 / 60)
    assert world.time == 31 / 60
