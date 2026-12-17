"""FP-91 (the portfolio's SIM-4): a solid becomes something to collide with: convex pieces today, made once and used
everywhere; and the bake-off that decides concave shapes (FP-ADR-0038, DD-008). CoACD's and Rapier's numbers in DD-008
are measured by tools/bake_off_concave.py and tools/bake_off_rapier.mjs, not here: CoACD takes seconds a solid."""
import importlib.util
import json

import pytest

three = pytest.importorskip("funground_physics.three")
pytest.importorskip("manifold3d")

from test_ladder import ROOT  # noqa: E402

spec = importlib.util.spec_from_file_location("bake_off", ROOT / "tools" / "bake_off_concave.py")
bake = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bake)


def test_saved_pieces_load_exactly_and_collide_the_same(tmp_path):
    solid = bake.cup_solid()
    pieces = three.convex_pieces(solid)                                   # the built-in split, as Meshes
    path = tmp_path / "cup_pieces.json"
    three.save_pieces(pieces, str(path), made_by="voxels, detail 24")
    loaded = three.load_pieces(str(path))
    assert len(loaded) == len(pieces)
    assert all((a.vertices == b.vertices).all() and (a.triangles == b.triangles).all() for a, b in zip(pieces, loaded))
    assert json.loads(path.read_text())["made_by"] == "voxels, detail 24"

    def hash_with(given):
        w = three.World()
        w.ground()
        w.mesh((0, 0, 0), solid, collide=given, fixed=True)
        w.ball((0.03, 0, 0.8), bake.BALL)
        for _ in range(120):
            w.step()
        return w.state_hash()

    assert hash_with(pieces) == hash_with(loaded)                          # the same pieces, the same world


def test_a_file_that_is_not_pieces_is_refused(tmp_path):
    path = tmp_path / "other.json"
    path.write_text(json.dumps({"format": "something else", "pieces": []}))
    with pytest.raises(ValueError, match="not a file of convex pieces"):
        three.load_pieces(str(path))
    path.write_text(json.dumps({"format": "funground-physics convex pieces", "version": 2, "pieces": []}))
    with pytest.raises(ValueError, match="version 2"):
        three.load_pieces(str(path))


@pytest.mark.parametrize("scene, key", [("cup", "ball_error_mm"), ("loose", "ball_error_mm"), ("ring", "ring_error_mm")])
def test_the_bake_off_as_dd_008_gives_it(scene, key):
    run = getattr(bake, f"scene_{scene}")
    hull, voxels = run("hull"), run("voxels")
    assert hull[key] > 300                          # a hull fills the dent: the ball sits on top, the ring on the peg
    assert abs(voxels[key]) < 10                    # boxes are stepped by a cell, but hold it
    if scene == "loose":
        assert voxels["cup_tilt_deg"] < 1 and abs(voxels["cup_error_mm"]) < 10
