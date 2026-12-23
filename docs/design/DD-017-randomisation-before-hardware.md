# DD-017: Randomisation before hardware: the one-servo stand-in and its gaps

| | |
|---|---|
| Story | FP-113 (coordination, 17 Dec: the physics-owned pieces of the 3-week outline's missing list) |
| Status | Measured 17 Dec 2026, then again with solids' printed parts (funground #60, d7f24bf) as the nominal masses. **Simulation; real hardware not tested** |
| Builds on | [The 3-week outline](../learn/ladder/learning/3_weeks_outline.md) (FP-112), [FP-ADR-0043](../adr/0043-the-gaps-to-real-hardware-are-knobs-drawn-by-seed.md), [DD-015](DD-015-search-beside-reward-learning.md) for the style of the comparison |

## The question

A controller trained on one exact simulated stand-in meets a real one that is a little different in many ways at
once. Does training on many randomly different stand-ins (**randomisation**) give a controller that copes better,
before any real hardware exists? And can a learner see why?

## The stand-in: `learn.ServoStand`

```
          ┌──┐
          │  │  the body block: 30 × 220 × 20 mm, 48.9 g, its centre 95.3 mm above the ankle
          │▪ │  ◀── the lean sensor (2 g, ours), at the block's centre
          │  │
        ╭─●─╮  ◀── the ankle: an SG90 (typical: 0.18 N·m, 0.10 s per 60°), at the rocker circle's centre
        │ ┃ │      the foot, 34.6 g: SG90 9 g, bracket 3.9 g, hollow tower 9.2 g, deck 4.7 g, runners 7.8 g
       ╰─────╯  its sole: an arc of 100 mm radius, the circle's centre 100 mm up
```

| | |
|---|---|
| Observation | the lean as the sensor reads it (÷ 30°), how fast it leans (÷ 200°/s), the servo angle last asked (÷ 60°) |
| Action | the servo's angle, -1 to 1, × 60°: the body against the foot |
| Reward | +1 for every step it stays up (180 steps, 6 s); fallen past 40° of lean, or the foot rolled past 60° |
| Pushes | at 1, 3 and 5 s, each 30 to 80 mm/s, its direction and size from the seed |
| Physics | Box2D, 240 steps a second; the agent decides 30 times a second |

**How it was arrived at** (each step measured while designing; the scripts were scratch, not kept):

1. **A flat foot gave nothing to learn.** On a 60 mm flat foot, holding the servo at 0° did as well as every
   controller tried, by hand or by CEM. The stand-in is a stiff object on a foot: a push tips it or it does not,
   whatever the servo does.
2. **At 60 physics steps a second the light foot rocked by itself**, with no push (1.7° and growing). At 240 it does
   not (0.14°), so the stand-in steps at 240.
3. **A small rocker (40 mm) could not be balanced at all**: a random search of 1,500 linear controllers (seeing even
   the foot's spin) held it at most 2.6 s. Balancing it needs faster reactions than 30 decisions a second and this
   servo model give.
4. **A 100 mm rocker can be.** The same search held a 220 mm body on it for the full 4 s within 178 tries. With the
   guessed masses and the servo held still it fell (a median 56 of 180 steps on starts 1-40); a CEM controller held
   all 180. With #60's parts, held still it falls sooner (a median 29, before the first push: the figure's centre of
   mass is a little ahead of the ankle); a CEM controller still holds all 180 on all 40 starts.

So the foot became a rocker. A rocker foot is a real thing to print; the outline now says so.

**The masses are solids' printed parts** (funground #60, commit d7f24bf, SOL-31, not merged), at `FILL` (30%) in
PLA at 1.24 g/cm³: a rocker foot whose ankle sits at the circle's centre, built to fall when the servo is held still.
Each part is put at its centre of mass as solids gave it, seen from the side (forward, up, from the ankle); its own
spread is not modelled, except the body's, which is a block. The SG90's place, about 5 mm ahead of the ankle, is what
#60's whole-figure centre of mass (83.5 g, 138.4 mm up) leaves for it. The whole figure here is 85.5 g: #60's 83.5 g
and our 2 g lean sensor. At 100% infill #60's figure is 257.4 g.

**The lean sensor sits at the body block's centre**, 95.3 mm above the ankle, where the build mounts it (coordination,
17 Dec, with circuits' CIR-30, funground-circuits #63: the gyroscope reads the same anywhere on a stiff body; nearer
the ankle the accelerometer feels about half the swing; the wires are shorter). Before, it sat at the top, 200 mm
above the ankle. The body's inertia about the ankle is now about 6630 g·cm², as circuits has it (about 7250 before).
**Its mount is solids' funground #68** (not merged): 1.59 g at `FILL`, its centre of mass 66.1 mm above the ankle,
put on the body's centre line (its offset forward or back in solids' frame is a few millimetres at most).

