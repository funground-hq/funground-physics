"""PHY-16: simulated sensors read like their real parts: range always, noise and response only when asked for."""
import math
import os
import pathlib
import statistics

import pytest

from funground_physics import World
from funground_physics.honest import traceable
from funground_physics.sensing import (DistanceSensor, Noise, TiltSensor, TouchSensor, WheelSensor)

ROOT = pathlib.Path(__file__).resolve().parent.parent


def post_ahead(gap_cm, scale=100):
    """A fixed car with a distance sensor on its nose, and a post `gap_cm` ahead of the sensor."""
    w = World(scale=scale)
    car = w.box(100, 200, 40, 10, fixed=True)
    eyes = DistanceSensor(car, 20, 0)
    post_x = 120 + gap_cm / 100 * scale
    w.box(post_x + 10, 200, 20, 100, fixed=True)
    return w, eyes


@pytest.mark.parametrize("gap", [2.5, 30.0, 399.0])
def test_distance_reads_what_is_there_inside_its_range(gap):
    _, eyes = post_ahead(gap)
    assert eyes.read() == pytest.approx(gap, abs=0.01)


@pytest.mark.parametrize("gap", [1.0, 420.0])
def test_distance_gives_no_echo_nearer_than_2_cm_or_further_than_400(gap):
    _, eyes = post_ahead(gap)
    assert eyes.distance() == pytest.approx(gap, abs=0.01) and eyes.read() is None


def test_distance_does_not_see_its_own_body_or_what_it_ignores():
    w = World(scale=100)
    car = w.box(100, 200, 40, 10, fixed=True)
    eyes = DistanceSensor(car, 0, 0)                        # inside the car: it looks out of it
    assert eyes.read() is None
    w.box(200, 200, 10, 100, fixed=True)
    assert eyes.read() == pytest.approx(95.0, abs=0.01)


def test_distance_noise_is_its_figure_seeded_and_one_draw_a_step():
    readings = {}
    for seed in (1, 1, 2):
        w, eyes = post_ahead(100.0)
        eyes.noise, eyes.seed, eyes._noise = True, seed, Noise(seed)
        out = []
        for _ in range(2000):
            w.step()
            assert eyes.read() == eyes.read()               # the same step reads the same
            out.append(eyes.read())
        readings.setdefault(seed, []).append(out)
    assert readings[1][0] == readings[1][1] and readings[1][0] != readings[2][0]
    assert statistics.mean(readings[1][0]) == pytest.approx(100.0, abs=0.05)
    assert statistics.pstdev(readings[1][0]) == pytest.approx(0.3, rel=0.1)


def test_distance_respond_measures_every_60_ms():
    w = World(scale=100)
    car = w.box(100, 200, 40, 10, scripted=True)
    car.velocity = (100, 0)                                 # 1 m/s towards the post
    eyes = DistanceSensor(car, 20, 0, respond=True)
    w.box(330, 200, 20, 100, fixed=True)
    changes = 0
    last = eyes.read()
    for _ in range(60):
        w.step()
        now = eyes.read()
        changes += now != last
        last = now
    assert changes == 15                                    # 60 steps of 1/60 s: a new measurement every 4th


@pytest.mark.parametrize("angle", [0.0, 20.0, -35.0])
def test_tilt_reads_the_bodys_angle_when_still(angle):
    w = World()
    t = TiltSensor(w.box(100, 100, 40, 40, angle=angle, fixed=True))
    for _ in range(3):
        w.step()
    lean, turning = t.read()
    assert lean == pytest.approx(angle, abs=1e-6) and turning == 0


def test_tilt_feels_nothing_falling_and_its_gyroscope_stops_at_its_range():
    w = World()
    falling = w.box(100, 0, 20, 20)
    t = TiltSensor(falling)
    for _ in range(10):
        w.step()
    assert t.acceleration() == pytest.approx((0.0, 0.0), abs=1e-5)       # Box2D keeps gravity as 9.8000002
    falling.spin = 1000
    assert t.turning() == pytest.approx(32767 / 131)                       # 250.13 °/s: its counts' end
    assert TiltSensor(falling, gyro_range=500).turning() == pytest.approx(32767 / 65.5)
    falling.spin = -1000
    assert t.turning() == pytest.approx(-32768 / 131)


