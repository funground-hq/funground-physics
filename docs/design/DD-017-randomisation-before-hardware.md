# DD-017: Randomisation before hardware: the one-servo stand-in and its gaps

| | |
|---|---|
| Story | FP-113 (coordination, 17 Dec: the physics-owned pieces of the 3-week outline's missing list) |
| Status | Measured 17 Dec 2026. **Simulation; real hardware not tested** |
| Builds on | [The 3-week outline](../learn/ladder/learning/3_weeks_outline.md) (FP-112), [FP-ADR-0043](../adr/0043-the-gaps-to-real-hardware-are-knobs-drawn-by-seed.md), [DD-015](DD-015-search-beside-reward-learning.md) for the style of the comparison |

## The question

A controller trained on one exact simulated stand-in meets a real one that is a little different in many ways at
once. Does training on many randomly different stand-ins (**randomisation**) give a controller that copes better,
before any real hardware exists? And can a learner see why?

## The stand-in: `learn.ServoStand`

```
          ┌──┐  ◀── the lean sensor (2 g)
          │  │
          │  │  the body: one stiff printed piece, 30 × 220 × 20 mm, 50 g
          │  │
        ╭─●─╮  ◀── the ankle: an SG90 (typical: 0.18 N·m, 0.10 s per 60°)
       ╰─────╯  the foot: a rocker, its sole an arc of 100 mm radius; 60 g (a guess) + the SG90's 9 g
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
   servo held still it falls (a median 56 of 180 steps on starts 1-40); a CEM controller holds all 180.

So the foot became a rocker. A rocker foot is a real thing to print; the outline now says so.

**How these masses compare with solids' printed parts** (funground #59, SOL-30, not merged): its body is 33.2 g,
bracket 19.3 g and flat foot plate 47.6 g (centre of mass (0.0600, 0.0400, 0.0020) m in the plate's frame), with an
MG996R servo of 55 g, all at **100% infill**. The stand-in here assumes the learner prints at the usual walls and
about 15% infill, modelled as 30% of each part's outside volume (`FILL`), so its body is 50 g for a larger block
(30 × 220 × 20 mm). It uses an SG90 (9 g), and its foot is a rocker with a guessed 60 g, not #59's flat plate. So the
figures differ in three ways: infill (#59's figures are the solid upper bound), part sizes, and servo. The mass knob
(× 0.85 to 1.15) does not cover the difference. Once solids publishes a matching rocker foot, its weighed or
sliced masses should become the nominal values here, and the comparison should be run again.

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

**Not modelled: the gears' play.** Play was tried as a light horn the servo turns, with the body swinging freely on
it within the play. That changed the result even at 0.001° of play (a controller that held all 20 starts it was tried
on held a mean of 42 steps), so the model, not the play, was doing it. It was taken out rather than kept wrong.

## Each gap alone, then all at once

`python tools/servo_stand_gaps.py --each-gap`: CEM trained with the gaps off (5 runs, 25 generations of 20, the best
5 kept, 5 episodes each), tested on starts 1-40 with one gap at a time open to its full range. A start's score is
the median of the 5 runs. This describes; it claims nothing.

| Open | Median steps held (of 180) | Starts held all 180 |
|---|---|---|
| none | 180 | 40 of 40 |
| servo speed, servo torque, dead band, pulses, sensor noise, rate noise, sensor delay, mass, friction: **each alone** | 180 | 40 of 40, every one |
| **all at once** | 45.5 | 4 of 40 |

**No single gap breaks it; all of them together do.** This is the lesson for learners. Test a controller against
each difference alone and it passes every test; the real stand-in has every difference at once.

## Gaps off against gaps on

`python tools/servo_stand_gaps.py`: the same CEM, same budget, trained with the gaps off or with them on (drawn
afresh each episode), 5 runs each. Tested with the gaps on, on starts 1-40, which training never used. Fixed in
advance: a two-sided sign test over the 40 starts, p below 0.05 / 2.

| Gap size | Trained with the gaps | Median steps held (of 180) | Starts held all 180 | Mean |
|---|---|---|---|---|
| 1 (the guesses) | off | 45.5 | 4 of 40 | 61.2 |
| 1 | on | 58.5 | 1 of 40 | 73.0 |
| 1 | still, no controller (reference) | 56 | 0 of 40 | 67.5 |
| 0.5 (half of each) | off | 180 | 26 of 40 | 142.2 |
| 0.5 | on | 180 | **37 of 40** | **177.0** |
| 0.5 | still, no controller (reference) | 56 | 0 of 40 | 67.5 |

| Gap size | Gaps on against gaps off | p | Verdict |
|---|---|---|---|
| 1 | 30 wins, 10 losses, 0 ties | 0.0022 | trained with the gaps on holds longer |
| 0.5 | 14 wins, 0 losses, 26 ties | 0.00012 | trained with the gaps on holds longer |

Both learners still hold a median 180 on the stand-in as simulated: training with the gaps on cost nothing there.

Time on this laptop (4 cores, two runs at once): 459 s for the 5 gaps-off runs; 251 s and 341 s for the gaps-on runs.

## What it shows, and what it does not

- **At half the guessed gaps, randomisation clearly helps.** The controller trained on one exact stand-in held 26 of
  40 starts; trained on varied ones, 37 of 40. It lost on none.
- **At the full guessed gaps, it holds longer, but nothing stands.** Gaps on beats gaps off (30 to 10), yet its
  median, 58.5 steps, is about what holding the servo still gets (56). No test was made against still, so no claim:
  read it as "neither controller copes". If the real gaps are this large, this stand-in, this servo and 30 decisions
  a second may not be enough, and week 3 would find that out.
- **The sizes of the real gaps are unknown.** Which row applies is a question for the real stand-in, not for the
  simulation. That is the outline's week 3.
- One learner (CEM with a linear policy) and one budget. A larger controller or more training may do better with
  the full gaps; that was not tried.
- **Simulation; real hardware not tested.** Nothing here says how long a printed stand-in will stand.

## In short

- The stand-in stands on a rocker foot, because on a flat foot there was nothing to learn.
- Each gap alone is harmless; all of them together drop a controller trained on the exact stand-in from 40 of 40
  starts to 4.
- Trained with the gaps drawn afresh each episode, CEM holds 37 of 40 starts at half the guessed gaps, against 26
  (p 0.00012). At the full guesses it holds longer (p 0.0022) but no better than doing nothing, so the real gaps'
  sizes decide which story is true.
- Gear play is not modelled; every range is a guess; real hardware not tested.
