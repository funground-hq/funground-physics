# The learner ladder: learning agents

Three rungs, each with something you make and a way to know you have done it. Each builds on the one before, and
every step goes **predict, run, compare**: write your guess first, then run, then explain the difference.

| Rung | You | You have done it when | Start here |
|---|---|---|---|
| [30 minutes](30_minutes.md) | balance a pole by hand, then with a switch (on-off) | your time, the switch's and doing nothing's, side by side, and why the switch falls | example 24 |
| [3 hours](3_hours.md) | a controller (PID) against a learner, scored two ways; then your own environment, the ball in the cup | a table of time held and hardest kick for both, and your environment's score before and after training | example 24, then example 28 |
| [3 days](3_days.md) | the crawler five ways; learning in stages against directly; where to train | which way crawls furthest and at what cost; why one run is not a comparison; where you would train each task | `tools/` |
| [3 weeks (outline)](3_weeks_outline.md) | *a design note, not a page yet:* a printed figure kept upright by a servo, driven by an Uno running a controller you trained | the real figure stands, and you can say by how much it differs from the simulation, and why | — |

Every snippet on these pages is run by the tests (`tests/test_ladder_learning.py`), and what the pages say it
prints is what it prints, except where a page says yours will differ (a computer's speed).

Each page has **How true is it?** boxes: what the simulation, the test or the score leaves out.

This is the desktop path, for a computer with Python. It moves into FunGround's Play when Play exists.

**In short:** 30 minutes to feel the problem, 3 hours to score it properly and make your own task, 3 days to
compare five ways fairly and decide where training belongs.
