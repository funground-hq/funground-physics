"""FP-75: a solid from funground's solid library as a physics body (solids' interface FS-S-001).

The stand-in below has the exact shape of solids' MeshResource (funground, branch fs-scene-resources, commit 2b12f60,
solid/funground_solid/_resource.py), so physics never imports funground_solid.
"""
import hashlib
from dataclasses import dataclass

import pytest

np = pytest.importorskip("numpy")  # 3D needs numpy: without it (a 2D-only install) these tests skip

pytest.importorskip("mujoco")

from funground_physics import three  # noqa: E402
from funground_physics.three._mesh import Mesh  # noqa: E402


@dataclass(frozen=True)
class MeshResource:
    key: str
    vertices: np.ndarray            # float32 (n, 3), metres, z up
    triangles: np.ndarray           # int32 (m, 3), counter-clockwise from outside, closed
    exact: bool = True
    approximations: tuple = ()
    rounding: float = 0.0
    units = "m"
    up = "z"

    def __iter__(self):
        yield self.vertices
        yield self.triangles


def resource(vertices, triangles, approximations=()) -> MeshResource:
    v, t = np.asarray(vertices, np.float32), np.asarray(triangles, np.int32)
    key = hashlib.sha1(v.tobytes() + t.tobytes()).hexdigest()[:16]
    return MeshResource(key, v, t, exact=not approximations, approximations=tuple(approximations))


def cup(a=0.05, b=0.04, h=0.08, f=0.01):
    """A square cup in metres (outer half-width a, inner b, height h, floor f): closed, dented."""
    sq = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    v = [(r * x, r * y, z) for r, z in ((a, 0), (a, h), (b, h), (b, f)) for x, y in sq]
    ob, ot, it, fl = ([4 * k + i for i in range(4)] for k in range(4))
    quads = [ob[::-1], fl] + [q for i in range(4) for j in [(i + 1) % 4]
                              for q in ([ob[i], ob[j], ot[j], ot[i]], [ot[i], ot[j], it[j], it[i]],
                                        [it[i], it[j], fl[j], fl[i]])]
    return v, [t for p, q, r, s in quads for t in ((p, q, r), (p, r, s))]


def cup_volume(a=0.05, b=0.04, h=0.08, f=0.01):
    return (2 * a) ** 2 * h - (2 * b) ** 2 * (h - f)


def test_the_key_is_ours():
    r = resource(*cup())
    assert Mesh(r.vertices, r.triangles).key == r.key


def test_a_resource_goes_straight_in():
    world = three.World()
    world.ground()
    body = world.mesh((0, 0, 0.2), resource(*cup()))            # no tuple, no import of the solid library
    world.step()
    assert body.parts[0].mesh.key == resource(*cup()).key


def test_mesh_volume_is_exact_for_a_closed_mesh():
    assert Mesh(*cup()).volume == pytest.approx(cup_volume(), rel=1e-6)


@pytest.mark.parametrize("collide", ["hull", "pieces", "given"])
def test_volume_gives_the_exact_mass_whatever_it_collides_as(collide):
    world = three.World()
    world.ground()
    v, t = cup()
    shape = collide
    if collide == "given":                                    # two convex pieces of our own: the cup's two halves
        shape = [three.Mesh(*_box((-0.025, 0, 0.04), (0.05, 0.1, 0.08))),
                 three.Mesh(*_box((0.025, 0, 0.04), (0.05, 0.1, 0.08)))]
    body = world.mesh((0, 0, 0.2), resource(v, t), collide=shape, density=2.7, volume=cup_volume())
    assert body.mass == pytest.approx(2.7 * 1000 * cup_volume(), rel=1e-9)


def test_without_volume_the_mass_is_what_it_collides_as():
    world = three.World()
    world.ground()
    hull = world.mesh((0, 0, 0.2), resource(*cup()))
    full = 1000 * 0.1 * 0.1 * 0.08                             # the hull of the cup is the full block
    assert hull.mass == pytest.approx(full, rel=1e-6)


def test_approximations_say_how_it_collides_and_carry_the_solids_own():
    world = three.World()
    world.ground()
    r = resource(*cup(), approximations=["a round side of radius 20 mm is 64 flat faces: at most 0.0241 mm inside"])
    pieces = world.mesh((0, 0, 0.2), r, collide="pieces")
    hull = world.mesh((1, 0, 0.2), r)
    ball = world.ball((2, 0, 1), 0.3)
    assert pieces.approximations[0].startswith("collides as ") and "boxes" in pieces.approximations[0]
    assert pieces.approximations[1] == r.approximations[0]
    assert "convex hull" in hull.approximations[0]
    assert ball.approximations == ()


def _box(centre, size):
    c, s = np.asarray(centre, float), np.asarray(size, float) / 2
    v = [c + s * np.array([x, y, z]) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    t = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
         (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return v, t


def test_with_the_real_solid_library():
    """The flagship path end to end, when funground's solid library is installed (its branch, until released)."""
    solid = pytest.importorskip("funground_solid")
    cup_solid = solid.revolve([(0, 0), (30, 0), (32, 60), (28, 60), (26, 4), (0, 4)], sides=48)
    r = solid.mesh_resource(cup_solid)
    world = three.World()
    world.ground()
    body = world.mesh((0, 0, 0.005), r, collide="pieces", density=1.24, volume=cup_solid.volume / 1e9)
    assert any(p.mesh is not None and p.mesh.key == r.key for p in body.parts)       # drawn from the resource
    assert body.mass == pytest.approx(1.24 * cup_solid.volume / 1000 / 1000, rel=1e-9)   # g → kg
    assert body.approximations[1:] == r.approximations
    for _ in range(60):
        world.step()
    ball = world.ball((0.005, 0, 0.2), 0.03, density=7.8)
    for _ in range(180):
        world.step()
    assert body.up[2] > 0.99 and ball.z < 0.03 and abs(ball.x - body.x) < 0.03   # upright, and the ball inside
