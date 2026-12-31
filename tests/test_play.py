"""3D in Play (S-482): Play's Python has no MuJoCo, so a 3D sketch there must end with one plain sentence."""
import subprocess
import sys

import pytest

# A Python that says it is the browser's, with or without MuJoCo: in a process of its own, because it changes `sys`.
IMPORT_3D = """
import sys
sys.platform = "emscripten"
sys.modules["mujoco"] = None
{line}
"""


@pytest.mark.parametrize("line", ["from funground_physics.three import World", "from funground_physics import three"])
def test_3d_in_play_says_that_it_does_not_run_there_yet(line):
    result = subprocess.run([sys.executable, "-c", IMPORT_3D.format(line=line)], capture_output=True, text=True)
    assert result.returncode == 1
    last = result.stderr.strip().splitlines()[-1]
    assert last == ("ImportError: 3D physics does not run in Play yet. 2D physics does: "
                    "use World from funground_physics, not from funground_physics.three.")
