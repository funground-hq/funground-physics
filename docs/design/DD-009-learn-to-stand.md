# DD-009: Learn to stand: a first measured attempt

| | |
|---|---|
| Stories | FP-94 (the portfolio's SIM-27, an explore story) |
| Status | First attempt, measured 16 Dec 2026. **Not done**: the target is 9 of 10 unseen pushes survived; the best run here survives 7 |
| Builds on | [FP-ADR-0039](../adr/0039-a-figure-is-built-from-a-small-rig-interface.md) (the figure), [FP-ADR-0040](../adr/0040-a-figures-servos-are-mounted-to-fit-its-joints.md) (its servos), [DD-008](DD-008-concave-shapes-bake-off.md) for the style |

## The question

The stand-in figure (FP-92) has a servo at every joint (FP-93). Can an agent learn to keep it standing when it is
pushed, with the learners this package already has? And what would it take to reach "9 of 10"?

## The environment: `learn.Stand`

```
        push ──▶  ┌───┐         the torso: the agent sees how it leans, and how fast
   (at 2, 5, 8 s, │   │
    0.1 s each,   └─┬─┘
    a direction   hip ●  ◀── hip pitch, hip roll     the agent sets four offsets, each up to 20°
    each seed       │                                from straight; both legs get the same ones
    chooses)      knee ●     (held straight)
                    │
                ankle ●  ◀── ankle pitch, ankle roll
                 ▀▀▀▀▀▀▀
```

| | |
|---|---|
| Observation (10 numbers) | lean forward and sideways (÷ 30°), how fast each changes (÷ 100°/s), the torso's speed forward and sideways (m/s), the four offsets it set last |
| Action (4 numbers, −1 to 1) | ankle pitch, ankle roll, hip pitch, hip roll; × 20° |
| Reward | +1 for every step it stays up |
| Ends | the torso leans past 45° or sinks below 20 cm; or after 300 steps (10 s) |
| Push | the torso is pushed sideways at `push` m/s² for 0.1 s: a kick of `push` ÷ 10 m/s |

Why so few actions? A **linear policy** (each action is a weighted sum of the observations: 10 × 4 weights plus 4)
has 44 numbers to find with 4 actions; with all ten joints it would have 110, and the knees add nothing to
balancing while the legs stay straight. Both legs get the same offsets for the same reason.

## What it measured

Each policy plays seeds 1 to 10: ten sets of push directions it never trained on (training uses seeds from 1000).
"Upright" counts the episodes it survived all 10 s.

The **cross-entropy method** (CEM): try 24 random sets of weights near a guess, keep the best 6, move the guess to
their average, and repeat, here 12 times (12 **generations**), each set scored on 3 episodes. Trained at push 4.

| Upright, out of 10 | push 3 | push 4 (trained on) | push 5 | push 6 |
|---|---|---|---|---|
| standing still (all offsets 0) | 10 | 3 | 2 | 0 |
| hand rule: tilt the ankles against the lean | 10 | 5 | 2 | 0 |
| CEM, spread 0.2, seed 0 (48 s to train) | 10 | **7** | 1 | 0 |
| CEM, spread 0.2, seed 1 (59 s) | 10 | **7** | 0 | 0 |
| CEM, spread 0.2, seed 2 (59 s) | 6 | **4** | 0 | 0 |
| CEM, spread 0.1, seed 0 (100 s) | 10 | 6 | 1 | 0 |
| CEM, spread 1.0, seed 0 | 0 | 0 | 0 | 0 |

**Spread** is how far from the guess the first sets of weights are drawn. The hand rule sets the ankle offsets to
minus the lean observation: leaning 30° forward tilts the ankles 20° back.

Reproduce: `python tools/train_stand.py SPREAD SEED` (about a minute).

## What it means

1. **The learner beats doing nothing, and sometimes beats the hand rule**: 7 of 10 against 3 and 5, twice. Seed 2
   learned worse than the hand rule, and worse than standing still at push 3. One run is not a result: three runs
   give 7, 7 and 4.
2. **Spread 1.0 never learned.** Weights that far from zero throw the legs about at once: all 864 training
   episodes fell, so every set of weights scored about the same and there was nothing to choose between. Small
   spreads start near "stand still", which already survives a third of the pushes, and improve from there.
3. **It learns only the push it trains on.** No policy survives push 6 (a kick of 0.6 m/s). With straight legs
   and ankles that tilt 20° at most, the feet cannot catch a big push: a person would take a step, and a step is a
   sequence of moves a linear policy cannot make.
4. **Choosing the best on 3 episodes is noisy.** CEM keeps the single best set of weights it saw, scored on 3
   pushes; a lucky 3 can win. That is the likeliest reason seed 2 did badly.

## What would it take to reach 9 of 10

In order of cost, each to be measured before the next:

- **Score on more episodes** (10, not 3) and keep the best mean of the last generations, not the luckiest single
  set: cheap, and it attacks point 4.
- **Let the knees bend**: a slight crouch lowers the torso and gives the ankles more to work with; one more action.
- **Each leg its own offsets**: 8 actions; a sideways push needs one leg longer than the other.
- **A learner with memory or steps**: a small neural network trained with PPO (proximal policy optimisation, the
  usual method for robots), which can learn to take a step. This needs a dependency the package does not have and
  much longer training: a story of its own (backlog FP-54 already plans a Stable-Baselines3 learner).

## What is not claimed

- The servos are FP-90's MG996R figures, labelled typical: not yet checked against a datasheet file.
- The figure is the stand-in (0.97 kg, masses given in code), not a measured robot.
- 10 test seeds is small: 7 of 10 could be 5 or 9 on another ten.

## FP-95, step 1: score on more episodes (measured 16 Dec 2026)

DD-009's cheapest step: score every set of weights on 10 episodes, not 3, so a lucky 3 cannot win.

| Upright at push 4, seeds 1 to 10 | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| CEM, 3 episodes (above) | 7 | 7 | 4 |
| CEM, 10 episodes (140 to 156 s to train) | 7 | 7 | 4 |
| CEM, 10 episodes: the final average, not the best set | 3 | 4 | 4 |
| CEM, 3 episodes: the best of 7 candidates, chosen on 20 other seeds (500 to 519) | 7 | 7 | 5 |

**No gain.** Looking inside the runs shows why: the sets of weights that test best were found in the **first
generation**, close to "stand still"; the later generations, the ones CEM learned its way to, stand no better and
often worse. On seeds 500 to 519, the average of the last generation stands 0 to 8 of 20, where standing still
stands 6 and the hand rule 9. The search is not climbing: more careful scoring cannot fix that.

### Why it falls: one shape of fall

Standing still on seeds 1 to 20, every fall is the same: **backwards**, 45° to 53°, never sideways, whatever the
push's direction. One run step by step (seed 2, pushed forward at 2 s):

```
  t (s)   2.0   2.2   2.27   2.4   2.47   2.6   2.8   3.0    3.2
  lean    0°    +8°   +9°    +4°   −2°    −9°   −15°  −21°   −41°  → down
          pushed onto its toes ─┘   falls back ─┘  past its heel, and over
  every joint angle: 0.0° all the way: the servos hold; the figure rocks as one stiff block
```

- The two feet side by side make it **wide sideways**, so it never falls that way.
- Front to back, the balance point is **6 cm behind the toe but only 4 cm in front of the heel**: tipping over the
  heel takes 13° of lean, over the toe 19°. A push forward rocks it onto its toes, and the swing back carries it over
  the heel.
- So the job is not to resist the push, it is to **stop the swing back**: a move that needs the right timing, which
  a linear policy finding its way through mostly-falling episodes does not find.

A fixed crouch (hips and ankles bent d°, knees 2d°) helps a little, seeds 500 to 519, push 4:

| crouch | 0° | 10° | 20° | 30° |
|---|---|---|---|---|
| standing still | 6 | 6 | 10 | 10 |
| hand rule | 9 | 9 | 10 | 0 |

That is step 2's question: with the knees as a fifth action, does training find more?

## FP-95, step 2: the knees as a fifth action (measured 16 Dec 2026)

`Stand(knees=True)` adds a fifth action, the **crouch**: hips and ankles bend d°, knees 2d°, so the torso stays
upright and only drops. An action of a gives d = 15° × (a + 1), from 0° to 30°; an action of 0, standing still, is a
15° crouch.

| Upright at push 4, seeds 1 to 10 | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| before: four actions, CEM, 3 episodes | 7 | 7 | 4 |
| standing still, with knees (a 15° crouch) | 5 | 5 | 5 |
| CEM with knees, 3 episodes (34 to 41 s) | 6 | 3 | **8** |
| CEM with knees, 10 episodes (126 to 170 s) | 6 | 4 | **8** |

**No reliable gain.** Six runs average 5.8 of 10 against 6.0 before; one run reaches 8, still short of 9, and
another falls to 3. Crouching makes standing still better (3 → 5) but gives the learner nothing it can climb.

## Where FP-95 stands after two steps

Neither step met 9 of 10. The two together point at **the reward**, not the learner's care or what it can move:

```
   reward today: +1 a step until it falls
   ───────────────────────────────────────────────────────────────▶ time
   push ─┐   rocks forward, swings back, ......... over the heel ✗
         2 s                                       2.5 to 3.3 s
   every policy near "stand still" earns about the same until the fall, and nearly all fall:
   the learner is told only *when* it fell, never *how close* it came
```

The next steps, cheapest first, for whoever picks FP-95 up again:

1. **Shape the reward**: take away a little for lean and for the speed of the lean every step, so a policy that
   damps the swing back scores better before it ever survives. Cheap; it changes what the agent learns, so the
   reward line must say so.
2. **A longer heel**: the stand-in's foot sits 4 cm behind the balance point and 6 cm in front. That is a change to
   the figure, not to learning; measured alone it would show how much is the foot.
3. **A neural network with PPO** (backlog FP-54): only once 1 and 2 are measured.

## FP-95, step 3: shape the reward (measured 16 Dec 2026)

`Stand(shaped=True)`: each step pays 1, less up to 0.5 for lean (all of it at 45°) and up to 0.5 for lean speed
(all of it at 200°/s). Its reward line says it is shaped. Tests still count only who stays up all 10 s.

| Upright at push 4, seeds 1 to 10 | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| CEM's returned policy, plain reward | 7 | 7 | 4 |
| CEM's returned policy, shaped | 7 | 7 | 4 |
| CEM's returned policy, shaped, with knees | 6 | 3 | 8 |
| the last generation's average weights, plain reward | 0 | 1 | 2 |
| the last generation's average weights, shaped | 0 | 0 | 1 |

**No gain, and the reason is the learner, not the reward.**

- `cross_entropy` returns the single best set it ever scored. Each generation is scored on different seeds
  (1000 + 7g), and none ever beats the lucky score of generation 0 (shaped, seed 0: 241.8 at generation 0, and
  still 241.8 after 12). So the policy it returns is a generation-0 sample, the same one whatever the reward is.
- The average it learns its way to gets **worse** as it goes: on seeds 500 to 519 it stands 5 to 8 of 20 at
  generation 3, and 0 to 5 at generation 12, shaped or not.

So a better-shaped signal is wasted on this search. What would use it:
- a learner that compares sets on the **same** seeds across generations, and keeps the average when it tests
  better than the best single set;
- or one that learns from every step rather than whole episodes: PPO (see below).

## FP-95, step 4: a longer heel (measured 16 Dec 2026)

**A change to the figure, not to the learner.** `stand_in(heel=0.06)` makes each foot reach 6 cm behind the
ankle instead of 4 cm (the toe still reaches 6 cm; the foot's mass stays 0.05 kg). The figure's lines say so:
"a stated change to the figure: each heel reaches 6 cm behind the ankle, not 4 cm". `Stand(heel=0.06)` uses it.

| Upright, seeds 1 to 10 | push 4 | push 5 | push 6 |
|---|---|---|---|
| **4 cm heel** (as built): standing still | 3 | 2 | 0 |
| 4 cm heel: CEM, three runs | 7, 7, 4 | 1, 0, 0 | 0 |
| **6 cm heel**: standing still | **10** | 4 | 0 |
| 6 cm heel: hand rule | 10 | 4 | 0 |
| 6 cm heel: CEM, three runs | **10, 10, 9** | 3, 5, 1 | 0 |
| **8 cm heel**: standing still | 10 | 8 | 2 |
| 8 cm heel: CEM, three runs | 10, 10, 8 | 7, 3, 4 | 0 |

**"9 of 10" is met on paper and not in substance.** With a 6 cm heel all three trained runs pass, but standing
still passes too, on all 10. The foot did it, not the learning: at push 5, where standing still falls on 6 of 10,
the trained policies do no better (3, 5, 1 against 4), and with an 8 cm heel they do worse (7, 3, 4 against 8).

What the four steps show together:

```
   what changed            push 4, upright of 10 (three runs)     who did it
   ─────────────────────   ───────────────────────────────────    ─────────────
   nothing (#17)           7  7  4     still: 3                    luck near "stand still"
   10 episodes (#18)       7  7  4                                 –
   knees (#19)             6  3  8     still: 5                    –
   shaped reward (#20)     7  7  4                                 –
   6 cm heel (this)       10 10  9     still: 10                   the foot
```

So SIM-27's done criterion, as written, can be met by the figure alone. A test that asks something of the
learner would be: **on a push that standing still fails, the trained policy stands where standing still falls**,
e.g. the 6 cm heel at push 5 (standing still: 4 of 10). No learner here does that yet.

## Proposal: PPO, for FP-54 (not built)

**PPO** (proximal policy optimisation) trains a small neural network from every step, not only from whole
episodes: after each batch of episodes it nudges the network towards the actions that did better than expected,
and no further than a set limit per batch, so it does not throw away what it had.

Why it fits what we found:
- CEM's trouble is choosing between whole episodes that nearly all end the same way. PPO scores each **step** by
  what followed it, so it can use the shaped reward (step 3), which CEM wasted.
- A network can learn timing (damp the swing back, then let go), which one linear sum of the observations cannot.

What it would take:

| | |
|---|---|
| Dependency | Stable-Baselines3 and PyTorch, on desktop only: neither runs in Pyodide, so in the browser the trained network would run as plain Python weights, as `LinearPolicy` does today |
| Where | `learn/_gym.py` already wraps any environment for Gymnasium, so `Stand` plugs in as it is |
| Cost | a guess, to be measured: 10⁵ to 10⁶ steps, minutes to an hour on a laptop CPU, against about a minute for CEM |
| Test | the one above: 6 cm heel, push 5, unseen seeds 1 to 10; better than standing still's 4, or it has not learned |
| Risk | new heavy dependencies for the desktop extra; FP-ADR-0014 keeps numpy out of the core, so it stays an extra |

Recommendation: do FP-54 with this test as its done criterion, and change SIM-27's done line to ask the learner to
beat standing still.

## FP-96: the learner fixed, and the table again (measured 16 Dec 2026)

Step 3 found that `cross_entropy` kept a lucky generation-0 sample. FP-96 fixes it for every learner using it:
each generation plays the best so far again on its own seeds, and at the end the best and the final mean each play
10 episodes from seed 1500; the better is returned.

| Upright, seeds 1 to 10 (three runs) | before the fix | after the fix |
|---|---|---|
| 4 cm heel, push 4 | 7, 7, 4 | 7, 3, 2 |
| 6 cm heel, push 4 | 10, 10, 9 | 10, 5, 8 |
| 6 cm heel, push 5 | 3, 5, 1 | 3, 0, 3 |
| standing still: 4 cm push 4 / 6 cm push 4 / 6 cm push 5 | 3 / 10 / 4 | the same |

**The earlier "trained" numbers were mostly the lucky sample**: a set near "stand still", chosen on 3 episodes.
A fair learner returns what CEM actually learns here, and on this task that is worse than standing still. So, with a
fair learner, step 4's "9 of 10" is not met even on paper (10, 5, 8). Nothing in this design note's conclusion
changes: a linear policy found by CEM does not learn to stand; the foot matters more than the learning.

## FP-97: PPO, measured (16 Dec 2026; measured again with numpy PPO, 17 Dec)

The proposal above, built as a tool, not a library feature: `tools/train_stand_ppo.py`, PPO with a network of two
layers of 64. The test is the one proposed: 6 cm heel, push 5, seeds 1 to 10 never trained on; standing still
stands 4.

**It was first run with Stable-Baselines3 and PyTorch** (16 Dec). Samir's answer to Q-P1 (17 Dec) was "Keep
PyTorch out", so PPO is now `tools/_ppo.py`, about 200 lines of numpy with Stable-Baselines3's settings
(FP-ADR-0048), and every run was measured again with it. Both are below; only the numpy one can be reproduced from
this repository.

| Run (4 copies on 4 cores) | numpy PPO: training | numpy PPO: upright, seeds 1 to 10 | first run, Stable-Baselines3 |
|---|---|---|---|
| standing still | – | 4 | 4 |
| PPO, noise 1.0 (about 20° of joint, SB3's default), plain reward, 300 000 steps | 134 s | **1** | 0 |
| the same, shaped reward | 125 s | **0** | 0 |
| PPO, noise 0.14 (about 3°), plain reward, 300 000 steps | 117 s | 4 | 5 |
| the same, shaped reward | 116 s | 3 | 4 |
| PPO, noise 0.14, plain reward, **1 000 000 steps** | 388 s | **4** | 5 |

On all 40 seeds (1 to 40) the 1 000 000-step network stands 15, and standing still 15 (with Stable-Baselines3: 17
against 15). **That is a tie, not a win**, with either PPO. The training curve says the same: the mean training
episode lasts about 125 steps at the start and about 150 over the last 200 000 steps, short of standing still's 192 (its mean
over seeds 10000 to 10039, with 10 of 40 upright).

```
 mean training episode, steps (300 = stood the whole 10 s), numpy PPO, every 50 000 steps
 192 ┤· · · · · · · · · · · · · · · · · · ·  standing still
     ┤▁ ▃ ▂ ▂ ▁ ▃ ▂ ▁ ▃ ▂ ▅ ▄ ▃ ▂ ▂ ▄ ▄ ▄ ▅ ▃   from 123 to 158; 143 at the end
 115 └───────────────────────────────────────▶ 1 000 000 training steps (6.5 minutes, 4 cores)
```

numpy PPO trains at about 2 600 agent steps a second on 4 cores here, Stable-Baselines3 at about 1 440: the time
goes into the physics, and the small network costs little either way.

What it found:
- **Too much exploration throws it over.** At a spread of 1.0 every early episode falls at the first push, and
  PPO learns nothing (0 or 1 of 10). With a twentieth of the noise it keeps up with standing still.
- **It is climbing, slowly**: about 25 steps of episode length in a million steps. Whether 10 million would beat
  standing still is open; at about 2 600 steps a second that is an hour a run here.
- So no learner here, linear or neural, yet keeps the stand-in up better than doing nothing. The next question is
  not the learner but the body: whether this figure, with these servos, *can* recover from push 5 at all. A
  controller written by hand that recovers would answer it; if none can, the test is asking the impossible.

## FP-98: can the body recover at all? (measured 16 Dec 2026)

Neither learner beat standing still at push 5, so FP-98 asked the body, with controllers written by hand
(`tools/recover_stand.py`, about two minutes):

**1. An ankle-then-hip recovery controller**, the two classic balance strategies, built from FP-88's PIDs: each
ankle answers its lean with a PID, and past a set lean the hips join in. 90 settings were tuned on seeds 500 to 519
(both directions of hip, gains from gentle to stiff, hips always on or from 5°).

| 6 cm heel, push 5 | seeds 500 to 519 (tuning) | seeds 1 to 10 | seeds 1 to 40 |
|---|---|---|---|
| standing still | 6 | 4 | 15 |
| the best of 90 recovery controllers | 6 | 4 | 16 |
| controllers better than standing still | **0 of 90** | | |

**2. The strongest response there is.** When it leans 3°, ankles and hips go at once to the ends of their travel
(ankles 45°, hips 60°: three times the actions' 20°), in all nine combinations of directions. On the six pushes
standing still does not survive for a second (seeds 2, 9, 10, 11, 12 and 15), every one of the 54 runs falls. The
best combination, ankles and hips both with the lean, holds on 0 to 3 agent steps longer (at most 0.1 s). No servo
stalls: it is not too weak, the joints cannot move the body enough, fast enough.

The pushes it cannot survive are the ones **along its feet**, forward or backward (344°, 347°, 167°, 206°, 163°,
171°: 0° is forward). Sideways, its two feet make it wide, and it survives without help.

**3. At push 4, with the heel as built (4 cm)**, seeds 1 to 10: standing still 3, the recovery controller 3, the
hand rule (ankles against the lean) **5**. So at push 4 a better answer exists, and a learner can be asked to find
one.

### Conclusion

**Push 5 needs a step; the test as written asks too much.** No controller with ankles and hips, written or
learned, can keep this figure up when it is pushed 0.5 m/s along its feet, and with a 6 cm heel standing still
already survives everything else. SIM-27's 9 of 10 at push 5 is not a learning problem until the figure can step.

### Proposed done line for SIM-27

> At push 4 with the stand-in as built, on seeds 1 to 10 never trained on, the trained policy stands more episodes
> than standing still (3), and the reward, the tries and the failures are shown with honest lines.

The hand rule shows that 5 is reachable; whether more is, nobody has shown. Once a figure can take a step, a second
line can ask for push 5 again. "9 of 10" should come back only when something, written or learned, has shown it can
be done.

## FP-99: SIM-27 against its new done line (measured 16 Dec 2026)

The line adopted after FP-98: *at push 4, with the stand-in as built, on unseen seeds 1 to 10, the trained policy
stands more episodes than standing still (3), with honest lines*; then the same on seeds 1 to 40. Fixed before
running: **"clearly better" on 40 means a one-sided sign test below 0.05.** Of the seeds where exactly one of the
two stands, the trained policy must win so many that a fair coin would do as well less than 5% of the time.

| Push 4, heel as built | seeds 1 to 10 | seeds 1 to 40 | only it stands / only standing still stands | sign test |
|---|---|---|---|---|
| standing still | 3 | 13 | | |
| **CEM** (fixed, FP-96), the run picked on seeds 500 to 539 | **7** | **23** | 13 / 3 | **0.011** |
| PPO (numpy, FP-ADR-0048), 1 000 000 steps, training seed 0 (464 s) | 4 | 17 | 7 / 3 | 0.17 |
| PPO (numpy), training seed 1 (406 s) | **5** | **20** | 8 / 1 | **0.020** |
| PPO (numpy), training seed 2 (400 s) | **5** | **19** | 7 / 1 | **0.035** |
| *first run, 16 Dec: PPO (Stable-Baselines3), one run (643 s)* | *5* | *20* | *7 / 0* | *0.008* |

**CEM's procedure beats standing still clearly. SIM-27 is done against its adopted line.**

PPO was first run once with Stable-Baselines3, and passed. With PyTorch out (FP-ADR-0048) it was run again with
numpy PPO, on three training seeds, because one run had proved unreliable for CEM: two pass (0.020, 0.035) and one
does not (0.17). **One PPO run is not reliable either**; SIM-27's "done" rests on CEM's procedure, which did not
change.

How the CEM row was chosen, because it matters: three runs (seeds 0, 1, 2) score 23, 15 and 5 on seeds 1 to 40.
Picking the best of those by its test score would be choosing on the test. So `tools/check_sim27.py` picks on seeds
500 to 539, which neither training nor the test uses (19, 10 and 9 of 40; standing still 11), and only then tests
the pick. It picked run 0. **One CEM run alone is not reliable**: one of three beat standing still. The procedure
(three runs and a pick on held-out seeds) is what passes. numpy PPO's training curve (seed 0) rose from 144 steps an
episode to about 180 over a million steps, where at push 5 it had stayed below standing still.

Reproduce: `python tools/check_sim27.py` (3 minutes) and
`python tools/train_stand_ppo.py --push=4 --heel=built 1000000 SEED` (about 7 minutes on 4 cores; numpy, no
PyTorch).

What is still not claimed:
- 9 of 10: the best here is 7. It returns as a line only once something has shown it can be done.
- Push 5: it needs a step (FP-98).
- The servo figures are still FP-90's typical ones, not checked against a datasheet file.
