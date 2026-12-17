# DD-016: Where training runs

| | |
|---|---|
| Stories | FP-110 (the portfolio's SIM-29), an explore: a design note only, no code |
| Status | Proposed 17 Dec 2026, from numbers already measured; the rented machine is not measured. Revised the same day for numpy PPO (Samir's Q-P1: "Keep PyTorch out", FP-ADR-0048) |
| Builds on | [RESULTS.md](../../RESULTS.md) (SIM-5: steps a second, desktop and Pyodide), [DD-015](DD-015-search-beside-reward-learning.md) (SIM-28: what each learner costs), FP-ADR-0023 (physics in a worker) |

## The question

A learner trains an agent. Where should that run?
- **The browser worker:** Pyodide in a web worker, beside the page. Nothing to install, and it is the learner's
  own machine.
- **The desktop:** CPython on the learner's computer. Faster, and it has every core.
- **A rented machine:** a cloud server paid by the hour. More cores, and the learner's computer stays free.

## What is measured, and what is estimated

**Measured** (one Linux x86-64 cloud machine, Intel Xeon at 2.10 GHz, one core per run):
- SIM-5: Pyodide under Node trains at **54 %** of desktop's speed for 2D (Balance) and **46 %** for 3D (Reach3D).
- SIM-28: on the crawler, one CEM run (about 173,000 agent steps) takes 17 to 22 s on the desktop. One PPO run with
  the same steps takes about 37 s with numpy PPO (85 to 115 s with Stable-Baselines3, the first run). The whole
  comparison, five ways, took about 8 minutes with numpy PPO (15 with Stable-Baselines3, on a busier machine).
- The examples' desktop times, from [the learning guide](../learn/06_learning.md): example 15 about 3 s, 16 about
  4 s, 17 about 5 s, 28 about 10 s, 19 about 30 s. SIM-11's comparison about 1 minute and SIM-21's follow-up about
  4 ([DD-012](DD-012-the-same-task-four-ways.md), [DD-013](DD-013-learning-in-stages.md)). FP-97: a million PPO
  steps on the figure, 6.5 to 8 minutes on 4 cores with numpy PPO (about 26 to 31 minutes of one core).

**Estimated**, not measured:
- **Browser times** are desktop times divided by SIM-5's share: 0.54 for 2D, 0.46 for 3D. They are Node's, not a
  page's (a page shares the machine with drawing and the page's scripts), and only for this processor.
- **Phones** are unknown. FP-62 counted moving bodies on a budget Android phone, not steps a second.
- **The rented machine** is not measured: it needs Samir's account and budget (see below).

## Where each task should train

```
                        browser worker      desktop            rented machine
estimated wall time     < about 1 min       < about 30 min     longer, or many runs at once
PPO (numpy)             small runs          yes                sweeps
the learner's machine   busy, but it's a    busy               free
                        worker: the page
                        keeps drawing
```

| Task | Desktop (measured) | Browser worker (estimated) | Train it in |
|---|---|---|---|
| Balance, CEM (example 15) | about 3 s | about 6 s | **the browser worker** |
| Balance, Q-learning (example 16) | about 4 s | about 7 s | **the browser worker** |
| Lander, CEM (example 17) | about 5 s | about 9 s | **the browser worker** |
| Ball in the cup, CEM (example 28) | about 10 s | about 19 s | **the browser worker** |
| Crawler, one CEM run (SIM-28) | 17 to 22 s | about 31 to 41 s | **the browser worker**, with progress shown |
| Reach3D, CEM (example 19) | about 30 s | about 65 s | **the browser worker**, with progress shown; the desktop when it must be quick |
| SIM-11's four ways, compared (`tools/four_ways.py`) | about 1 min | about 2 min | **the desktop**, or the browser worker with progress shown |
| SIM-21's follow-up, 20 runs of each way (`tools/stages.py --more`) | about 4 min | about 7 min | **the desktop** |
| SIM-28's searches, 5 runs each (preparing only) | 184 s for three ways; 327 s for four | about 6 to 10 min | **the desktop** |
| Crawler, one PPO run (SIM-28, numpy PPO) | about 37 s | about 70 s, if numpy PPO runs in Pyodide as fast (not tried) | **the browser worker**, with progress shown; the desktop when it must be quick |
| SIM-28 entire, PPO included | about 8 min | about 15 min | **the desktop** |
| PPO on the figure, a million steps (FP-97, numpy PPO) | 6.5 to 8 min on 4 cores | about an hour in one worker | **the desktop** for one run; **a rented machine** for a sweep of seeds or settings |
| Anything over about 30 minutes, or many runs in parallel | | | **a rented machine** |

The three lines drawn above are choices, not measurements:
- **About 1 minute for the browser:** a learner who clicks "train" waits for it, so it should finish while they
  watch. Beyond a minute, show progress (the learners' `progress` callback) and make the wait worth it.
- **About 30 minutes for the desktop:** past that, the learner cannot use their own computer comfortably, and a
  run can be lost when the laptop sleeps.
- **PyTorch no longer decides anything:** it is out (FP-ADR-0048). PPO is numpy, and numpy is in Pyodide, so PPO
  could train in the browser worker too. Whether it is as fast there, relative to the desktop, as SIM-5's share
  says was not measured.

## The rented machine: not measured

**Not measured: it needs Samir's account and budget.** An estimate from public prices, assuming one rented vCPU
(a hardware thread) runs our code about as fast as one core of the machine above, which is itself a rented cloud
machine. That assumption is not checked.

| Machine | Cores | Price, on demand | Source |
|---|---|---|---|
| AWS EC2 c7i.xlarge, us-east-1 | 4 vCPUs | about $0.18 an hour | third-party trackers: [DoiT](https://www.doit.com/compute/spot/us-east-1/c7i.xlarge), [Holori](https://calculator.holori.com/aws/ec2/c7i.xlarge/us-east-1), [Vantage](https://instances.vantage.sh/aws/ec2/c7i.xlarge); AWS's own page not checked |
| Hetzner Cloud CCX13, Germany or Finland | 2 dedicated vCPUs | about €0.069 an hour, after Hetzner's June 2026 change | [Hetzner's price-adjustment notice](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/); two versions of it differ slightly |

What that would cost, if the assumption holds:
- **SIM-28 entire** (15 minutes of one core): about $0.05 on the AWS machine, less run in parallel.
- **A sweep of 10 PPO runs on the figure** (10 × about 30 minutes of one core, numpy PPO): about 5 hours of core
  time. On 4 vCPUs, that is about 75 minutes if 4 at once run 4 times as fast, and about $0.25. Two vCPUs share a physical core on
  most such machines, so 4 at once may well not be 4 times faster; that is not measured.

So the computer time is cheap. The real costs are an account, a budget, setting the machine up, and moving
results back. Those are Samir's to judge.

## Recommendation

1. **Default to the browser worker** for learners' examples: every example-sized learner (CEM, Q-learning,
   random search, hill climbing) on a 2D task, and CEM on the 3D arm with progress shown. All are estimated at
   about a minute or less, on a processor like this one.
2. **Use the desktop** for fair comparisons (several runs of several ways), for PPO on the 3D figure, and for
   anything estimated at over about a minute that the learner wants back fast.
3. **Rent a machine** only for sweeps: many seeds or settings of a neural-network learner, or anything over about
   half an hour. Measure it first (steps a second, the parallel speed-up, the real bill) before recommending it
   for anyone but us.

## What would change this

- **Measured in a real page and on phones.** If a page runs at well under Node's speed, or a phone at a tenth,
  the browser's line moves down. That needs the browser checks of FP-62's kind, with steps a second added.
- **numpy PPO measured in Pyodide.** It exists now (FP-ADR-0048); if it runs at SIM-5's share of desktop speed, a
  crawler-sized PPO run fits in the browser's minute or two.
- **A measured rented machine.** That would replace the estimate above.

**In short:** train example-sized learners in the browser worker (estimated at a minute or less), comparisons and
PPO on the 3D figure on the desktop, and only long sweeps on a rented machine. PyTorch is out; numpy PPO could run
in the browser, not yet measured there. The browser numbers are Node's,
estimated from SIM-5's share. The rented machine is not measured; from public prices it would cost cents an hour,
and its real cost is the account and the set-up.
