"""FP-88 (the portfolio's PHY-14, desktop first): on-off, proportional and PID controllers, each recording its error
at every step; `world.on_step` to run them before every fixed step; example 23 plots them."""
import pytest

from funground_physics import World
from funground_physics.control import PID, OnOff, Proportional
from test_ladder import run_sketch

H = 1 / 60


# ---- the controllers on their own

def test_on_off_switches_with_a_band_and_holds_in_between():
    c = OnOff(target=1.0, on=5.0, off=-1.0, band=0.2)
    assert c(0.5, H) == 5.0              # well below: on
    assert c(0.95, H) == 5.0             # inside the band: keeps what it was
    assert c(1.2, H) == -1.0             # well above: off
    assert c(1.05, H) == -1.0            # inside the band: still off


def test_proportional_is_kp_times_the_error_within_its_limits():
    c = Proportional(target=2.0, kp=3.0, bias=1.0, limits=(-4, 4))
    assert c(1.5, H) == 3.0 * 0.5 + 1.0
    assert c(-5.0, H) == 4 and c(9.0, H) == -4


def test_pid_adds_up_the_error_and_brakes_on_the_measurement():
    c = PID(target=1.0, kp=0.0, ki=2.0, kd=0.0)
    for _ in range(30):
        c(0.0, H)
    assert c.integral == pytest.approx(30 * 1.0 * H)
    d = PID(target=0.0, kp=0.0, kd=1.0)
    d(0.0, H)
    assert d(0.1, H) == pytest.approx(-0.1 / H)      # moving towards +: it brakes
    d.target = 5.0                                    # a new target does not kick the derivative
    assert d(0.1, H) == pytest.approx(0.0)


def test_pid_stops_adding_up_while_held_at_a_limit():
    c = PID(target=10.0, kp=1.0, ki=1.0, limits=(0, 2))
    for _ in range(120):
        assert c(0.0, H) == 2                         # held at the top for two seconds
    assert c.integral == 0.0                          # anti-windup: nothing piled up to overshoot with later


def test_every_call_is_recorded_with_its_step_and_time():
    c = Proportional(target=1.0, kp=2.0)
    for measured in (0.0, 0.5, 1.0):
        c(measured, H)
    assert [r.step for r in c.record] == [1, 2, 3] and c.record[2].time == 3 * H
    assert c.errors == [1.0, 0.5, 0.0] and [r.output for r in c.record] == [2.0, 1.0, 0.0]
    c.reset()
    assert c.record == [] and c.summary() == {"overshoot": None, "settled_at": None, "steady_error": None}


def test_bad_limits_and_steps_are_refused():
    with pytest.raises(ValueError, match="lowest first"):
        PID(limits=(1, 0))
    with pytest.raises(ValueError, match="more than 0 seconds"):
        Proportional()(0.0, 0.0)


# ---- world.on_step: before every fixed step, at any frame rate

@pytest.mark.parametrize("frame", [1 / 30, 1 / 60, 1 / 144])
def test_on_step_runs_before_every_fixed_step(frame):
    w = World()
    calls = []
    w.on_step = lambda: calls.append(w.steps)
    while w.steps < 60:
        w.update(frame)
    assert calls == list(range(60))                   # once per step, before it: steps 0..59 seen


def test_thrust_given_in_on_step_acts_for_that_step_only():
    w = World(gravity=0)
    ball = w.ball(100, 100, 20)
    w.on_step = lambda: ball.thrust(60, 0)            # 60 pixels/s² every step
    for _ in range(30):
        w.update(1 / 30)                              # two steps a frame: no doubling up
    assert ball.velocity[0] == pytest.approx(60 * w.time, rel=1e-3)


def test_on_step_in_3d():
    three = pytest.importorskip("funground_physics.three")
    w = three.World(gravity=0)
    box = w.box((0, 0, 1), (0.2, 0.2, 0.2))
    w.on_step = lambda: box.thrust((1.0, 0, 0))
    for _ in range(30):
        w.update(1 / 30)
    assert box.velocity[0] == pytest.approx(1.0 * w.time, rel=1e-2)


# ---- example 23, as a learner runs it

def test_example_23_shows_what_each_controller_does():
    ns = run_sketch("23_controllers.py", 60 * 8)
    found = {name: controller.summary() for name, _, _, controller in ns["blocks"]}
    assert found["on-off"]["settled_at"] is None                               # it swings for ever
    assert found["proportional"]["steady_error"] == pytest.approx(9.8 / 20, rel=0.01)   # gravity ÷ KP, short
    assert found["proportional"]["settled_at"] is not None
    assert abs(found["PID"]["steady_error"]) < 0.005 and found["PID"]["settled_at"] < 4
    assert found["PID"]["overshoot"] < 0.1
    assert all(len(c.record) == ns["world"].steps for _, _, _, c in ns["blocks"])     # one reading per step
