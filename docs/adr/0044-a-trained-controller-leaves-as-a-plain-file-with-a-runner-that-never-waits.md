# FP-ADR-0044: A trained controller leaves the simulation as a plain file, run by a runner whose link never waits

| | |
|---|---|
| Status | Proposed |
| Date | 2026-12-17 |
| Sprint | 22 |
| Story / design | FP-114 (a slice of SIM-32: the trained controller runs on the computer and drives the board); builds on [FP-ADR-0043](0043-the-gaps-to-real-hardware-are-knobs-drawn-by-seed.md) and [DD-017](../design/DD-017-randomisation-before-hardware.md) |

**Context.**
- SIM-32: a controller trained on the stand-in runs on the computer and drives the board. The board link (fg_link,
  DEV-26) is still being built; circuits' CIR-30 runs a simple controller on the board's side.
- A learner should be able to take the trained controller out of the simulation, read it, and swap it in for the
  simple one, without the physics engines.
- The simulation's results are the same on every computer (FP-ADR-0041). The runner's should be too, and equal to
  the simulation's, or "it worked in the simulation" says nothing about the runner.

**Decision.**
- **A plain JSON file** (`funground stand-in controller`, version 1): the 4 weights, each input's name, unit and
  scaling, the output's unit, range and scaling, how they combine, the decision rate (30 a second), how it was
  trained, and "simulation; real hardware not tested".
- **A runner with no physics**: `funground_physics.stand_in_controller.Controller`, plain Python using only the
  package's exact arithmetic (`_exact.tanh`). `step(lean, lean_speed)` takes degrees and degrees a second and gives
  the servo angle in degrees. It repeats the simulation's arithmetic step for step, so on the same inputs it gives
  the same angle **bit for bit**. A test proves it on recorded episodes with the gaps off and on.
- **The seam is a `Link` with two methods, and neither waits** (DEV-26's rule): `latest_lean()` gives the newest
  reading already there, or `None` before the first, and never waits for a fresh one; `send_servo(degrees)` returns
  at once. `tick(controller, link)` is one decision. The caller's clock calls it 30 times a second; nothing sleeps.

**Consequences.**
- fg_link plugs in by giving those two methods; nothing else changes.
- A stale reading is used again rather than waited for, so a slow sensor shows up as a delay, which DD-017's gaps
  already train for, not as a stalled controller.
- The file is versioned; a runner refuses a version it does not read, in one sentence.
- Not decided here: the Uno-side code (the outline's policy-to-sketch tool), and how fg_link timestamps readings.