def test_tilt_noise_is_the_datasheets_at_power_up():
    w = World()
    t = TiltSensor(w.box(100, 100, 40, 40, fixed=True), noise=True, seed=4)
    forwards, rates = [], []
    for _ in range(3000):
        w.step()
        forwards.append(t.acceleration()[0])
        rates.append(t.turning())
    assert statistics.pstdev(forwards) == pytest.approx(400e-6 * math.sqrt(260), rel=0.1)       # 6.4 mg
    assert statistics.pstdev(rates) == pytest.approx(0.005 * math.sqrt(256), rel=0.1)          # 0.08 °/s


def test_touch_needs_its_operating_force():
    for kg, pressed in ((0.2, True), (0.03, False)):        # 2 N and 0.3 N on a switch that needs 0.5 N
        w = World(scale=100)
        w.ground([(0, 300), (400, 300)])
        box = w.box(200, 280, 20, 20, density=kg / 0.04)
        switch = TouchSensor(box)
        for _ in range(60):
            w.step()
        assert switch.force() == pytest.approx(kg * 9.8, rel=0.01)
        assert switch.read() is pressed and len(switch.touching()) == 1


def test_a_wheel_counts_two_a_slot_whichever_way_it_turns():
    w = World(gravity=0)
    hub = w.box(100, 100, 10, 10, fixed=True)
    wheel = w.ball(100, 100, 30)
    w.hinge(wheel, hub, 100, 100)
    counter = WheelSensor(wheel, hub)
    wheel.spin = 360                                        # a turn a second
    for _ in range(60):
        w.step()
    assert counter.read() == 40 and counter.turns() == 1.0
    wheel.spin = -360
    for _ in range(30):
        w.step()
    assert counter.read() == 60                             # backwards counts up too


def test_a_still_wheel_on_an_edge_counts_only_with_noise():
    counts = []
    for noise in (False, True):
        w = World(gravity=0)
        wheel = w.ball(100, 100, 30)
        counter = WheelSensor(wheel, noise=noise, seed=5)
        counter._turned = 9.0                               # the beam's edge: 360 / 20 slots / 2
        for _ in range(120):
            w.step()
        counts.append(counter.read())
    assert counts[0] <= 1 and counts[1] > 10


def test_every_sensor_says_what_it_rests_on_and_every_number_is_traced():
    w = World()
    body, wheel = w.box(100, 100, 40, 40), w.ball(100, 150, 20)
    for noise in (False, True):
        DistanceSensor(body, noise=noise, respond=noise)
        TiltSensor(body, noise=noise)
        TouchSensor(body)
        WheelSensor(wheel, body, noise=noise)
    lines = [line for line in w.assumptions() if "sensor" in line.subject]
    assert len(lines) == 2 + 4 + 2 + 3 + 2 + 2 + 1 + 2      # off, then on: noise and response add their lines
    assert all(traceable(line) == [] for line in lines), [line.text for line in lines if traceable(line)]
    assert all(line.label in ("datasheet", "typical", "simplified") for line in lines)


def test_the_car_stops_before_the_wall_with_and_without_noise():
    os.environ.setdefault("FUNGROUND_HEADLESS", "1")
    source = (ROOT / "examples" / "28_car_stops_before_a_wall.py").read_text(encoding="utf-8")
    sketch = source.rpartition("f.run()")[0]
    for noise in (False, True):
        ns = {"__name__": "car"}
        exec(compile(sketch, "28_car_stops_before_a_wall.py", "exec"), ns)
        ns["noise"] = noise
        ns["build"]()
        pressed = False
        for _ in range(60 * 8):
            ns["control"]()
            ns["world"].step()
            pressed |= ns["bumper"].read()
        assert not pressed                                  # it never hit the wall
        assert ns["car"].speed < 1 and 15 < ns["eyes"].distance() < 25
        assert ns["rolled"].distance(ns["WHEEL_CM"]) == pytest.approx((ns["car"].x - 90) / 2, rel=0.1)
