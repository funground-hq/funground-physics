# web/: the browser side

Python runs the 3D world in a Web Worker; three.js draws it on the page. The design is
[DD-002](../docs/design/DD-002-3d-in-the-browser.md).

| File | What it is |
|---|---|
| `viewer.js` | `Viewer(canvas)`: `apply(message)` for each wire message, then `render()`. Knows nothing of physics |
| `worker.js` | loads Pyodide, numpy, the MuJoCo wheel and `funground_physics`; runs a sketch; answers each `tick` |
| `demo.html` | the page: the viewer, the worker, a status line, and the pointer (mouse, touch, pen, wheel, pinch) |
| `demo_world.py` | the demo's world: shapes rain onto a floor (a sketch with `setup()` and `update(world, seconds)`) |
| `input_world.py` | the input check's world: one box on a floor |
| `budget_world.py` | a pile of `?bodies=N` shapes, for measuring |
| `phone_test.html` | measures a device at 10, 30 and 60 bodies; **Copy** or **Report** the numbers (FP-71) |
| `viewer_check.html`, `check/stream.json` | the viewer's check page and its recorded stream (`tools/record_stream.py`) |

## On the web

The demo is published as a static site (FP-ADR-0030): https://funground-hq.github.io/funground-physics/, with the
phone test at `web/phone_test.html`. [docs/developer/browser.md](../docs/developer/browser.md#the-public-site)
says how it is built, checked and published.

## Run the demo

You need Node (for three.js), a Pyodide distribution and the MuJoCo Pyodide wheel
([docs/developer/wasm.md](../docs/developer/wasm.md) says how to build it).

```
cd web && npm ci && cd ..
python tools/serve_web.py --mount /pyodide/=PATH/TO/pyodide --mount /wheels/=PATH/TO/WHEEL/FOLDER
```

Then open http://127.0.0.1:8000/web/demo.html. Drag a shape to pick it up, drag empty space to look round,
and use the wheel (or pinch, on a phone) to zoom. To run your own world, put a sketch next to the demo and open
`demo.html?sketch=my_world.py`.

## Check it

```
node tools/check_viewer.mjs                                   # the viewer, from a recorded stream
PYODIDE_DIR=... MUJOCO_WHEEL=... node tools/check_demo.mjs    # the whole path, in headless Chromium
PYODIDE_DIR=... MUJOCO_WHEEL=... node tools/check_input.mjs   # mouse drag, orbit, wheel and a touch drag
```

## Input (DD-005, FP-ADR-0029)

The page does not send events to the worker. It keeps the pointer as a state and sends a snapshot,
`{x, y, pressed, width, height, zoom}`, with each `tick`; the worker calls the sketch's
`pointer(world, **snapshot)` if it has one, else `world.handle_pointer(**snapshot)`, then `update`.
A click shorter than one tick can be missed; a drag never is. Two fingers only zoom, and after a pinch
the last finger does nothing until it lifts. A sketch may also define `status(world)`: a small dict the
page keeps as `demo.status`, which the checks read.
