"""The input check's world (FP-67): one box on a floor, nothing else moving, so a check can tell what input did.

Drag the box and it follows the pointer; drag empty space and the camera turns; the wheel or a pinch zooms.
The worker calls world.handle_pointer(...) with the page's pointer snapshot before each update (FP-ADR-0029).
"""
from funground_physics import three


def setup():
    world = three.World()
    world.ground(size=10)
    world.box((0, 0, 0.5), (1, 1, 1), color="tomato")
    world.view.look((0, -6, 3), (0, 0, 0.5))
    return world


def update(world, seconds):
    world.update(seconds)


def status(world):
    """What the check reads: where the box is, and how the camera stands."""
    crate = world.bodies[0]
    return {"box": [round(v, 3) for v in crate.position], "around": round(world.view.around, 2),
            "distance": round(world.view.distance, 3)}
