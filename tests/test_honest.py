"""FP-78 and FP-79: labels, world.assumptions(), and collision and mass lines with their sizes (core's ADR-P3)."""
import math

import pytest

three = pytest.importorskip("funground_physics.three")  # 3D needs numpy: without it these tests skip
from funground_physics import World
from funground_physics.honest import Assumption, Explanation, Value, sig, traceable, worst
from funground_physics.three import Mesh
from funground_physics.three._mesh import unit_box

from test_solid_bodies import cup


# ---- the types (a stand-in for core's module, ADR-P3 §5)

def test_labels_abouts_and_kinds_are_closed_lists():
    with pytest.raises(ValueError):
        Assumption("model", "rough", "text")
    with pytest.raises(ValueError):
        Assumption("physics", "ideal", "text")
    with pytest.raises(ValueError):
        Explanation("warning", "text")


def test_the_worst_label_wins_and_simplified_is_worst():
    assert worst([]) == "ideal"
    assert worst(["ideal", "typical"]) == "typical"
    assert worst(["typical", "simplified", "datasheet"]) == "simplified"


def test_numbers_are_shown_to_three_significant_figures():
    assert [sig(x) for x in (0.8, 352.3, 4.1666, 0.024149, 65.43, 1000, 0)] == \
        ["0.8", "352", "4.17", "0.0241", "65.4", "1000", "0"]


def test_traceable_finds_numbers_no_value_accounts_for():
    good = Assumption("model", "simplified", "a side of radius 20 mm is 64 faces: 0.0241 mm in",
                      [Value("radius", 20, "mm"), Value("sides", 64), Value("gap", 0.024149, "mm")])
    assert traceable(good) == []
    bad = Assumption("model", "simplified", "steps of 1/60 s", [Value("step", 0.0167, "s")])
    assert traceable(bad) == ["1", "60"]
    named = Explanation("engine failure", "MuJoCo stopped (mjWARN_BADQACC) at step 12", [Value("step", 12)])
    assert traceable(named) == []          # numbers inside names are not quoted numbers


# ---- 2D (FP-78)

def world2d():
    w = World()
    w.walls(600, 400)
    w.ball(100, 100, 30)
    w.box(200, 100, 30, 30, friction=0.3, bounce=0.5)
    return w


def test_2d_world_says_its_contact_step_drawing_and_defaults_first():
    lines = world2d().assumptions()
    texts = [line.text for line in lines]
    assert texts[0].startswith("contact is soft") and "30 Hz" in texts[0]
    assert texts[1] == "time moves in 60 steps a second; anything quicker than a step is not seen"
    assert lines[2].about == "view"
    assert "1 moving body and 4 fixed ones have funground's default friction, 0.6" in texts   # the box's was given
    assert "2 bodies have funground's default density, 1" in texts                # a fixed body's weight does nothing
    assert "1 moving body and 4 fixed ones have funground's default bounce, 0" in texts
    assert all(line.subject == "world" for line in lines)


def test_2d_bodies_collide_as_drawn_so_they_are_ideal():
    w = world2d()
    assert {b.label for b in w.bodies} == {"ideal"} and all(b.assumptions() == () for b in w.bodies)


def test_without_smooth_drawing_there_is_no_view_line():
    w = world2d()
    w.smooth = False
    assert all(line.about != "view" for line in w.assumptions())


def test_a_step_that_is_not_a_whole_number_a_second_is_said_in_ms():
    w = three.World(step_size=0.007)
    step = w.assumptions()[1]
    assert step.text.startswith("time moves in steps of 7 ms") and traceable(step) == []
    assert three.World(step_size=1 / 120).assumptions()[1].text.startswith("time moves in 120 steps a second")


# ---- 3D (FP-78, FP-79)

def world3d():
    w = three.World()
    w.ground()
    ball = w.ball((0, 0, 1), 0.2)
    v, t = cup()
    hull = w.mesh((1, 0, 0.5), (v, t))
    pieces = w.mesh((2, 0, 0.5), (v, t), collide="pieces", density=1.24)
    exact = w.mesh((3, 0, 0.5), (v, t), collide="pieces", density=1.24, volume=abs(Mesh(v, t).volume))
    block = w.mesh((6, 0, 1.5), unit_box())                 # a 2 m cube, clear of the others
    arm = w.box((0, 2, 1), (0.1, 0.1, 0.5))
    w.hinge(arm, None, (0, 2, 1.25), motor="angle")
    return w, dict(ball=ball, hull=hull, pieces=pieces, exact=exact, block=block, arm=arm)


