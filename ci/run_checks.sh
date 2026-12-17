#!/usr/bin/env bash
# The checks of the Definition of Done. CI runs the first two on every push (.github/workflows/test.yml, FP-ADR-0028);
# the browser checks run by hand at each sprint's close.
#   ci/run_checks.sh            tests (which include running the quick examples) and the docs' links
#   ci/run_checks.sh --browser  also the Pyodide smoke tests and the headless-Chromium checks of web/
#                               (needs Node, Playwright, `cd web && npm ci` and a Pyodide distribution; see docs/developer/wasm.md)
set -euo pipefail
export PYTHON="${PYTHON:-python}"     # the browser checks compare against, and serve with, this Python
cd "$(dirname "$0")/.."
echo "== tests"
python -m pytest -q
echo "== links in the docs"
python tools/check_links.py
if [[ "${1:-}" == "--browser" ]]; then
  : "${PYODIDE_DIR:?set PYODIDE_DIR to an unpacked Pyodide distribution}"
  : "${BOX2D_WHEEL:?set BOX2D_WHEEL to the Box2D Pyodide wheel}"
  echo "== 2D in Pyodide"
  node wasm/smoke.mjs "$PYODIDE_DIR" "$BOX2D_WHEEL" .
  echo "== same seed, same result in Pyodide (FP-105): the reference fingerprint, bit for bit"
  BOX2D_WHEEL="$BOX2D_WHEEL" PYODIDE_DIR="$PYODIDE_DIR" node tools/same_seed.mjs
  if [[ -n "${MUJOCO_WHEEL:-}" && -f wasm/three_smoke.mjs ]]; then
    echo "== 3D in Pyodide"
    node wasm/three_smoke.mjs "$PYODIDE_DIR" "$MUJOCO_WHEEL" .
  fi
  echo "== the three.js viewer in Chromium"
  python tools/record_stream.py
  node tools/check_viewer.mjs
  if [[ -n "${MUJOCO_WHEEL:-}" && -f tools/check_demo.mjs ]]; then
    echo "== the 3D demo end to end in Chromium"
    node tools/check_demo.mjs
    echo "== input in the browser: mouse, wheel, touch and pinch (FP-67)"
    node tools/check_input.mjs
    echo "== a 100,000-triangle mesh reaches the page as buffers (FP-76)"
    node tools/check_binary_meshes.mjs --runs 1
    echo "== the static site, as GitHub Pages serves it (FP-70, FP-71)"
    python tools/build_site.py --pyodide "$PYODIDE_DIR" --wheel "$MUJOCO_WHEEL"
    node tools/check_site.mjs
  fi
fi
echo "== all checks passed"
