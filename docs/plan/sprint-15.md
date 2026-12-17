# Sprint 15: lane B: balance three ways, real motors, solids to collide with

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | One 3-hour exploration from hand to controller to training; motors with datasheet limits; solids that collide as convex pieces, with a decision on concave shapes |
| Capacity | 6 points (coordination, 16 Dec: lane B's next three from funground-product's `queue.md`, each its own pull request stacked on the one before) |
| Status | in progress, on branches, each with a pull request for coordination to review |

The portfolio IDs stay for matching: FP-89 is SIM-7, FP-90 is PHY-13, FP-91 is SIM-4. None of the three has a card
in `roadmap/backlog/cards`, so each scope below comes from its `queue.md` row. PHY-8 waits for core's PLT-7.

## Stories

### FP-89 (SIM-7): Balance by hand, then write a controller, then train one (points: 2)

Scope, from the queue row ("Balance by hand, then write a controller, then train one: one 3-hour exploration";
done when "the learner's trained policy balances longer than their hand does"):
1. One sketch with three players on the same cart and pole: you, a PID controller (PHY-14), a trained policy.
2. Every player starts from the same seeds, and the scoreboard compares only the starts both have played.
3. A 3-hour page on the learner ladder, with worked answers measured from the sketch.

**As** a learner who has met environments, controllers and training one at a time, **I want** to try all three on
one problem, **so that** I can see what each one knows and why the trained one wins or does not.

**Acceptance criteria**
- [x] [example 24](../../examples/24_balance_three_ways.py): keys 1, 2, 3 pick who plays; a for the training's lines
- [x] the controller is `control.PID` (FP-88) on the lean, reset each episode; the trained policy is
  `cross_entropy` (example 15) on the same `Balance` environment
- [x] the verdict compares means over the same starts only, and says how many; a tie at the limit is called that
- [x] a kick test tells apart players who both reach the limit (coordination's review)
- [x] the trained policy is tested on starts it never trained on (1, 2, 3, ... against 1000 to 1078)
- [x] [the 3-hour page](../learn/ladder/3_hours_balance.md): predict, play, explain; every number on it is tested

**Status:** done, on its own branch

**Done notes:**
- Measured on starts 1 to 10: the PID with D lasts 16.7 s (500 steps) on all ten, never leaning further than its
  start; P alone lasts 3.9 s on average (2.3 to 5.2 s), swinging wider each time; the trained policy, 12
  generations, lasts 16.7 s on all ten. Its training: 720 episodes, 630 failed.
- Coordination's review: 16.7 s for both is the episode's limit, not a tie. Now said on the page, in the verdict
  ("time cannot tell you apart") and on the scoreboard ("the limit"); and a kick test separates them: on the same
  ten starts, the controller survives a kick of 72 °/s on average, the trained policy 55 °/s.
- Tests: `tests/test_balance_three_ways.py`, 7.
- "In Play" is not here: Play does not exist yet. The sketch is the desktop version; the page says so.
- The hand cannot be tested; the verdict's logic is, with made-up hand results.
