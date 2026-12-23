# Changelog

What changes for someone using funground-physics, newest first. Each entry names its story; the sprint pages in
[docs/plan](docs/plan/README.md) have the detail.

## Unreleased

### Behaviour change

- **The same seed now gives the same 2D episode and the same learned weights on Linux, Windows, macOS and in the browser** (FP-105).
  Angles read back from 2D bodies, the environments' trigonometry, continuous actions (`tanh`) and the learners'
  random draws no longer use the platform's maths library, which rounds the last bit differently on different
  machines. A run may differ from before in its last bits; no result pinned in the tests changed. MuJoCo's 3D runs
  still replay exactly only on the machine that made them ([DD-014](docs/design/DD-014-same-seed-same-result.md)).
- **`cross_entropy` returns what it learned, not a lucky early sample** (FP-96). It now compares on the same seeds:
  each generation re-plays the best so far, and at the end the best and the final mean each play 10 more
  episodes (seeds 1500 to 1509, `check=`) and the better is returned. Training plays a few more episodes, and
  its lines say so. Example 17's lander now lands 19 of 20, not 20; example 19 reaches −106, not −137.
- **3D: `bounce` is now the share of its speed a body keeps, as in 2D** (FP-84). Before, a 3D bounce kept about
  the square root of its value: `bounce=0.6` kept 0.76 of the speed, `bounce=0.3` kept 0.56. Now 0.6 keeps
  0.6, give or take 0.07 at 60 steps a second, so **every 3D scene with a bounce bounces lower than before**:
  - [example 10](examples/10_first_3d_world.py) (balls with `bounce=0.5`);
  - [example 11](examples/11_printed_parts.py) (balls with `bounce=0.3`);
  - the public demo, once it is republished.

  For the old feel, use the square root of the old value: what was `bounce=0.6` is now about `bounce=0.77`.

### Fixed

- Example 15 tests its policy on seeds it never trained on (2000 onwards); before, its "new" episodes were seeds it
  had trained on. The new training lines showed it (FP-86).

### Added

- `examples/controllers/uno_link.py`: `UnoLink`, the stand-in controller's `Link` on core's `uno` module (fg_link 2):
  the lean from an MPU-6050 over I2C (gyroscope at ±500 °/s and accelerometer, through a complementary filter with
  a 0.5 s time constant, run on every reading; poll it faster than the controller decides), the servo angle as
  `SERVO 9 <0-180>`; neither waits. **Needs funground #64** (DEV-26), not merged; its test skips without it. Not tried on a real board (FP-115).
- `funground_physics.stand_in_controller`: a trained stand-in controller as a plain JSON file (weights, units,
  scaling, 30 decisions a second), and `Controller`, which runs it with no physics engine and gives the
  simulation's servo angles bit for bit. `Link` and `tick` are the seam for the board link: neither waits.
  `examples/controllers/stand_in.json` is one trained with the gaps' size drawn per episode too, so it holds on
  the exact stand-in and at the full guessed gaps. Simulation; real hardware not tested
  (FP-114, FP-ADR-0044).
- `ServoStand` and `Gaps` in `funground_physics.learn`: the 3-week outline's one-servo stand-in (a printed body on
  an SG90, on a rocker foot), and the gaps to real hardware as knobs drawn per episode by the seed.
  `tools/servo_stand_gaps.py` trains CEM with the gaps off and on and tests both with them on. Simulation; real
  hardware not tested (FP-113, FP-ADR-0043, DD-017). `Gaps.drawn_scale(0, 1)` draws the gaps' size per episode
  too, for gaps of any size up to the guesses; `--drawn-scale` compares it with always-full.
- The learner ladder for learning agents, [docs/learn/ladder/learning/](docs/learn/ladder/learning/README.md): 30
  minutes, 3 hours and 3 days, with every snippet run by the tests (FP-111).
- An outline of the 3-week rung, a design note: a printed figure kept upright by a servo on an Uno running a
  controller trained in simulation, with what will differ on the table (FP-112).
- `YourEnvironment`, `Score` and `Ends` in `funground_physics.learn`: an environment from a scene function and four
  named parts (what the agent sees, what it can do, how it is scored, when it ends), no subclass; the score's
  sentence must give every number it quotes. Example 28 keeps a ball in a cup (FP-109, FP-ADR-0042).
- `tools/search_beside_reward.py`: one crawling task solved by hand, by random search, by CEM, by an evolution strategy
  and by PPO, compared on unseen grounds with sign tests (FP-107, [DD-015](docs/design/DD-015-search-beside-reward-learning.md)).
  PPO is left out for now (FP-ADR-0049): without Stable-Baselines3 the tool runs the other four ways and says it
  skipped PPO.
