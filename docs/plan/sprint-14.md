# Sprint 14: lane B: learning, said honestly and on the core clock

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Training runs say what they rest on; environments step on core's clock; a controller toolkit for the desktop |
| Capacity | 6 points (coordination, 16 Dec: Samir's "keep the builders busy", lane B stories SIM-10, SIM-1 and PHY-14 from funground-product's groomed backlog) |
| Status | done, on branches, each with a pull request for coordination to review |

The portfolio IDs stay for matching: FP-86 is SIM-10, FP-87 is SIM-1, FP-88 is PHY-14 (desktop first).

## Stories

### FP-86 (SIM-10): Honest lines for learning (points: 2)

**As** a learner training an agent, **I want** every training run to say its reward, how many tries it took,
its seed and when it failed, **so that** I know what the trained agent rests on, and can repeat or question it.

**Acceptance criteria**
- [x] every learner (`random_search`, `hill_climb`, `cross_entropy`, `q_learning`) gives what it returns a
  `training` record, whose `lines()` are honest-model lines (core's ADR-P3 shape):
  - the reward (`simplified`: a stand-in for what we want);
  - the tries: episodes, steps, simulated seconds;
  - the seed, and that the same seed gives the same run (or that there was none);
  - the seeds its episodes used (`simplified`: it is tested only on those starts);
  - when it fails: how many episodes ended early and why, the shortest, how many ran to the end; or that none can
- [x] each built-in environment says its reward and its failure in a sentence, with every number traced
- [x] an environment that does not describe itself says so
- [x] the lines keep the settings it trained with (example 19 changes `max_steps` after training)
- [x] the player shows the episode's seed
- [x] the training examples (15, 16, 17, 19) and `python -m funground_physics.learn` print the lines

**Design:** none needed (a record on what learners return; no change to the environment contract) · **ADRs:**
— · **Status:** done

**Done notes:**
- The lines found a mistake at once: example 15 tested its policy "on 5 new episodes" with seeds 1000 to 1004,
  which `cross_entropy` had trained on. It now tests on 2000 onwards.
- Balance, 12 generations of `cross_entropy`: 720 episodes, 73383 steps, 2446 simulated seconds; 24 seeds from
  1000 to 1078; 630 failed, the shortest after 10 steps, and 90 ran all 500.
- Card: funground-product `roadmap/backlog/cards/SIM-10.md` (branch `claude/portfolio-backlog`, aef79c9).

### FP-87 (SIM-1): One environment contract on the core clock (points: 2)

There is no card for SIM-1 in funground-product's `roadmap/backlog/cards`. Scope, from its line in `queue.md`
and coordination's message:
1. An `Environment` runs on core's `Clock` as a domain: reset, step, observe, act, reward, in one contract.
2. Physics' environment tests pass on it.
3. Observations never blend (ADR-P2).

**As** Play running a learning scene, **I want** an environment to step with the scene's one clock, **so that**
training and watching use the same steps, at any frame rate.

**Acceptance criteria**
- [x] `env.join(clock, policy, seed)`: one physics step per clock step; an agent step every `frame_skip`; episodes
  follow one another with seed + 1
- [x] `step(action)` and the clock run one path: every built-in environment gives the same episodes either way
- [x] `publish()` gives the agent step's observation: never a drawing blend, never mid agent step
- [x] while joined, `step()` refuses and `reset()` follows the clock; a step size that differs is refused
- [x] tested against core's own `Clock` (PR #40) and a stand-in

**Design:** [FP-ADR-0036](../adr/0036-an-environment-on-cores-clock.md) · **Status:** done, waits for funground
PR #40

**Done notes:**
- With PR #40's code at f90a9cb on the path: `tests/test_env_on_clock.py` 21 of 21, and the whole suite 305
  passed, 2 skipped. Without it (CI today): 287 passed, 20 skipped.
- The environment is the domain, not its world: a fresh world each episode is what makes a seed repeatable, and
  core's clock cannot remove a domain.
- Not here: the player still keeps its own accumulator; it moves with Play's scene runner.

### FP-88 (PHY-14, desktop first): A controller toolkit (points: 2)

There is no card for PHY-14 in funground-product's `roadmap/backlog/cards`; its `queue.md` line is "A controller
toolkit: on-off, proportional, PID, with the error plotted", after PHY-18 (the shared plot panel). Scope:
1. On-off, proportional and PID controllers that a learner calls once per physics step, each recording its error.
2. A hook, `world.on_step`, that runs before every fixed step, so control is the same at any frame rate.
3. A desktop example that plots the three errors; the shared plot panel (PHY-18, STU-16) replaces its chart later.

**As** a learner who has balanced a block by hand, **I want** to write the rule that does it for me and watch its
error, **so that** I can see why on-off swings, proportional falls short and PID gets there.

**Acceptance criteria**
- [x] `funground_physics.control`: `OnOff` (with a band, so it does not chatter), `Proportional`, `PID`
  (derivative on the measurement, no wind-up at the limits); every call is kept as a `Reading`
- [x] `summary()`: overshoot, the error left at the end, and when it settled (or that it never did)
- [x] `world.on_step(world)` runs before each fixed step, in 2D and 3D; thrust given there acts for that step only
- [x] the same controller gives the same result at 30, 60 and 144 frames a second
- [x] [example 23](../../examples/23_controllers.py): three blocks lifted to 2 m, the three errors plotted over time

**Status:** done, on its own branch

**Done notes:**
- Measured (example 23, 60 steps a second): on-off never settles, it swings round the target; proportional settles
  in 3.9 s but stops 0.49 m short, which is g / kp = 9.8 / 20 (tested within 1%); PID settles in 3.2 s, about 5%
  over on the way, with 0.00 m left.
- Tests: `tests/test_control.py`, 12. The whole suite: 300 passed, 20 skipped without core's clock.
- Not here: the browser, and the shared plot panel; SIM-7 (by hand, then a controller, then trained) builds on this.