def test_primitives_and_convex_meshes_collide_as_drawn_so_they_are_ideal():
    w, b = world3d()
    for name in ("ball", "block", "arm"):
        assert b[name].label == "ideal" and b[name].assumptions() == (), name


def test_a_dented_mesh_says_how_much_its_hull_fills_in_and_what_it_then_weighs():
    w, b = world3d()
    collision, mass = b["hull"].assumptions()
    assert b["hull"].label == "simplified"
    assert collision.about == "collision" and collision.text == \
        "collides as its convex hull, 800 cm³: dents and hollows are filled in; the solid itself is 352 cm³"
    assert mass.about == "model" and mass.text == "it weighs what its hull holds, 800 g, not what the solid would, 352 g"
    assert b["hull"].mass == pytest.approx(mass.values[0].si, rel=1e-6)        # the line is what MuJoCo weighs


def test_voxel_pieces_say_their_cell_size_and_volumes():
    w, b = world3d()
    collision, mass = b["pieces"].assumptions()
    assert collision.text.startswith("collides as 5 boxes that fill it, from cells of 4.17 mm (voxel pieces)")
    assert "the boxes hold 341 cm³, the solid 352 cm³" in collision.text
    assert b["pieces"].mass == pytest.approx(mass.values[0].si, rel=1e-6)


def test_a_given_volume_makes_the_mass_exact_and_says_so():
    w, b = world3d()
    mass = b["exact"].assumptions()[-1]
    assert mass.text == "it weighs 436 g: its exact volume, 352 cm³, times its density, 1.24 g/cm³"
    assert mass.label == "ideal"                       # the learner's density, the solid's exact volume
    assert b["exact"].label == "simplified"            # it still collides as boxes
    assert b["exact"].mass == pytest.approx(mass.values[0].si, rel=1e-6)


def test_a_solids_own_lines_follow_physics_lines_for_its_body():
    from test_solid_bodies import resource
    w = three.World()
    said = "a round side of radius 20 mm is 64 flat faces: at most 0.0241 mm inside the circle"
    body = w.mesh((0, 0, 1), resource(*cup(), approximations=[said]), collide="pieces")
    lines = body.assumptions()
    assert [line.about for line in lines] == ["collision", "model", "model"]
    assert lines[-1].text == said and lines[-1].label == "simplified"
    assert body.approximations == (lines[0].text, said)


def test_a_solids_structured_lines_keep_their_values():
    from test_solid_bodies import resource
    line = Assumption("model", "simplified", "64 flat faces: at most 0.0241 mm inside",
                      [Value("sides", 64), Value("gap", 0.0241, "mm")])
    w = three.World()
    body = w.mesh((0, 0, 1), resource(*cup(), approximations=[line]), collide="pieces")
    passed = body.assumptions()[-1]
    assert passed.values == line.values and traceable(passed) == []
    assert body.approximations[-1] == line.text


def test_3d_world_lines_come_first_then_each_bodys():
    w, b = world3d()
    lines = w.assumptions()
    assert lines[0].text == "contact is soft: resting bodies sink about 0.1 mm into each other"
    assert "1 motor has funground's default strength, 10 N·m" in [line.text for line in lines]
    assert "the ground has funground's default friction, 1" in [line.text for line in lines]
    world_part = [line.subject == "world" for line in lines]
    assert world_part == sorted(world_part, reverse=True)       # every world line before any body's line
    assert {line.subject for line in lines if line.subject != "world"} == {
        f"mesh #{b[n].id}" for n in ("hull", "pieces", "exact")}


def test_given_numbers_are_not_called_defaults():
    w = three.World()
    w.ball((0, 0, 1), 0.2, friction=0.5, density=2, bounce=0.3)
    texts = [line.text for line in w.assumptions()]
    assert not any("default" in t for t in texts)


@pytest.mark.parametrize("make", [lambda: world2d(), lambda: world3d()[0]])
def test_every_number_in_every_line_is_in_its_values(make):
    for line in make().assumptions():
        assert traceable(line) == [], line.text


# ---- problems (FP-80): engine failures, diagnostics, unknowns

def every_problem_is_traceable(world):
    for problem in world.problems():
        assert traceable(problem) == [], problem.text


