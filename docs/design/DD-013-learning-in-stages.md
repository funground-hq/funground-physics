# DD-013: Learning in stages, easy first

| | |
|---|---|
| Stories | FP-104 (the portfolio's SIM-21) |
| Status | Measured 17 Dec 2026 (`tools/stages.py`: about a minute; `--more`: about 4 minutes) |
| Builds on | [DD-012](DD-012-the-same-task-four-ways.md) (SIM-11: the same task, the learner, the sign test), [DD-009](DD-009-learn-to-stand.md) (FP-96: the learner re-plays its best on each generation's seeds) |

## The question

Does a learner do better if it starts on an easy version of a task and moves to harder ones, rather than starting
on the hard one? Learning in stages like this is called a *curriculum*. Both ways get the same budget, the same
number of episodes, and are tested on the hard task's unseen starts.

## The stages

The task is SIM-11's pole on a cart (`Balance`). `Staged(stage)` makes it harder in steps:

| Stage | The start leans up to | Kicks |
|---|---|---|
| 1 | 3° (Balance as it is) | none |
| 2 | 12° | none |
| 3 | 12° | 240 °/s, left or right at random, at 2, 6 and 10 s |

## The two ways

Both ways use the cross-entropy method at the same size: 15 generations of 30 policies, 3 episodes each. Both play
exactly 1412 episodes.

- **In stages.** The learner starts on stage 1. After each generation, the score of its best policy on that
  generation's episodes is checked. When it is at least **475 of 500 steps**, the next generation plays the next
  stage. Nothing else changes: the learner's mean and spread carry on. This uses the learner's own after-each-
  generation hook, so the package was not changed.
- **Directly.** The same learner plays stage 3 from the first generation.

**Fixed before the comparison:** the stages, the threshold, the size, the training seeds, and the test: stage 3's
seeds 1-40, which neither way trained on.

## How stage 3 was chosen, honestly

1. **The first try was too easy.** With 60 °/s kicks, all 5 runs of both ways held all 40 test starts for the whole
   episode, so the comparison could tell nothing apart. (The run is in this story's history: it is a result too.
   At that difficulty, starting easy bought nothing.)
2. **The kick was then raised, judged by the direct way alone.** The direct way trained once (training seed 0) with
   kicks of 100 to 250 °/s, tested on the test starts:

   | Kick | 100 | 150 | 200 | 215 | 230 | 240 | 245 | 250 |
   |---|---|---|---|---|---|---|---|---|
   | Whole episodes, of 40 | 40 | 40 | 40 | 29 | 40 | 21 | 22 | 3 |

   240 °/s, where it held about half, was kept.
3. **That run looked at the test starts**, so the comparison uses other training seeds (10-14, then 15-34). The
   difficulty was chosen from one way only, so this favours neither way on purpose. But it does depend on those
   test starts.

## Results

### The comparison fixed in advance: 5 runs each

For each test start, each way's steps were added up over its 5 runs, and the two totals were compared. A two-sided
sign test was run on the starts where they differ.

| | In stages | Directly |
|---|---|---|
| Runs holding all 40 test starts | 4 of 5 | 3 of 5 |
| Runs that never reached stage 3 | 1 | – |
| Whole episodes, of 200 | 160 | 159 |
| Mean time up | 14.3 s | 15.1 s |
| Starts where its 5-run total is longer | 13 | 27 |

**Sign test: p = 0.038, below 0.05, so learning directly is better.** That is the rule fixed in advance, and it is
reported as it came out.

But **one run decides it.** The staged run with training seed 11 never left stage 1 and held 0 starts, and its
short times pull down the staged total on every start. Counted as whole episodes, the two ways are level, 160
against 159. The thing that varies here is the training run, and 5 runs a side is too few.

### A follow-up, fixed before running it: 20 more runs each

Each run is scored by the number of test starts it holds for the whole episode. Runs are paired by training seed
(15-34), with a two-sided sign test at 0.05.

| | In stages | Directly |
|---|---|---|
| Runs holding all 40 | 5 of 20 | **14 of 20** |
| Whole episodes per run, sorted | 0 0 0 2 3 3 4 8 12 31 33 33 37 38 39 40 40 40 40 40 | 2 27 37 38 38 38 40 ×14 |
| Runs that never reached stage 3 | 3 | – |
| Pairs it wins | 2 | **14** (4 tied) |

**p = 0.0042: learning directly is better.** On this task, at this budget, starting easy costs more than it gives.

### Why: the stage log

Each staged run prints a log, one row a generation. Here is the run that got stuck (training seed 11):

```
  gen  0  stage 1  best 196.3 ████████████
  gen  3  stage 1  best 357.3 █████████████████████
  gen  5  stage 1  best  66.7 ████
  gen  9  stage 1  best 203.7 ████████████
  gen 13  stage 1  best 461.3 ████████████████████████████      475 needed: never reached
  gen 14  stage 1  best 423.3 █████████████████████████
```

When a staged run reached stage 3 decides how well it did:

```
  reached stage 3 at generation   2-6     7-10        11-13    never
  whole episodes, of 40           37-40   8-40        2-4      0
  runs                            5       8           4        3
```

- **Every generation spent on the easy stages is a generation not spent on the hard one.** A run that reaches stage
  3 late has a few generations left for it, and holds few test starts.
- **The gate can stall.** Each generation's best is re-played on that generation's new episodes (FP-96), so its
  score bounces. A score that must reach 475 can hover below it for the whole budget. Three of 20 runs never
  reached stage 3.
- **A likely reason, not measured:** on stage 1, small leans let even a poor policy survive a while, so good and bad
  policies score alike and the learner gets little signal. Larger leans and kicks separate them sooner.

## What is not claimed

- **One task, one learner, one budget, one threshold.** Stages help in other settings: tasks where the hard
  version gives almost no reward at first, and other learners or thresholds. This result says to measure, not to
  assume.
- **The threshold was not tuned.** A lower bar (say 400) or a cap on generations per stage might stop the stalls.
  That would be a new comparison, fixed in advance, not a change to this one.
- **Stage 3 was set from the direct way's results on the test starts** (see above).
