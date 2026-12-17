# DD-008: Concave shapes: a bake-off on one set of scenes

| | |
|---|---|
| Stories | FP-91 (the portfolio's SIM-4) |
| Status | Measured 16 Dec 2026; the decision is [FP-ADR-0038](../adr/0038-concave-shapes-convex-pieces-today-rapier-to-be-evaluated.md) |
| Builds on | [DD-003](DD-003-dented-solids.md), [FP-ADR-0025](../adr/0025-dented-solids-collide-as-boxes-from-voxels.md), backlog FP-56 |

## The question

A **concave** solid has a dent: a cup, a ring, the hole a hinge's pin goes through. Collision engines are fast
with **convex** shapes (no dents), so a concave solid is usually split into convex **pieces**. The portfolio's
SIM-4 asks which way to go for shapes like a cup and a hinge: split it (**decomposition**), give MuJoCo a
**signed distance field** (an SDF: for every point, how far it is from the surface, so any shape can collide),
or collide it in **Rapier** (another engine, which collides the triangles themselves).

## The scenes

Each scene has an exact answer, so every method has an error in millimetres.

```
   cup                          loose                          ring
   a round cup, fixed;          the same cup, free, dropped     a ring dropped over a peg
   a ball dropped in            on the ground; then the ball    (a hinge's pin in its hole)

      │   ●   │                    │   ●   │                         ┃
      │       │                    │       │                         ┃
      └───────┘                  ══└───────┘══                    ▄▄▄┃▄▄▄  ← falls to the ground
   exact: the ball rests        exact: cup flat on the          exact: the ring rests
   on the inner floor           ground, ball on its floor       on the ground
```

The cup: outer radius 25 cm, inner 20 cm, 40 cm tall, a 5 cm floor, 64 sides, made with Manifold. The ball: 15 cm
across. The ring: 15 cm outer radius, 8 cm inner, 6 cm tall; the peg: 5 cm radius, 50 cm tall. 4 s at 60 steps a
second. Reproduce: `python tools/bake_off_concave.py DIR`, then `node tools/bake_off_rapier.mjs DIR`.

## What it measured

Error is where it came to rest minus where it should: + means it is held up.

| Engine · method | cup: ball | loose: cup, ball | ring | pieces (cup, ring) | time to make (cup) | ms a step (loose) | in the browser |
|---|---|---|---|---|---|---|---|
| MuJoCo · hull (today's default) | **+350 mm** (on the rim) | 0, **+350 mm** | **+500 mm** (on the peg) | 1, 1 | 0 | 0.16 | yes |
| MuJoCo · voxel boxes (`collide="pieces"`) | +4.0 mm | +8.3, +3.9 mm | +1.2 mm | 45, 22 | 19–29 ms | 0.58 | yes |
| MuJoCo · CoACD pieces | −0.2 mm | 0, −0.2 mm | 0 mm | 19, 12 | 3.4–4.3 s | 0.27 | no (no Pyodide build) |
| MuJoCo · SDF | not measurable: see below | | | | | | no |
| Rapier · triangles (trimesh) | −0.1 mm | 0, −0.3 mm | −0.1 mm | 1, 1 | 0.1 ms | 0.04 | yes (WebAssembly) |
| Rapier · its own decomposition | +1.3 mm | −0.1, +0.3 mm | −0.1 mm | 12, 7 | 0.7 s | 0.04 | yes |

Every method but the hull holds the ball in the cup and lets the ring down over the peg. Measured on this Linux
container; MuJoCo 4.1.0 from pip, CoACD from pip, Rapier 0.21.0 (`@dimforge/rapier3d-compat`, run by Node 22).

- **Voxel boxes** are stepped by a cell (here 2 cm): the ball sits 4 mm high on a round floor, the loose cup 8 mm
  high on its bottom boxes. Good enough to see and to learn from; not good enough for a snug fit.
- **CoACD** fits to a fraction of a millimetre, but takes seconds a solid, depends on a seed, and has no browser
  build. Saved once, its pieces work everywhere (`save_pieces` / `load_pieces`, this story).
- **MuJoCo's SDF** needs a plugin. The pip wheel ships only fixed shapes (`mujoco.sdf.bowl`, `torus`, `gear`,
  `nut`, `bolt`), not `sdflib`, which would turn a learner's mesh into an SDF; our Pyodide build has no plugins
  at all. A learner's cup cannot become an SDF in either place without building MuJoCo ourselves.
- **Rapier** collides the triangles exactly, makes them at once, and steps this scene faster than MuJoCo. Its
  WebAssembly build is 3.1 MB (1.2 MB gzipped), against our slim MuJoCo wheel's 2.6 MB. But it is a second engine:
  its own contacts, units (y up), friction and bounce rules, and no Python bindings.

## What it does not show

- One scene set, on one machine: not a benchmark. The step times are for these few bodies only.
- Rapier ran from JavaScript, not from Python and not in Pyodide; how it would sit beside MuJoCo in our 3D world
  is FP-56's question.
- Box3D (FP-56's other candidate) was not run: its moving bodies are convex only, so a loose cup or ring would be
  pieces there too.

**In short:** the hull fails every dent; voxel boxes work everywhere within a cell; CoACD fits best but only on a
desktop; MuJoCo's SDF is not available for a learner's own mesh; Rapier is exact, fast and in the browser, at the
cost of a second engine.
