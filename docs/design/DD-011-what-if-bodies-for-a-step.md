# DD-011: What-if bodies for a step

| | |
|---|---|
| Stories | FP-102 (the portfolio's SIM-30, path step 4), an explore |
| Status | Explored 16 Dec 2026. Nothing adopted: every body here is a **what-if, not the built figure** |
| Builds on | [DD-010](DD-010-a-recovery-step.md) (path step 1: one scripted step falls short), [DD-009](DD-009-learn-to-stand.md) (FP-95's heel) |
| Decision needed | The maintainer's: whether to change the printed figure (see the end) |
| Defaults (coordination, 17 Dec; the maintainer can overturn them) | The figure does not change; the 6 cm heel is on the maintainer's list as a question. SIM-30 is parked, not closed: a scripted step is out of reach for this body (DD-010, DD-011); a learned step waits for a desktop run and the maintainer's word |

## The question

FP-101 showed that one scripted step, on the stand-in as built, cannot catch half the falls. Which is the smallest
change to the body, one thing at a time, after which it can?

## How it was measured (`tools/body_what_ifs.py`, about 15 minutes on 4 cores)

- **The test case is FP-101's:** SIM-27's push 4, a 0.1 s kick at 2, 5 and 8 s. Seeds 1-40 are the test and
  500-539 are for tuning.
- **Each body is the stand-in with one change, made in code.** Its lines say "what-if, not the built figure", with
  the number and the as-built number. The servo-speed what-if changes the MG996R's top speed, not the rig.
- **Each body, three steps:**
  1. standing still: how many seeds fall;
  2. the scripted step of `tools/scripted_step.py`, its setting picked again for this body from 48 settings, on the
     tuning seeds;
  3. that setting on the test seeds.
- **The done line (DD-010):** the step stands through at least half of the test seeds where standing still falls.

## Results

| What-if (one change) | Still falls, of 40 | Step catches (half) | Step topples, of the standers | Stands, still → step |
|---|---|---|---|---|
| as built | 27 | 1 (13.5) | 8 of 13 | 13 → 6 |
| heel 5 cm (4 built) | 13 | 0 (6.5) | 9 of 27 | 27 → 18 |
| **heel 6 cm** | **0** | nothing to catch | – | **40** |
| foot width 6 cm (5 built) | 27 | 7 (13.5) | 5 of 13 | 13 → 15 |
| foot width 7 cm | 28 | 8 (14) | 1 of 12 | 12 → 19 |
| **foot width 8 cm** | 28 | **11** (14) | **0 of 12** | 12 → **23** |
| legs 5.5 cm from the middle (4.5 built) | 27 | 8 (13.5) | 2 of 13 | 13 → 19 |
| legs 6.5 cm from the middle | 28 | 6 (14) | 1 of 12 | 12 → 17 |
| torso 0.25 kg (0.35 built) | 28 | 2 (14) | 4 of 12 | 12 → 10 |
| torso 0.15 kg | 27 | 3 (13.5) | 4 of 13 | 13 → 12 |
| torso 7.5 cm tall (10 built) | 22 | 3 (11) | 2 of 18 | 18 → 19 |
| torso 5 cm tall | 18 | 2 (9) | 3 of 22 | 22 → 21 |
| servos 2× the MG996R's speed | 27 | 6 (13.5) | 6 of 13 | 13 → 13 |
| servos 4× | 27 | 2 (13.5) | 7 of 13 | 13 → 8 |
| *two at once:* feet 8 cm + legs 5.5 cm | 27 | 9 (13.5) | 0 of 13 | 13 → 22 |
| *two at once:* feet 8 cm + heel 5 cm | 13 | 1 (6.5) | 0 of 27 | 27 → 28 |

**No body reaches the done line.** The closest is 8 cm feet, at 11 of 28. Here is what each kind of change does:

```
                        standing still        the step
  longer heel           falls much less       nothing left it can catch
  wider feet            no change             stops toppling the figure, catches more (7 → 8 → 11)
  legs further apart    no change             some help (8), then less (6)
  lighter / lower torso falls less (height)   no help
  faster servos         no change             no help: it topples more
```

- **A longer heel stops the falls themselves.** With a 6 cm heel, standing still never falls at push 4 (FP-95
  found the same). A step is then not needed.
- **Wide feet make lifting a leg safe.** With feet 8 cm wide, the stance foot alone holds the figure, so a step
  never fells a figure that would have stood. That fixes FP-101's worst problem, a step that does harm. But the step
  is still too slow for most falls.
- **A lighter or lower torso, and faster servos, don't help the step.** A lower torso helps standing still. Why
  none of the three helps the step was not looked into: the step catches 2 to 6 on each.
- **Picking a setting on 29 tuning seeds is noisy.** With 4× servos, the picked setting caught 11 tuning falls but
  only 2 test falls. Settings that score well on tuning may not do as well on new seeds.

## What this does and does not show

- **It shows:** no single cheap body change, nor the two best ones together, gets one scripted step to half on push 4.
- **It does not show:** that no step could. The step is one family (DD-010): one step, triggered by the capture
  point. A step planned before the kick, two steps, or a learned step were not tried here.
- **These are code what-ifs, not printed parts.** Masses stay as they were unless the what-if is the mass. A wider
  foot or a longer heel would weigh more when printed.

## Recommendation, and a question for Samir

**Recommendation: don't change the figure to make it step.** None of these changes makes one scripted step catch
half the falls.

If the figure changes at all, the **6 cm heel** is the change that counts, for standing rather than stepping:
- it turns push 4 into a stand on all 80 seeds;
- it is one printed part per foot (the foot grows from 10 cm to 12 cm long);
- FP-95 has already measured it.

**8 cm feet** are second, if a step comes back later: they make a step safe, though not enough.

Push 5, along the feet, still fells the 6 cm-heel figure (FP-98), and SIM-30's step was for that. So SIM-30 would
stay open: either for a learned step on the changed body, or to close as out of reach for this body.

> **Question for Samir:** should the printed stand-in get the 6 cm heel (one longer foot part each side)? And with
> that, should SIM-30 (a recovery step) close as out of reach for this body, or go on to a learned step?
