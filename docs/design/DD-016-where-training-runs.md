# DD-016: Where training runs

| | |
|---|---|
| Stories | FP-110 (the portfolio's SIM-29), an explore: a design note only, no code |
| Status | Proposed 17 Dec 2026, from numbers already measured; the rented machine is not measured |
| Builds on | [RESULTS.md](../../RESULTS.md) (SIM-5: steps a second, desktop and Pyodide), [DD-015](DD-015-search-beside-reward-learning.md) (SIM-28: what each learner costs), FP-ADR-0023 (physics in a worker) |

> **PPO is left out for now** (decision, 23 Dec 2026, FP-ADR-0049): nothing in this repository installs PyTorch. The
> PPO rows below apply only to someone who installs it themselves, on the desktop:
> [Optional: PPO](../learn/06_learning.md#optional-ppo-desktop-only-advanced).

## The question

A learner trains an agent. Where should that run?
- **The browser worker:** Pyodide in a web worker, beside the page. Nothing to install, and it is the learner's
  own machine.
- **The desktop:** CPython on the learner's computer. Faster, and it can use PyTorch.
- **A rented machine:** a cloud server paid by the hour. More cores, and the learner's computer stays free.

## What is measured, and what is estimated

**Measured** (one Linux x86-64 cloud machine, Intel Xeon at 2.10 GHz, one core per run):
- SIM-5: Pyodide under Node trains at **54 %** of desktop's speed for 2D (Balance) and **46 %** for 3D (Reach3D).
- SIM-28: on the crawler, one CEM run (about 173,000 agent steps) takes 17 to 22 s on the desktop. One PPO run with
  the same steps takes 85 to 115 s. The whole comparison took 11 minutes with four ways and 15 with five (the
  second run on a busier machine).
- The examples' desktop times, from [the learning guide](../learn/06_learning.md): example 15 about 3 s, 16 about
  4 s, 17 about 5 s, 28 about 10 s, 19 about 30 s. SIM-11's comparison about 1 minute and SIM-21's follow-up about
  4 ([DD-012](DD-012-the-same-task-four-ways.md), [DD-013](DD-013-learning-in-stages.md)). FP-97: a million PPO
  steps on the figure, about 12 minutes.

**Estimated**, not measured:
- **Browser times** are desktop times divided by SIM-5's share: 0.54 for 2D, 0.46 for 3D. They are Node's, not a
  page's (a page shares the machine with drawing and the page's scripts), and only for this processor.
- **Phones** are unknown. FP-62 counted moving bodies on a budget Android phone, not steps a second.
- **The rented machine** is not measured: it needs Samir's account and budget (see below).

## Where each task should train

```
                        browser worker      desktop            rented machine
estimated wall time     < about 1 min       < about 30 min     longer, or many runs at once
needs PyTorch           no                  yes, if needed     yes, if needed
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
| Crawler, one PPO run (SIM-28) | 85 to 115 s | cannot: PyTorch does not run in Pyodide | **the desktop** |
| SIM-28 entire, PPO included | 11 to 15 min | cannot | **the desktop** |
| PPO on the figure, a million steps (FP-97) | about 12 min a run | cannot | **the desktop** for one run; **a rented machine** for a sweep of seeds or settings |
| Anything over about 30 minutes, or many runs in parallel | | | **a rented machine** |

The three lines drawn above are choices, not measurements:
- **About 1 minute for the browser:** a learner who clicks "train" waits for it, so it should finish while they
  watch. Beyond a minute, show progress (the learners' `progress` callback) and make the wait worth it.
- **About 30 minutes for the desktop:** past that, the learner cannot use their own computer comfortably, and a
  run can be lost when the laptop sleeps.
- **PyTorch decides by itself:** PPO and every neural-network learner can't train in the browser. The trained
  policy can still run there if its weights are exported, but that was not tried.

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
- **A sweep of 10 PPO runs on the figure** (10 × 12 minutes of one core): about 2 hours of core time. Run 4 at a
  time on 4 vCPUs, that is about 30 minutes if 4 at once run 4 times as fast, and about $0.10 to $0.20. Two vCPUs share a physical core on
  most such machines, so 4 at once may well not be 4 times faster; that is not measured.

So the computer time is cheap. The real costs are an account, a budget, setting the machine up, and moving
results back. Those are Samir's to judge.

## Recommendation

1. **Default to the browser worker** for learners' examples: every example-sized learner (CEM, Q-learning,
   random search, hill climbing) on a 2D task, and CEM on the 3D arm with progress shown. All are estimated at
   about a minute or less, on a processor like this one.
2. **Use the desktop** for fair comparisons (several runs of several ways), for anything with PyTorch, and for
   anything estimated at over about a minute that the learner wants back fast.
3. **Rent a machine** only for sweeps: many seeds or settings of a neural-network learner, or anything over about
   half an hour. Measure it first (steps a second, the parallel speed-up, the real bill) before recommending it
   for anyone but us.

## What would change this

- **Measured in a real page and on phones.** If a page runs at well under Node's speed, or a phone at a tenth,
  the browser's line moves down. That needs the browser checks of FP-62's kind, with steps a second added.
- **A learner that runs in the browser beyond CEM-sized ones**, for example a small policy-gradient learner in
  plain Python or numpy. That would bring PPO-like tasks into the browser at some speed.
- **A measured rented machine.** That would replace the estimate above.

**In short:** train example-sized learners in the browser worker (estimated at a minute or less), comparisons and
anything with PyTorch on the desktop, and only long sweeps on a rented machine. The browser numbers are Node's,
estimated from SIM-5's share. The rented machine is not measured; from public prices it would cost cents an hour,
and its real cost is the account and the set-up.
