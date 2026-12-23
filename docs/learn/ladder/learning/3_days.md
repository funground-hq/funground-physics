# 3 days: one task five ways, learning in stages, and where to train

**You will:** solve one movement task by hand, by three kinds of search and by reward learning, and compare them
fairly. Then you'll test an idea that sounds obviously right, easy first, and see it lose. Finally you'll work out
which computer each kind of training belongs on.
**You have done it when** you can say, with numbers, which way crawls furthest and what it cost; why one training
run is not a comparison; and where you would train each task, with your own computer's speed in the sum.

Every step goes **predict, run, compare**. Start from the [3-hour rung](3_hours.md). Run every snippet from the
repository's top folder: they use the tools in `tools/`.

```
   Day 1  the crawler: by hand, then one learner        →  then the full five-way comparison
   Day 2  learning in stages: easy first, then harder    →  why it lost
   Day 3  where training runs: browser, desktop, rented  →  your computer's own number
```

## Day 1: the crawler, five ways

The **crawler** is a box with a two-joint arm that must drag itself right. Its score is how far it gets in 13.3 s,
in pixels. Each seed gives it its own ground (how grippy) and its own body (how heavy), so a new seed is a ground it
has never seen.

**Predict:** a rhythm written by hand (both joints swinging together, twice a second) or one run of the
cross-entropy method (CEM): which crawls further, on the median of 10 new grounds?

<!-- snippet: crawler -->
```python
import statistics
import sys

sys.path.insert(0, "tools")                      # run from the repository's top folder
from search_beside_reward import Crawl, Rhythm, distance
from funground_physics.learn import cross_entropy

env = Crawl()                                    # each seed: its own ground (grip) and body (weight)
rhythm = Rhythm(2, 0)                            # by hand: both joints swing together, twice a second
by_hand = [distance(env, rhythm, seed) for seed in range(1, 11)]
cem = cross_entropy(Crawl(), generations=10, population=20, elite=4, episodes=2, seed=0)   # one run, about 20 s
learned = [distance(env, cem, seed) for seed in range(1, 11)]
for name, d in (("by hand", by_hand), ("one CEM run", learned)):
    print(f"{name}: median {statistics.median(d):.0f} px on seeds 1-10, from {min(d):.0f} to {max(d):.0f}")
```

<details><summary>What it printed</summary>

<!-- prints: crawler -->
```text
by hand: median 45 px on seeds 1-10, from -2 to 385
one CEM run: median 244 px on seeds 1-10, from -32 to 324
```

The rhythm is uneven: 385 px on one ground, backwards on another. It has no feedback, so it can't adjust to the
ground. One CEM run is better on the median. But it is *one* run: train it with `seed=1` and it learns other
weights. Try it.

</details>

