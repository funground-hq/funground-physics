"""FP-66 (DD-005, FP-ADR-0029): pointer handling for any host, with or without FunGround."""
import subprocess
import sys

import pytest

pytest.importorskip("mujoco")
from funground_physics.three import World  # noqa: E402

W, H = 640, 480


def box_world():
    world = World()
    world.ground()
    box = world.box((0, 0, 0.3), (0.6, 0.6, 0.6))
    world.view.look((0, -5, 2), (0, 0, 0.3))          # the canvas centre looks at the box
    world.update(1 / 60)
    return world, box


def test_handle_pointer_lifts_a_body():
    world, box = box_world()
    world.handle_pointer(W / 2, H / 2, True, W, H)
    for _ in range(90):
        world.handle_pointer(W / 2, H / 2 - 120, True, W, H)     # hold it higher up the screen
        world.update(1 / 60)
    assert box.z > 0.8
    around = world.view.around
    world.handle_pointer(W / 2, H / 2 - 120, False, W, H)
    assert world.view.around == around                          # dragging a body never turned the view
    for _ in range(90):
        world.update(1 / 60)
    assert box.z < 0.35                                         # let go: it falls back


def test_handle_pointer_turns_and_zooms_the_view():
    world, box = box_world()
    around, above, distance = world.view.around, world.view.above, world.view.distance
    world.handle_pointer(20, 20, True, W, H)                    # the sky: nothing to pick
    world.handle_pointer(70, 40, True, W, H)
    assert world.view.around == pytest.approx(around - 50 * 0.4)
    assert world.view.above == pytest.approx(above + 20 * 0.4)
    world.handle_pointer(W / 2, H / 2, True, W, H)              # moving over the box while looking: no pick
    assert world._drag is None
    world.handle_pointer(W / 2, H / 2, False, W, H, zoom=1.25)  # zoom > 1: closer
    assert world.view.distance == pytest.approx(distance / 1.25)
    assert box.z == pytest.approx(0.3, abs=0.01)


def test_handle_pointer_without_funground():
    code = ("import sys; sys.modules['funground'] = None\n"
            "from funground_physics import three\n"
            "w = three.World(); w.ground(); b = w.ball((0, 0, 0.3), 0.6)\n"
            "w.view.look((0, -5, 2), (0, 0, 0.3)); w.update(1/60)\n"
            "w.handle_pointer(320, 240, True, 640, 480)\n"
            "for _ in range(60):\n"
            "    w.handle_pointer(320, 120, True, 640, 480); w.update(1/60)\n"
            "print('ok' if b.z > 0.8 else b.z)\n")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert result.stdout.strip().endswith("ok"), result.stdout + result.stderr
