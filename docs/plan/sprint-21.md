# Sprint 21: lane B: the one-servo stand-in, its gaps to real hardware, and why randomisation matters

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Build the physics-owned pieces of the 3-week outline's missing list, and show learners why randomisation matters before real hardware |
| Capacity | 3 points (coordination, 17 Dec, on #37: "the physics-owned pieces from your missing list, one PR stacked on #37 ... Label it all 'simulation; real hardware not tested'. Then stop.") |
| Status | done, on a branch; stopped for review |

## Stories

### FP-113: The one-servo stand-in, sim-to-real knobs, and randomisation measured (points: 3)

Scope, from coordination: "the one-servo stand-in environment (a stiff body on an ankle servo, with solids' typical
masses labelled); sim-to-real knobs: servo speed and torque, dead band and gear play, decision rate (30/s against
50 Hz), sensor noise and delay, mass and friction ranges, with randomisation by seed; CEM trained with the knobs off
against with them on, each tested on unseen seeds with the knobs on, plus a sign test. The point is to show learners
why randomisation matters before real hardware."

**Acceptance criteria**
- [x] `learn.ServoStand`: a stiff printed body on an SG90 at the ankle; printed masses from volume × fill × PLA's
  density, each labelled typical or a guess; its lines start "simulation; real hardware not tested"
- [x] `learn.Gaps`: servo speed and torque, dead band, 50 Hz pulses against 30 decisions a second, sensor noise and
  delay, mass and friction, drawn per episode by the seed; the same pushes for a seed with the gaps on or off;
  `Gaps.scaled(0)` gives the exact episode bit for bit (FP-ADR-0043)
- [ ] gear play: **not modelled**. Tried and taken out: the model changed the result even at 0.001° of play (DD-017)
- [x] `tools/servo_stand_gaps.py`: CEM with the gaps off against on, 5 runs each, tested with the gaps on, on
  starts 1-40, sign tests fixed in advance; `--each-gap` opens one gap at a time
- [x] DD-017; the learning guide's section; the 3-week outline updated (rocker foot, physics hosts the page)
- [x] tests: 8 in `tests/test_servo_stand.py`, and the clock test now covers it (each environment joins a clock of its own physics step); full suite 433 passed, 2 skipped

**Status:** done; stopped for review

**Done notes:**
- **The stand-in's foot is a rocker.** On a flat foot, holding the servo still did as well as any controller: nothing
  to learn. A 40 mm rocker could not be balanced by any linear controller found; a 100 mm one can.
- **Each gap alone is harmless; all together are not**: the exact-trained controllers hold 40 of 40 starts with any
  one gap, 4 of 40 with all of them.
- **Randomisation helps**: at half the guessed gaps, 37 of 40 starts against 26 (14 wins, 0 losses, p 0.00012). At
  the full guesses, gaps on holds longer (30 wins, 10 losses, p 0.0022), but its median, 58.5 steps, is about what
  holding still gets (56): neither copes. Which applies depends on the real gaps' sizes, unknown until week 3.
- A bug found on the way: with the play model's extra body, the body and the foot collided, and holding still
  "stood" with the gaps on. The stand-in's parts are now on a layer that ignores itself.
- The masses differ from solids' printed parts in funground #59 (100% infill, a flat plate, an MG996R): DD-017
  says how and why; nominal values move to solids' rocker foot once it exists.
- Not done, and not asked: the policy-to-sketch tool (the outline's other physics piece).
