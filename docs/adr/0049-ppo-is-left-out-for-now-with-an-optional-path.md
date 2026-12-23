# FP-ADR-0049: PPO is left out for now; an optional path for advanced users, desktop only

| | |
|---|---|
| Status | Accepted (decision, 23 Dec 2026); on branch `fp-98-recovery-controller` (#24) |
| Date | 2026-12-23 |
| Sprint | 18 |
| Story / design | FP-97 (#23, unmerged); [DD-009](../design/DD-009-learn-to-stand.md), DD-015 (#33) |

**Context.**
- #23 trained PPO, a neural-network learner, with Stable-Baselines3 through a `ppo` extra. That brought PyTorch:
  4.2 GB here, with its CUDA libraries. Neither runs in the browser.
- The decision, 23 Dec: "No PyTorch dependency for now => no PPO. Please document for us as well as advanced users
  the optional path to PPO."
- The branches stacked on #23 (#24 to #40) carried its code. The merge gate refuses a `ppo` extra.

**Decision.**
- **No PPO in the repository for now.** There is no `ppo` extra, no PyTorch or Stable-Baselines3 in any dependency
  list, in CI or in a lockfile, and no PPO training tool. The built-in learners (random search, CEM, Q-learning,
  plain Python) are what the package, its tests and its exported controller rely on.
- **#23 stays unmerged.** The branches after it no longer carry its code. Its measurements stay in DD-009 as a
  record of what was measured, marked as left out.
- **One tool may try PPO when it is there.** `tools/search_beside_reward.py` (#33) compares four built-in ways and
  PPO. Without Stable-Baselines3 it runs the four and skips PPO, saying how to install it. It never installs anything.
- **The optional path is written down.** For advanced users, in the learning guide: how to install Stable-Baselines3
  and PyTorch themselves (CPU-only PyTorch is much smaller), desktop only. For the team, in the developer docs: why
  PPO is out, what it measured and what bringing it back would take.

**Consequences.**
- Installing the package stays small. Nothing in the repository downloads gigabytes.
- The crawler comparison's PPO row (736 px against CEM's 278) can be reproduced only by someone who installs
  Stable-Baselines3 themselves.
- Bringing PPO back needs a new decision record superseding this one, then: the extra, a CI job that installs it
  (desktop only, or skipped), and the install size said where people install.

**Alternatives.**
- **The `ppo` extra, optional**: what #23 did. Out: no PyTorch dependency, even an optional one, for now.
- **A small PPO in numpy, no PyTorch**: built on #23 on 17 Dec (`tools/_ppo.py`), and it measured the same
  conclusions. It is still PPO, so it is out with the rest. It stays on #23's branch if PPO is wanted later
  without PyTorch.
