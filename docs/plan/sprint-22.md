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
- The exported controller (CEM, gaps on at the full guesses, training seed 0) holds 35 of 40 unseen starts with the
  gaps on (median 180) and 0 of 40 on the exact stand-in (median 58), on starts 1-40. As DD-017 found, training
  for the gaps costs something on the exact stand-in, and more with the sensor at the body's centre.
- **Re-exported, 17 Dec**, after the lean sensor moved to the body block's centre (FP-113's follow-up). The first
  export, trained with the sensor at the top, held 38 of 40 with the gaps on and 20 of 40 exact; on the moved
  sensor it holds 34 of 40 and 4 of 40. The bit-identical test passes on the new file; it now compares 8 episodes,
  not 4, because with the gaps off the new controller falls sooner and 4 gave fewer than its 300 decisions.
- Not connected: fg_link (DEV-26) is being built. The seam is named and tested with a stand-in link only.
- Not done: the Uno-side code (the outline's policy-to-sketch tool); circuits' CIR-30 runs its own simple
  controller on the board.