Before #60, the masses were guesses (a 50 g body whose centre was 111 mm above the ankle, a 60 g rocker centred on
the ankle). Those results are kept below, marked "guessed masses". An earlier #60 (and #59) put the ankle 40 mm up,
below the circle's centre: that stand-in rights itself (held still, it survived pushes up to 800 mm/s), so it was
not used.

## The gaps: `learn.Gaps`

Each episode's seed draws one value from each range. **Every range is a guess, not a measurement.**

| Gap | Range in `Gaps()` | Where the guess comes from |
|---|---|---|
| servo speed | × 0.7 to 1.0 of 0.10 s per 60° | slower under load and on a sagging supply |
| servo torque | × 0.67 to 1.0 of 1.8 kgf·cm | sellers' sheets give 1.2 to 1.8 kgf·cm |
| dead band | 0 to 1° | a change of target smaller than this is ignored |
| pulses | on | the target reaches the servo only on its 50 Hz pulses, at a phase the seed draws |
| sensor noise | 0 to 1° (one standard deviation) | a filtered accelerometer-and-gyroscope board |
| rate noise | 0 to 5 °/s | the same board's gyroscope |
| sensor delay | 0 to 20 ms | the board's filter and the bus |
| mass | × 0.85 to 1.15 of every part | infill and walls vary; wires add mass |
| friction | 0.4 to 1.0 | the table under the foot |

`Gaps.scaled(s)` shrinks or grows every range about the stand-in as built: 0 closes all of them (the same episode,
bit for bit, as no gaps), 0.5 halves them.

**Not modelled, and so not a gap knob:**
- **How often the sensor is read.** The stand-in reads it every physics step (240 a second) and the agent decides on
  the newest reading. A real link that reads only once per decision (30 a second) misses fast turns: circuits'
  CIR-30 found its loop then rang by ±7°. The board link reads faster than it decides (FP-115).
- **The gyroscope's range.** The lean speed here has no limit. An MPU-6050 at its power-up ±250 °/s clips a snap
  (about 360 °/s, CIR-30); the board link sets ±500 °/s (FP-115).
- **The accelerometer's error while the body swings.** The sensor's lean is the true lean plus noise and delay, not
  an accelerometer shaken by the swing; the board link filters it (FP-115).

**Not modelled: the gears' play.** Play was tried as a light horn the servo turns, with the body swinging freely on
it within the play. That changed the result even at 0.001° of play (a controller that held all 20 starts it was tried
on held a mean of 42 steps), so the model, not the play, was doing it. It was taken out rather than kept wrong.

## Each gap alone, then all at once

*Run with the sensor at the top (before 17 Dec); not re-run with it at the centre.*

`python tools/servo_stand_gaps.py --each-gap`: CEM trained with the gaps off (5 runs, 25 generations of 20, the best
5 kept, 5 episodes each), tested on starts 1-40 with one gap at a time open to its full range. A start's score is
the median of the 5 runs. This describes; it claims nothing.

| Open | Median steps held (of 180) | Starts held all 180 |
|---|---|---|
| none | 180 | 40 of 40 |
| servo speed, servo torque, dead band, rate noise, mass, friction: each alone | 180 | 40 of 40, every one |
| sensor noise alone | 180 | 39 of 40 |
| pulses alone; sensor delay alone | 180 | 38 of 40, each |
| **all at once** | 78.5 | 1 of 40 |

