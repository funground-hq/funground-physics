"""3D physics for funground, with MuJoCo: balls, boxes, capsules, cylinders, any mesh (Manifold solids too),
hinges, sliders and motors, drawn with funground on any canvas.

    import funground as f
    from funground_physics.three import World

    world = World()
    world.ground()
    world.ball((0, 0, 2), 0.4, bounce=0.7)

    def setup():
        f.size(640, 480)

    def draw():
        world.update()
        world.look_with_mouse()
        world.draw()

    f.run()

Units: metres, kilograms, seconds and degrees; z is up and the ground is at z = 0.
"""
from __future__ import annotations

import importlib.util
import sys

if sys.platform == "emscripten" and importlib.util.find_spec("mujoco") is None:
    # Play loads the 2D engine only. The 3D demo page (web/) installs MuJoCo before it imports this, so it goes on.
    raise ImportError("3D physics does not run in Play yet. 2D physics does: "
                      "use World from funground_physics, not from funground_physics.three.")

from ._mesh import Mesh
from ._pieces import convex_pieces, load_pieces, save_pieces
from ._render import View, draw_frame
from ._scene import Camera, Frame, Instance, Light, Scene, Segment, Shadow
from ._wire import WireSender, from_wire, to_wire
from ._world3d import GROUND, Body, Eye, Joint, Part, World

__all__ = ["World", "Body", "Joint", "Part", "Eye", "GROUND", "Mesh", "Frame", "Scene", "Camera", "Light",
           "Instance", "Segment", "Shadow", "View", "draw_frame", "WireSender", "to_wire", "from_wire",
           "convex_pieces", "save_pieces", "load_pieces"]
