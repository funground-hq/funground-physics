# Sprint 11: the honest model in physics

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | A learner can ask any physics world how far to trust it, and read the answer with numbers: labels, assumptions and problems, as core's ADR-P3 sets out |
| Capacity | 8 points (approved by the maintainer, 16 Dec, through coordination) |
| Status | in review: branch `sprint-11`, pull request for coordination to review; not merged |

## Stories

### FP-78: Labels and `world.assumptions()` (points: 3)

**As** a learner, **I want** each body to carry a label and each world to list what it leaves out, **so that** I
know how far to trust what I see.

**Acceptance criteria**
- [x] `body.label` in 2D and 3D: `ideal` when it collides as drawn, `simplified` otherwise (ADR-P3 §6 P1)
- [x] `world.assumptions()`: the world's lines first (soft contact, step size, smooth drawing, defaults in use),
  then each body's
- [x] every number in every line is in its `values`, to three significant figures (`honest.traceable`)
- [x] the types (`Value`, `Assumption`, `Explanation`) match ADR-P3 §3–4, as a stand-in for core's module

**Design:** core's ADR-P3 · **ADRs:** [FP-ADR-0034](../adr/0034-physics-follows-the-honest-model-with-a-stand-in-for-cores-types.md) · **Status:** done

### FP-79: Sized collision lines and the mass line (points: 2)

**As** a learner who drops a solid, **I want** to be told how far its collision shape is from it, in numbers,
**so that** I can tell whether a ball resting on its rim is the physics or my design.

**Acceptance criteria**
- [x] a hull says its volume and the solid's
- [x] voxel pieces say their count, their cell size in mm, and the boxes' volume against the solid's
- [x] a mass line:
  - with `volume=`: exact volume × density;
  - without it: what the hull or boxes hold, and what the solid would weigh.
- [x] the numbers in the mass line equal what MuJoCo weighs (tested)

**Design:** core's ADR-P3 §6 (sizes) · **ADRs:** FP-ADR-0032, FP-ADR-0034 · **Status:** done

### FP-80: Diagnostics, engine failures and unknowns (points: 3)

**As** a learner whose world misbehaves, **I want** to be told what went wrong in the engine's own words or by a
stated rule, **so that** I am not left guessing.

**Acceptance criteria**
- [x] engine failures:
  - MuJoCo's BADQACC, BADQPOS, BADQVEL, CONTACTFULL, CNSTRFULL and BADCTRL, and a failed compile;
  - each names MuJoCo's status and guesses no cause.
- [x] Box2D has no status: positions that are not numbers are an engine failure
- [x] diagnostics:
  - a body moving more than its size in a step;
  - touching masses over 1,000 times apart;
  - a motor at full strength for half a second;
  - mjWARN_INERTIA.
- [x] unknowns: convex pieces given from outside
- [x] each reported once, in `world.problems()` and to `world.on_problem`; no measurable cost per frame

**Design:** core's ADR-P3 §2, §6 P4 · **ADRs:** FP-ADR-0034 · **Status:** done

## Done notes

- **Tests:** `tests/test_honest.py` (27 tests), one per rule.
  - Each problem is provoked for real: a NaN speed, a NaN motor command, a mesh MuJoCo cannot build.
  - The exception is the 2D failure: Box2D refuses NaN input, so its pose reader is patched.
- **Found by the new diagnostic, while writing its test:** a test world put a 2 m cube over a cup. MuJoCo pushed
  them apart at 6 m/s, and "moves more than its own size in one step" said so. The test was fixed.
- **Cost:** the first version checked each body's speed one by one, and cost 30 % more per frame. Reading every
  speed and MuJoCo's warning counters as arrays brought it back to noise:
  - 60 bodies: 1.69 ms a frame before, 1.56 ms after.
- **Example 20** prints the world's lines and any problem as it is found. A learner sees:
  - "collides as 47 boxes that fill it, from cells of 4.92 mm …";
  - "it weighs 65.4 g: its exact volume, 52.7 cm³, times its density, 1.24 g/cm³".
- **Learner page:** chapter 5, "How far to trust it".

## Review

- 3 of 3 stories done, 8 of 8 points. Tests: 181 → 209.
- Waiting: coordination's review of the pull request; the swap to core's module once it exists.

## Retrospective

- **Keep:** writing the test that provokes each failure for real. The fast-body rule caught a bad test world on
  its first run.
- **Keep:** measuring the cost of a feature that runs every frame before calling it done. The first version would
  have taken a third more of a phone's budget.