With the guessed masses it was the same story: 40 of 40 with every gap alone, 4 of 40 (median 45.5) with all.

**No single gap breaks it; all of them together do.** This is the lesson for learners. Test a controller against
each difference alone and it passes every test; the real stand-in has every difference at once.

## Gaps off against gaps on

`python tools/servo_stand_gaps.py`: the same CEM, same budget, trained with the gaps off or with them on (drawn
afresh each episode), 5 runs each. Tested with the gaps on, on starts 1-40, which training never used. Fixed in
advance: a two-sided sign test over the 40 starts, p below 0.05 / 2.

With solids' parts (#60) as the nominal masses, **the sensor at the body block's centre on its mount (#68)**: the
full gaps only, re-run (`--full-only`, the same threshold, 0.05 / 2):

| Gap size | Trained with the gaps | Median steps held (of 180) | Starts held all 180 | Mean |
|---|---|---|---|---|
| 1 (the guesses) | off | 67.5 | 0 of 40 | 72.8 |
| 1 | on | 180 | **36 of 40** | **174.9** |
| 1 | still, no controller (reference) | 29 | 0 of 40 | 29.0 |

| Gap size | Gaps on against gaps off | p | Verdict |
|---|---|---|---|
| 1 | 40 wins, 0 losses, 0 ties | 1.8e-12 | trained with the gaps on holds longer |

Tested back on the stand-in as simulated (gaps off), the gaps-on learners hold a median 164 (15 of 40 starts all
180); trained with the gaps off, a median 180. Time: 483 s for the 5 gaps-off runs, 607 s for the gaps-on runs.

Without the mount (the sensor at the centre, the run before): gaps on 35 of 40, gaps off 1 of 40 (38 wins, 1 loss,
p 1.5e-10); the gaps-on learners held a median 79.5 on the exact stand-in. 1.59 g, 29 mm below the body's centre,
moved that figure a long way: how much it moves from one learning run to the next was not measured.

## The gaps' size drawn per episode

The trouble with training only at the full guesses: the real gaps' sizes are unknown until the outline's week 3,
and may be smaller. A learner who first tries such a controller on the exact simulated stand-in may see it fall (the
first exported file held 0 of 40 there). `Gaps.drawn_scale(0, 1)` draws each episode's scale from 0 to 1, then
its knobs at that scale: it trains for gaps of any size up to the guesses.

`python tools/servo_stand_gaps.py --drawn-scale`, fixed before the run: the same CEM and budget, 5 runs each,
trained with the gaps always full or with the scale drawn; tested on starts 1-40 at scales 0, 0.5 and 1; a start's
score is the median of the 5 runs; a sign test at each scale, p below 0.05 / 3; "holds most starts" is all 180
steps on at least 21 of 40 at every scale. With the sensor on its mount:

| Tested at scale | Trained with the gaps | Median steps held (of 180) | Starts held all 180 | Mean |
|---|---|---|---|---|
| 0 (exact) | always full | 164 | 15 of 40 | 152.6 |
| 0 | scale drawn | 180 | **40 of 40** | **180.0** |
| 0.5 | always full | 180 | 40 of 40 | 180.0 |
| 0.5 | scale drawn | 180 | 40 of 40 | 180.0 |
| 1 | always full | 180 | 36 of 40 | 174.9 |
| 1 | scale drawn | 180 | 34 of 40 | 176.2 |

| Scale | Drawn against full | p | Verdict |
|---|---|---|---|
| 0 | 25 wins, 0 losses, 15 ties | 6e-08 | the scale drawn holds longer |
| 0.5 | 0 wins, 0 losses, 40 ties | 1 | no difference shown |
| 1 | 3 wins, 3 losses, 34 ties | 1 | no difference shown |

**Drawing the size too fixes the exact stand-in and costs nothing shown at the full guesses**: it holds most starts
at all three scales (40, 40, 34 of 40); always-full does not (15 at scale 0). Time: 618 s and 624 s for the 5 runs.

With the sensor at the top (the run before), both sizes:

| Gap size | Trained with the gaps | Median steps held (of 180) | Starts held all 180 | Mean |
|---|---|---|---|---|
| 1 (the guesses) | off | 78.5 | 1 of 40 | 88.0 |
| 1 | on | 180 | **37 of 40** | **174.7** |
| 1 | still, no controller (reference) | 29 | 0 of 40 | 29.0 |
| 0.5 (half of each) | off | 132 | 14 of 40 | 135.8 |
| 0.5 | on | 180 | **40 of 40** | **180.0** |
| 0.5 | still, no controller (reference) | 29 | 0 of 40 | 29.0 |

| Gap size | Gaps on against gaps off | p | Verdict |
|---|---|---|---|
| 1 | 39 wins, 0 losses, 1 tie | 3.6e-12 | trained with the gaps on holds longer |
| 0.5 | 26 wins, 0 losses, 14 ties | 3e-08 | trained with the gaps on holds longer |

There, the gaps-on learners held a median 180 (half the gaps) and 135.5 (the full gaps) on the exact stand-in. Time
on this laptop (4 cores, two runs at once): 490 s for the 5 gaps-off runs; 628 s and 587 s for the gaps-on runs.

With the guessed masses (the first run), for comparison:

| Gap size | Gaps off: median, held all 180 | Gaps on: median, held all 180 | Still: median | Sign test |
|---|---|---|---|---|
| 1 | 45.5, 4 of 40 | 58.5, 1 of 40 | 56 | 30 wins, 10 losses; p 0.0022 |
| 0.5 | 180, 26 of 40 | 180, 37 of 40 | 56 | 14 wins, 0 losses; p 0.00012 |

## What it shows, and what it does not

- **Still learnable, with solids' parts.** Held still, the stand-in falls (a median 29 of 180 steps, every start), so
  holding still is far from enough and no top mass is needed. CEM trained on the exact stand-in holds all 40 starts.
- **Harder to leave alone, easier to train for its gaps.** Held still it falls sooner than with the guessed masses
  (29 against 56). But with the full guessed gaps, randomisation now works: the controller trained with them on holds
  36 of 40 starts, against 0 of 40 for the one trained on the exact stand-in (40 wins, 0 losses; with the sensor at
  the top it was 37 against 1). With the guessed
  masses, neither coped with the full gaps. The lighter foot and body, with the body's centre lower (95 mm above the
  ankle, not 111), is what changed; which of these matters most was not measured.
