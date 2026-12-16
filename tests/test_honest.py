"""FP-78 and FP-79: labels, world.assumptions(), and collision and mass lines with their sizes (core's ADR-P3)."""
import pytest

from funground_physics import World
from funground_physics import three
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
    assert "1 body has funground's default friction, 0.6" in texts      # the box's friction was given
    assert "2 bodies have funground's default density, 1" in texts
    assert "1 body has funground's default bounce, 0: they do not bounce back" in texts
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
    block = w.mesh((4, 0, 0.5), unit_box())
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
