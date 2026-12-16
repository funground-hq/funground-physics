# 3 hours: predict, run, explain

**You will:** work out on paper what four experiments should do, run them, and explain each difference.
**You have done it when** you have a table: predicted, measured, and why they differ.

Every experiment is in one sketch, [`examples/22_predict_run_explain.py`](../../../examples/22_predict_run_explain.py).
Near its top is the line that picks one:

```python
EXPERIMENT = "fall"          # ← "fall", "pendulum", "ramp" or "bounce"
```

For each experiment, do the same three things, in this order:

```
  1 PREDICT              2 RUN                       3 EXPLAIN
  ┌──────────────┐       ┌────────────────────┐      ┌──────────────────────────────┐
  │ the formula, │  ──▶  │ the formula says … │ ──▶  │ press a: the world's list of │
  │ on paper     │       │ physics measured … │      │ what it simplifies. Is the   │
  │ (write it    │       │ difference …       │      │ reason there, or in your     │
  │  down first) │       └────────────────────┘      │ formula?                     │
  └──────────────┘                                   └──────────────────────────────┘
```

Write your prediction down before you run it. A prediction made after you have seen the answer teaches you nothing.

Start your table now:

| Experiment | I predicted | Physics measured | Why they differ |
|---|---|---|---|
| fall | | | |
| pendulum, 10° | | | |
| pendulum, 45° | | | |
| ramp | | | |
| bounce | | | |

## 1. A fall (30 minutes)

A ball is dropped from 3 m. **How long does it take to reach the floor?**

The formula: time = √(2 × height ÷ g), where g, gravity, is 9.8 m/s². Work it out, write it in the table, then run
the sketch.

<details><summary>The worked answer</summary>

√(2 × 3 ÷ 9.8) = √0.612 = **0.782 s**. Physics measures **0.783 s**.

**Why:** press **a**. One line says *"time moves in 60 steps a second; anything quicker than a step is not seen"*.
The world only looks at the ball every 1/60 s = 0.017 s, so it can only say when it landed to the nearest step.
The difference, 0.001 s, is smaller than one step: the prediction is right.

</details>

## 2. A pendulum (45 minutes)

Set `EXPERIMENT = "pendulum"`. A ball hangs from a 2 m rod and swings from 10° out. **How long does one swing take,
there and back?** (That time is its **period**.)

The formula: period = 2π × √(length ÷ g). Predict, run, compare.

Now change `ANGLE = 10` to `ANGLE = 45` and run it again, without changing your prediction: the formula does not
have the angle in it.

<details><summary>The worked answer</summary>

2π × √(2 ÷ 9.8) = **2.84 s**. At 10°, physics measures **2.850 s**: right to within a step.
At 45°, physics measures **2.950 s**, 4% longer.

**Why:** this time, the reason is not in the world's list. It is in the formula: 2π√(L/g) is only right for
**small** swings. A wider swing takes longer. A better formula for wide swings is period × (1 + θ² ÷ 16), with θ
(theta, the angle) in radians: 45° is 0.785 radians, which gives 2.84 × 1.039 = 2.95 s.

So a difference can come from the world's simplifications, or from your formula's.

</details>

## 3. A ramp (45 minutes)

Set `EXPERIMENT = "ramp"`. A block with friction 0.2 slides down a 30° ramp. **How quickly does it speed up?**
(That is its **acceleration**, in metres a second, every second: m/s².)

The formula: acceleration = g × (sin 30° − friction × cos 30°), with sin 30° = 0.5 and cos 30° = 0.866.

<details><summary>The worked answer</summary>

9.8 × (0.5 − 0.2 × 0.866) = **3.20 m/s²**. Physics measures **1.96 m/s²**: much slower.

**Why:** press **a**. One line says *"two bodies that touch share friction as √(a × b) of their two
frictions"*. The ramp has friction too. Another line says *"5 fixed bodies have funground's default friction,
0.6"*: the four walls and the ramp. So the friction between
them is √(0.2 × 0.6) = 0.346, and 9.8 × (0.5 − 0.346 × 0.866) = **1.96 m/s²**. Right on.

Try `BLOCK_FRICTION = 0.6`: the formula says −0.19, a block that slows down. A block that slows down from rest
just stays put: tan 30° = 0.58 is less than 0.6, so the ramp holds it.

</details>

## 4. A bounce (45 minutes)

Set `EXPERIMENT = "bounce"`. A ball with bounce 0.6 is dropped from 3 m. **How high does it come back up?**

On the [30-minute rung](30_minutes.md) you saw that a bounce of 0.9 came back more than twice as high as 0.6.
Here is why: the ball keeps 0.6 of its **speed**, and the height it reaches goes with the speed squared. So the
formula is: height back = bounce² × height dropped.

<details><summary>The worked answer</summary>

0.6² × 3 = 0.36 × 3 = **1.08 m**. Physics measures **1.06 m**, 2% short.

**Why:** the floor's bounce is 0 (*"4 fixed bodies have funground's default bounce, 0"*), but a line says touching bodies share bounce as *the larger of
their two*, so the 0.6 counts. The 2% is the step line again: the hit lasts less than a step, and the world
catches it a little late. To check, give the world smaller steps. Change the world's line to

```python
world = World(gravity=G, scale=SCALE, step_size=1 / 240)
```

and physics measures **1.069 m**: closer. (At 960 steps a second, it is 1.079 m.)

One more line explains why a ball stops bouncing at all: *"a body that hits slower than 1 m/s does not bounce"*.

</details>

## Show it

Fill in the last column of your table in your own words, then say which kind each reason was:

- **the world simplifies** (it is in `world.assumptions()`): the fall, the ramp, the bounce;
- **the formula simplifies**: the pendulum at 45°.

## Going further

- Change `G` to 1.62, the Moon's gravity, and predict all four again. Which answers change, and which do not?
- Give the ball some air: after it is made, add `thing.drag = 0.5`. The *"there is no air"* line goes away. Is
  the fall slower?
- The [3-day rung](README.md) uses the same habit on a cup you design: predict where it tips, then tilt it.

## New words

| Word | Means |
|---|---|
| **prediction** | what you work out will happen, before you run it |
| **formula** | a rule for working a number out, such as time = √(2 × height ÷ g) |
| **g** (gravity) | how quickly a falling thing speeds up: 9.8 m/s² on Earth |
| **period** | how long one swing there and back takes |
| **acceleration** | how quickly something speeds up, in m/s²: metres a second, every second |
| **friction** | how much a surface holds back what slides on it: 0 is ice, 1 is rubber |
| **step** | the world moves time on in small jumps, 60 a second unless you say otherwise |
| **assumption** | something the world simplifies; `world.assumptions()` lists them with their numbers |
| **radians** | another way to measure angles: a whole turn is 2π, so 45° is 0.785 |
