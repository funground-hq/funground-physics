# DD-015: Search beside reward learning

| | |
|---|---|
| Stories | FP-107 (the portfolio's SIM-28) |
| Status | Measured 17 Dec 2026 (`tools/search_beside_reward.py`); random search added the same day; PPO measured again with numpy PPO the same day, after Samir's Q-P1 answer (FP-ADR-0048): about 8 minutes, 3 of them PPO |
| Builds on | [DD-012](DD-012-the-same-task-four-ways.md) (SIM-11: unseen starts, counted costs, sign tests), [DD-013](DD-013-learning-in-stages.md) (several training runs, not one), [DD-009](DD-009-learn-to-stand.md) (FP-96: CEM re-plays its best) |

## The question

One movement task, solved five ways: written by hand, found by three kinds of search, and learned from reward. Which way covers
the most ground on starts none of them prepared on, and what does each cost?

- A **search** (random search, CEM, the evolution strategy) tries whole policies and keeps the ones whose episodes scored best.
  It sees only each episode's total.
- **Reward learning** (PPO) changes its policy a little after every batch of steps, using each step's reward.

## The task

`Crawler`: a box drags itself right with a two-joint arm, for 400 agent steps (13.3 s). The score is the distance its
body covers, in pixels. To make an unseen start mean something, each seed draws its own ground friction (0.6 to 1.2)
and body density (0.8 to 1.25). The tool wraps `Crawler` for this; the package's `Crawler` is unchanged.

## The five ways

| Way | What it is | Its budget |
|---|---|---|
| by hand | two sine waves, shoulder `sin(2πft)` and elbow `sin(2πft + φ)`, no feedback; f and φ tuned from 20 pairs on seeds 1000-1009 | 200 episodes |
| random | pure random search, the package's `random_search`: 219 linear policies drawn at random, each played on the same 2 seeds, the best kept | 438 episodes a run |
| CEM | the package's `cross_entropy`, a linear policy: 10 generations of 20, the best 4 kept, 2 episodes each | about 440 episodes a run |
| ES | a (4+17) evolution strategy, CEM extended: the best 4 *survive* into the next generation, and the spread follows the one-fifth rule (grow it when more than a fifth of the new ones beat their parents, shrink it otherwise) | about 450 episodes a run |
| PPO | PPO, a small neural network learning from every step's reward: `tools/_ppo.py`, numpy, with Stable-Baselines3's settings (first run: Stable-Baselines3 itself) | as many agent steps as CEM used: 173,299 a run |

The learners were each trained 5 times (training seeds 0-4). On a test start, a learner's score is the median of its
5 trained policies, so a single lucky or unlucky run does not decide it.

**Fixed before the comparison:** the task and its variation, the four ways and their sizes, the 5 runs, the test
seeds 1-40, the median of 5, and a two-sided sign test at p below 0.05 / 6 (six pairs, Bonferroni). Nothing was
changed after the results.

**Random search was added after the first run**, at coordination's request: SIM-28's done line names it. Its size
(CEM's episodes) was fixed before it ran. With five ways there are ten pairs, so the threshold became 0.05 / 10 =
0.005. Every verdict of the first run is the same under it. The whole comparison was run again: every distance and
every run's mean came out the same to the pixel (computer times differ: the machine was busier, see below).

## Results

Linux x86-64 cloud machine (Intel Xeon, 2.10 GHz), CPython 3.13.18, numpy, one core.

**PPO was run twice.** First (17 Dec) with Stable-Baselines3 2.9.2 and PyTorch 2.15.0. Then, after Samir's answer
to Q-P1 ("Keep PyTorch out", FP-ADR-0048), with `tools/_ppo.py`, numpy, the same settings, and the whole comparison
run again. The four searches came out the same to the pixel; only PPO's row changed. Both PPO rows are below; only
the numpy one can be reproduced from this repository.

| Way | Episodes before the test | Agent steps before the test | Computer time preparing | Median distance on the 40 unseen starts (lowest to highest) | Each run's mean |
|---|---|---|---|---|---|
| by hand | 200 | 73,113 | 7 s | 80 px (−3 to 600) | 222 |
| random | 2,190 | 833,849 | 83 s | 201 px (32 to 297) | 120, 135, 233, 222, 194 |
| CEM | 2,190 | 866,494 | 85 s | 278 px (180 to 373) | 261, 102, 254, 622, 621 |
| ES | 2,270 | 865,414 | 87 s | 46 px (39 to 54) | 31, 407, 31, 190, 44 |
| **PPO** (numpy) | 2,180 | 870,400 | 184 s | **732 px** (530 to 957) | 762, 773, 597, 743, 690 |
| *PPO, first run (Stable-Baselines3)* | *2,183* | *870,400* | *573 s* | *736 px (548 to 873)* | *571, 743, 816, 726, 684* |

Computer times are the numpy run's, on a quiet machine. The Stable-Baselines3 run's times were 9, 104, 109 and
105 s for by hand, random, CEM and ES, on a busier machine (7, 86 and 91 s for by hand, CEM and ES on the first,
quieter one).

```
Median distance on the 40 unseen starts, pixels
PPO      ██████████████████████████████████████  732
CEM      ██████████████▍                          278
random   ██████████▍                              201
by hand  ████▏                                     80
ES       ██▍                                       46
```

Sign tests (wins are starts where the first way covered more), numpy PPO:

| Pair | Wins | Losses | p | Verdict, at p < 0.005 |
|---|---|---|---|---|
| PPO against by hand | 38 | 2 | 1.5e-09 | PPO covers more |
| PPO against random | 40 | 0 | 1.8e-12 | PPO covers more |
| PPO against CEM | 40 | 0 | 1.8e-12 | PPO covers more |
| PPO against ES | 40 | 0 | 1.8e-12 | PPO covers more |
| CEM against random | 37 | 3 | 1.9e-08 | CEM covers more |
| CEM against ES | 40 | 0 | 1.8e-12 | CEM covers more |
| random against ES | 35 | 5 | 1.4e-06 | random covers more |
| by hand against ES | 27 | 13 | 0.038 | no difference shown |
| by hand against random | 18 | 22 | 0.64 | no difference shown |
| by hand against CEM | 17 | 23 | 0.43 | no difference shown |

With Stable-Baselines3, PPO's wins against by hand were 39 of 40, and every verdict was the same.

```
PPO  >  CEM  >  random  >  ES          by hand: no difference shown from random, CEM or ES
```

**What it shows:**
- **Reward learning wins here, by far,** with either PPO: numpy PPO's median start is 732 px against CEM's 278,
  and it beats every other way on at least 38 of 40 starts. Every one of its 5 runs averaged more than 590 px. CEM's best runs (about 620 px)
  come close to PPO's typical run, but its median start does not.
- **It costs more computer time:** with the same number of agent steps, numpy PPO took about twice CEM's computer
  time (184 s to 85 s); Stable-Baselines3's took about five times (573 s to 109 s). The physics is the same; the
  rest is the learner's own work, which numpy PPO does with a smaller toolkit. Where the time goes was not measured.
- **Random search sits between:** better than this ES on 35 of 40 starts, worse than CEM on 37 of 40. CEM earns
  its keep over drawing at random; this ES does not.
- **The evolution strategy lost to CEM, the method it extends,** on all 40 starts. Three of its 5 runs stayed at
  31-44 px. This is one simple design, run as fixed in advance; it says this ES is worse here, not that evolution
  strategies are. Why its runs stall was not looked into.
- **By hand is cheap and uneven:** 7 s of tuning, and 80 px on the median start, but from −3 to 600. The rhythm
  needs no learning and has no feedback, so it works well on some grounds and not at all on others. No difference
  from CEM was shown.

## What is not claimed

- **Not other tasks.** This is one task with continuous actions and a reward every step. In DD-012's balance task, CEM's
  linear policy held every start; PPO was not tried there.
- **Not other sizes.** PPO's network and settings are Stable-Baselines3's defaults (bar the batch size); CEM and ES
  are small. A bigger CEM or a tuned ES may close the gap. That was not tried, because nothing was tuned after the
  results.
- **Not the same budget to the episode.** Random search and CEM played 2,190 episodes, ES 2,270 (its first
  generation and final check differ) and PPO 2,180. Agent steps are within 1 % of each other, except random
  search's, 4 % fewer: some of its random policies tip the crawler over early.
- **Not the browser.** numpy PPO could run in Pyodide (numpy is there), but it was not tried. It ran here, in the
  cloud, on the CPU.
- **By hand is a person's rule written once, not a person.** A better hand-written gait, with feedback, may well do
  better.

**In short:** on a crawler over varied ground, PPO's reward learning covers far more than any search (732 px on the
median unseen start, against CEM's 278 and random search's 201), at about twice CEM's computer time, in numpy. CEM beats
random search; the simple evolution strategy does worse than both. A hand-written rhythm is cheap and works only on
some grounds.
