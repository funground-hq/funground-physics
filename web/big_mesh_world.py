"""FP-76: one large mesh (about 100,000 triangles, like a detailed printed part), for measuring how meshes reach
the page: open demo.html?sketch=big_mesh_world.py, with &binary=0 for the base64 way. ?triangles=N to change it.
"""
import math

from funground_physics import three
from funground_physics.three._mesh import unit_sphere

options = {}


def setup():
    n = int(options.get("triangles", 100_000))
    rings = max(4, round(math.sqrt(n / 4)))                  # a sphere of rings × 2·rings quads: 4·rings² triangles
    world = three.World()
    world.ground(size=6)
    world.view.look((0, -4, 2), (0, 0, 0.8))
    world.mesh((0, 0, 0.8), unit_sphere(rings, 2 * rings), fixed=True, color="darkorange")
    world.ball((0.3, 0, 3), 0.4, color="steelblue")
    return world


def update(world, seconds):
    world.update(seconds)
