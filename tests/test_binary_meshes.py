"""FP-76: live mesh messages carry their arrays as buffers beside the JSON (FP-ADR-0031); files keep base64.

Both must be the same message: the binary one, with its buffers put back as base64, equals the base64 one.
"""
import base64
import json

import pytest

np = pytest.importorskip("numpy")  # 3D needs numpy: without it (a 2D-only install) these tests skip

pytest.importorskip("mujoco")

from funground_physics import three  # noqa: E402
from funground_physics.three import WireSender  # noqa: E402
from funground_physics.three._mesh import unit_sphere  # noqa: E402


def world_with_meshes():
    world = three.World()
    world.ground()
    world.ball((0, 0, 1), 0.4)
    world.box((1, 0, 1), (0.3, 0.3, 0.3))
    world.mesh((-1, 0, 1), unit_sphere(40, 80))
    return world


def as_base64(messages, buffers):
    out = []
    for m in messages:
        m = dict(m)
        for field in ("vertices", "triangles"):
            if isinstance(m.get(field), dict):
                m[field] = base64.b64encode(buffers[m[field]["buffer"]]).decode("ascii")
        out.append(m)
    return out


def test_binary_and_base64_are_the_same_messages():
    world = world_with_meshes()                                    # one world: body ids are global
    text_sender, binary_sender = WireSender(), WireSender(binary=True)
    for k in range(3):
        if k == 1:
            world.box((0, 1, 2), (0.2, 0.2, 0.2))                   # a new body: no new mesh (unit box)
        if k == 2:
            world.mesh((0, -1, 2), unit_sphere(12, 24))              # a new mesh, mid-run
        world.step()
        text = text_sender.messages(world)
        binary = binary_sender.messages(world)
        buffers = binary_sender.take_buffers()
        assert as_base64(binary, buffers) == text
        assert binary_sender.take_buffers() == []                  # taken once


def test_binary_mesh_messages_are_small_json_and_name_their_buffers():
    sender = WireSender(binary=True)
    messages = sender.messages(world_with_meshes())
    buffers = sender.take_buffers()
    meshes = [m for m in messages if m["type"] == "mesh"]
    assert meshes and all(isinstance(m["vertices"], dict) for m in meshes)
    assert all(len(json.dumps(m)) < 200 for m in meshes)            # the numbers are not in the JSON
    big = max(buffers, key=len)
    assert len(big) > 50_000 and isinstance(big, bytes)
    for m in meshes:
        v = np.frombuffer(buffers[m["vertices"]["buffer"]], "<f4").reshape(-1, 3)
        t = np.frombuffer(buffers[m["triangles"]["buffer"]], "<u4").reshape(-1, 3)
        assert m["vertices"]["type"] == "f32" and m["triangles"]["type"] == "u32"
        assert three.Mesh(v, t).key == m["key"]


def test_frames_stay_json():
    sender = WireSender(binary=True)
    frame = sender.messages(world_with_meshes())[-1]
    assert frame["type"] == "frame" and isinstance(frame["instances"], str)
