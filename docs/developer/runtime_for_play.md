# What funground-physics needs from Play's runtime

For the coordination session and funground-web (Play), which must load physics, solids and circuits together on
one Pyodide. Facts are from `wasm/versions.env`, [wasm.md](wasm.md) and [browser.md](browser.md); this page only
gathers them. Status: answer to coordination's runtime request, 2026-12-16.

## 1. Pyodide

| What | Value |
|---|---|
| Pyodide | built with **314.0.7** (Python 3.14.2); **checked on 314.0.7 and 314.0.8** (FP-74: every Pyodide and browser check passes on 314.0.8 with the same wheels). The public site runs 314.0.8 |
| ABI (the binary interface compiled wheels must share) | `2026_0`, wheel tag `pyemscripten_2026_0_wasm32` |
| Emscripten (the C/C++-to-WebAssembly compiler) | 5.0.3 |
| pyodide-build | 0.39.1 |

These match funground-cairo-wasm's `scripts/versions.env` on purpose: every compiled wheel in one page must
share the ABI. A Pyodide upgrade means rebuilding both wheels below.

## 2. Wheels and packages

| Needed for | Package | Where it comes from | Size |
|---|---|---|---|
| 2D | `box2d-python` 3.2.0rc1 | built by us: `wasm/build_box2d.sh` (sdist pinned by SHA-256) | 424 KB |
| 2D | `cffi` 2.0.0 (+ `pycparser`) | Pyodide's own packages | – |
| 3D | `mujoco-core` 4.1.0 | built by us: `wasm/build_mujoco.sh`, patches in `wasm/patches/mujoco/`; `SLIM=1` gives the slim wheel | 2.58 MB slim (3.67 MB full) |
| 3D | `numpy` 2.4.6 | Pyodide's own packages | – |
| both | `funground_physics` | pure Python, one zip | 77 KB |

- **Build:** the toolchain is funground-cairo-wasm's `scripts/setup_toolchain.sh` (emsdk, a Python 3.14 venv
  with pyodide-build, the xbuildenv). Then `wasm/build_box2d.sh` (about 1 minute) and `wasm/build_mujoco.sh`
  (about 10 minutes on 4 cores). Both scripts check the source archive's SHA-256 and refuse a wrong ABI. Neither
  is built in CI yet.
- **Loading is lazy** (FP-ADR-0024): 3D does not import Box2D, and 2D does not import MuJoCo or numpy. Play can load
  each wheel the first time a sketch imports it.
- **Checks:** `wasm/smoke.mjs` (2D) and `wasm/three_smoke.mjs` (3D: the same bits as native).
- **No special headers:** nothing uses `SharedArrayBuffer` (memory shared between threads), so no COOP/COEP
  headers are needed. The public demo runs from plain GitHub Pages:
  https://funground-hq.github.io/funground-physics/

## 3. Could our worker setup (FP-ADR-0023) become Play's?

**Recommendation: no second runtime. Play keeps its own worker; physics plugs into it.**

```
 Play's page                                  Play's worker (one Pyodide)
┌───────────────────────────┐   tick + pointer  ┌───────────────────────────────────────────────┐
│ 2D: Play's canvas, as now │  ───────────────▶ │ FunGround sketches, as now                     │
│ 3D: web/viewer.js         │  ◀─────────────── │ + funground_physics (2D draws through          │
│     (three.js; knows no   │   wire messages   │   FunGround; 3D sends WireSender.messages())   │
│      physics)             │   (FP-ADR-0022)      │ + solids, circuits                             │
└───────────────────────────┘                   └───────────────────────────────────────────────┘
```

- **2D physics needs nothing new:** it draws through FunGround, so it runs inside Play's existing Python runner.
- **3D needs three pieces, none of which is a worker:**
  - the wheels above;
  - `WireSender.messages(world)` called once a frame;
  - `web/viewer.js` on the page, which applies those messages.
- **Our `web/worker.js` is a reference, not a runtime.** It is about 70 lines of protocol, which Play can copy
  into its own worker:
  - the page pulls one frame at a time (`tick`) and waits for the answer, so frames never queue up;
  - each tick carries the pointer as a snapshot (FP-ADR-0029);
  - Python answers with the wire messages.
- **Running two Pyodides on one page would cost twice the memory** (about 100 MB each) and twice the load time.

## 4. Open points for coordination

- **The 3D scene IR** that physics now owns comes next, as a joint design note for coordination and solids.
  Today it is wire format v1: z up, metres, meshes reused by key. Solids asks for static meshes, millimetres and
  a decision on which way is up. No format change happens before that note is reviewed.
- **Our ADRs are renamed** to FP-ADR-0001…0029 at a sprint boundary.
