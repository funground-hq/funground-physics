# Sprint 17: lane B: learn to stand, the rest (FP-95)

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Take DD-009's cheapest one or two steps towards "9 of 10 seeds upright", measuring each before and after |
| Capacity | 3 points (coordination, 16 Dec: "take DD-009's cheapest one or two steps, each as its own PR stacked on #17"; then the next two, the reward and the heel, on #19; then stop) |
| Status | in progress, on branches; the done criterion is not met |

FP-95 is the rest of SIM-27: its done criterion, "a trained policy keeps the figure upright for 10 s under three
pushes on 9 of 10 seeds". Every step reports push 4 on unseen seeds 1 to 10, before and after, whatever the result.

## Stories

### FP-95 (SIM-27, the rest): Learn to stand on 9 of 10 seeds (points: 3)

**As** a learner, **I want** to see what it takes to train a figure that keeps its balance, **so that** I know
which changes matter: the learner, what it can move, or the figure.

**Steps, each its own pull request**
- [x] Step 1: score on 10 episodes, not 3. Before 7, 7, 4; after 7, 7, 4: **no gain**. It found why: every fall
  is backwards, over the heel, after a push rocks the figure ([DD-009](../design/DD-009-learn-to-stand.md))
- [x] Step 2: the knees as a fifth action, `Stand(knees=True)`. Before 7, 7, 4; after 6, 3, 8 (3 episodes) and
  6, 4, 8 (10 episodes): **no reliable gain**; one run reaches 8
- [x] Step 3: shape the reward, `Stand(shaped=True)`. Before 7, 7, 4; after 7, 7, 4 (with knees 6, 3, 8): **no
  gain**. CEM returns a generation-0 sample whatever the reward is, and its average gets worse as it goes
- [ ] Step 4: a longer heel (a stated change to the figure)
- [ ] 9 of 10 unseen seeds upright

**Design:** [DD-009](../design/DD-009-learn-to-stand.md) · **Status:** in progress

**Done notes:**
- Tests: `tests/test_stand.py`, 8 (the crouch action; the shaped reward line).