def test_a_body_too_fast_for_its_size_is_a_diagnostic():
    w = three.World()
    ball = w.ball((0, 0, 1), 0.02)
    ball.velocity = (20, 0, 0)
    w.update(1 / 60)
    [p] = w.problems()
    assert p.kind == "diagnostic" and p.status is None
    assert p.text == f"ball #{ball.id} moves 33.3 cm in one step, more than its own size, 2 cm: it may pass " \
                     "through thin things"
    w.update(1 / 60)
    assert len(w.problems()) == 1                      # reported once
    every_problem_is_traceable(w)


def test_touching_masses_far_apart_are_a_diagnostic():
    w = three.World()
    w.ground()
    light = w.box((0, 0, 0.05), (0.1, 0.1, 0.1), density=0.001)
    heavy = w.box((0, 0, 0.4), (0.5, 0.5, 0.5))
    for _ in range(60):
        w.update(1 / 60)
    [p] = w.problems()
    assert p.text.startswith(f"box #{heavy.id} is 125000 times heavier than box #{light.id}, which it touches")
    every_problem_is_traceable(w)


def test_a_motor_at_its_limit_for_half_a_second_is_a_diagnostic():
    w = three.World()
    arm = w.box((0.5, 0, 1), (1, 0.1, 0.1))
    joint = w.hinge(arm, None, (0, 0, 1), motor="angle", strength=0.5)
    joint.target = -90
    for _ in range(20):
        w.update(1 / 60)
    assert w.problems() == []                          # a moment at full strength is normal
    for _ in range(40):
        w.update(1 / 60)
    [p] = w.problems()
    assert p.text.startswith(f"the motor of hinge #{joint.id} has pushed with all its strength, 0.5 N·m")
    every_problem_is_traceable(w)


def test_mujoco_failures_name_its_status_and_guess_no_cause():
    import math
    w = three.World()
    w.ground()
    ball = w.ball((0, 0, 1), 0.2)
    heard = []
    w.on_problem = heard.append
    w.update(1 / 60)
    ball.velocity = (math.nan, 0, 0)
    w.update(1 / 60)
    [p] = w.problems()
    assert p.kind == "engine failure" and p.status == "mjWARN_BADQVEL" and heard == [p]
    assert p.text == "MuJoCo could not continue at step 2: its speeds were not numbers (mjWARN_BADQVEL). MuJoCo " \
                     "put the world back to its start"
    assert ball.z == pytest.approx(1, abs=0.01)        # it did: the ball is back where it was made
    every_problem_is_traceable(w)


def test_a_motor_command_that_is_not_a_number():
    import math
    w = three.World()
    arm = w.box((0.5, 0, 1), (1, 0.1, 0.1))
    joint = w.hinge(arm, None, (0, 0, 1), motor="angle")
    w.update(1 / 60)
    joint.target = math.nan
    w.update(1 / 60)
    assert [p.status for p in w.problems()] == ["mjWARN_BADCTRL"]
    every_problem_is_traceable(w)


def test_a_world_mujoco_cannot_build_is_an_engine_failure_with_its_own_words():
    w = three.World()
    w.mesh((0, 0, 1), ([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]]))
    with pytest.raises(ValueError, match="MuJoCo could not build the world"):
        w.update(1 / 60)
    [p] = w.problems()
    assert p.kind == "engine failure" and p.status == "compile" and '"at least 4 vertices required' in p.text
    every_problem_is_traceable(w)


def test_given_pieces_are_an_unknown():
    w = three.World()
    v, t = cup()
    body = w.mesh((0, 0, 1), (v, t), collide=[unit_box()])
    [p] = w.problems()
    assert p.kind == "unknown" and p.subject == f"mesh #{body.id}"
    assert p.text == "physics cannot check that the 1 pieces given cover the solid; compare them with it to be sure"


def test_reset_forgets_the_problems_found():
    w = three.World()
    w.ball((0, 0, 1), 0.02).velocity = (20, 0, 0)
    w.update(1 / 60)
    assert w.problems()
    w.reset()
    assert w.problems() == []


def test_2d_positions_that_are_not_numbers_are_an_engine_failure(monkeypatch):
    import math
    from funground_physics import _box2d
    w = World()
    w.ball(100, 100, 20)
    w.update(1 / 60)
    assert w.problems() == []
    monkeypatch.setattr(_box2d, "get_pose", lambda native: (math.nan, 0.0, 0.0))   # Box2D refuses NaN input
    w.update(1 / 60)
    [p] = w.problems()
    assert p.kind == "engine failure" and p.text == "Box2D's step 2 gave ball #1 a position that is not a number"
    every_problem_is_traceable(w)


