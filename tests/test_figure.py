"""FP-92 (the portfolio's PHY-23): a rig becomes a physical body: each bone a body, each joint a hinge with its
limits, the rig's masses. The rig is a stand-in built in code until ANI-21; any rig with the same fields plugs in."""
import pytest

three = pytest.importorskip("funground_physics.three")

from funground_physics.figure import Bone, Figure, Rig, RigJoint, stand_in  # noqa: E402
from funground_physics.honest import traceable  # noqa: E402


def built(rig=None, at=(0, 0, 0)):
    world = three.World()
    world.ground()
    return world, Figure(world, rig or stand_in(), at=at)


def test_every_bone_is_a_body_and_every_joint_a_hinge_with_its_limits():
    rig = stand_in()
    world, figure = built(rig)
    assert set(figure.bodies) == {b.name for b in rig.bones} and len(figure.bodies) == 11
    assert set(figure.joints) == {j.name for j in rig.joints} and len(figure.joints) == 10
    for j in rig.joints:
        assert figure.joints[j.name].limits == j.limits and figure.joints[j.name].kind == "hinge"


def test_mass_and_balance_point_are_the_rigs():
    rig = stand_in()
    world, figure = built(rig)
    assert figure.mass == pytest.approx(sum(b.mass for b in rig.bones)) == pytest.approx(0.97)
    centre = lambda b: [(s + e) / 2 for s, e in zip(b.start, b.end)]          # noqa: E731
    expected = [sum(b.mass * centre(b)[i] for b in rig.bones) / figure.mass for i in range(3)]
    assert figure.balance_point == pytest.approx(expected, abs=1e-9)


def test_dropped_it_folds_at_its_joints_within_their_limits():
    world, figure = built(at=(0, 0, 0.15))
    worst = 0.0
    for _ in range(240):
        world.step()
        worst = max([worst, *figure.past_limits(0.0).values()])
    angles = figure.angles()
    assert angles["knee left"] > 30 and angles["knee right"] > 30           # knees fold, the way knees do
    assert figure.root.position[2] < 0.1                                    # it has fallen
    assert worst < 2.0                                                      # MuJoCo's limits are soft, a little
    assert figure.past_limits() == {}


def test_any_rig_with_the_same_fields_plugs_in():
    pendulum = Rig("pendulum", (
        Bone("post", None, "box", (0, 0, 0), (0, 0, 1.0), (0.1, 0.1, 1.0), 5.0),
        Bone("arm", "post", "capsule", (0, 0, 1.0), (0.5, 0, 1.0), 0.05, 1.0)),
        (RigJoint("swing", "arm", (0, 0, 1.0), (0, 1, 0), (-10, 90)),),
        source="a test", label="ideal")
    world, figure = built(pendulum)
    for _ in range(120):
        world.step()
    assert 80 < figure.angles()["swing"] < 92                               # it swings down to its stop
    assert figure.lines()[0].label == "ideal"


@pytest.mark.parametrize("change, says", [
    (lambda bones, joints: (bones + [Bone("b", None, "box", (0, 0, 0), (0, 0, 1), (1, 1, 1), 1)], joints), "root"),
    (lambda bones, joints: (bones, joints + [RigJoint("again", "shin left", (0, 0, 0), (1, 0, 0), (-1, 1))]),
     "two joints"),
    (lambda bones, joints: (bones, [j for j in joints if j.bone != "foot left"]), "no joint"),
    (lambda bones, joints: (bones, [RigJoint(j.name, j.bone, j.point, j.axis, (5, -5)) for j in joints]), "lowest"),
])
def test_a_rig_physics_cannot_build_is_refused_saying_why(change, says):
    rig = stand_in()
    bones, joints = change(list(rig.bones), list(rig.joints))
    with pytest.raises(ValueError, match=says):
        Rig("bad", tuple(bones), tuple(joints), source="a test").check()


def test_the_stand_in_says_it_is_one():
    world, figure = built()
    lines = figure.lines()
    assert lines[0].label == "simplified" and "a stand-in built in code, until the animation tools make rigs" in lines[0].text
    assert any("not measured from a solid: 0.97 kg in all" in line.text for line in lines)
    assert all(traceable(line) == [] for line in lines)


def test_example_26_drops_it_and_it_folds():
    import os
    os.environ.setdefault("FUNGROUND_HEADLESS", "1")
    from test_ladder import ROOT
    source = (ROOT / "examples" / "26_figure_falls.py").read_text(encoding="utf-8")
    ns = {"__name__": "ladder"}
    exec(compile(source.rpartition("f.run()")[0], "26", "exec"), ns)
    ns["setup"]()
    for _ in range(240):
        ns["world"].update(1 / 60)
    assert ns["figure"].angles()["knee left"] > 30 and ns["figure"].past_limits() == {}