**The full comparison** runs five ways, each learner trained 5 times, on 40 new grounds, with the tests fixed before
the run. PPO is left out of this repository for now, so without it the script runs the other four ways (about 5
minutes) and prints `PPO: skipped`. With Stable-Baselines3 installed yourself, on a desktop
([Optional: PPO](../../06_learning.md#optional-ppo-desktop-only-advanced)), it runs all five in about 15 minutes:

```bash
python tools/search_beside_reward.py          # four ways; five if you installed Stable-Baselines3
```

The numbers below include PPO, from when it was run here.

**Predict the order** before you read it: by hand, random search (try random rules, keep the best), CEM, an
evolution strategy (CEM, but the best few survive) and PPO (a neural network learning from every step's reward).

<details><summary>What it measured (DD-015)</summary>

| Way | Agent steps to prepare | Computer time | Median distance, 40 new grounds |
|---|---|---|---|
| by hand | 73,113 | 9 s | 80 px |
| random search | 833,849 | 104 s | 201 px |
| CEM | 866,494 | 109 s | 278 px |
| evolution strategy | 865,414 | 105 s | 46 px |
| PPO | 870,400 | 573 s | 736 px |

PPO beats every other way on 39 or 40 of the 40 grounds, at about five times CEM's computer time. CEM beats random
search (37 of 40), and random search beats this evolution strategy (35 of 40). By hand shows no difference from the
three searches. The full write-up, with every sign test: [DD-015](../../../design/DD-015-search-beside-reward-learning.md).

</details>

> **How true is it?**
> - **One task.** On SIM-11's balance task a small linear learner was enough. Which way wins depends on the task.
> - **Small learners.** CEM and the evolution strategy are small, and nothing was tuned after the results. A bigger
>   CEM might close some of the gap. The "evolution strategy lost" result is about this design, not evolution.
> - The ground and body vary in **two numbers** only. Real ground has bumps, slopes and sand.

## Day 2: learning in stages, and why it lost

It sounds obviously right: learn an easy version first, then harder ones (a **curriculum**). Stage 1: the pole
starts nearly upright. Stage 2: it starts leaning more. Stage 3: it is also kicked hard, three times. The learner
moves on when it scores 475 of 500 on a stage. The other way learns stage 3 **directly**. Both get the same number
of episodes and are tested on stage 3's new starts.

**Predict:** which holds more of the 40 kicked test starts?

<!-- snippet: stages -->
```python
import sys

sys.path.insert(0, "tools")
from stages import stage_log, test, train

for way in ("in stages", "directly"):
    policy, log, episodes = train(way, seed=10)  # the same size and the same number of episodes, both ways
    held = sum(steps == 500 for steps in test(policy))
    played = [stage for _, stage, _, _ in log]
    print(f"{way}: {episodes} episodes; generations on stages 1, 2, 3: "
          f"{played.count(1)}, {played.count(2)}, {played.count(3)}; holds {held} of 40 kicked test starts")
```

It takes about a minute.

<details><summary>What it printed</summary>

<!-- prints: stages -->
```text
in stages: 1412 episodes; generations on stages 1, 2, 3: 8, 1, 6; holds 40 of 40 kicked test starts
directly: 1412 episodes; generations on stages 1, 2, 3: 0, 0, 15; holds 40 of 40 kicked test starts
```

**A tie, on this run.** So is the curriculum as good? One run can't say. SIM-21 ran 20 of each
([DD-013](../../../design/DD-013-learning-in-stages.md)): learning directly held all 40 starts on **14** runs, in
stages on **5** (p 0.0042). Directly is better here.

**Why it lost** shows in the second number: in stages spent 9 of its 15 generations on the easy stages. Those
generations taught it nothing about kicks, and the test is all kicks. On 3 of the 20 runs it never reached stage 3
at all: the gate (475 of 500) held it back.

</details>

> **How true is it?**
> - **One task, one curriculum.** Stages are usually argued for when the hard task gives a beginner *no* reward to learn from. Here a
>   beginner on stage 3 still scores something, so there is no such gap to bridge.
> - The threshold (475) and the stages were fixed before the comparison. Other choices might do better; that was not
>   tried, on purpose.
> - Run the snippet with `seed=11`, `12`... Each is one more run. Twenty, compared start by start, is what DD-013
>   counts.

## Day 3: where should training run?

Three places can train an agent: the **browser** (Python inside the web page, in a background worker), the
**desktop** (Python on your computer), or a **rented machine** (a cloud computer paid by the hour). The browser is
slower: Python compiled to WebAssembly ran about **0.54** times desktop speed for 2D tasks and **0.46** for 3D
([RESULTS.md](../../../../RESULTS.md); measured under Node, not in a real page).

**Predict:** how many seconds would one crawler CEM run take on *your* computer? And in the browser?

<!-- snippet: speed -->
```python
import sys

sys.path.insert(0, "tools")
from steps_per_second import measure

rate = measure(runs=1, mujoco=False)["tasks"]["balance"]["training"]["median"]
budget = 173_299                                  # agent steps in one CEM run on the crawler (SIM-28)
print(f"this computer trains Balance at about {rate:,.0f} agent steps a second")
print(f"one crawler CEM run: about {budget / rate:.0f} s here, about {budget / (rate * 0.54):.0f} s in the browser")
```

<details><summary>What it printed on our machine (yours will differ)</summary>

<!-- prints, varies: speed -->
```text
this computer trains Balance at about 12,759 agent steps a second
one crawler CEM run: about 14 s here, about 25 s in the browser
```

**Compare with Day 1:** the crawler run actually took about 20 s here, not 14. Balance is a quicker task per
step than the crawler, so an estimate from Balance runs fast. Use your own task's speed when it matters.

</details>

Then decide where each task trains. The lines below are choices, not measurements ([DD-016](../../../design/DD-016-where-training-runs.md)):

| If the training | Train it in |
|---|---|
| takes under about a minute in the browser, and needs no PyTorch | the browser worker (show progress over about 30 s) |
| needs PyTorch (PPO, any neural network), or is a fair comparison of several runs | the desktop |
| is a sweep of many runs, or takes more than about 30 minutes | a rented machine (not measured: it needs an account and a budget) |

Fill this in for Day 1 and Day 2's runs:

| Run | My estimate here | My estimate in the browser | Where I'd train it |
|---|---|---|---|
| one CEM run on the crawler | | | |
| the full five-way comparison | | | |
| one in-stages run | | | |

> **How true is it?**
> - The browser share (0.54) was measured **under Node**, which runs WebAssembly the way Chrome does, but not in a
>   real page with drawing beside it. Phones were not measured.
> - The speed snippet measures one quick run of Balance. Other tasks, and a busy computer, run slower.
> - The rented machine's cost is an estimate from public prices (cents an hour), not a bill.

## New words

| Word | Means |
|---|---|
| **search** (random, CEM, evolution) | trying whole rules and keeping the ones whose episodes scored best |
| **reward learning** (PPO) | changing the rule a little after every batch of steps, using each step's reward |
| **curriculum** | learning easy versions of a task first, then harder ones |
| **sign test** | counting the starts where A beat B and B beat A: could that split be luck? |
| **median** | the middle value: half the results are above it, half below; one wild result does not move it much |
| **WebAssembly** | a way to run compiled programs, such as Python itself, inside a web page |

**In short:** on the crawler, reward learning (PPO) went furthest at five times the computer time; a sensible-sounding
curriculum lost to learning directly once enough runs were counted; and where you train is a sum: your computer's
speed, the task's steps, and whether it needs PyTorch.
