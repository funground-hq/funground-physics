"""FP-93 (the portfolio's PHY-24): a servo at every joint, driven by targets, its travel the joint's limits from the
rig; a pose from a timeline drives the body. The servos are FP-90's model."""
import math
import os

import pytest

three = pytest.importorskip("funground_physics.three")

from funground_physics.figure import Figure, Timeline, stand_in  # noqa: E402
from funground_physics.honest import traceable  # noqa: E402
from funground_physics.motors import MG996R, SG90  # noqa: E402

THIGH_AND_SHIN = 0.17          # metres: the stand-in's hip-to-knee plus knee-to-ankle


def driven(spec=MG996R):
    world = three.World()
    world.ground()
    return world, Figure(world, stand_in(), servos=spec)


def squat(depth):
    return {f"{joint} {side}": sign * depth for side in ("left", "right")
            for joint, sign in (("hip pitch", -1), ("knee", 2), ("ankle pitch", -1))}


def test_every_joint_has_a_servo_whose_travel_is_the_rigs_limits():
    world, figure = driven()
    rig = figure.rig
    assert set(figure.servos) == {j.name for j in rig.joints}
    assert all(figure.servos[j.name].spec.travel == j.limits for j in rig.joints)
    assert figure.servos["knee left"].spec.stall_torque == MG996R.stall_torque


def test_a_target_past_a_limit_stops_at_the_limit_and_says_so():
    world, figure = driven()
    assert figure.pose({"knee left": 150, "hip roll left": 10}) == {"knee left": 150}
    assert figure.servos["knee left"].target == 120
    with pytest.raises(ValueError, match="no joint called"):
        figure.pose({"elbow left": 10})
    with pytest.raises(ValueError, match="no joint called"):
        Figure(three.World(), stand_in(), servos={"tail": MG996R})


def test_it_stands_and_squats_as_its_geometry_says():
    world, figure = driven()
    for _ in range(600):                                       # 10 s standing
        world.step()
    standing = figure.root.position[2]
    assert figure.stalled == [] and abs(standing - 0.285) < 0.002
    moves = Timeline([(world.time, squat(0)), (world.time + 1.0, squat(40))])        # eased in over 1 s
    for _ in range(120):
        figure.pose(moves.at(world.time))
        world.step()
    drop = THIGH_AND_SHIN * (1 - math.cos(math.radians(40)))  # both leg bones lean 40° from upright
    assert standing - figure.root.position[2] == pytest.approx(drop, abs=0.002)
    assert all(figure.servos[name].arrived for name in squat(40))


def test_sent_straight_to_a_deep_squat_it_tips_over_without_stalling():
    world, figure = driven()
    for _ in range(60):
        world.step()
    figure.pose(squat(40))                                     # every servo at its top speed at once
    for _ in range(120):
        world.step()
    w, x, y, z = figure.root.quaternion
    lean = math.degrees(math.acos(min(1.0, abs(1 - 2 * (x * x + y * y)))))
    assert lean > 45 and figure.stalled == []                  # it fell over: too fast, not too weak


def test_small_servos_hold_a_shallow_squat_at_their_limit_and_stall_in_a_deep_one():
    for depth, holds in ((30, True), (40, False)):
        world, figure = driven(SG90)
        moves = Timeline([(0.0, squat(0)), (1.0, squat(0)), (2.0, squat(depth)), (3.0, squat(depth))])
        for _ in range(240):
            figure.pose(moves.at(world.time))
            world.step()
        if holds:
            assert figure.stalled == [] and figure.root.position[2] > 0.25
        else:
            assert "knee left" in figure.stalled and figure.root.position[2] < 0.1
            assert any(p.subject == "knee left" and "stalled" in p.text for p in world.problems())


def test_a_timeline_blends_its_keys_and_loops():
    moves = Timeline([(0.0, {"a": 0.0}), (1.0, {"a": 10.0, "b": 4.0}), (2.0, {"a": 0.0})], loop=True)
    assert moves.at(0.5) == {"a": 5.0, "b": 4.0}
    assert moves.at(1.5)["a"] == 5.0 and moves.at(2.5)["a"] == 5.0          # looped
    assert Timeline([(0.0, {"a": 1.0}), (1.0, {"a": 3.0})]).at(9.0) == {"a": 3.0}   # held
    with pytest.raises(ValueError):
        Timeline([(1.0, {}), (0.5, {})])


def test_its_lines_say_the_servos_are_mounted_to_fit():
    world, figure = driven()
    lines = figure.lines()
    servo_line = next(line for line in lines if "driven by servos" in line.text)
    assert "10 joints driven by servos (MG996R servo)" in servo_line.text
    assert any(line.label == "typical" and "MG996R" in line.text for line in lines)   # FP-90's source line
    assert all(traceable(line) == [] for line in lines)


def test_example_27_squats_with_mg996r():
    os.environ.setdefault("FUNGROUND_HEADLESS", "1")
    from test_ladder import ROOT
    source = (ROOT / "examples" / "27_figure_servos.py").read_text(encoding="utf-8")
    ns = {"__name__": "ladder"}
    exec(compile(source.rpartition("f.run()")[0], "27", "exec"), ns)
    ns["setup"]()
    lowest = 1.0
    for _ in range(300):
        ns["figure"].pose(ns["moves"].at(ns["world"].time))
        ns["world"].update(1 / 60)
        lowest = min(lowest, ns["figure"].root.position[2])
    assert lowest == pytest.approx(0.285 - THIGH_AND_SHIN * (1 - math.cos(math.radians(40))), abs=0.003)
    assert ns["figure"].stalled == []
