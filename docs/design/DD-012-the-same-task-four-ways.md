# DD-012: The same task four ways, compared fairly

| | |
|---|---|
| Stories | FP-103 (the portfolio's SIM-11) |
| Status | Measured 17 Dec 2026 (`tools/four_ways.py`, about a minute) |
| Builds on | [example 24](../../examples/24_balance_three_ways.py) and [the 3-hour page](../learn/ladder/3_hours_balance.md) (lane B1, SIM-7), [DD-009](DD-009-learn-to-stand.md) (the sign test, FP-96's fair choosing) |

## The question

One task, four ways of doing it. Which does it best, and what does each cost to get ready? The task is lane B1's 2D
balance: a pole on a cart (`Balance`), 16.7 s (500 steps) at most, each start leaning up to 3°.

## What "fairly" means here

- **The same unseen starts for every way.** All four are tested on seeds 1-40. None of them saw those starts first:
  tuning uses seeds 1000-1009, and the learner trains on 1000 onwards and checks itself on 1500 onwards.
- **Each way gets its own tuning, and its cost is counted.** "Tries" is the number of episodes it played before the
  test. "Preparing" is the computer time that took.
- **A score that still tells two ways apart once both last the whole episode.** Each start is scored by how long the
  pole stays up. When it lasts the whole episode, the start is also scored by the kick test (example 24's): the
  pole is kicked 2 s in, 10 °/s harder each time, and the score is the hardest kick it survives for 8 s.
- **A difference is claimed only with a sign test.** It counts the starts where one way beats the other and asks
  how likely so lopsided a count would be if neither were better. It is one-sided and uses only the starts where
  the two differ. There are six pairs, so the threshold is 0.05 / 6 (a Bonferroni correction: stricter, because
  six chances to find a difference make a false one likelier). The threshold was fixed before the run.
- **A floor.** Doing nothing at all is measured too, so "better" can be checked against "better than nothing".

## The four ways

| Way | What it is | Tuned on 1000-1009 |
|---|---|---|
| by hand | a **model** of a person at the keys, not a person: notices a lean once it passes 2°, reacts 0.2 s later, pushes toward the lean | no: the two numbers are typical for a person, set before the run |
| on-off | full push left or right from the lean, with a band (`control.OnOff`) | band from 0, 1, 2, 4, 8° |
| PID | push from the lean and how fast it changes (`control.PID`, example 24's rule) | KP from 2, 4, 8, 16, 32; KD from 0, 0.25, 0.5, 1, 2 |
| learned | a linear policy, by the cross-entropy method (example 24's size) | trains itself: 12 generations of 30 |

## Results

| Way | Setting | Tries before the test | Preparing | Mean time up | Whole episode, of 40 | Mean hardest kick |
|---|---|---|---|---|---|---|
| by hand (model) | notices 2°, reacts in 0.2 s | 0 | 0 s | 3.3 s | 6 | 0 °/s |
| on-off | band 0° | 50 | 0.3 s | 4.1 s | 0 | 0 °/s |
| **PID** | KP 4, KD 0.25 | 1455 | about 40 s | **16.7 s** | **40** | **72 °/s** |
| learned | cross-entropy | 762 | about 6 s | **16.7 s** | **40** | 54 °/s |
| *floor: doing nothing* | – | 0 | 0 s | 3.8 s | 6 | 0 °/s |

Every pair differs, and every difference passes the sign test (p below 0.001 each, against 0.05 / 6):

```
  PID  >  learned  >  on-off  >  by hand (model)
  │        │           │            └ worse than doing nothing (3.3 s against 3.8 s)
  │        │           └ lasts longer than the model on 34 starts, never the whole episode
  │        └ the whole episode on all 40; survives kicks of 54 °/s
  └ the whole episode on all 40; survives a harder kick on 35 starts, the same on 5, never a weaker one
```

What the results say:

- **PID is best, and the learner is a close second at a sixth of the cost.** Both hold the pole on every start.
  Only the kick test tells them apart: PID survives kicks of 72 °/s on average, the learner 54 °/s.
  - The learner got ready in 762 tries and about 6 s.
  - PID's tuning took 1455 tries and about 40 s, because each setting also played the kick test.
  - Example 24's hand-picked gains (KP 8, KD 0.5) do as well as the tuned ones on start 1 (a 70 °/s kick).
- **The speed term is what matters.** On-off and the model of a person react only to the lean, not to how fast it
  changes, and neither keeps the pole up. PID's D term and the learned policy's weight on spin both use the speed.
- **Time alone is a poor score.** 6 of the 40 starts lean less than 0.25°. On those, doing nothing keeps the pole up
  for the whole 16.7 s. Without the kick test, these 6 starts would credit doing nothing with a perfect score.

## The model of a person

It fails, whatever its two numbers. Over reaction times from 0.1 to 0.3 s and noticing a lean from 0.5° to 2°, it
keeps the pole up 3.0 to 3.8 s on average, never better than doing nothing. A person who only pushes toward the
lean is an on-off controller with a delay. Real people do better because they watch how fast the pole falls,
which this model leaves out.

So this table does not say how a person does. A person's row has to come from a person: example 24 records each
episode of play on the same starts (seeds 1, 2, 3, ...). That is a human trial, and it was not run here.

## What is not claimed

- **One task.** The order may differ on another task. Here a linear rule, which both PID and the learner are, can
  do the whole job.
- **One learner, at one size.** A bigger budget, or PPO, might close the gap with PID. The cross-entropy method was
  kept at example 24's size, as asked.
- **The tuning grids are small and fixed.** A finer grid might find a better on-off band or PID setting. On-off's
  best was no band at all, and it still never lasts the whole episode.
- **The model of a person stands for no one.** See above.
