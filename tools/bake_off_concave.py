"""The concave-shape bake-off (FP-91, the portfolio's SIM-4): one set of scenes, every way of colliding a dented solid.

    python tools/bake_off_concave.py            # MuJoCo: hull, voxel boxes, CoACD pieces; writes the meshes
    node tools/bake_off_rapier.mjs DIR          # Rapier (its WebAssembly build), on the same meshes

Three scenes, each with an exact answer:
  cup     a round cup (Manifold) fixed on the ground; a ball dropped in.   The ball rests on the inner floor.
  loose   the same cup, free, dropped on the ground, then the ball.        Both rest: the cup flat, the ball inside.
  ring    a ring dropped over a fixed peg (a hinge's pin in its hole).     The ring falls to the ground round it.
It prints one JSON line per scene and method: the errors against the exact answers, the pieces, and the time.
"""
import json
import math
import os
import sys
import time

import manifold3d as m

from funground_physics import three
from funground_physics.three import Mesh, convex_pieces

SEGMENTS = 64
CUP = dict(outer=0.25, inner=0.20, height=0.40, floor=0.05)
BALL = 0.15                              # diameter, m
RING = dict(outer=0.15, inner=0.08, height=0.06)
PEG = dict(radius=0.05, height=0.5)
STEPS = 240                              # 4 s at 60 steps a second


def cup_solid():
    c = CUP
    return (m.Manifold.cylinder(c["height"], c["outer"], c["outer"], SEGMENTS)
            - m.Manifold.cylinder(c["height"], c["inner"], c["inner"], SEGMENTS).translate((0, 0, c["floor"])))


def ring_solid():
    r = RING
    return (m.Manifold.cylinder(r["height"], r["outer"], r["outer"], SEGMENTS)
            - m.Manifold.cylinder(r["height"] * 3, r["inner"], r["inner"], SEGMENTS).translate((0, 0, -r["height"])))


def collide_as(method, solid):
    """What world.mesh is given, and how long making it took (ms)."""
    started = time.perf_counter()
    if method == "hull":
        how = "hull"
    elif method == "voxels":
        how = "pieces"
        from funground_physics.three._pieces import _cache, box_pieces
        _cache.clear()
        box_pieces(Mesh.from_manifold(solid), 24)           # made here, so the time is counted here
    else:
        how = convex_pieces(solid, method="coacd", threshold=0.05, seed=0)
    return how, (time.perf_counter() - started) * 1000


def run(world, bodies, steps=STEPS):
    started = time.perf_counter()
    for _ in range(steps):
        world.step()
    return (time.perf_counter() - started) * 1000 / steps


def pieces_of(body):
    how, info = body._collision
    return 1 if how == "hull" else len(info["volumes"])


def scene_cup(method):
    solid = cup_solid()
    how, ms_make = collide_as(method, solid)
    w = three.World()
    w.ground()
    cup = w.mesh((0, 0, 0), solid, collide=how, fixed=True)
    ball = w.ball((0.03, 0, 0.8), BALL)
    ms_step = run(w, [ball])
    exact = CUP["floor"] + BALL / 2
    return {"ball_error_mm": round((ball.position[2] - exact) * 1000, 1), "pieces": pieces_of(cup),
            "ms_make": round(ms_make, 1), "ms_step": round(ms_step, 3)}


def scene_loose(method):
    solid = cup_solid()
    how, ms_make = collide_as(method, solid)
    w = three.World()
    w.ground()
    cup = w.mesh((0, 0, 0.1), solid, collide=how, volume=solid.volume())
    for _ in range(60):
        w.step()
    ball = w.ball((0.03, 0, 0.8), BALL, density=0.3)
    ms_step = run(w, [cup, ball])
    w_, x_, y_, z_ = cup.quaternion
    tilt = math.degrees(math.acos(min(1.0, abs(1 - 2 * (x_ * x_ + y_ * y_)))))        # how far it leans
    return {"cup_error_mm": round(cup.position[2] * 1000, 1), "cup_tilt_deg": round(tilt, 1),
            "ball_error_mm": round((ball.position[2] - cup.position[2] - CUP["floor"] - BALL / 2) * 1000, 1),
            "pieces": pieces_of(cup), "ms_make": round(ms_make, 1), "ms_step": round(ms_step, 3)}


def scene_ring(method):
    solid = ring_solid()
    how, ms_make = collide_as(method, solid)
    w = three.World()
    w.ground()
    w.cylinder((0, 0, 0), (0, 0, PEG["height"]), PEG["radius"] * 2, fixed=True)
    ring = w.mesh((0, 0, PEG["height"] + 0.1), solid, collide=how, volume=solid.volume())
    ms_step = run(w, [ring])
    return {"ring_error_mm": round(ring.position[2] * 1000, 1), "pieces": pieces_of(ring),
            "ms_make": round(ms_make, 1), "ms_step": round(ms_step, 3)}


def write_meshes(folder):
    """The same meshes, for the Rapier run."""
    os.makedirs(folder, exist_ok=True)
    for name, solid in (("cup", cup_solid()), ("ring", ring_solid())):
        mesh = Mesh.from_manifold(solid)
        with open(os.path.join(folder, f"{name}.json"), "w") as out:
            json.dump({"vertices": mesh.vertices.ravel().tolist(), "triangles": mesh.triangles.ravel().tolist(),
                       "volume": solid.volume()}, out)
    with open(os.path.join(folder, "scenes.json"), "w") as out:
        json.dump({"CUP": CUP, "BALL": BALL, "RING": RING, "PEG": PEG, "STEPS": STEPS}, out)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        write_meshes(sys.argv[1])
    for scene in (scene_cup, scene_loose, scene_ring):
        for method in ("hull", "voxels", "coacd"):
            print(json.dumps({"scene": scene.__name__[6:], "engine": "mujoco", "method": method, **scene(method)}))
