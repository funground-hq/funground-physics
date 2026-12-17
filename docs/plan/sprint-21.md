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
- **The masses are solids' printed parts** (funground #60, d7f24bf: the ankle at the rocker circle's centre), as
  coordination asked. Held still it falls (median 29 of 180 steps), so no top mass is needed.
- **Each gap alone is nearly harmless; all together are not**: the exact-trained controllers hold 38 to 40 of 40
  starts with any one gap, 1 of 40 with all of them.
- **Randomisation helps**: with the full guessed gaps, 35 of 40 starts against 1 (38 wins, 1 loss, p 1.5e-10), with
  the sensor at the body block's centre (coordination's decision, 17 Dec, after circuits' CIR-30). With it at the
  top: 37 against 1, and at half the gaps 40 of 40 against 14 (p 3e-08). It costs steps on the exact stand-in
  (median 79.5 for the full-gaps learners; 135.5 with the sensor at the top).
- **Follow-up, 17 Dec:** the sensor moved to the body block's centre; held still and the full gaps re-run
  (`--full-only`); DD-017 names three things not modelled: how often the sensor is read, the gyroscope's range, the
  accelerometer shaken by the swing (circuits' CIR-30).
- **Follow-up, 17 Dec (2):** the sensor's mount (solids' #68, 1.59 g) added; the full gaps re-run: 36 of 40 against
  0 (40 wins, 0 losses, p 1.8e-12). `Gaps.drawn_scale(0, 1)`: each episode draws the gaps' size too. Against always
  full, tested at scales 0, 0.5 and 1: 40, 40, 34 of 40 against 15, 40, 36 (scale 0: 25 wins, 0 losses, p 6e-08;
  no difference shown at 0.5 or 1). It holds most starts at all three; always-full does not. With the first, guessed masses the full-gaps result was weaker: neither coped (DD-017
  keeps both).
- A bug found on the way: with the play model's extra body, the body and the foot collided, and holding still
  "stood" with the gaps on. The stand-in's parts are now on a layer that ignores itself.
- An earlier solids foot (#59, and #60 before d7f24bf) put the ankle below the rocker circle's centre: it rights
  itself, held still it survived pushes up to 800 mm/s, so it was not used (reported to coordination first).
- Not done, and not asked: the policy-to-sketch tool (the outline's other physics piece).
