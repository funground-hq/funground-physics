# FP-ADR-0037: A real motor drives a plain hinge, every step, within its datasheet's limits

| | |
|---|---|
| Status | Proposed; on branch `fp-90-servos` |
| Date | 2026-12-16 |
| Sprint | 15 |
| Story / design | FP-90 (the portfolio's PHY-13); core's ADR-P3 for the lines |

**Context.**
- PHY-13 asks for motors and servos with real limits: "a top speed and torque from a datasheet, labelled as such,
  and stalling under overload".
- Both engines already have a motor on a hinge: Box2D's is a target speed with a fixed most torque; MuJoCo's is an
  actuator with a fixed force range. Neither has a torque that falls as the motor speeds up, nor a servo's own
  controller, nor a word for "stalled".
- Hobby servo sheets give stall torque in kgf·cm and speed as "seconds per 60°", at a voltage. Sheets for one part
  differ from seller to seller (an SG90: 1.2 to 1.8 kgf·cm).

**Decision.**
- **One engine-neutral model** (`funground_physics.motors`), driving an ordinary hinge. Before every fixed step it
  sets the hinge's target speed and its most torque; after the step it checks for a stall. The worlds give it two
  things: set speed and torque, read the torque used.
- **The straight line**: torque available = stall torque × (1 − speed ÷ top speed), all of it when pushed backwards.
- **A servo's controller is simplified and said so**: it turns at 15 °/s per degree still to go, up to its top
  speed. Its travel is the hinge's hard stops; a target outside it is clamped.
- **Stalled** means: short of its target, using at least 95% of its stall torque, and not moving on for 0.25 s.
  It is reported once, as a diagnostic (ADR-P3), naming the torque from the sheet.
- **Every number names its source**: `MotorSpec.from_datasheet(...)` takes the sheet's own units; each part's line
  says where it comes from. A part checked against its own sheet is labelled `datasheet`. The two shipped,
  SG90 and MG996R, are labelled `typical`: their numbers are TowerPro's figures as commonly published, found by a
  web search that quoted copies of the sheets; no datasheet file was read (coordination's review, 16 Dec).

**Consequences.**
- The same servo behaves the same in 2D and 3D: an overloaded arm sinks to where its load's pull matches the stall
  torque (tested in both, to within half a degree in 2D and a degree in 3D).
- A light arm under a much heavier weld goes soft in Box2D and rings round the target; example 25 uses a 60 g arm.
- Two parts ship, SG90 and MG996R. A learner with another part writes its own `MotorSpec` from its own sheet.
- Not modelled, and said in the lines: heating, battery sag, gearbox friction and backlash.

**Alternatives.**
- **MuJoCo's own actuator dynamics** (a motor model with gear, a force-velocity curve through a bias): 3D only, and
  in units a learner does not read on a sheet.
- **A servo as a PID from `control.py`**: possible, but real servos hide their controller; the simple one, said as
  simplified, is more honest than a tuned one that looks like the maker's.
