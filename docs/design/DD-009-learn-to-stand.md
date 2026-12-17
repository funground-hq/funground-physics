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
