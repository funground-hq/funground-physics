# Physics' review of circuits' simulation clock draft

| | |
|---|---|
| Reviews | `Simulation_Clock_Draft.md`, lekhagar branch `circuits-core-drafts`, commit 77052b2 (`funground/docs/direction/drafts/`) |
| Against | [FP-ADR-0003](../adr/0003-fixed-step-accumulator-at-most-8-steps-a-frame.md) (fixed step), [FP-ADR-0021](../adr/0021-draw-a-blend-of-the-last-two-steps.md) (smooth drawing), `World.update`/`step` in `funground_physics/three/_world3d.py` and `_world2d.py`, [DD-007](../design/DD-007-core-scene-model-draft.md) open question 2 |
| Status | Comments only, for circuits and core. Written here, not on a lekhagar branch: this session can read lekhagar but not push to it |

## In one paragraph

The draft and physics agree on what matters:
- a fixed 1/60 s step, at most 8 a frame, overflow dropped and not replayed;
- results that depend on the step count, not the frame rate;
- interpolation for drawing only, with true state for logic and RL;
- domains that substep inside a step.

Three corrections from physics. **(a)** Clear the accumulator on pause, yes, but also draw the newest state
while paused, or the picture jumps back by up to a step. **(b)** Physics already interpolates (FP-ADR-0021
superseded the line in FP-ADR-0003). Say "the presentation side blends with alpha", not "the renderer", so
the blend can happen where the two states are known. **(c)** Single-stepping while paused exists, and the draft
should keep it. Physics also learned something from the draft: our `world.time` is summed step by step, where
the draft's `t = n × h` is right. We will change that.

## The three points

**(a) Pause clears the accumulator.** FP-ADR-0003 does not say; the code keeps what is waiting (less than one
step) and uses it after the pause. Clearing is better: a pause should not carry a fraction of a step into the
next run, and both runs then agree. **But** the draft sets `alpha = acc / h`, so a cleared accumulator gives
`alpha = 0`, and the picture would jump back to the previous step for as long as the pause lasts. Proposal:
**on pause, `acc = 0` and `alpha = 1`** (draw the newest published state), until the next step.

**(b) Interpolation.** FP-ADR-0003's "sub-step interpolation is not done" is out of date. FP-ADR-0021 (Sprint 2)
blends each body's pose between the last two steps with `alpha = waiting / step_size`, exactly the draft's
alpha. It blends only what is drawn; `body.position` and everything a sketch or RL reads stay the newest true
state. So physics agrees with the draft's rule. One wording change: **"the presentation side blends", not "the
renderer"**. In the browser, the page receives one state a frame (FP-ADR-0023), so the worker blends before
sending. On the desktop the drawing code blends. DD-007 open question 2 gets the same answer:
- the clock publishes `alpha`;
- whoever holds the last two states blends;
- the scene model may later carry two states, so a renderer can blend on its own clock (a 120 Hz phone);
- observations never blend.

**(c) Single-stepping while paused.** Yes. `world.step()` takes one step whether `running` is true or not
(FP-ADR-0003; both worlds), for stepping frame by frame. The draft should add `clock.step()`: one full step
(events, controllers, domains, publish), paused or not, with `alpha = 1` afterwards.

## Smaller points

- **Overflow, precisely.** Physics caps the accumulator before stepping:
  `acc = min(acc + dt × speed, 8 h)`, then steps while `acc ≥ h`. After an overflow the remainder is 0, not a
  fraction. The draft's "left over beyond 8 steps is dropped" could mean either. Suggest saying "cap the
  accumulator at 8 h before stepping", and count the dropped seconds as the draft proposes (physics doesn't
  count them yet; it will).
- **Time from the step count.** Agreed, and physics will change: `World.time` is `time += step_size` today,
  which drifts in the last bits over long runs. It becomes `steps × step_size`. The state hash does not
  include time, so recorded digests stay.
- **Float tolerance.** Physics steps while `acc ≥ h − 1e-9`, so 60 frames of `1/60 s` give exactly 60 steps,
  despite rounding. The clock needs the same, or the step count of a 60 Hz run will wobble between 0 and 2 a
  frame.
- **Slow motion.** Same as physics' `speed`: it scales `dt`, not `h`.

## Step order (§4)

**Events → controllers → domains → publish** fits physics:
- what a sketch asks for (a joint target, `thrust`, `twist`) is held and applied at the start of the next
  step;
