# 30 minutes: change one value, see the effect

**You will:** run a sketch where a ball falls and bounces, change one number, and see what it does.
**You have done it when** you can show two runs side by side and say which value made the difference.

## 1. Run it (10 minutes)

If you have not yet, install funground-physics ([setting up](../README.md#setting-up)), then:

```bash
python examples/21_change_one_value.py
```

A ball falls from 3 metres and bounces. Each time it comes back up, the sketch writes how high it got:

```
BOUNCE = 0.6
dropped from 3.0 m
bounce 1: back up to 1.06 m
bounce 2: back up to 0.37 m
```

Write the first height down.

## 2. Change one value (10 minutes)

Open `examples/21_change_one_value.py`. Near the top is the one line to change:

```python
BOUNCE = 0.6                 # ← the one value to change
```

Change `0.6` to `0.9`, save, and run it again. Then try `0.3`. Write down the first height each time.

**What the number means:** when the ball hits the floor, it keeps that much of its speed, and bounces back with
it. `1` keeps it all (a perfect bouncer), `0` keeps none (a lump of clay). A real tennis ball is about 0.75.

## 3. Show it (10 minutes)

Put your runs side by side, as a table or as screenshots:

| BOUNCE | first bounce back up to |
|---|---|
| 0.3 | about 0.25 m |
| 0.6 | about 1.06 m |
| 0.9 | about 2.40 m |

Then say it in one sentence: *"The higher BOUNCE is, the more speed the ball keeps, so the higher it comes back."*

## Going further

- Notice that 0.9 is not 1.5 times as high as 0.6, but more than twice. Why? That is a question for the
  [3-hour rung](3_hours.md): predict, run, explain.
- What does the world leave out? Add `print(*world.assumptions(), sep="\n")` at the end of `setup()`. Each line
  says one thing the simulation simplifies, with its numbers ([chapter 5](../05_three_d.md#how-far-to-trust-it)).

## New words

| Word | Means |
|---|---|
| **bounce** (restitution) | how much of its speed a thing keeps when it hits something: 0 to 1 |
| **value** | a number in the code that you can change |