- **Each gap alone is still nearly harmless, and all at once still are not**: 38 to 40 of 40 starts with any one
  gap, 1 of 40 with all of them.
- **Randomisation at the full guesses has a cost on the exact stand-in.** Trained for the full gaps, CEM holds 15 of
  40 starts there (a median 164). **Drawing the gaps' size per episode removes it**: 40 of 40 on the exact
  stand-in, 34 of 40 at the full guesses (36 for always-full; no difference shown).
- **The sizes of the real gaps are unknown.** The ranges are guesses; the outline's week 3 measures them.
- One learner (CEM with a linear policy) and one budget.
- **Simulation; real hardware not tested.** Nothing here says how long a printed stand-in will stand.

## In short

- The stand-in stands on a rocker foot, because on a flat foot there was nothing to learn. Its masses are now solids'
  printed parts (funground #60), with the ankle at the rocker circle's centre.
- Held still it falls (median 29 of 180 steps); CEM trained on the exact stand-in holds every start.
- Each gap alone is nearly harmless; all of them together drop that controller to 1 start in 40.
- Trained with the gaps drawn afresh each episode, CEM holds 36 of 40 starts with the full guessed gaps, against 0
  (p 1.8e-12), with the sensor at the body's centre on its mount. With it at the top: 37 against 1, and 40 of 40 at
  half the gaps, against 14 (p 3e-08).
- Trained with the gaps' size drawn too (0 to 1), it holds 40, 40 and 34 of 40 at scales 0, 0.5 and 1: it no longer
  fails on the exact stand-in (always-full held 15 of 40 there; p 6e-08).
- Not modelled: gear play, how often the sensor is read, the gyroscope's range, the accelerometer shaken by the
  swing. Every range is a guess; real hardware not tested.
