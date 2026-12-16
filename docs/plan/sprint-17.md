# Sprint 17: lane B: learn to stand, the rest (FP-95)

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Take DD-009's cheapest one or two steps towards "9 of 10 seeds upright", measuring each before and after |
| Capacity | 3 points (coordination, 16 Dec: "take DD-009's cheapest one or two steps, each as its own PR stacked on #17"; stop after two unless one meets the done criterion) |
| Status | in progress, on branches |

FP-95 is the rest of SIM-27: its done criterion, "a trained policy keeps the figure upright for 10 s under three
pushes on 9 of 10 seeds". Every step reports push 4 on unseen seeds 1 to 10, before and after, whatever the result.

## Stories

### FP-95 (SIM-27, the rest): Learn to stand on 9 of 10 seeds (points: 3)

**As** a learner, **I want** to see what it takes to train a figure that keeps its balance, **so that** I know
which changes matter: the learner, what it can move, or the figure.

**Steps, each its own pull request**
- [x] Step 1: score on 10 episodes, not 3. Before 7, 7, 4; after 7, 7, 4: **no gain**. It found why: every fall
  is backwards, over the heel, after a push rocks the figure ([DD-009](../design/DD-009-learn-to-stand.md))
- [ ] Step 2: the knees as a fifth action

**Design:** [DD-009](../design/DD-009-learn-to-stand.md) · **Status:** in progress
