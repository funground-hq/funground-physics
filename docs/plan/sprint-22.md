# Sprint 22: lane B: the trained controller as a plain file, run with no physics, and the seam for the board link

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | A slice of SIM-32 (the trained controller runs on the computer and drives the board), before fg_link exists |
| Capacity | 2 points (coordination, 17 Dec, after #38: "Export a trained stand-in controller to a small plain file ... a pure-Python runner with no physics dependency ... Name the seam where fg_link plugs in later ... matching DEV-26's 'never waits' rule. One PR, then stop.") |
| Status | done, on a branch; stopped for review |

## Stories

### FP-114 (SIM-32, a slice): The controller leaves the simulation (points: 2)

**Acceptance criteria**
- [x] a plain file: the weights, each input's and the output's name, unit and scaling, the decision rate (30 a
  second), how it was trained, "simulation; real hardware not tested" (FP-ADR-0044)
- [x] `Controller`: lean (°) and lean speed (°/s) in, servo angle (°) out; imports no physics engine, FunGround or
  numpy (a test blocks them and runs it)
- [x] bit-identical to the in-simulation controller on recorded inputs: every decision of 4 episodes, gaps off and
  on, compared as exact floats
- [x] the seam: `Link` (`latest_lean()`, `send_servo(degrees)`), neither waiting; `tick(controller, link)`
- [x] `examples/controllers/stand_in.json`, trained with the gaps on by `tools/export_stand_in_controller.py`
- [x] tests: 6 in `tests/test_stand_in_controller.py`

**Status:** done; stopped for review

**Done notes:**
- **The exported controller** (CEM, training seed 0, with the gaps' size drawn per episode too:
  `Gaps.drawn_scale(0, 1)`), on unseen starts 1-40: 30 of 40 exact, 40 of 40 at half the gaps, 36 of 40 at the full
  guesses (median 180 at each). Re-exported, 17 Dec (2), after DD-017's drawn-scale comparison won; the rule, fixed
  before it was run: replace the file only if the export holds at least 21 of 40 at all three.
- The file before it, trained always at the full guesses, holds 0, 38 and 34 of 40 on the same physics (the sensor
  on its mount): it fell on every exact start, which a learner trying it first in the perfect simulation would see.
  `--full` still trains that one.
- **Re-exported, 17 Dec (1)**, after the lean sensor moved to the body block's centre (FP-113's follow-up). The first
  export, trained with the sensor at the top, held 38 of 40 with the gaps on and 20 of 40 exact; on the moved
  sensor it holds 34 of 40 and 4 of 40. The bit-identical test passes on the new file; it now compares 8 episodes,
  not 4, because with the gaps off the new controller falls sooner and 4 gave fewer than its 300 decisions.
- Not connected: fg_link (DEV-26) is being built. The seam is named and tested with a stand-in link only.
- Not done: the Uno-side code (the outline's policy-to-sketch tool); circuits' CIR-30 runs its own simple
  controller on the board.
