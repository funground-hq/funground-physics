# FP-ADR-0043: The gaps to real hardware are knobs, drawn per episode by its seed, and labelled as guesses

| | |
|---|---|
| Status | Proposed |
| Date | 2026-12-17 |
| Sprint | 21 |
| Story / design | FP-113; [DD-017](../design/DD-017-randomisation-before-hardware.md); the 3-week outline ([FP-112](../learn/ladder/learning/3_weeks_outline.md)) |

**Context.**
- The 3-week outline lists the ways a real stand-in will differ from the simulated one: the servo's speed and
  torque, its dead band and play, the 50 Hz pulses against 30 decisions a second, a noisy and late sensor, printed
  masses and the foot's friction.
- None of these is measured: there is no real stand-in yet. A controller trained on one exact simulated stand-in
  may lean on details the real one will not have.
- **Randomisation** is a usual answer: train on many stand-ins, each a little different, so the controller cannot
  lean on any one of them. Learners should see why before they meet real hardware.
- Results must stay the same on every computer (FP-ADR-0041), including every drawn knob and noise.

**Decision.**
- `Gaps` in `funground_physics.learn`: one range per gap (or a switch, for the pulses). `ServoStand(gaps=None)` is
  the stand-in exactly as simulated; `ServoStand(gaps=Gaps())` draws every knob afresh for each episode.
- **The seed decides everything.** The pushes come from the scene's random, drawn first, so a seed gives the same
  pushes with the gaps on or off: a paired comparison. The knobs and the sensor's noise come from their own
  generators, named by the seed, and the noise is drawn with the exact Gaussian (`_exact.gauss`).
- `Gaps.scaled(s)` grows or shrinks every range about the stand-in as built: 0 closes every gap (the same episode,
  bit for bit, as `gaps=None`), 1 is `Gaps()`.
- **Every range is labelled a guess.** The environment's lines say so, and the stand-in's lines start with
  "simulation; real hardware not tested".
- **A gap whose model is known to be wrong is left out, and the lines say so.** Gear play is not modelled (DD-017:
  a free-swinging horn changed the result even at 0.001° of play).

**Consequences.**
- A learner can train with the gaps off or on, test either way, and open one gap at a time to see which matters.
- The ranges can be replaced by measured ones once a stand-in is built and measured, without changing the code.
- Nothing here says how the real stand-in will behave. Week 3 of the outline measures that.
