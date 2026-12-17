# Sprint 15: lane B: balance three ways, real motors, solids to collide with

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | One 3-hour exploration from hand to controller to training; motors with datasheet limits; solids that collide as convex pieces, with a decision on concave shapes |
| Capacity | 6 points (coordination, 16 Dec: lane B's next three from funground-product's `queue.md`, each its own pull request stacked on the one before) |
| Status | done, on branches, each with a pull request for coordination to review |

The portfolio IDs stay for matching: FP-89 is SIM-7, FP-90 is PHY-13, FP-91 is SIM-4. None of the three has a card
in `roadmap/backlog/cards`, so each scope below comes from its `queue.md` row. PHY-8 waits for core's PLT-7.

## Stories

### FP-89 (SIM-7): Balance by hand, then write a controller, then train one (points: 2)

Scope, from the queue row ("Balance by hand, then write a controller, then train one: one 3-hour exploration";
done when "the learner's trained policy balances longer than their hand does"):
1. One sketch with three players on the same cart and pole: you, a PID controller (PHY-14), a trained policy.
2. Every player starts from the same seeds, and the scoreboard compares only the starts both have played.
3. A 3-hour page on the learner ladder, with worked answers measured from the sketch.

**As** a learner who has met environments, controllers and training one at a time, **I want** to try all three on
one problem, **so that** I can see what each one knows and why the trained one wins or does not.

**Acceptance criteria**
- [x] [example 24](../../examples/24_balance_three_ways.py): keys 1, 2, 3 pick who plays; a for the training's lines
- [x] the controller is `control.PID` (FP-88) on the lean, reset each episode; the trained policy is
  `cross_entropy` (example 15) on the same `Balance` environment
