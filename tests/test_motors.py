"""FP-90 (the portfolio's PHY-13): motors and servos with real limits: a top speed, a stall torque and a travel from
a datasheet, labelled so; a servo asked for more than it has stalls, and the world says so."""
import math

import pytest

from funground_physics import World
from funground_physics.honest import traceable
from funground_physics.motors import KGF_CM, MG996R, SG90, MotorSpec

G = 9.8


def test_datasheet_units_become_newton_metres_and_degrees_a_second():
    assert SG90.stall_torque == pytest.approx(1.8 * 0.0980665) and SG90.top_speed == pytest.approx(600)
    assert MG996R.stall_torque == pytest.approx(9.4 * KGF_CM) and MG996R.top_speed == pytest.approx(60 / 0.17)
    assert SG90.label == MG996R.label == "typical"                 # commonly published, not read from a sheet
    assert "4.8 V" in SG90.source and "not yet checked against a datasheet file" in MG996R.source


def test_torque_falls_in_a_straight_line_to_none_at_top_speed():
    assert SG90.torque_at(0) == SG90.stall_torque
    assert SG90.torque_at(300) == pytest.approx(SG90.stall_torque / 2)
    assert SG90.torque_at(600) == 0 and SG90.torque_at(900) == 0
    assert SG90.torque_at(-100) == SG90.stall_torque           # pushed backwards: all of it
    with pytest.raises(ValueError):
        World().motor(World().ball(0, 0, 10), None, 0, 0, MotorSpec("dud", 0.0, 100))


def arm_world(spec, load, steps=600, target=-45):
    """A 15 cm arm of 60 g with `load` kg at its end, on a servo: example 25's set-up."""
    w = World(scale=1000)
    arm = w.box(75, 0, 150, 10, density=0.06 / (0.15 * 0.01))
    weight = w.ball(150, 0, 20, density=load / (math.pi * 0.01 ** 2))
    w.weld(weight, arm, 150, 0)
    servo = w.servo(arm, None, 0, 0, spec)
    servo.target = target
    for _ in range(steps):
        w.step()
    return w, servo, G * (load * 0.15 + 0.06 * 0.075)


def test_a_servo_that_is_strong_enough_holds_with_the_torque_the_load_needs():
    w, servo, level = arm_world(MG996R, 0.3)
    assert servo.angle == pytest.approx(-45, abs=0.2) and servo.arrived and not servo.stalled
    assert abs(servo.torque) == pytest.approx(level * math.cos(math.radians(45)), rel=0.02)
    assert w.problems() == []


def test_an_overloaded_servo_sinks_to_where_the_load_matches_its_stall_torque_and_says_so():
    w, servo, level = arm_world(SG90, 0.3)
    predicted = math.degrees(math.acos(SG90.stall_torque / level))      # below level: clockwise, positive
    assert servo.angle == pytest.approx(predicted, abs=0.5)
    assert servo.stalled and abs(servo.torque) == pytest.approx(SG90.stall_torque, rel=0.01)
    [problem] = w.problems()
    assert problem.kind == "diagnostic" and problem.subject == "SG90 micro servo" and "stalled" in problem.text
    assert traceable(problem) == []


def test_a_servo_stays_inside_its_travel():
    w, servo, _ = arm_world(MG996R, 0.05, target=-80)                      # its travel is -60 to 60
    assert servo.target == -60 and servo.angle == pytest.approx(-60, abs=0.5)


def test_a_free_motor_reaches_its_top_speed_and_no_faster():
    w = World(scale=500)
    wheel = w.ball(0, 0, 50)
    motor = w.motor(wheel, None, 0, 0, SG90)
    motor.power = 1.0
    for _ in range(60):
        w.step()
    assert motor.speed == pytest.approx(600, rel=0.01)
    motor.power = -0.5
    for _ in range(60):
        w.step()
    assert motor.speed == pytest.approx(-300, rel=0.01)


def test_the_world_says_where_each_number_comes_from():
    w, servo, _ = arm_world(SG90, 0.02, steps=1)
    lines = [line for line in w.assumptions() if line.subject == "SG90 micro servo"]
    labels = [line.label for line in lines]
    assert labels == ["typical", "simplified", "typical", "simplified"]
    assert "TowerPro's SG90 figure as commonly published, at 4.8 V" in lines[0].text and "600 °/s" in lines[0].text
    assert "from -90° to 90°" in lines[2].text
    assert all(traceable(line) == [] for line in lines)


def test_two_servos_of_one_part_get_two_names():
    w = World()
    a, b = w.box(0, 0, 10, 10), w.box(50, 0, 10, 10)
    assert [w.servo(a, None, 0, 0, SG90).name, w.servo(b, None, 50, 0, SG90).name] == \
        ["SG90 micro servo", "SG90 micro servo 2"]


def test_in_3d_too():
    three = pytest.importorskip("funground_physics.three")
    w = three.World()
    arm = w.box((0.075, 0, 1.0), (0.15, 0.01, 0.01), density=0.06 / (0.15 * 0.01 * 0.01) / 1000)
    weight = w.ball((0.15, 0, 1.0), 0.02, density=0.8 / (4 / 3 * math.pi * 0.01 ** 3) / 1000)
    w.weld(weight, arm)
    servo = w.servo(arm, None, (0, 0, 1.0), MG996R)
    servo.target = -45
    for _ in range(600):
        w.step()
    level = G * (0.8 * 0.15 + 0.06 * 0.075)
    assert servo.angle == pytest.approx(math.degrees(math.acos(MG996R.stall_torque / level)), abs=1.0)
    assert servo.stalled and [p.subject for p in w.problems()] == ["MG996R servo"]   # once, and no motor line
    assert any(line.label == "typical" and line.subject == "MG996R servo" for line in w.assumptions())


def test_a_part_checked_against_its_sheet_is_labelled_datasheet():
    mine = MotorSpec.from_datasheet("my servo", 2.0, 0.12, travel=(-90, 90), volts=5.0,
                                    source="the sheet in the box, at 5 V")
    w = World()
    servo = w.servo(w.box(0, 0, 50, 10), None, 0, 0, mine)
    assert servo.lines()[0].label == "datasheet" and "the sheet in the box" in servo.lines()[0].text


def test_example_25_measures_what_its_page_predicts():
    from test_ladder import run_sketch
    ns = run_sketch("25_servos.py", 60 * 8)
    sg90, mg996r = ns["servos"]
    assert ns["needs"]() == pytest.approx(0.4851)
    assert sg90.stalled and -sg90.angle == pytest.approx(-68.7, abs=0.3)          # shown as "up is +"
    assert mg996r.arrived and abs(mg996r.torque) == pytest.approx(0.343, abs=0.002)
