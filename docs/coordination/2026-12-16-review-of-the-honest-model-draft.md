# Review of the honest-model convention draft, from physics' side

| | |
|---|---|
| Status | **Comments only, 16 Dec 2026.** By the physics session, as coordination asked (maintainer decision Q4: adopt with solids' three changes, after a short physics review). Reviews circuits' `Honest_Model_Convention_Draft.md` (lekhagar `circuits-core-drafts`), with solids' review in mind (`Honest_Model_review_solids.md`, lekhagar `solids-draft-review` 2a72435). Core decides |
| Checked against | funground-physics `sprint-10`: `body.approximations` (FP-75), collision pieces (DD-003, FP-ADR-0025), mesh mass (FP-ADR-0032) |

## In short

**Physics can follow the convention, and solids' three changes help physics too.** Physics asks for four more
things, none blocking:

1. **A body has two labels' worth of model: its shape and its contact.** The draft's "a rigid body with exact
   contact" is not what either engine does, so physics' bodies are never `ideal` as a whole. Per-world lines fix
   this without a fifth label (§1).
2. **Collision lines carry a size, as solids' lines do:** how far the collision shape is from the solid, in mm and in
   volume (§2).
3. **A default is `typical`, with "funground's default" as its source.** Physics gives every body a friction, a
   bounce and a density nobody asked for (§3).
4. **Physics' diagnostics and engine failures exist in the engines today, and nothing says them yet** (§4).

## 1. What `ideal` means for a body

The draft's physics column says `ideal` is "a rigid body with exact contact". Neither engine has exact contact:

| Engine | Contact as solved | What a learner can see |
|---|---|---|
| MuJoCo (3D) | soft: bodies sink into each other by a small, solver-set amount, and friction is a cone made of a few planes | a 20 cm box resting on the ground sits 0.1 mm into it (measured for this review); a heavy stack settles slowly |
| Box2D v3 (2D) | soft too: contacts are stiff springs (30 Hz, Box2D's `contactHertz`), solved in sub-steps | shapes settle into each other slightly; very fast bodies can pass through thin ones |

So suggest:

- **The shape and the contact are labelled apart.** A ball's shape is `ideal` (it collides as a true sphere). The
  world's contact model is `simplified`, stated **once per world**, not once per body:
  `Assumption(about="model", label="simplified", text="contact is soft: resting bodies sink about 0.1 mm into each other", values=[...])`.
- **A body's own label is its shape's**, the worst of its parts, as solids' review says for assemblies. The world's
  contact line is listed first in `world.assumptions()`, so it is not lost.
- **The step size is a stated model too:** "time moves in steps of 1/60 s; anything faster than a step is not seen".
  That is one line per world, `about="model"`, with the value 0.0167 s.

This follows the draft's own rule (§2): the label belongs to the model **as solved, including the engine**. The
same `world.ball(...)` is a different contact model in 2D and in 3D, so the line comes from the engine, as circuits'
`model_note(part)` does.

## 2. Collision approximations: hull and voxel pieces

Solids' `about` field (model, view, collision, print) fits physics well. Physics' collision is exactly what that
field was asked for (draft §4: "this cup collides as voxel pieces"). Physics today:

| `collide=` | Sentence today (`body.approximations`) | Label | What the line should add |
|---|---|---|---|
| `"hull"` | "collides as its convex hull: dents and hollows are filled in" | `simplified` | **how much is filled:** the hull's volume against the solid's. "Collides as its convex hull: 0.80 L, where the cup holds 0.35 L; a ball cannot go inside" |
| `"pieces"` (voxel pieces) | "collides as 47 boxes that fill it, from a grid of at most 24 cells across (voxel pieces): edges are steps of up to one cell" | `simplified` | **the cell's size in mm**, as solids states its gaps: "steps of up to N mm", with N the cell size. The volume of the boxes against the solid's, too |
| a list of convex pieces | "collides as the 6 convex pieces given" | `ideal` if they were made from the solid exactly, otherwise the maker's own label | nothing: physics cannot know how they were made, so it says so (`unknown`, see §4) |
| a ball, box or capsule | nothing | `ideal` | nothing |

- **These lines are `about="collision"`.** They never change what is drawn: the cup is drawn as solids' mesh, and
  only the contact uses the hull or boxes. A learner who sees a ball stop above the cup's rim needs exactly this
  line, so the inspector should show it on hover first.
- **A collision line is a `simplified` model line, not a view line.** A solid whose mesh is `ideal` becomes a body
  that is `simplified`, because it is solved as its boxes. So a solid's label and its body's label can differ, and
  both are right.
- **The numbers go in `values`.** Each line names its count, cell size and volumes, so §3's traceability test runs on
  physics unchanged. Physics would use three significant figures, as solids does.
- **Mass has its own line.** With `volume=` the body weighs the solid's exact volume times the density (FP-ADR-0032).
  The density is the learner's or a `typical` one ("PLA at 1.24 g/cm³, a common filament"). Without `volume=`, the
  body weighs its hull or its boxes, and the line must say so: "it weighs what its hull holds, not what the cup is",
  with both masses. Today only the first case is said.
- **The solid's own lines are kept.** `body.approximations` already lists solids' lines after physics' own.
  With `about`, a tool can tell them apart: solids' are `model`, physics' are `collision`.

## 3. Defaults are `typical`

Every physics body has numbers nobody gave: friction 0.8, bounce 0, density 1 (water), the ground's friction 1.0.
These are not measured, and not from any datasheet. Suggest:

- A default is labelled `typical`, with the source "funground's default". Circuits' "a common 1/4 W resistor" is the
  same idea.
- `world.assumptions()` lists the defaults in use once, not per body: "3 bodies use funground's default friction,
  0.8; real rubber on wood is about 0.7 to 0.9, ice about 0.05".
- A given number is the learner's, and the line says so ("friction 0.3, as given").

## 4. Physics' sentences of the four kinds

| Kind | Physics' sentences of that kind | Today |
|---|---|---|
| Result | positions, speeds, a joint's force (`joint.force`) and speed, contact forces; with units | values only, no sentences |
| Diagnostic | "the ball moves 0.42 m in one step, more than its 0.05 m radius: it may pass through thin walls"; "the box is 1,000 times heavier than the one under it: the stack may sag"; "the motor asks 3 N·m, more than its 1.2 N·m limit" | **not said yet** |
| Engine failure | MuJoCo's warnings: the contact list is full; the solver gave not-a-number accelerations (the simulation blew up). Box2D gives none | **not said yet;** MuJoCo resets quietly |
| Unknown | convex pieces given from outside: physics cannot check they cover the solid. A servo with no torque limit given: "no torque limit is known for this motor; give it one with `max_force=`" | **not said yet** |

- **An engine failure never guesses a cause,** as the draft says. When MuJoCo's accelerations become not-a-number,
  physics should say "MuJoCo could not continue the simulation at step 812" and point at the diagnostics of the
  steps before (a mass ratio, a speed), not claim one of them as the reason.
- **Observations for learning agents are values, never sentences.** An RL observation carries the numbers. The
  labels and lines are for the learner, at the inspector and in `assumptions()`. This agrees with maintainer
  decision Q3: observations never blend.

## 5. Two points where physics differs from solids' review

- **float32 rounding: agreed,** stated once and never labelled, as solids says. Physics adds a second case of the
  same rule: **Windows gives different last bits** from Linux, macOS and the browser (FP-ADR-0027). That is stated
  once, in the docs, not labelled per body. It is far below any effect a learner can see.
- **`about` needs one more value for physics: none.** Model, view, collision and print cover physics: the contact
  model and step size are `model`, the hull and boxes are `collision`, the blended drawing is `view` ("drawn between
  the last two steps, so it looks smooth; the numbers are the latest step's"). Keep the list closed, as solids
  suggests.

## 6. Answers to the open questions, from physics' side

| # | Question | Physics |
|---|---|---|
| 1 | Where `Value`, `Explanation` and the labels live | In core, with no engine imported. Physics' boundary test can allow it, as solids' does |
| 2 | A closed label set? | Yes, four words, plus `about` from a closed list. Physics needs no fifth label once the contact model is a world line (§1) |
| 3 | Translations from templates and values | Enough for physics. Physics' units are SI in values and the learner's own (degrees, mm where asked) in text, which a template can format |

## What physics would change, if core adopts this

Proposed stories, not started (maintainer decision Q10: a proposed story waits for the maintainer's yes):

| Story | Change | Size |
|---|---|---|
| Labels and `assumptions()` | `body.label`; `world.assumptions()` with the contact model, step size and defaults in use; `about` on each line | 3 |
| Sized collision lines | the hull's and boxes' volumes and the cell size in mm, in `values`; the mass line without `volume=` | 2 |
| Diagnostics and engine failures | fast bodies against their size, mass ratios, motor limits; MuJoCo's warnings as engine failures | 3 |
