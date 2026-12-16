"""FP-53: the three scenes that Pyodide is checked against (wasm/three_scene.py) give the same bits natively on
every operating system CI runs. The digests were recorded on Linux x86_64 and match Pyodide (ADR-0027).

If this fails on one operating system only, MuJoCo's own arithmetic differs there: record it in ADR-0027 rather
than change the digests.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("mujoco")

RECORDED = {"state_hash": "d80da3a37621a342", "cup_state_hash": "00a0926e17ee96dd",
            "churn_state_hash": "90c7e85d3c164f59"}


def test_the_pyodide_check_scenes_give_the_same_digests():
    script = Path(__file__).resolve().parent.parent / "wasm" / "three_scene.py"
    out = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True).stdout
    result = json.loads(out.strip().splitlines()[-1])
    assert {k: result[k] for k in RECORDED} == RECORDED
