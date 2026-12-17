# FP-ADR-0048: Learning code is numpy only; PyTorch and Stable-Baselines3 stay out

| | |
|---|---|
| Status | Proposed; on branch `fp-97-ppo` (#23) |
| Date | 2026-12-17 |
| Sprint | 18 |
| Story / design | FP-97 (the backlog's FP-54); Samir's answer to Q-P1, 17 Dec 2026: "Keep PyTorch out." |

**Context.**
- #23 first trained PPO with Stable-Baselines3 through a `ppo` extra. That brought PyTorch: 4.2 GB here, with its
  CUDA libraries. Neither runs in Pyodide.
- Q-P1 asked Samir whether the project takes that dependency. His answer, 17 Dec: "Keep PyTorch out."
- The questions PPO answered still matter: whether reward learning beats a search (DD-015), and whether a neural
  network stands where a linear policy did not (DD-009).

**Decision.**
- **No PyTorch and no Stable-Baselines3 anywhere**: not in `pyproject.toml`, not in an extra, not in CI and not in a
  lockfile. The `ppo` extra is gone.
- **PPO is written in numpy**, in `tools/_ppo.py`, about 200 lines, for the tools that need it. It is not part of the
  library: the library's learners stay plain Python (FP-ADR-0014).
- It keeps Stable-Baselines3's PPO settings, which the first runs used: two layers of 64 (tanh) for the policy and
  for the value, orthogonal starting weights, 1024 steps a copy, mini-batches of 256, 10 passes, Adam at 0.0003,
  GAE with 0.95, a clip of 0.2, gradients cut at 0.5. Copies of the environment step in worker processes, as
  `SubprocVecEnv` did.
- **Every PPO number is measured again with it**, and each document says so. The Stable-Baselines3 numbers stay in
  the record as what was first measured, marked as such.
- Simpler searches (random search, CEM, ES) stay as they were: plain Python in the library.

**Consequences.**
- `pip install funground-physics[three]` (numpy and MuJoCo) is enough for every tool. Nothing in the repository
  downloads gigabytes.
- numpy runs in Pyodide, so PPO could train in the browser too: slowly, and not measured yet.
- A tested, maintained library is swapped for our own code. `tests/test_ppo.py` checks the network's gradients
  against small nudges and that PPO learns a small task, the same each run. It does not prove the code matches
  Stable-Baselines3 bit for bit; the results are compared instead (DD-009, DD-015).
- A learner who wants Stable-Baselines3 can still use `env.as_gymnasium()` (FP-ADR-0016) in their own install; the
  repository just does not depend on it.

**Alternatives.**
- **Keep the `ppo` extra, optional**: what #23 did. Out, by Samir's answer.
- **Search only (CEM or random search), no PPO**: enough for the one-servo stand-in, but it would drop the question
  DD-015 answers (search beside reward learning). A small numpy PPO keeps it.
- **A numpy port of a whole RL library**: more code than the question needs.
