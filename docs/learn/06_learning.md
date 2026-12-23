# 6. Learning agents

<p><img src="../images/13_balance_by_hand.png" width="32%"> <img src="../images/16_q_learning.png" width="32%">
<img src="../images/19_reach_in_3d.png" width="30%"></p>

Examples 13 – 19. A physics world is a fine place to *learn by trying*: try something, see how it went, try
something a little better. This is *reinforcement learning* (RL).

## The loop

```
          ┌───────────── observation (numbers: what the agent can see) ◀──────────┐
          │                                                                        │
          ▼                                                                        │
     ┌─────────┐   action (what it does: push left, motor speeds...)   ┌───────────────────┐
     │  agent  │ ─────────────────────────────────────────────────────▶ │   environment     │
     │ (policy)│ ◀───────────────────────────────────────────────────── │ (a physics world) │
     └─────────┘   reward (one number: how well that went; more = better) └───────────────────┘
```

* The **environment** is a physics world plus rules: what the agent sees, what it can do, how it is scored.
* The **agent** chooses actions with a **policy**: a function from observation to action.
* An **episode** is one go, from `reset()` until it ends: the pole falls (*terminated*), or time runs out
  (*truncated*). Its *return* is the total reward.
* **Learning** means changing the policy so the return grows.

```python
from funground_physics.learn import Balance

env = Balance()
observation, info = env.reset(seed=1)        # the same seed gives the same episode
while True:
    action = my_policy(observation)
    observation, reward, terminated, truncated, info = env.step(action)
    if terminated or truncated:
        break
print(env.total_reward)
```

