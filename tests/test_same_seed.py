"""FP-105 (the portfolio's SIM-3): same seed, same result, on every machine CI runs on (Linux, Windows, macOS;
Python 3.12 and 3.13) and, by hand, in Pyodide (`node tools/same_seed.mjs`, in ci/run_checks.sh --browser).

The reference is tests/same_seed_reference.json, made on Linux with CPython. Every run must match it bit for bit,
except those bound to the machine (MuJoCo's own maths): those must replay on the machine that runs them.
"""
import importlib.util
import json
import math
import platform
import random

import pytest

from test_ladder import ROOT

try:                                                     # core's Clock: core_contracts on core's main, or the
    import funground.core_contracts  # noqa: F401           # older funground._simulation
except ImportError:
    pytest.importorskip("funground._simulation", reason="core's Clock")

spec = importlib.util.spec_from_file_location("same_seed", ROOT / "tools" / "same_seed.py")
same = importlib.util.module_from_spec(spec)
spec.loader.exec_module(same)
REFERENCE = json.loads(same.REFERENCE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def mine():
    return same.fingerprints()


def test_this_machine_gives_the_reference_bits(mine):
    differ, _ = same.compare(mine, REFERENCE)
    assert differ == [], f"{platform.system()} {platform.machine()} Python {platform.python_version()}: {mine}"


def test_on_the_clock_and_by_step_give_the_same_episode(mine):
    assert mine["balance clock"] == mine["balance step"]


def test_the_3d_run_replays_on_this_machine(mine):
    # MuJoCo's runs are bound to the machine (DD-014): GitHub's Linux x86-64 runners differ from the Linux x86-64
    # machine that made the reference, with the same glibc. What holds everywhere is that a run replays where it ran.
    pytest.importorskip("mujoco")
    from funground_physics.learn import Reach3D
    assert same.digest(same.on_clock(Reach3D(), 100, seed=5)) == mine["reach3d clock"]


def test_the_exact_functions_keep_their_edges():
    from funground_physics import _exact as e
    assert math.copysign(1.0, e.atan2(-0.0, 1.0)) == -1.0 and e.atan2(0.0, -1.0) == math.pi
    assert e.atan2(1.0, 0.0) == math.pi / 2 and e.atan(math.inf) == math.pi / 2
    assert e.log(1.0) == 0.0 and e.log(0.0) == -math.inf and e.exp(0.0) == 1.0
    assert e.cos_sin_radians(0.0) == (1.0, 0.0) and e.tanh(30.0) == 1.0
    for x in (0.1, 0.5, 1.0, 2.0, 10.0, -3.0):
        assert abs(e.atan(x) - math.atan(x)) <= math.ulp(math.atan(x))
        assert abs(e.exp(x) - math.exp(x)) <= math.ulp(math.exp(x))
        assert abs(e.tanh(x) - math.tanh(x)) <= 1e-15
        c, s = e.cos_sin_radians(x)
        assert abs(c - math.cos(x)) <= 2e-16 and abs(s - math.sin(x)) <= 2e-16
    for x in (0.01, 0.5, 1.0, 3.0, 1e6):
        assert abs(e.log(x) - math.log(x)) <= math.ulp(math.log(x))


def test_gauss_draws_as_cpython_does_within_an_ulp_and_keeps_the_stream():
    from funground_physics._exact import gauss
    a, b = random.Random(3), random.Random(3)
    ours = [gauss(a, 1.0, 2.0) for _ in range(1001)]
    theirs = [b.gauss(1.0, 2.0) for _ in range(1001)]
    assert max(abs(x - y) for x, y in zip(ours, theirs)) < 1e-14
    assert a.random() == b.random()                   # the same draws from the stream, in the same order
