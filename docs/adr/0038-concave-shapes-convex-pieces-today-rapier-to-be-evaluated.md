# FP-ADR-0038: Concave shapes: convex pieces today, made once and used everywhere; Rapier next, not MuJoCo's SDF

| | |
|---|---|
| Status | Proposed; on branch `fp-91-solid-collision` |
| Date | 2026-12-16 |
| Sprint | 15 |
| Story / design | FP-91 (the portfolio's SIM-4); [DD-008](../design/DD-008-concave-shapes-bake-off.md); extends [FP-ADR-0025](0025-dented-solids-collide-as-boxes-from-voxels.md) |

**Context.**
- SIM-4: "A solid becomes something to collide with: convex pieces today, and a decision on concave shapes (a cup,
  a hinge)", decided by "a bake-off on one scene: decomposition, MuJoCo SDF or Rapier".
- DD-008 ran the bake-off on three scenes (a fixed cup, a loose cup, a ring over a peg), each with an exact answer.
  - The hull is 350–500 mm out.
  - Voxel boxes are within 8.3 mm, everywhere.
  - CoACD is within 0.2 mm, but takes seconds a solid and runs on the desktop only.
  - MuJoCo's SDF cannot take a learner's mesh: the pip wheel and our Pyodide build lack the `sdflib` plugin.
  - Rapier's triangles are within 0.3 mm, made at once, in WebAssembly.

**Decision.**
- **Today, convex pieces, in MuJoCo.**
  - `collide="pieces"` (voxel boxes) stays the way to collide a dented solid on every platform. The hull stays
    the default (FP-ADR-0011), and its line says how much it fills.
  - **CoACD's pieces are made once and saved**: `three.save_pieces(pieces, path, made_by=...)` and
    `three.load_pieces(path)`. A file made on the desktop collides the same way in the browser. The file says
    how its pieces were made. A world given pieces says it cannot check that they cover the solid (FP-80).
- **Not MuJoCo's SDF.** It would mean building and shipping our own MuJoCo with the `sdflib` plugin, on every
  platform including Pyodide, for a result Rapier already gives. Revisit only if MuJoCo's wheels start to ship it.
- **Exact concave collision is Rapier's, to be evaluated under FP-56** (a second 3D engine for games and play,
  MuJoCo kept for robots and learning). DD-008's numbers go into FP-56 as its first measurement. Rapier is not
  added here: a second engine needs its own decision on units, rules, bindings and the honest lines.

**Consequences.**
- A cup holds a ball, and a ring drops over a pin, on every platform today, within a voxel cell. A snug fit (a
  hinge pin in a 1 mm clearance hole) needs saved CoACD pieces, or waits for FP-56.
- Saved pieces are data: they can be checked into a project, shared, and loaded where CoACD cannot run.
- FP-56 starts from measured numbers: Rapier's 3.1 MB WebAssembly build, its exact triangles, its step speed.

**Alternatives.**
- **CoACD automatically, when installed.** Rejected again (FP-ADR-0025): the same sketch would collide differently
  on two machines.
- **Rapier now, for concave bodies only, beside MuJoCo.** Two engines in one world cannot share contacts: a ball
  in a Rapier cup would have to be in Rapier too.
- **Finer voxels by default.** More pieces cost every step (0.58 ms against the hull's 0.16 ms for the loose cup);
  `detail` already lets a learner choose.