- Docs: why PPO is left out and what bringing it back would take ([developer/ppo_left_out.md](docs/developer/ppo_left_out.md));
  the optional path for advanced users, desktop only, with CPU-only PyTorch ([06_learning.md](docs/learn/06_learning.md#optional-ppo-desktop-only-advanced)).
- [RESULTS.md](RESULTS.md): measured numbers, starting with training steps per second on desktop and in Pyodide;
  `tools/steps_per_second.py` and `.mjs` make them (FP-106).
- `tools/same_seed.py` and `tools/same_seed.mjs`: fingerprints of runs on core's Clock, natively and in Pyodide,
  against `tests/same_seed_reference.json`; CI checks every platform (FP-105).
- `tools/stages.py`: learning in stages (a curriculum) against learning the hard stage directly, for the same
  number of episodes, with a printed stage log (FP-104). On a pole kicked 240 °/s, learning directly is better
  (20 runs each, p 0.0042). [DD-013](docs/design/DD-013-learning-in-stages.md).
- `tools/four_ways.py`: balance a pole four ways on the same 40 unseen starts: a model of a person, on-off, PID and
  learned, with doing nothing as a floor (FP-103). PID holds every start and survives the hardest kicks; the
  learner holds every start at a sixth of PID's tuning time. [DD-012](docs/design/DD-012-the-same-task-four-ways.md).
- `tools/body_what_ifs.py`: what-if bodies for a step, one change at a time, each labelled "what-if, not the built
  figure" (FP-102). None lets one scripted step catch half the falls; a 6 cm heel stops the falls instead.
  [DD-011](docs/design/DD-011-what-if-bodies-for-a-step.md) ends with a question for the maintainer.
- `Stand(push_seconds=)`: a push can last longer than SIM-27's 0.1 s (FP-101).
- `tools/scripted_step.py`: a planned scripted recovery step, from the capture point (FP-101). On SIM-27's push 4 it
  stands on 4 of the 27 seeds where standing still falls, and falls on 8 of the 13 where standing still stands. It
  falls short of half; [DD-010](docs/design/DD-010-a-recovery-step.md) says why.
- `tools/step_spike.py`: a first try at a scripted recovery step (FP-100). It catches 1 of the 6 pushes that need
  one; [DD-010](docs/design/DD-010-a-recovery-step.md) plans the cheapest way to a real step.
- `tools/check_sim27.py`: SIM-27's adopted done line, checked: at push 4 the trained policy stands 23 of 40
  against standing still's 13 (sign test 0.011). SIM-27 is done (FP-99).
- `tools/recover_stand.py`: hand-written ankle-then-hip recovery controllers for the stand-in (FP-98). At push 5
  none beats standing still: a push along its feet needs a step ([DD-009](docs/design/DD-009-learn-to-stand.md)).
- `stand_in(heel=...)` and `Stand(heel=...)`: a longer heel, a stated change to the figure that its lines name
  (FP-95). With 6 cm, standing still survives the training push on 10 of 10 seeds
  ([DD-009](docs/design/DD-009-learn-to-stand.md)).
- `Stand(shaped=True)`: a reward that pays less for lean and lean speed, and says so (FP-95). Measured in
  [DD-009](docs/design/DD-009-learn-to-stand.md): no gain, because the learner never uses it.
- `Stand(knees=True)`: the crouch as a fifth action (FP-95). Measured in
  [DD-009](docs/design/DD-009-learn-to-stand.md): no reliable gain; still not 9 of 10.
- `learn.Stand`: the stand-in figure, pushed three times, keeps its balance with its ankles and hips; a first
  attempt at learning it, measured in [DD-009](docs/design/DD-009-learn-to-stand.md): 7 of 10, not yet 9 (FP-94).
- A servo at every joint of a figure: `Figure(world, rig, servos=MG996R)`, `figure.pose({...})`, and a stand-in
  `Timeline` of poses ([example 27](examples/27_figure_servos.py), FP-93).
- A figure in 3D physics: `Figure(world, rig)` makes each bone a body and each joint a hinge with its limits,
  from a small rig interface; `stand_in()` is a two-legged robot built in code until the animation tools make rigs
  ([example 26](examples/26_figure_falls.py), FP-92).
- Convex pieces made once, used everywhere: `three.save_pieces(...)` and `three.load_pieces(...)`, so CoACD's
  pieces from a desktop collide the same in the browser. The concave-shape bake-off and its decision: DD-008,
  FP-ADR-0038 (FP-91).
- Motors and servos with real limits: `world.servo(...)` and `world.motor(...)` in 2D and 3D, with a datasheet's
  stall torque, top speed and travel (SG90 and MG996R included); an overloaded servo stalls and says so
  ([example 25](examples/25_servos.py), FP-90).
- A second 3-hour path on the learner ladder: balance a pole by hand, with a PID controller, then trained, all on
  the same starts ([example 24](examples/24_balance_three_ways.py), FP-89).
- Controllers: `funground_physics.control` has on-off, proportional and PID, each keeping its error step by
  step; `world.on_step` runs your code before every fixed step; [example 23](examples/23_controllers.py) plots
  the three (FP-88).
- A learning environment can run on core's simulation clock: `env.join(clock, policy, seed)`; it publishes each
  agent step's observation, never blended (FP-87).
- Every training run says its reward, its tries, its seed, the seeds its episodes used, and how episodes failed:
  `policy.training.lines()` (FP-86). The player shows the episode's seed.
- A 2D or 3D world can join core's simulation clock as a domain: `world.join(clock)` (FP-85).
- 3D `world.assumptions()` says how touching bodies share friction (the larger) and bounce (the smaller), how
  exact a bounce is at the world's step size, and that there is no air (FP-84).
- 2D `world.assumptions()` says how touching bodies share friction (√(a × b)) and bounce (the larger), that a
  hit slower than 1 m/s does not bounce, and that there is no air (FP-83).
- The learner ladder: the 30-minute rung (FP-82, example 21) and the 3-hour rung (FP-83, example 22).
- `body.balance_point` and `world.tilt_table(body)` for the cup project's Day 2 (FP-81).
- The honest model: labels, `world.assumptions()`, `world.problems()` and `world.on_problem` (FP-78 to FP-80).
- `world.time` is steps × step size; `world.dropped_seconds` (FP-77).
