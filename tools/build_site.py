"""FP-70: build the static site of the browser demo (DD-006, FP-ADR-0030).

    python tools/build_site.py --pyodide PATH/TO/pyodide --wheel PATH/TO/mujoco_core-...wasm32.whl [--out _site]

The site needs no server of its own: any static host (GitHub Pages) serves it as files. It holds the demo pages,
their sketches, the three.js files the viewer imports, funground_physics as one zip, the MuJoCo wheel and only
the Pyodide files the demo uses. Check it with `node tools/check_site.mjs`, then publish it with
`tools/publish_site.sh` (the gh-pages branch).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from serve_web import package_zip  # noqa: E402  (the same zip that the local server makes)

WEB_FILES = ["demo.html", "phone_test.html", "viewer.js", "worker.js",
             "demo_world.py", "input_world.py", "budget_world.py"]
THREE_FILES = ["build/three.module.js", "build/three.core.js", "examples/jsm/utils/BufferGeometryUtils.js", "LICENSE"]
PYODIDE_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
PYODIDE_PACKAGES = ["numpy"]     # what worker.js loads by name

INDEX = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>funground-physics in the browser</title>
<style>
  body {{ margin: 0 auto; max-width: 34rem; padding: 1.5rem; font: 17px/1.5 system-ui, sans-serif; color: #222;
         background: #f6f7f9; }}
  a.card {{ display: block; margin: 0.8rem 0; padding: 0.9rem 1rem; border-radius: 10px; background: white;
           color: inherit; text-decoration: none; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.12); }}
  a.card b {{ color: #1f5fa8; }}
  small {{ color: #666; }}
</style>
</head>
<body>
<h1>funground-physics</h1>
<p>3D physics in Python (MuJoCo, through Pyodide), running in this page, drawn by three.js.
The first load takes a few seconds: Python itself is being downloaded.</p>
<a class="card" href="web/demo.html"><b>The demo</b><br>Shapes rain onto a floor. Drag a shape to pick it up,
drag empty space to look around, use the wheel or pinch to zoom.</a>
<a class="card" href="web/demo.html?sketch=input_world.py"><b>One box</b><br>A quiet world to try the controls.</a>
<a class="card" href="web/phone_test.html"><b>Phone test</b><br>Measures how this device copes with 10, 30 and 60
bodies (about 40 seconds), then lets you copy or report the numbers.</a>
<p><small>Built from <a href="https://github.com/funground-hq/funground-physics">funground-hq/funground-physics</a>
at {commit}. What this site redistributes, and under which licence: <a href="NOTICE.md">NOTICE.md</a>.</small></p>
</body>
</html>
"""

NOTICE = """# What this site redistributes

| Part | Where it is | Licence |
|---|---|---|
| funground_physics | `funground_physics.zip`, `web/` | LGPL-2.1, https://github.com/funground-hq/funground-physics |
| Pyodide {pyodide} | `pyodide/` (the runtime, the Python standard library, its lock file) | MPL-2.0 (Pyodide); PSF (CPython) |
| NumPy | `pyodide/numpy-*.whl`, as built by Pyodide | BSD-3-Clause |
| MuJoCo 4.1 | `wheels/mujoco_core-*.whl`, built for Pyodide by this project (docs/developer/wasm.md) | Apache-2.0 |
| three.js {three} | `web/node_modules/three/` (its LICENSE file is there) | MIT |
"""


def build(pyodide: Path, wheel: Path, out: Path) -> Path:
    if out.exists():
        shutil.rmtree(out)
    (out / "web").mkdir(parents=True)
    for name in WEB_FILES:
        shutil.copy2(ROOT / "web" / name, out / "web" / name)
    three = ROOT / "web" / "node_modules" / "three"
    for name in THREE_FILES:
        (out / "web/node_modules/three" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(three / name, out / "web/node_modules/three" / name)
    (out / "funground_physics.zip").write_bytes(package_zip())

    (out / "pyodide").mkdir()
    for name in PYODIDE_FILES:
        shutil.copy2(pyodide / name, out / "pyodide" / name)
    lock = json.loads((pyodide / "pyodide-lock.json").read_text())
    for package in PYODIDE_PACKAGES:
        entry = lock["packages"][package]
        if entry.get("depends"):
            raise SystemExit(f"{package} depends on {entry['depends']}: add them to PYODIDE_PACKAGES")
        shutil.copy2(pyodide / entry["file_name"], out / "pyodide" / entry["file_name"])
    (out / "wheels").mkdir()
    shutil.copy2(wheel, out / "wheels" / wheel.name)

    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                                text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = "an unknown commit"
    pyodide_version = json.loads((pyodide / "package.json").read_text())["version"]
    three_version = json.loads((three / "package.json").read_text())["version"]
    (out / "index.html").write_text(INDEX.format(commit=commit))
    (out / "NOTICE.md").write_text(NOTICE.format(pyodide=pyodide_version, three=three_version))
    (out / ".nojekyll").write_text("")         # GitHub Pages: serve the files as they are
    return out


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pyodide", type=Path, required=True, help="an unpacked Pyodide distribution")
    parser.add_argument("--wheel", type=Path, required=True, help="the MuJoCo Pyodide wheel")
    parser.add_argument("--out", type=Path, default=ROOT / "_site")
    a = parser.parse_args(argv)
    out = build(a.pyodide, a.wheel, a.out)
    files = [p for p in out.rglob("*") if p.is_file()]
    print(f"{out}: {len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
