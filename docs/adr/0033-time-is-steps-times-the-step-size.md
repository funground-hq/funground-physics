# FP-ADR-0033: Time is steps × step size; a pause empties the accumulator; dropped time is counted

| | |
|---|---|
| Status | Accepted; on branch `fp-77-clock-from-steps`, to merge at the next sprint review |
| Date | 2026-12-16 |
| Sprint | proposed for 11 |
| Story / design | FP-77; refines [FP-ADR-0003](0003-fixed-step-accumulator-at-most-8-steps-a-frame.md); the maintainer's decision Q3 of 16 Dec (adopt the simulation clock draft with physics' corrections) |

**Context.**
- The org's simulation clock (circuits' draft, adopted by the maintainer as Q3) asked physics' review for three
  rules that physics did not yet follow itself.
- **Time was a running sum.** Each step added `step_size` to `time`. After 600 steps of 1/60 s, the sum said
  10.000000000000076 s. Two worlds with the same steps should say the same time, and a learner reading `world.time`
  should see 10.0.
- **The pause kept the accumulator.** A paused world remembered the part of a step it was owed. It took that step
  early after the pause, and drew a blend of two steps while paused.
- **Dropped time was silent.** After a stall (a dragged window, a slow phone), the cap of 8 steps a frame threw
  the rest away, and nothing said so. That breaks the honest-model rule: a learner timing a fall on a slow phone
  should be able to see that time was dropped.

**Decision.**
- **`world.time` is `steps × step_size`**, counted from the last reset. Setting `time` or `step_size` starts a new
  count from the current time, so changing the step size mid-run keeps the time where it was.
- **Pausing empties the accumulator and draws the latest step** (alpha 1). `step()` still takes one step by hand while paused.
- **The cap comes before stepping,** as before, and **`world.dropped_seconds`** adds up what it cuts. Paused time
  is not dropped time.
- **One clock for both worlds.** All of this lives in `funground_physics/_clock.py` (`FixedClock`), mixed into the
  2D and 3D `World`, so the two cannot drift apart.

**Consequences.**
- `world.time` can differ from before in its last bits. No recorded digest changed: they hash bodies, not time.
- The frames' wire `time` (FP-ADR-0022) now shows whole multiples of the step.
- A learner's code that paused mid-step loses less than one step of owed time, by design.
- Tests: `tests/test_clock.py`, each rule for both worlds.

**Alternatives.**
- **Keep the sum and round it for display.** This hides the error without removing it, and RL episode times
  would still differ between runs that took the same steps by different paths (a restore, a reset).
- **Use the engine's own time** (MuJoCo's `data.time`). It is also a sum, and Box2D has none.
