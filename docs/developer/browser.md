# 3D in the browser: how it works and where its limits are

The design is [DD-002](../design/DD-002-3d-in-the-browser.md) (with FP-ADR-0022, FP-ADR-0023 and FP-ADR-0024); how to
run it is in [web/README.md](../../web/README.md). This page is the map for changing it.

## The path of one frame

```
 page (main thread)                                   Web Worker (Pyodide)
 ──────────────────                                   ────────────────────
 requestAnimationFrame ──{tick, seconds}────────────▶ sketch.update(world, seconds)   physics: world.update()
                                                       sender.messages(world)          the 3D IR as wire messages
 JSON.parse                ◀──{messages, json, ──────  json.dumps
   viewer.apply(message)       stepMs, steps, wireMs}
     "mesh"  → BufferGeometry, once per key
     "frame" → place instances, camera, lights
 viewer.render()  → WebGL
```

- **Pull, not push.** The page asks for a frame only when the last one has arrived. One tick is in flight at a
  time, so a slow worker never builds up a queue: the world slows down instead (`update()` runs at most 8
  steps, FP-ADR-0003).
- **One string a tick.** Python's `json.dumps` and JavaScript's `JSON.parse` are cheaper than handing nested
  objects across Pyodide's bridge.
- **z up becomes y up in one place:** `Z_UP` in `viewer.js`, a turn of −90° about x, used by the root group
  and by `zUp()` for the camera and the light.

## The files

| File | Role | Checked by |
|---|---|---|
| `funground_physics/three/_wire.py` | the IR as messages (format v1); `WireSender` remembers which meshes a receiver has, and builds frames straight from the world's arrays (`World._draw_arrays`, FP-63), byte-identical to `to_wire(*world.frame())` | `tests/test_wire.py` |
| `web/viewer.js` | three.js: meshes cached by key, instances reused by slot, a sun with shadow maps sized to the ground | `tools/check_viewer.mjs` (pixel colours under known bodies) |
| `web/worker.js` | loads Pyodide, numpy, the MuJoCo wheel and the package zip; runs a sketch | `tools/check_demo.mjs` |
| `web/demo.html` | the page: viewer, worker, status line; query parameters reach the sketch as `options` | `tools/check_demo.mjs` |
| `tools/serve_web.py` | serves the repository, mounts Pyodide and the wheels, zips the package on request | used by both checks |
| `wasm/three_scene.py`, `wasm/three_smoke.mjs` | the same scenes natively and in Pyodide; equal `state_hash` | `ci/run_checks.sh --browser` |
| `tools/phone_budget.mjs`, `web/budget_world.py` | the phone budget, estimated in throttled Chromium | run by hand |
| `web/big_mesh_world.py`, `tools/check_binary_meshes.mjs` | a 100,000-triangle mesh, reaching the page as transferred buffers or as base64 (FP-ADR-0031) | `ci/run_checks.sh --browser` |
| `web/input_world.py` | one box, for the input check; `handle_pointer` takes the page's pointer snapshot (FP-ADR-0029) | `tools/check_input.mjs` |
| `web/phone_test.html` | measures a device at 10, 30 and 60 bodies; copies or reports the numbers (FP-71) | `tools/check_site.mjs` |
| `tools/build_site.py`, `tools/publish_site.sh` | the static site, and its push to the `gh-pages` branch (FP-ADR-0030) | `tools/check_site.mjs` (plain static server, no special headers) |

## Writing a sketch for the browser

A browser sketch is a module with `setup()`, which returns a `three.World`, and optionally
`update(world, seconds)`. It differs from a desktop sketch in three ways:

- there is no FunGround in the worker, so it never calls `world.draw()` or `f.*`; the page draws
- `update()` needs its `seconds`, given by the worker
- the pointer reaches the world through `world.handle_pointer`, or the sketch's own `pointer(...)`; keys do not
  reach it yet

## Limits, measured

| | | where |
|---|---|---|
| first frame after opening the page | 4.0–4.5 s (Pyodide ≈ 2 s, numpy + MuJoCo ≈ 0.6 s, package + sketch ≈ 1.1 s) | Sprint 3 |
| frame message, 20 bodies | ≈ 3.7 KB; the first, with meshes, ≈ 53 KB | FP-31, FP-33 |
| phone budget | measured on a budget Android (Nokia 5.x): about 10 moving bodies smoothly, up to 30 in real time; mid-range estimate (FP-41): up to 30 at 60 fps | [wasm.md](wasm.md), FP-41, FP-62 |
| adding or removing a body | rebuilds the model: up to ≈ 20 ms in the browser | FP-34, backlog FP-61 |
| line widths | ignored: WebGL lines are one pixel wide | DD-002 |
| `Shadow` ops | ignored: three.js casts real shadows | DD-002 |

## The public site

`tools/build_site.py` builds `_site/`: the pages, the sketches, three.js, the package as a zip, the MuJoCo wheel,
and only the six Pyodide files the demo uses (21 MB in all). It needs no special headers: no `SharedArrayBuffer`
(memory shared between threads, which needs them) is used. `tools/check_site.mjs` checks it as GitHub Pages
serves it; `tools/publish_site.sh` makes it the one commit of `gh-pages` (FP-ADR-0030).

```
python tools/build_site.py --pyodide PATH/TO/pyodide --wheel PATH/TO/mujoco_core-...wasm32.whl
node tools/check_site.mjs && tools/publish_site.sh
```

GitHub Pages serves the branch (Settings → Pages shows it: deploy from `gh-pages`, `/ (root)`) at
https://funground-hq.github.io/funground-physics/, a minute or so after each publish. The phone test is at `web/phone_test.html` there.

## In short

Python steps the world in a Web Worker and sends small JSON messages; three.js draws them on the page. The page
pulls one frame at a time. The limits that matter are the first load (about 4 s) and the phone's CPU, about
30 bodies at 60 fps.