- the engine substeps inside the step (8 substeps of 1/480 s);
- positions are recomputed at the end, which is "publish".

One change for physics under the clock: `world.on_touch` callbacks run **inside** the step today, right after
the engine. Under the draft they become **events published at `tₙ₊₁`** and delivered in phase 1 of the next
step. The same moment within one step, but no sketch code runs halfway through a step.

Today's controllers run once a **frame** (in `draw()`), and their thrust acts on every step of that frame. Under
the clock they run once a **step**. That is what makes the servo test's first criterion (the same trace at 30,
60 and 144 fps) possible. Physics' part is to deliver held commands per step, which it already does.

## The servo → joint test (§7)

| Criterion | Physics today | Needed |
|---|---|---|
| 1. same trace to 1e-9 at 30/60/144 fps and jittery frames | holds on one machine: results depend only on steps (FP-ADR-0003). Checked for this review: `test_the_same_states_at_any_frame_rate` runs an angle-servo arm for 2 s at 30, 60 and 144 fps and ends in the same bits. **Across machines, not on Windows:** MuJoCo there gives other bits (FP-53, FP-ADR-0027) | state "on one platform". Across Linux, macOS and the browser it holds today |
| 2. 0° → 180° in the servo's rated time | `motor="angle"` is a position servo: critically damped, with a torque limit (`strength`) but **no speed limit**, so it turns as fast as its torque allows | the rated speed is the servo's, so the **circuits servo part should ramp its target** at its rated speed (60° per 0.1 s). Physics stays a plain servo. Otherwise physics can add `max_speed` to angle motors: a small FP story |
| 3. supply sags while the servo moves | physics publishes `joint.speed` (°/s) and `joint.force` (N·m, the motor's torque in the last step) | servo current mostly follows **torque**, with speed adding back-EMF (the voltage a turning motor makes). Link both. Physics publishes both at every step |

## Open questions (§10), physics' view

1. **Every step or the last per frame?** In-process (desktop, RL, headless), every step: `world.step()` is the
   domain step. Across the worker boundary, the last state per frame (plus the one before it, if blending moves
   to the page). Headless RL never crosses the boundary.
2. **Where the clock lives:** in **Python, in core**. Physics and circuits are both Python domains in one
   Pyodide, so a Python clock steps them directly. The page already only says "this much time passed"
   (FP-ADR-0023's `tick(seconds)`), and that stays the page's only job. A JS clock would call into Python every
   step.
3. **`h` per domain:** no, for v1. Physics substeps inside its step already, and circuits' Repath chooses its own
   steps, so nobody needs a second `h`.
4. **Units on links:** agreed, and important for physics: the **learner API uses degrees**. `joint.angle`,
   `joint.speed` and `spin` are in degrees and degrees a second, while SI is radians. Proposal: links are **SI
   always** (rad, rad/s, N·m, m), and each domain's adapter converts. Physics will publish radians on its
   domain side and keep degrees in the learner API.

## What physics will change if core adopts the draft

All small, none started:
- `time = steps × h`;
- accumulator cleared on pause, with `alpha = 1`;
- dropped seconds counted;
- `on_touch` as an event at the next step;
- a domain adapter (`advance_to(t)`, `publish()` in SI).

## Also: solids' two corrections to DD-007

Coordination asked whether physics accepts two corrections from solids' review of DD-007 (lekhagar
`solids-draft-review` 2a72435, `DD-007_review_solids.md`). DD-007 itself is not edited yet.

| Solids' correction | Physics | Why |
|---|---|---|
| (a) The key hashes **int32** triangle indices, little-endian, not uint32 | **Accept** | Physics' code already does it: `_mesh.py` hashes `t.astype(np.int32)`. The bytes are the same below 2³¹, so no key changes. DD-007 §1's diagram and §2 then say int32 for the key. The wire may still carry the triangles as uint32 (FP-ADR-0022/0031), since the bytes are the same |
| (c) Release a mesh when **no node names it**, with no "producer will not reuse it" | **Accept** | Physics has the same case: a learner can drop a body and add the same shape a line later. The rule becomes simple: count zero means release, and a later `mesh.define` with the same key sends the bytes again. Content keys make that safe. A receiver may keep a small cache of released meshes, but the protocol must not depend on it |
