# 3 hours: balance by hand, then write a controller, then train one

**You will:** balance a pole yourself, write a rule that does it, then let the computer learn one, and compare all
three fairly.
**You have done it when** the sketch's last line says *the trained policy balances longer than you*, and you
can say why each player lasted as long as it did.

Everything is in one sketch, [`examples/24_balance_three_ways.py`](../../../examples/24_balance_three_ways.py).
Run it; training takes about ten seconds before the window opens. Keys **1**, **2** and **3** pick who plays.
This is the desktop version, for a computer with Python; it moves into FunGround's Play when Play exists.

```
   1 YOU                    2 A CONTROLLER                3 TRAINED
   ┌───────────────┐        ┌──────────────────────┐      ┌───────────────────────┐
   │ arrow keys    │  ──▶   │ a rule you write:    │ ──▶  │ a rule the computer   │
   │ push the cart │        │ PID, from example 23 │      │ found by trying       │
   └───────────────┘        └──────────────────────┘      └───────────────────────┘
          every player starts from the same seeds: episode 3 is the same start for all three
```

A **seed** is the number that decides an episode's random start (how far the pole leans at first). The same seed
gives the same start, so the scoreboard can compare players on exactly the same starts. A **perfect episode** lasts
500 steps: 16.7 s.

Start your table now:

| Player | I predict it lasts | It lasted (mean) | Why |
|---|---|---|---|
| you | | | |
| controller, KD = 0 | | | |
| controller, KD = 0.5 | | | |
| trained | | | |
| kick test: controller and trained | | | |

## 1. By hand (45 minutes)

Press **1**. Predict how long you will last, write it down, then play at least five episodes. The scoreboard keeps
each one: the bars are your episodes, a full bar is a perfect one.

Notice *how* you balance. Do you push when the pole leans, or when it starts to fall?

## 2. Write a controller (60 minutes)

Press **2**. The controller is a **PID** (example 23): it looks at the **error**, how far the pole leans from
upright, and gives an output from three parts.

```
   P  KP × the lean now                 push towards the lean, harder the further it leans
   I  (not used here)                   would add up the lean over time
   D  KD × how fast the lean changes    push against the falling, before the lean gets big
```

The cart has only three pushes: left, none, right. So the controller's size does not matter here, only its sign.

Set `KD = 0.0` at the top of the sketch: only P is left. Predict, then run it and press 2.

<details><summary>What it measured</summary>

With `KD = 0.0` the pole falls after **3.9 s** on average (10 starts, from 2.3 s to 5.2 s). It swings round
upright, a little wider every time (about 20° in the first two seconds, then past 30°): just like the on-off block
in example 23, which only had full push or none.

**Why:** P pushes only for where the pole is, not for where it is going. By the time it leans far enough to push
the other way, it is already falling fast, and the push comes too late.

With `KD = 0.5` it lasts the full **16.7 s** on all 10 starts, never leaning further than its start (under 3°). D sees the pole
starting to fall and pushes before the lean grows. Is that what you did by hand?

</details>

## 3. Train one (60 minutes)

Press **3**. Before the window opened, the computer played 762 episodes with policies it invented (example 15), and
kept the best. Press **a** to read what its score rests on.

Three questions for your table:

1. **Does it balance longer than you?** The last line of the sketch answers it, on the starts you both played. If
   you both reach 16.7 s, the limit, time cannot tell you apart: kick it (k) and compare.
2. **Is the race fair?** Read the line about seeds. It trained on seeds 1000 to 1078 and chose its answer on 1500
   to 1509; the sketch tests it on 1, 2, 3, and so on: starts it has never seen. A test on the starts it trained on
   would flatter it.
3. **What does it want?** Read the line about the reward: +1 for every step the pole stays up. Nothing in it says
   "keep the cart in the middle". If a policy drifts to the edge of the track, that is why.

<details><summary>What it measured</summary>

Trained for 12 generations, it lasts the full **16.7 s** on all 10 starts it never trained on, as the controller
with D does. 659 of its 762 training episodes failed: learning by trying means failing a lot first.

**But 16.7 s is the episode's limit**, not a tie in skill: an episode stops after 500 steps, so both players hit
the ceiling and this test cannot tell them apart. The sketch's **kick test** can. On the same ten starts, it kicks
the pole 2 s in, harder each time, until it falls. The controller survives **72 °/s** on average (60 to 80); the
trained policy **55 °/s** (40 to 70). The rule you wrote recovers better than the one the computer found. The
computer was only ever paid for staying up on starts nobody kicked: it learned nothing about recovering.

Press **k** to kick the pole yourself, 60 °/s, whoever is playing.

</details>

## What you found

- A person balances by reacting to the pole starting to fall: the D in PID.
- A controller is a rule a person wrote, and can explain; a trained policy is a rule the computer found, and its
  lines say what it was paid for and which starts it saw.
- A fair comparison uses the same starts for everyone, and starts the learner did not train on.

**In short:** play it, write it, train it: three ways to the same balance, compared on the same seeds.