This is the shape of [Gymnasium](https://gymnasium.farama.org), the standard for RL in Python, so what you
learn here carries over.

## The environments

| Name | The task | Observation | Action |
|---|---|---|---|
| `balance` | keep a pole upright on a cart | cart position and speed, pole angle and spin | push left / nothing / right |
| `drone` | fly a two-rotor drone to a target and hover | where the target is, speed, tilt, spin | each rotor's power, 0 to 1 |
| `reacher` | touch a target with a two-joint arm | joint angles and speeds, where the target is | each joint's motor speed |
| `crawler` | crawl as far right as possible | body tilt, height and speed, leg angles | each leg's motor speed |
| `reach3d` | touch a ball with a three-joint 3D arm | joint angles and speeds; turn, reach and climb to the target | each joint's motor speed |

`make("drone")` makes one by name. Play any of them yourself:
`python -m funground_physics.learn drone keys` (or `random`, or `train`).

## Step 1: be the agent (example 13)

Balance the pole with the arrow keys. You *are* the policy. Notice what you look at - the lean, and how
fast it is falling - and what you do about it.

## Step 2: write a policy (example 14)

A rule of thumb, written as code: "push towards where the pole is leaning or falling":

```python
def my_policy(observation):
    position, speed, angle, spin = observation
    score = 1.0 * angle + 0.5 * spin
    return 2 if score > 0 else 0              # 2 = push right, 0 = push left
```

That rule - weigh each number, add them up, act on the total - is a **linear policy**. Its *weights*
(1.0 and 0.5) decide everything. The question for learning becomes: which weights?

### Controllers: rules engineers have named (example 23)

Engineers have three classic rules for "get this number to that value". Each looks at the **error** (target minus
what was measured) once per physics step:

```
on-off        full push while below the target, none above it      → swings round the target for ever
proportional  push = kp × error                                    → settles, but short of the target
PID           kp × error + ki × (error added up) − kd × (speed)    → settles on the target
```

- **kp, ki, kd** are the three weights: for the error now (P), for the error added up over time (I, which removes
  what P leaves short) and for how fast the measurement changes (D, which brakes before overshooting).
- **Overshoot** is how far past the target it goes; **settled** means the error stays in a small band from then on.

```python
from funground_physics.control import PID

lift = PID(target=2.0, kp=30, ki=20, kd=10, limits=(0, 40))
def control():                       # thrust is in pixels, and y points down, hence the minus
    block.thrust(0, -lift(height(block), world.step_size) * SCALE)

world.on_step = control
print(lift.summary())   # overshoot, the error left, when it settled
```

`world.on_step` runs before every fixed physics step, so the controller acts at the same moments at any frame rate.
Example 23 lifts three blocks to 2 m, one per rule, and plots the three errors. What it measured: on-off never
settles; proportional stops 0.49 m short (gravity, 9.8, divided by kp, 20); PID settles in about 3.2 s.

To put the three side by side on the pole, by hand, with a PID and trained, follow the 3-hour path
[balance three ways](ladder/3_hours_balance.md) (example 24).

## Step 3: let the computer find the weights

**Random search** tries random weights and keeps the best. Simple, slow.

**Hill climbing** starts somewhere, tries a small random change, and keeps it if it does better.

**The cross-entropy method** (CEM, example 15) breeds weights:

```
 generation 1:  30 random policies ──▶ play ──▶ keep the best 6 ("elite") ──▶ new guess = their average
                                                                              new spread = how they differ
 generation 2:  30 policies near the new guess ──▶ play ──▶ keep the best 6 ──▶ ...
                (the spread shrinks as the elite agree: the search narrows onto what works)
 at the end:    the best policy it met and the last guess each play 10 new starts; it keeps the better
```

Every comparison is on the same starts: a policy that was lucky once does not stay "best" on that luck. Each
generation plays the best so far again, on that generation's starts.

```python
from funground_physics.learn import cross_entropy, evaluate
policy = cross_entropy(env, generations=12)       # a few seconds
print(evaluate(env, policy, episodes=5))          # 500.0: the pole never falls
policy.save("balance.json")                       # LinearPolicy.load("balance.json", env) brings it back
```

**Q-learning** (example 16) learns from every step instead of whole episodes. It keeps a table: for each
*situation* (the observation rounded into a few *bins*) and each action, a guess of all the reward still to
come - its *Q-value*. After each step:

```
 Q[situation, action]  ←  nudged towards  reward + 0.99 × (best Q of the next situation)
```

The 0.99 is the *discount*: reward soon counts a little more than reward later. It mostly picks the action
with the best Q-value, but sometimes acts at random to *explore*. It needs discrete actions (a few choices).

### What a training run says about itself

Every learner gives what it returns a `training` record. Print its lines to see what the run rests on:

```python
policy = cross_entropy(Balance(), generations=12)
print(*policy.training.lines(), sep="\n")
```

```
balance: the reward: +1 for every step the pole stays up; it stands in for what we want, and the agent learns only what it pays for
balance: cross_entropy tried 762 episodes of at most 500 steps: 82401 steps in all, 2747 simulated seconds
balance: its seed was 0: the same seed gives the same run
balance: its episodes used 34 seeds, from 1000 to 1509: what it learned is tested only on those starts
balance: 659 of 762 episodes failed (the pole leaned past 30° or the cart ran off its track); the shortest lasted 10 steps, and 103 ran all 500
```

Each line answers one question to ask of any trained agent:

| Line | The question | Why it matters |
|---|---|---|
| the reward | What was it paid for? | It learns exactly that, which may not be what you meant. |
| the tries | How much did it practise? | More episodes cost time; too few, and the score is luck. |
| the seed | Can I get the same run again? | The same seed gives the same run, to the bit. |
| the episodes' seeds | What starts did it see? | Test it on **other** seeds: a policy can be good only where it practised. |
| when it fails | How did episodes end? | Many early failures, or a short shortest, say it has not learned yet. |

The reward is labelled `simplified`: a reward is a stand-in for what we really want. For your own environment,
set `reward_text` and `failure_text` (a sentence each, with their numbers as `Value`s); until you do, the lines
say that it does not describe itself.

### Training and watching on one clock

In a scene with other moving things (a circuit, a second world), an environment steps with the scene's clock
instead of its own loop:

```python
env.join(clock, policy, seed=0)     # each clock step: one physics step; every frame_skip steps, the agent acts
clock.latest(env)["observation"]    # what the agent saw at its last step: never a blend between two steps
```

The same seed and policy give the same episodes as `env.step()` does, at any frame rate.

## Step 4: your own environment (example 17)

Subclass `Environment` and fill in five methods. The lander in example 17:

```python
class Lander(Environment):
    def build(self, world):   ...   # make the scene; use self.random for anything random
    def act(self, action):    ...   # turn the action into thrust
    def observe(self):        ...   # the numbers the agent sees, roughly between -1 and 1
    def reward(self):         ...   # the score for this step
    def done(self):           ...   # ended early? (landed or crashed)
```

Three tips that decide whether learning works:

1. **Observe what matters, in a helpful frame.** Divide numbers so they sit roughly between -1 and 1.
   Give "how far to the target" rather than two raw positions.
2. **Shape the reward.** A reward only at the very end ("landed: +10") gives a learner nothing to go on
   until it lands by luck. Rewarding each step for *getting closer* guides it there. Example 17 pays the
   change in closeness, so hovering in place earns nothing.
3. **Keep the action simple.** A few motors, each from -1 to 1.

### Without a class: a scene and four parts (example 28)

You can also make an environment without subclassing anything. Build the scene in a function, then name what the
agent sees, what it can do, how it is scored and, if you like, when an episode ends:

```python
from funground_physics.honest import Value
from funground_physics.learn import Ends, Score, YourEnvironment

def scene(world, random):                       # a new world each episode; random is seeded per episode
    cup = world.box(300, 330, 90, 10, scripted=True)
    ball = world.ball(300 + random.uniform(-200, 200), 60, 24)
    return {"cup": cup, "ball": ball}           # the parts, by name: it.cup, it.ball below

env = YourEnvironment("cup", scene,
    sees={"ball left or right of the cup": lambda it: (it.ball.x - it.cup.x) / 100},
    does={"slide the cup": lambda it, a: setattr(it.cup, "velocity", (a * 300, 0))},
    score=Score("+1 for every step the ball is in the cup", lambda it: ..., Value("reward a step", 1)),
    ends=Ends("the ball reached the floor", lambda it: it.ball.y > 360),
    max_steps=240)
```

| Part | What you give | What the agent gets |
|---|---|---|
| `sees` | a name and a function giving one number, for each thing it sees | an observation, in this order, with these names |
| `does` | a name and what one number from -1 to 1 does, for each thing it can do | an action of that many numbers |
| `score` | a sentence and a function; every number in the sentence as a `Value` | the reward; the sentence goes into the training lines |
| `ends` | (optional) a sentence and a function that says the episode is over | episodes that end early, said in the training lines |

Two things are checked when you make it, so mistakes show up at once and not mid-training:
- **The score must say itself honestly.** A sentence that quotes a number no `Value` gives ("+2 a step" with no
  `Value(..., 2)`) is refused. A learner learns exactly what it is paid for, so the sentence is the first training
  line.
- **Every part runs once**, on a scene built with seed 0. A typo (`it.bal.x`) or a part that gives two numbers
  instead of one is named in the error.

It is an `Environment`, so every learner, `Player`, `as_gymnasium()` and `join(clock, policy)` take it. Example
28 trains it with CEM: the ball stays in the cup about 212 of 240 steps on 20 new episodes, against about 42 for a
cup that never moves. When you need more (drawing extras, discrete actions, a 3D world), subclass as in example 17.

### Before real hardware: train on many slightly different stand-ins

*Simulation; real hardware not tested.* `ServoStand` is a printed body balanced on one SG90 servo, on a rocker foot.
`Gaps` are the ways a real one will differ: a slower, weaker servo, a dead band, 50 Hz pulses, a noisy and late
sensor, other masses and friction. Each range is a guess.

```python
from funground_physics.learn import Gaps, ServoStand, cross_entropy

exact = ServoStand()                          # one stand-in, exactly as simulated
varied = ServoStand(gaps=Gaps.scaled(0.5))    # a different stand-in every episode, drawn by its seed
policy = cross_entropy(varied, generations=25, population=20, elite=5, episodes=5)
```

**Predict:** a controller trained on the exact stand-in passes a test against each gap on its own. Does it pass with
all of them at once? `python tools/servo_stand_gaps.py --each-gap` measured it (DD-017): 38 to 40 of 40 starts with
any one gap, 1 of 40 with all of them. Trained with the gaps drawn afresh each episode (randomisation), CEM held 36
of 40 starts with all the guessed gaps, against 0 for the exact-trained one. But trained only at the full guesses, it
held 15 of 40 on the exact stand-in: drawing the gaps' size too (`Gaps.drawn_scale(0, 1)`) held 40 of 40 there and
34 of 40 at the full guesses. The real gaps may be smaller than the guesses, so train for any size up to them.

### Taking the controller out of the simulation

A trained stand-in controller is 4 numbers. `export` writes them to a plain file, with what goes in and comes out and
in which units; `Controller` runs the file with plain Python, no physics engine, and gives the simulation's servo
angles to the last bit (FP-114). *Simulation; real hardware not tested.*

```python
from funground_physics.stand_in_controller import Controller

controller = Controller.load("examples/controllers/stand_in.json")
controller.step(lean=2.0, lean_speed=-10.0)      # degrees and °/s in; the servo angle out, in degrees
```

The file says it decides 30 times a second. A board link plugs in through `tick(controller, link)`: the link gives
the newest reading it already has and takes the servo angle, and neither waits.
`examples/controllers/uno_link.py` is one such link, on core's `uno` module (fg_link 2): an MPU-6050 on the Uno's
I2C pins for the lean (a complementary filter of its gyroscope and accelerometer; poll it faster than the controller
decides), an SG90 on pin 9 (FP-115). It **needs funground #64** (not merged yet) and has **not been
tried on a real board**; its test runs against a fake board that answers as fg_link 2 does.

## Step 5: bigger learners (example 18)

A linear policy can only learn simple rules. The 3D arm (example 19) shows its limit: each joint's best
move depends on the others, and a hand-written controller beats the learned one. *Neural-network* learners
such as PPO (proximal policy optimisation) learn rules of any shape; they need many more steps.
`env.as_gymnasium()` gives a real Gymnasium environment for libraries like Stable-Baselines3 (not installed
here; see [Optional: PPO](#optional-ppo-desktop-only-advanced)):

```python
from stable_baselines3 import PPO
model = PPO("MlpPolicy", make("drone").as_gymnasium())
model.learn(total_timesteps=50_000)
```

## Optional: PPO (desktop only, advanced)

This repository leaves PPO out for now ([FP-ADR-0049](../adr/0049-ppo-is-left-out-for-now-with-an-optional-path.md)):
nothing here installs it, and nothing here needs it. If you want to try it yourself, on a desktop or laptop, here is
the path. It does not work in the browser: PyTorch does not run in Pyodide.

```
  your Python environment
  ├── funground-physics           pip install funground-physics      (a few MB)
  ├── PyTorch, CPU-only build     from PyTorch's own download address  (much smaller; see below)
  └── Stable-Baselines3           pip install stable-baselines3       (PPO itself, about 2 MB)
```

**1. A separate environment**, so nothing else you use changes:

```bash
python -m venv ppo-env
source ppo-env/bin/activate          # Windows: ppo-env\Scripts\activate
pip install funground-physics
```

**2. PyTorch, the CPU-only build, first.** A plain `pip install torch` on Linux also brings NVIDIA's CUDA libraries
(the code that runs PyTorch on a graphics card), even with no such card: about 4.2 GB installed when measured here
(1.2 GB PyTorch, 3.0 GB CUDA). The CPU-only build comes from PyTorch's separate download address and leaves the CUDA
libraries out, so it is a fraction of that (its size was not measured here):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

On Windows and on macOS a plain `pip install torch` is already CPU-only (on a Mac it uses Apple's graphics through
"MPS", without CUDA). Installing PyTorch before Stable-Baselines3 matters: otherwise pip fetches the default build to
satisfy it.

**3. Stable-Baselines3:**

```bash
pip install stable-baselines3
python -c "import stable_baselines3, torch; print(stable_baselines3.__version__, torch.__version__)"
```

**4. Train**, on any environment here, through `as_gymnasium()`:

```python
from stable_baselines3 import PPO
from funground_physics.learn import make

env = make("drone").as_gymnasium()
model = PPO("MlpPolicy", env, device="cpu")
model.learn(total_timesteps=50_000)
```

**5. Run the crawler comparison with PPO**, from a checkout of this repository (the script is a tool, not part of the
installed package):

```bash
git clone https://github.com/funground-hq/funground-physics
cd funground-physics
python tools/search_beside_reward.py          # five ways, PPO among them: about 15 minutes, 10 of them PPO
```

Without Stable-Baselines3 the same command runs the other four ways and prints `PPO: skipped`; `--no-ppo` skips it
even when it is installed. What it measured when it was run here: PPO 736 px median, CEM 278, random 201, by hand 80,
ES 46, with PPO taking about five times CEM's computer time ([DD-015](../design/DD-015-search-beside-reward-learning.md)).

**In short:** separate environment → CPU-only PyTorch from `download.pytorch.org/whl/cpu` → `stable-baselines3` →
`as_gymnasium()`. Desktop only.

## What the examples measured

| Example | Before learning | After | Time |
|---|---|---|---|
| 15: balance, CEM | 9 – 40 | 500 (perfect) | ~3 s |
| 16: balance, Q-learning | ~20 | 500 | ~4 s |
| 17: lander, CEM | crashes | lands 19 times in 20 | ~5 s |
| 28: ball in the cup, CEM | 42 of 240 steps | 212 of 240 | ~10 s |
| 19: 3D reach, CEM | −267 | about −106 (hand-written: −43) | ~30 s |

**In short:** an agent's policy turns observations into actions; the environment answers with a reward;
learning means finding a policy with a bigger total. Try it by hand, write a rule, then let CEM or
Q-learning find better ones; make your own environment from a scene and four parts, or with five methods; use Gymnasium for big learners.
