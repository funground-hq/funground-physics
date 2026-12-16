# FP-ADR-0034: Physics follows core's honest model, with a stand-in for core's types

| | |
|---|---|
| Status | Accepted; in review on branch `sprint-11` |
| Date | 2026-12-16 |
| Sprint | 11 |
| Story / design | FP-78, FP-79, FP-80; core's ADR-P3 (lekhagar `core-contracts` 0b1c8c1), §6 closed with physics' answers |

**Context.**
- Core's ADR-P3 asks every capability to say how far to trust what it shows:
  - a label per object;
  - `assumptions()` lines, each with `about` and its values;
  - four kinds of sentence: result, diagnostic, engine failure, unknown.
- Physics' answers to its §6 were adopted:
  - a body is `ideal` when it collides as drawn;
  - contact and step size are world lines;
  - defaults are `typical`;
  - the list of engine failures.
- The types belong in core's module (ADR-P3 §5, decision C1), which does not exist yet.

**Decision.**
- **`funground_physics.honest` holds the types for now:** `Value`, `Assumption`, `Explanation`, the closed lists,
  `worst()` and `traceable()`. They have the names and fields ADR-P3 gives, plus two that physics needs:
  - `subject`: the object a line is about;
  - `Explanation.step` and `.status`: when it was found, and the engine's own status.
- **When core's module arrives,** `honest.py` imports from it and keeps only what physics adds. Core is told
  about the extra fields, so it can take them or not.
- **Labels:**
  - A body is `ideal` when it collides as drawn, `simplified` otherwise.
  - Its label is its worst line's, where `simplified` is worse than `typical`, and `typical` worse than
    `datasheet`.
  - Defaults are `typical` world lines, and do not change a body's label. Otherwise every body would read
    `typical`, and the label would tell a learner nothing (the same reasoning as P1).
- **A default is a value equal to funground's default,** whether typed or left out. The line says "has
  funground's default friction, 0.8", which is true either way. Telling the two apart would change every maker's
  signature.
- **Problems are reported once each,** in `world.problems()` and to `world.on_problem`.
  - MuJoCo's counters are read every step (one array read).
  - Physics' own rules are checked once a frame, on the latest step, with array reads.
  - Measured with 10, 30 and 60 bodies: no cost above noise.
- **Solids' own lines are passed on as `model`, `simplified` lines without values** until solids gives values
  (ADR-P3 §3). The traceability test runs on physics' own lines.

**Consequences.**
- Learners get the same three calls in 2D and 3D: `body.label`, `world.assumptions()`, `world.problems()`.
- `body.approximations` stays, as the collision line and then the solid's own lines (FP-75).
- The thresholds are physics' choices, written in `_problems3d.py`:
  - more than the body's own size in one step;
  - masses 1,000 times apart;
  - a motor at full strength for half a second.
- 2D has fewer checks: Box2D refuses bad input, has continuous collision for fast bodies, and gives no status.
  Positions that are not numbers are checked; the rest can follow.

**Alternatives.**
- **Wait for core's module.** That would leave the three approved stories blocked on work that has not started.
  The stand-in has the same names, so the switch is one import.
- **Every body `simplified` while contact is soft.** This was core's first proposal, replaced by P1.
