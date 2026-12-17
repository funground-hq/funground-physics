"""FP-116: physics uses core's contracts (funground.core_contracts): the honest model's types and test, and the Clock.
With FunGround installed they are core's own; without it, a copy of core's honest module (FP-ADR-0024, FP-ADR-0045)."""
import importlib.util
import os
import pathlib
import subprocess
import sys

import pytest

from funground_physics import honest

contracts = pytest.importorskip("funground.core_contracts", reason="needs FunGround from main (funground #48)")
ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_the_honest_types_and_test_are_cores_own():
    assert honest.CORE
    for name in ("Assumption", "Explanation", "Value", "LABELS", "KINDS", "ABOUTS", "untraced", "numbers_in"):
        assert getattr(honest, name) is getattr(contracts, name), name
    assert honest.traceable is contracts.untraced


def test_a_worlds_lines_pass_cores_test():
    from funground_physics import World
    w = World()
    w.walls(400, 300)
    w.ball(100, 50, 30)
    lines = w.assumptions() + [line for body in w.bodies for line in body.assumptions()]
    assert lines and all(isinstance(line, contracts.Assumption) for line in lines)
    assert all(contracts.untraced(line) == [] for line in lines)


def test_the_copy_for_a_bare_python_is_cores_module_byte_for_byte():
    spec = importlib.util.spec_from_file_location("sync_core_contracts", ROOT / "tools" / "sync_core_contracts.py")
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    core_source = pathlib.Path(contracts.honest.__file__).read_text(encoding="utf-8")
    copy = (ROOT / "funground_physics" / "_core_honest.py").read_text(encoding="utf-8")
    assert copy == sync.HEADER + core_source, "run python tools/sync_core_contracts.py"


def test_without_funground_the_copy_gives_the_same_lines():
    code = """
import sys
sys.modules["funground"] = None
from funground_physics import World, honest
assert not honest.CORE and honest.Assumption.__module__ == "funground_physics._core_honest"
w = World()
w.walls(400, 300)
w.ball(100, 50, 30)
print(sorted((str(line), tuple(line.values)) for line in w.assumptions()))
"""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}        # the lines hold °, √ ...: Windows' console code page has not
    bare = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", cwd=ROOT,
                          env=env)
    assert bare.returncode == 0, bare.stderr
    from funground_physics import World
    w = World()
    w.walls(400, 300)
    w.ball(100, 50, 30)
    assert bare.stdout.strip() == str(sorted((str(line), tuple(line.values)) for line in w.assumptions()))
