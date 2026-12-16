# Physics' answers to core's open points on the honest model (ADR-P3 §6)

| | |
|---|---|
| Status | **Comments only, 16 Dec 2026.** By the physics session, as coordination asked. Answers OPEN-P1 to OPEN-P5 of core's proposed `ADR-P3-honest-model.md` (lekhagar `core-contracts` 6d1f161). The longer review behind them: [2026-12-16-review-of-the-honest-model-draft.md](2026-12-16-review-of-the-honest-model-draft.md) |
| Checked against | funground-physics `sprint-10`; MuJoCo 4.1.0 (`mjtWarning`); Box2D v3.2 (`b2DefaultWorldDef`) |

| # | Core's proposal | Physics | In short |
|---|---|---|---|
| P1 | `simplified` whenever collision differs from display or contact is soft; `ideal` only for primitives with hard contact | **Accept the first half; change the second** | Neither engine has hard contact, so the rule as written makes every body `simplified`, and the chip tells a learner nothing. The contact goes in one world line instead |
| P2 | `collision` is enough | **Accept** | Hulls, voxel boxes and given pieces are all `collision`. The blended drawing is `view`, contact and step size are `model` |
| P3 | `values` carry what the text shows; SI travels on clock links | **Accept** | Physics also shows mm or cm for metres, so the rule is "the unit as shown", not only degrees |
| P4 | Physics lists them in its adoption story | **Accept, and here is the list** | Five MuJoCo warnings and a failed compile become engine failures. Box2D gives no status, so physics checks for not-a-number itself |
| P5 | Developer note only | **Accept** | Already a developer note (FP-ADR-0027). A learner's result does not change in meaning |

## OPEN-P1: which label a body gets

**What physics found.** Both engines' contact is soft:

| Engine | Contact | Measured or set |
|---|---|---|
| MuJoCo 4.1 (3D) | a constraint with a small, solver-set give | a 20 cm box resting on the ground sits 0.1 mm into it |
| Box2D v3 (2D) | stiff springs, solved in sub-steps | `contactHertz` 30 Hz, damping ratio 10 (Box2D's defaults) |

So "`ideal` only for primitives with hard contact" means **no physics body is ever `ideal`**. Every body would wear a
`simplified` chip for the same world-wide reason, and the chip would stop telling a learner which bodies are
approximated and which are not.

**Physics proposes:**

- **A body's label comes from its collision shape against its displayed shape.**
  - `ideal`: it collides as exactly what is drawn. A ball, box, capsule, a convex mesh colliding as itself.
  - `simplified`: collision differs from display (a hull with dents filled, voxel boxes, pieces), or a joint, motor
    or material model leaves something out on purpose.
  - `typical`: a number nobody gave is a funground default (friction 0.8, density of water).
- **The contact model is the world's, said once.** `world.assumptions()` begins with one `about="model"`,
  `simplified` line: "contact is soft: resting bodies sink about 0.1 mm into each other". Then a second one: "time
  moves in steps of 1/60 s". Both carry their values.
- **An inspector shows the world's lines above the body's**, so a learner looking at any body also sees the
  contact line. Nothing is hidden, and the per-body chip still means something.

If core prefers its rule as written, physics can follow it. Then the per-body chip is always `simplified` and the
body's own lines carry the difference. Physics recommends the proposal above.

## OPEN-P2: `collision` as an `about` value

Enough. Physics' lines by `about`:

| `about` | Physics' lines |
|---|---|
| `model` | soft contact; the step size; a joint's limit or motor as solved; the mass with or without `volume=` (FP-ADR-0032) |
| `collision` | "collides as its convex hull: 0.80 L where the cup holds 0.35 L"; "collides as 47 boxes from cells of N mm"; "collides as the 6 convex pieces given" |
| `view` | "drawn between the last two steps; the numbers are the latest step's" (FP-ADR-0021) |
| `print` | none |

## OPEN-P3: units in `values`

Accept: a `Value` carries the number and unit **as the text shows them**, and the traceability test compares those.
Two notes:

- Physics' text shows more than degrees: lengths in mm or cm when the learner set sizes that way, speeds in km/h
  for a car. The rule is "the unit shown", with SI only on links (the clock's, ADR-P2 §6) and in RL observations.
- A `Value` may also carry its SI value for tools (`si=0.0349` for 2°). That is optional and needs no change to
  the test.

## OPEN-P4: engine failures

The list for physics' adoption story. Each sentence names the engine's status, says what the engine could not do,
and guesses no cause. The steps before it keep their diagnostics, which the learner can read.

| Engine | Status | Kind | Sentence (template) |
|---|---|---|---|
| MuJoCo | `mjWARN_BADQACC` | engine failure | "MuJoCo could not continue at step {n}: accelerations were not numbers (mjWARN_BADQACC). The world was put back to its last good step." |
| MuJoCo | `mjWARN_BADQPOS`, `mjWARN_BADQVEL` | engine failure | the same, naming positions or speeds |
| MuJoCo | `mjWARN_CONTACTFULL`, `mjWARN_CNSTRFULL` | engine failure | "MuJoCo ran out of room for contacts at step {n} ({count} of {max}); some touches were left out" |
| MuJoCo | `mjWARN_BADCTRL` | engine failure | "MuJoCo was given a motor command that is not a number at step {n}" |
| MuJoCo | `mjWARN_INERTIA` | **diagnostic**, not engine failure | the model is the cause, and physics can name it: "{body} weighs {mass} kg, too little for the solver" |
| MuJoCo | a failed compile (`MjSpec.compile` raises) | engine failure | "MuJoCo could not build the world: {its message}" |
| Box2D v3 | no status exists | — | physics checks each step for poses that are not numbers, and reports "Box2D's step {n} gave positions that are not numbers" |

Diagnostics stay apart, from physics' own rules: a body moving more than its size in one step, mass ratios over
1,000, a motor asked beyond its limit.

## OPEN-P5: cross-platform bits

Accept: a developer note only. It is already FP-ADR-0027: Windows' MuJoCo gives different last bits from Linux,
macOS and the browser. Every platform is deterministic on its own, and no result a learner reads changes in meaning.
One condition: a record or replay file that a learner shares **across** platforms must say so. "This replay was
recorded on Windows; on another platform it may drift after a few seconds." That is a diagnostic at load time, not
an assumption line.
