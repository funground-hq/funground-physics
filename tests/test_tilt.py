"""FP-81: body.balance_point, and a tilt table that finds the angle a body goes over at (solids' Day 2)."""
import math

import pytest

three = pytest.importorskip("funground_physics.three")  # 3D needs numpy: without it these tests skip
from funground_physics.honest import traceable
from funground_physics.three import Mesh

from test_solid_bodies import cup


def settle(world, frames=60):
    for _ in range(frames):
        world.update(1 / 60)


def tilt_until_over(world, table, most_seconds=45):
    for _ in range(int(most_seconds * 60)):
        world.update(1 / 60)
        table.update()
        if table.tipped_at is not None:
            return table.tipped_at
    raise AssertionError("it never went over")


def test_the_balance_point_is_the_centre_of_mass_in_metres():
    w = three.World()
    box = w.box((1, 2, 3), (0.2, 0.4, 0.6))
    assert box.balance_point == pytest.approx((1, 2, 3))
    v, t = cup()
    body = w.mesh((0, 0, 0), (v, t), collide="pieces", density=1.24, volume=abs(Mesh(v, t).volume))
    assert body.balance_point[2] == pytest.approx(0.0325, abs=0.002)     # a cup's weight sits low, in its floor


def test_a_tall_box_goes_over_where_its_balance_point_says():
    w = three.World()
    w.ground(size=2)
    box = w.box((0, 0, 0.15), (0.1, 0.1, 0.3))
    settle(w)
    table = w.tilt_table(box)
    assert table.predicted == pytest.approx(math.degrees(math.atan(0.05 / 0.15)), abs=0.1)     # 18.4°
    assert tilt_until_over(w, table) == pytest.approx(table.predicted, abs=2)
    assert box.position[0] > 0.05                      # it went over the downhill edge, not back


def test_a_cup_goes_over_within_a_few_degrees_of_its_prediction():
    w = three.World()
    w.ground(size=1)
    v, t = cup()
    body = w.mesh((0, 0, 0), (v, t), collide="pieces", density=1.24, volume=abs(Mesh(v, t).volume))
    settle(w)
    table = w.tilt_table(body)
    assert tilt_until_over(w, table) == pytest.approx(table.predicted, abs=3)
    result = table.result()
    assert result.kind == "result" and result.text.startswith("it went over at ") and traceable(result) == []


def test_the_tilt_is_a_stated_model_choice():
    w = three.World()
    w.ground()
    box = w.box((0, 0, 0.15), (0.1, 0.1, 0.3))
    w.tilt_table(box, rate=1.5)
    [line] = [line for line in w.assumptions() if line.subject == "tilt table"]
    assert line.text.startswith("the floor tilts at 1.5° a second about the edge of the base, with a 3 mm stop")
    assert line.label == "simplified" and traceable(line) == []


def test_only_a_free_body_can_be_tilted():
    w = three.World()
    with pytest.raises(ValueError):
        w.tilt_table(w.box((0, 0, 0.5), (0.1, 0.1, 0.1), fixed=True))
