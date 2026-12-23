# 3 hours: a controller against a learner, then your own environment

**You will:** compare a controller you can explain with a rule the computer learned, find out why "how long it
stayed up" cannot tell them apart, then make an environment of your own and train it.
**You have done it when** you have a table with both kinds of score for both players, and your own environment's
score before and after training.

Every step goes **predict, run, compare**: write your guess first. Start from the
[30-minute rung](30_minutes.md); the walkthrough of example 24's window is [here](../3_hours_balance.md).

## 1. A controller: push for the lean *and* for the falling (45 minutes)

The switch of the 30-minute rung was late because it only saw where the pole was. A **PID controller** also sees
how fast the lean is changing (the **D**, for derivative). Example 24's PID has two settings: `KP = 8` (how hard to
push for the lean) and `KD = 0.5` (how hard to push against the falling).

**Predict:** out of 10 s, how long do you think PID keeps the pole up? And a learned rule (the cross-entropy
method, example 15's size)?

## 2. Score them two ways (60 minutes)

Save this as `two_ways.py` in the repository's top folder. It trains the learner first, a few seconds, then plays
both on the same 10 starts. Then it **kicks** the pole 2 s in, harder and harder, to find the hardest kick each
survives for the whole 10 s.

<!-- snippet: two ways -->
```python
from funground_physics.control import PID
from funground_physics.learn import Balance, cross_entropy


def pid():                                       # example 24's controller: KP 8, KD 0.5
    lean = PID(target=0.0, kp=8.0, kd=0.5)
    def rule(seen):
        push = -lean(seen[2] * 30, 1 / 30)
        return 2 if push > 0 else 0 if push < 0 else 1
    return rule


trained = cross_entropy(Balance(), generations=12, population=30, elite=6)   # example 24's size, a few seconds


def learned():
    return trained


def held(make_rule, seed, kick=0):
    """Seconds the pole stays up, at most 10; kicked `kick` degrees a second, 2 s in."""
    env = Balance()
    rule = make_rule()
    seen, _ = env.reset(seed=seed)
    for step in range(300):
        if step == 60:
            env.pole.spin += kick
        seen, _, fell, _, _ = env.step(rule(seen))
        if fell:
            return step / 30
    return 10.0


def hardest_kick(make_rule, seed):
    """The hardest kick, in steps of 10 °/s, that it still survives for the whole 10 s."""
    survived = 0
    for kick in range(10, 310, 10):
        if held(make_rule, seed, kick) < 10:
            return survived
        survived = kick
    return survived


for name, make_rule in (("PID", pid), ("learned", learned)):
    times = [held(make_rule, seed) for seed in range(1, 11)]
    kicks = [hardest_kick(make_rule, seed) for seed in range(1, 11)]
    print(f"{name}: held {sum(times) / 10:.1f} s of 10 on average; survives kicks of {sum(kicks) / 10:.0f} °/s "
          f"on average, from {min(kicks)} to {max(kicks)}")
```

<details><summary>What it printed (compare with your guesses)</summary>

<!-- prints: two ways -->
```text
PID: held 10.0 s of 10 on average; survives kicks of 72 °/s on average, from 60 to 80
learned: held 10.0 s of 10 on average; survives kicks of 55 °/s on average, from 40 to 70
```

**Time held alone is a weak score.** Both held the pole the whole 10 s on every start: by time, a tie. But 10 s
is the *limit* of the test, not a measure of skill. Both hit the ceiling, so time cannot tell them apart. The kick
test can: PID survives 72 °/s on average, the learner 55.

Why does the learner recover worse? Its reward paid +1 for every step the pole stayed up, on starts nobody kicked.
It was never paid for recovering, so it never learned to. An agent learns what it is paid for.

SIM-11 measured the same on 40 starts, with a sign test ([DD-012](../../../design/DD-012-the-same-task-four-ways.md)):
PID 72 °/s, the learner 54, every pair different.

</details>

| Player | I predicted | Held (s of 10) | Hardest kick (°/s) |
|---|---|---|---|
| PID | | 10.0 | 72 |
| learned | | 10.0 | 55 |

> **How true is it?**
> - The **kick** is a sudden turn of the pole, the same for both players: a fair test, but a made-up one. A real
>   knock would also push the cart.
> - The learner is **one** training run (seed 0). Another seed learns other weights and another kick score. SIM-11
>   checked across 40 starts, not across training runs.
> - Ten starts. The averages are what these ten gave; the sign test in DD-012 is what says the difference is real.

## 3. Your own environment: keep the ball in the cup (75 minutes)

So far the task came ready-made. Now make one. You build a scene, then say four things about it:

```
   sees    what the agent sees: numbers, with names
   does    what it can do: numbers from -1 to 1, with names
   score   how it is scored: a sentence AND a function. Every number in the sentence must be a Value.
   ends    (optional) when an episode is over early
```

Open [`examples/28_keep_the_ball_in_the_cup.py`](../../../../examples/28_keep_the_ball_in_the_cup.py). A ball is
thrown in from above; the agent slides a cup to catch it and keep it in. An episode is 240 steps (8 s), and the
score is +1 for every step the ball is in the cup.

**Predict:** out of 240, how many steps does a cup that never moves keep the ball? And after training?

```bash
python examples/28_keep_the_ball_in_the_cup.py
```

<details><summary>What it printed (the generation lines are left out)</summary>

<!-- prints: example 28 -->
```text
doing nothing, on 20 new episodes: 41.5
cup: the reward: +1 for every step the ball is in the cup; it stands in for what we want, and the agent learns only what it pays for
cup: 399 of 647 episodes failed (the ball reached the floor); the shortest lasted 34 steps, and 248 ran all 240
learned, on the same 20 new episodes: 211.9
```

- A cup that never moves catches the ball only when it falls near the middle: 41.5 of 240 steps.
- After about 10 s of training: 211.9. The first training line is your own sentence, labelled as a stand-in for
  what you want.
- 399 of 647 training episodes ended with the ball on the floor. Learning by trying means failing a lot first.

</details>

**Change one thing, predict, run, compare.** Fill in your guess, then run it:

| Change | Predict first | What happened |
|---|---|---|
| `SPEED = 300` to `SPEED = 150` | Can a slower cup still catch it? | Still: 41.5, as before (a still cup has no speed). Learned: **169.5**, not 211.9. Why? Watch where it loses the ball: that is the 3-hour question |
| the score's sentence to "+2 for every step..." without changing its `Value` | What happens? | It is **refused** when the environment is made: the sentence quotes a 2 that no Value gives |

> **How true is it?**
> - The **score is a stand-in** for what you want. "+1 a step in the cup" pays a cup that holds the ball; it does not
>   pay a gentle catch. If you wanted gentle, the score has to say so, or the agent won't learn it.
> - The test is on **new episodes** (seeds 1 to 20), not the ones it trained on (from 1000). A test on its own
>   training starts would flatter it.
> - The cup is **scripted**: it moves exactly as told, with no motor, no mass and no limit on how fast it changes
>   speed. A real cup on a real slide would be slower to start and stop.

## New words

| Word | Means |
|---|---|
| **PID controller** | a rule that pushes for the error (P), its total over time (I) and how fast it changes (D) |
| **ceiling** | the most a score can be; two players at the ceiling are not told apart by it |
| **kick test** | a second score: how hard a knock it survives, for when time alone ties |
| **reward** | the number the agent is paid each step; it learns what this pays for, not what you meant |
| **environment** | a task to learn: what the agent sees, what it does, how it is scored, when it ends |

**In short:** time held is a weak score when both reach the limit; a kick test tells a controller from a learner.
Your own environment is a scene plus four sentences, and its score says, in words, what the agent will learn.
