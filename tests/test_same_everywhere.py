"""FP-53: the three scenes that Pyodide is checked against (wasm/three_scene.py) give the same bits natively on
every operating system CI runs. Linux x86_64, macOS arm64 and Pyodide agree (FP-ADR-0027).

Windows does not: two scenes with tilted shapes differ there, the same on Python 3.12 and 3.13 (Sprint 8). The
rotations we hand MuJoCo are exact (FP-ADR-0027), so the difference is in MuJoCo's own arithmetic, built with
MSVC; FP-64 follows it up. Windows has its own digests, so a change on any platform is still caught. If this
fails, record it in FP-ADR-0027 rather than change the digests.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("mujoco")

RECORDED = {"state_hash": "6f9fe4ee304a3218", "cup_state_hash": "00a0926e17ee96dd",
            "churn_state_hash": "90c7e85d3c164f59"}
if sys.platform == "win32":
    RECORDED = {**RECORDED, "state_hash": "9440778110488b18", "churn_state_hash": "2a2f92535a734abf"}


def test_the_pyodide_check_scenes_give_the_same_digests():
    script = Path(__file__).resolve().parent.parent / "wasm" / "three_scene.py"
    out = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True).stdout
    result = json.loads(out.strip().splitlines()[-1])
    assert {k: result[k] for k in RECORDED} == RECORDED
