# 30 minutes: balance it by hand, then with a switch

**You will:** balance a pole on a cart yourself, then write the simplest rule that tries: push towards the lean.
**You have done it when** you have three times side by side (yours, the rule's, and doing nothing), and can say
why the rule falls.

Every step goes **predict, run, compare**. Write your guess down *before* you run, then compare. A wrong guess you
can explain teaches more than a right one you can't.

## 1. By hand (15 minutes)

```bash
python examples/24_balance_three_ways.py
```

Training takes about ten seconds before the window opens. Press **1**: the left and right arrows push the cart.
An episode ends when the pole leans past 30°, or after 16.7 s (500 steps) if you never drop it.

| | I predict | I got (5 episodes, mean) |
|---|---|---|
| me, by hand | | |

**Predict** how long you will last, then play five episodes. Notice *when* you push: as the pole leans, or as it
starts to fall?

## 2. A switch: push towards the lean (10 minutes)

The simplest rule a machine can follow is a **switch** (an on-off controller, like a thermostat): if the pole
leans right, push right; if left, push left. The cart moves under the pole and stands it back up. It has one
setting, the **band**: it changes its push only once the lean passes half the band on the other side, so it does
not flick left-right-left at every tiny wobble.

**Predict** before you run it, and fill in your guesses:

| Rule | I predict it stays up (mean of 10 starts) |
|---|---|
| doing nothing | |
| on-off, band 0° | |
| on-off, band 4° (it waits longer before switching) | |

Save this as `switch.py` in the repository's top folder and run it:

<!-- snippet: switch -->
```python
from funground_physics.control import OnOff
from funground_physics.learn import Balance


def seconds_up(make_rule, seed):
    """How long the pole stays up, in seconds, for one start (seed), with a fresh rule."""
    env = Balance()
    rule = make_rule()
    seen, _ = env.reset(seed=seed)
    while True:
        seen, _, fell, cut, _ = env.step(rule(seen))
        if fell or cut:
            return env.steps / 30          # 30 decisions a second


def nothing():
    return lambda seen: 1                  # 1 = do nothing (0 pushes left, 2 pushes right)


def on_off(band):
    def make_rule():
        switch = OnOff(target=0.0, on=1.0, off=-1.0, band=band)
        def rule(seen):
            lean = seen[2] * 30            # the third number is the lean, in thirtieths of 30°: × 30 gives degrees
            return 2 if switch(-lean, 1 / 30) > 0 else 0
        return rule
    return make_rule


for name, make_rule in (("nothing", nothing), ("on-off, band 0°", on_off(0)), ("on-off, band 4°", on_off(4))):
    times = [seconds_up(make_rule, seed) for seed in range(1, 11)]
    print(f"{name}: up {sum(times) / 10:.1f} s on average, from {min(times):.1f} to {max(times):.1f} s")
```

A **seed** is the number that decides a start: how far the pole leans at first. Seeds 1 to 10 are the same ten
starts for every rule, so the race is fair.

<details><summary>What it printed (compare with your guesses)</summary>

<!-- prints: switch -->
```text
nothing: up 3.0 s on average, from 1.2 to 16.7 s
on-off, band 0°: up 3.9 s on average, from 2.3 to 5.2 s
on-off, band 4°: up 1.8 s on average, from 1.2 to 2.4 s
```

- **The switch barely beats doing nothing**: 3.9 s against 3.0. It swings the pole back past upright, a little
  wider each time, until it falls. It pushes for where the pole *is*, never for where it is *going*, so it is always
  late.
- **A wider band is worse**, not calmer: waiting for 2° on the other side means pushing later still.
- **Doing nothing lasted the whole 16.7 s once.** One of the ten starts was almost exactly upright, and a pole
  that starts upright stays up for a while on its own. That is why one start is never a test.

</details>

## 3. Compare (5 minutes)

| Who | Seconds up |
|---|---|
| you, by hand | (yours) |
| on-off, band 0° | 3.9 |
| doing nothing | 3.0 |

Say it in one sentence. For example: *"I lasted longer than the switch because I pushed when the pole started to
fall, not when it was already leaning."* If you lasted less, that is fine too: the switch reacts 30 times a second,
and you see the screen a little late.

> **How true is it?**
> - The pole and cart are **simplified**: a rigid pole on a frictionless hinge, a push that acts at once, and no
>   motor that takes time to speed up. A real cart's motor would make every rule here a little later.
> - The rule decides **30 times a second**; you decide when your eyes and fingers do. That gap is part of why you
>   and the switch differ, and it is not in the numbers above.
> - Ten starts are few. The same ten for everyone makes it fair, but another ten would give other averages.
>   Example 24's scoreboard compares you on the starts you both played.

## Next

The [3-hour rung](3_hours.md) adds what the switch is missing, *how fast it is falling*, then lets the computer
find a rule of its own.

## New words

| Word | Means |
|---|---|
| **on-off controller** (a switch) | a rule with two outputs, full one way or full the other, like a thermostat |
| **band** (deadband) | how far past the target it waits before switching, so it does not chatter |
| **seed** | the number that decides an episode's random start: the same seed, the same start |
| **episode** | one try, from the start until the pole falls or the time is up |

**In short:** push towards the lean, and the pole falls a little later than doing nothing: the switch reacts to
where the pole is, not where it is going.