def test_a_quiet_world_has_no_problems():
    w, _ = world3d()
    for _ in range(120):
        w.update(1 / 60)
    assert [p.kind for p in w.problems()] == []


def test_2d_world_says_how_touching_bodies_share_numbers_and_that_there_is_no_air():
    w = world2d()
    texts = [line.text for line in w.assumptions()]
    assert any("share friction as √(a × b)" in t and "the larger of their two bounces" in t for t in texts)
    assert "a body that hits slower than 1 m/s does not bounce at all" in texts
    assert any(t.startswith("there is no air") for t in texts)
    for body in w.bodies:
        if body.kind == "dynamic":
            body.drag = 0.1
    assert not any(line.text.startswith("there is no air") for line in w.assumptions())


def test_2d_a_moving_bodys_default_bounce_says_it_does_not_bounce_back_when_nothing_fixed_has_the_default():
    w = World()
    w.ball(100, 100, 30)
    assert "1 body has funground's default bounce, 0: it does not bounce back" in [line.text for line in w.assumptions()]


# ---- 3D says how touching bodies share their numbers, how a bounce is made, and that there is no air (FP-84)

def rebound(bounce: float, ground_bounce: float = 0.0, drop: float = 1.0) -> float:
    """Speed kept: the fastest it goes up after landing, over the speed it hits at, sqrt(2 g h)."""
    w = three.World()
    w.ground(bounce=ground_bounce)
    ball = w.ball((0, 0, drop + 0.1), 0.2, bounce=bounce)
    hit, best = False, 0.0
    for _ in range(240):
        w.step()
        hit = hit or ball.z < 0.11
        if hit:
            best = max(best, ball.velocity[2])
    return best / math.sqrt(2 * 9.81 * drop)


@pytest.mark.parametrize("bounce", [0.3, 0.6, 0.9])
@pytest.mark.parametrize("drop", [0.3, 3.0])
def test_3d_a_bounce_keeps_about_that_much_of_its_speed_as_its_line_says(bounce, drop):
    assert rebound(bounce, drop=drop) == pytest.approx(bounce, abs=0.07)           # the line's band at 60 a second


def test_3d_the_bounce_line_gives_the_band_measured_for_the_step_size():
    from funground_physics.three._honest3d import bounce_line
    assert "give or take 0.07" in bounce_line(1 / 60).text and "give or take 0.07" in bounce_line(1 / 240).text
    assert "give or take 0.13" in bounce_line(1 / 30).text
    assert "has not been measured" in bounce_line(1 / 20).text


def test_3d_the_smaller_bounce_is_shared_and_zero_counts_as_none_given():
    assert rebound(0.3, 0.9) == pytest.approx(rebound(0.3), abs=0.005)
    assert rebound(0.9, 0.3) == pytest.approx(rebound(0.3), abs=0.005)
    assert rebound(0.0, 0.6) == pytest.approx(rebound(0.6), abs=0.005)


def test_3d_world_says_how_bodies_share_numbers_and_that_there_is_no_air():
    from funground_physics.honest import traceable
    w = three.World()
    w.ground()
    w.box((0, 0, 0.5), (0.2, 0.2, 0.2))
    texts = [line.text for line in w.assumptions()]
    assert any(t.startswith("two bodies that touch share friction as the larger") for t in texts)
    assert any(t.startswith("there is no air") for t in texts)
    assert not any(t.startswith("a bounce is a spring") for t in texts)               # nothing bounces
    assert "1 body has funground's default bounce, 0: it does not bounce back" in texts
    w.ball((1, 0, 0.5), 0.2, bounce=0.6)
    lines = w.assumptions()
    texts = [line.text for line in lines]
    assert "a bounce is a spring with a damper, not a rule: a body keeps its bounce of its speed, give or take 0.07, for bounces 0.3 to 0.9" in texts
    assert "1 body has funground's default bounce, 0" in texts                       # the ball can bounce it back
    assert all(traceable(line) == [] for line in lines)


def test_3d_default_lines_count_fixed_bodies_but_not_their_density():
    w = three.World()
    w.box((0, 0, 0.1), (1, 1, 0.2), fixed=True)
    w.box((0, 0, 1), (0.2, 0.2, 0.2))
    texts = [line.text for line in w.assumptions()]
    assert "1 moving body and 1 fixed one have funground's default friction, 0.8" in texts
    assert "1 body has funground's default density, 1 g/cm³ (as water)" in texts