- [x] the verdict compares means over the same starts only, and says how many; a tie at the limit is called that
- [x] a kick test tells apart players who both reach the limit (coordination's review)
- [x] the trained policy is tested on starts it never trained on (1, 2, 3, ... against 1000 to 1078)
- [x] [the 3-hour page](../learn/ladder/3_hours_balance.md): predict, play, explain; every number on it is tested

**Status:** done, on its own branch

**Done notes:**
- Measured on starts 1 to 10: the PID with D lasts 16.7 s (500 steps) on all ten, never leaning further than its
  start; P alone lasts 3.9 s on average (2.3 to 5.2 s), swinging wider each time; the trained policy, 12
  generations, lasts 16.7 s on all ten. Its training: 720 episodes, 630 failed.
- Coordination's review: 16.7 s for both is the episode's limit, not a tie. Now said on the page, in the verdict
  ("time cannot tell you apart") and on the scoreboard ("the limit"); and a kick test separates them: on the same
  ten starts, the controller survives a kick of 72 °/s on average, the trained policy 55 °/s.
- Tests: `tests/test_balance_three_ways.py`, 7.
- "In Play" is not here: Play does not exist yet. The sketch is the desktop version; the page says so.
- The hand cannot be tested; the verdict's logic is, with made-up hand results.

### FP-90 (PHY-13): Motors and servos with real limits (points: 2)

Scope, from the queue row ("A top speed and torque from a datasheet, labelled as such, and stalling under
overload"):
1. A motor or servo has a stall torque, a top speed and (a servo) a travel, from a named datasheet.
2. Its torque falls with its speed; a servo turns to a target within its travel; overloaded, it stalls and says so.
3. Every number is an ADR-P3 line saying its source, labelled `datasheet`, `typical` or `simplified`, in 2D and 3D.

**As** a learner building an arm, **I want** the servo I can buy, with its limits, **so that** what works on screen
works on my desk, and I can predict when it will not.

**Acceptance criteria**
- [x] `funground_physics.motors`: `MotorSpec` (from a sheet's kgf·cm and s/60°), `Motor` (power -1 to 1),
  `Servo` (target, travel, `arrived`, `stalled`); `SG90` and `MG996R` from TowerPro's sheets
- [x] `world.servo(...)` and `world.motor(...)` in 2D and 3D
- [x] torque available falls in a straight line from the stall torque at rest to none at the top speed
- [x] a stall is reported once as a diagnostic; the 3D "motor at full strength" line is not doubled for it
- [x] `world.assumptions()` gives each part's source, travel and simplifications; every line is traceable
- [x] [example 25](../../examples/25_servos.py): SG90 and MG996R lift one load; the page predicts where the
  small one's arm sinks to

**Design:** [FP-ADR-0037](../adr/0037-a-real-motor-drives-a-plain-hinge.md) · **Status:** done, on its own branch

**Done notes:**
- Measured (example 25, 0.3 kg on a 15 cm, 60 g arm, which need 0.485 N·m held level): the MG996R holds 45° using
  0.343 N·m (0.485 × cos 45°); the SG90 stalls and sinks to 68.7° below level, where cos⁻¹(0.177 ÷ 0.485) puts it.
  The same set-up in 3D sinks the MG996R under 0.8 kg to within a degree of its prediction.
- A free SG90 motor reaches 600 °/s, its top speed, and no faster.
- Sheets differ: copies of TowerPro's own sheets give the SG90 1.8 kgf·cm and 0.1 s/60°, and the MG996R 9.4 kgf·cm,
  0.17 s/60° and ±60° of travel, at 4.8 V; sellers' sheets give other numbers (an SG90 at 1.2 kgf·cm, an MG996R
  at 0.19 s/60° and 180°). The module and the learn chapter say so.
- Coordination's review asked whether the figures were read from a datasheet file. They were not: a web search
  quoted copies of TowerPro's sheets, and fetching the PDFs failed (their hosts are outside this session's
  network). So SG90 and MG996R are labelled `typical`, "as commonly published; not yet checked against a datasheet
  file". A part a learner checks against its own sheet is labelled `datasheet` (tested). Coordination has put
  "check the servo figures" on Samir's list.
- Found: a 300 g weight welded to a 15 g arm rings by ±2° in Box2D (the weld goes soft); a 60 g arm does not.
- Tests: `tests/test_motors.py`, 11. The whole suite: 320 passed, 20 skipped without core (after merging FP-89's fix); 335 passed, 2 skipped with
  PR #40's clock.

### FP-91 (SIM-4): A solid becomes something to collide with (points: 2)

Scope, from the queue row ("convex pieces today, and a decision on concave shapes (a cup, a hinge)"; done when "a
bake-off on one scene decides: decomposition, MuJoCo SDF or Rapier"):
1. Convex pieces today: the voxel split everywhere, and CoACD's pieces made once, saved, and loaded anywhere.
2. A bake-off on scenes with exact answers: a cup, a loose cup, a ring over a peg (a hinge's pin in its hole).
3. A written decision on concave shapes, with the bake-off's numbers.

**As** a learner who printed a cup and a hinge, **I want** them to collide as they are, **so that** a ball stays in
the cup and the pin goes through the hole, on my computer and in the browser.

**Acceptance criteria**
- [x] `three.save_pieces(pieces, path, made_by)` and `three.load_pieces(path)`: the same pieces, bit for bit, and
  the same world; a file that is not pieces is refused
- [x] `tools/bake_off_concave.py` (MuJoCo: hull, voxels, CoACD) and `tools/bake_off_rapier.mjs` (Rapier's
  WebAssembly build: triangles, its own decomposition) on the same meshes
- [x] [DD-008](../design/DD-008-concave-shapes-bake-off.md): the table, and why MuJoCo's SDF could not be measured
- [x] [FP-ADR-0038](../adr/0038-concave-shapes-convex-pieces-today-rapier-to-be-evaluated.md): the decision
- [x] FP-56 (a second 3D engine) carries the first Rapier numbers

**Status:** done, on its own branch

**Done notes:**
- Measured: hull 350 mm (cup) and 500 mm (ring) out; voxel boxes within 8.3 mm; CoACD within 0.2 mm, 3.4–4.3 s a
  solid; Rapier's triangles within 0.3 mm, 0.1 ms to make.
- MuJoCo's SDF: the pip wheel's plugin library has only fixed shapes (bowl, torus, gear, nut, bolt), no `sdflib`
  for a learner's mesh; our Pyodide build has no plugins.
- "A solid" here is a Manifold solid or a Mesh, as FP-75 made it a body; core's scene solid (PHY-8) waits for PLT-7.
- Tests: `tests/test_concave.py`, 5 (the voxel and hull rows of the table; save and load). The whole suite: 322
  passed, 20 skipped without core; 340 passed, 2 skipped with PR #40's clock.
