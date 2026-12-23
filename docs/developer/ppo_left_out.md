# PPO is left out for now: a note for the team

**Decision (23 Dec 2026), [FP-ADR-0049](../adr/0049-ppo-is-left-out-for-now-with-an-optional-path.md):** "No PyTorch
dependency for now => no PPO." This page explains why, what PPO measured while it was tried, and what bringing it
back would take. To run PPO yourself, see the learning guide's [optional path](../learn/06_learning.md#optional-ppo-desktop-only-advanced).

Words used here:
- **PPO** (proximal policy optimisation): a learner that trains a small neural network, a little after each batch
  of steps, using every step's reward.
- **Stable-Baselines3** (SB3): a Python library that provides PPO. It is built on **PyTorch**, a large
  neural-network library.
- **An extra**: an optional group of dependencies in `pyproject.toml`, installed with `pip install package[extra]`.
- **CUDA libraries**: the code that runs PyTorch on NVIDIA graphics cards. By default pip installs them with PyTorch,
  even on a machine without such a card.

## Why it is left out

```
  pip install funground-physics          a few MB     what everyone gets; runs in the browser too
  + Stable-Baselines3 + PyTorch          4.2 GB       measured here: 1.2 GB PyTorch, 3.0 GB CUDA libraries
```

- **Size.** One optional learner would cost about a thousand times the package. CI would download it on every run.
- **The browser.** PyTorch does not run in Pyodide, the Python that runs in the browser. Everything else here does.
- **What it bought.** On standing (DD-009) PPO only tied with doing nothing. On the crawler (below) it won clearly,
  at five times the computer time. The built-in learners cover the course.

## What it measured: the crawler (#33, SIM-28, DD-015)

A box drags itself right with a two-joint arm. The score is how far it gets, on 40 starts nobody trained on, each
with its own ground and body. Median distance, in pixels:

```
  PPO      ██████████████████████████████████████  736 px    573 s of computer time
  CEM      ██████████████                          278 px    109 s
  random   ██████████                              201 px    104 s
  by hand  ████                                     80 px      9 s
  ES       ██                                       46 px    105 s
```

- **PPO covered the most on every one of the 40 starts** against CEM, random and ES, and on 39 of 40 against the
  hand-written rhythm.
- **It took about five times CEM's computer time** (573 s against 109 s) for the same number of agent steps.
- **CEM** (cross-entropy method) is a search that keeps the best few policies of each round; **ES** is an evolution
  strategy that extends it; **random** is pure random search. All three are built in and need no PyTorch.

On standing (DD-009, #23): PPO stood 5 of 10 unseen seeds against standing still's 4, and 17 against 15 on 40: a tie.

## What stays, and where

| What | Where | State |
|---|---|---|
| PPO on standing, the `ppo` extra | #23 (`fp-97-ppo`) | unmerged; its branch keeps a small numpy PPO too, if PPO is wanted later without PyTorch |
| The measurements | DD-009 (FP-97, FP-99) and DD-015 | kept as a record, marked "left out for now" |
| The crawler comparison | `tools/search_beside_reward.py` | runs the four built-in ways; PPO only if someone installed SB3 themselves, else it says it skipped it |
| Any dependency on SB3 or PyTorch | `pyproject.toml`, CI, lockfiles | none |

## What bringing PPO back would take

1. **A decision number.** A new decision record that supersedes FP-ADR-0049, with whoever decides PyTorch's place.
2. **The extra.** `ppo = ["stable-baselines3>=2.3"]` in `pyproject.toml`. Pip cannot pick PyTorch's CPU-only build
   from there: that is chosen at install time (below), so the install docs say it.
3. **CI.** A job that installs the extra on one desktop runner, Linux, with CPU-only PyTorch, and runs the PPO tests.
   Every other job skips them. That job alone downloads hundreds of MB each run, so it may belong in the
   once-a-sprint run (S-490) rather than on every pull request.
4. **The install size, said where people install.** About 4.2 GB by default (measured here), much less with
   CPU-only PyTorch. Desktop only, never in the browser.
5. **Tests that skip without it.** `pytest.importorskip("stable_baselines3")`, so the rest of the suite still runs.
