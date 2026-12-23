"""SIM-28 (FP-107): search beside reward learning, on one 2D movement task. Crawl right: by hand, random search,
CEM, an evolution strategy that extends CEM, and PPO.

    python tools/search_beside_reward.py            # the four built-in ways; PPO too, only if you installed it
    python tools/search_beside_reward.py --no-ppo   # the four, even with Stable-Baselines3 installed

PPO is left out of this repository for now (FP-ADR-0049): nothing here installs Stable-Baselines3 or PyTorch. Without
them this runs the other four ways and says PPO was skipped. To run PPO too, desktop only, install them yourself:
docs/learn/06_learning.md, "Optional: PPO".

Everything below was fixed before the comparison was run.

The task: `Crawler` (a box dragging itself with a two-joint arm, 400 agent steps, 13.3 s), scored by the distance its
body covers to the right, in pixels. Each seed draws its own ground (friction 0.6 to 1.2) and its own body (density
0.8 to 1.25), so an unseen seed is a ground and a body nobody prepared on. Every way is tested on seeds 1-40.
Preparing uses seeds from 1000: tuning 1000-1009, learners' episodes 1000 onwards, PPO's from 100000 onwards.

  by hand   a rhythm, written by hand: shoulder = sin(2πft), elbow = sin(2πft + φ). No feedback. f from 0.5, 1,
            1.5, 2, 3 Hz and φ from 0°, 90°, 180°, 270° are tuned on seeds 1000-1009.
  random    pure random search, the package's random_search: 219 linear policies drawn at random, each played on
            the same 2 seeds, the best kept. 438 episodes, as CEM's (added after the first run, at coordination's
            request: SIM-28's done line names random search; fixed before it was run)
  CEM       the package's cross_entropy, a linear policy: 10 generations of 20, the best 4 kept, 2 episodes each.
            The baseline that the evolution strategy extends.
  ES        a (4+17) evolution strategy (below): CEM's sampling, but the best 4 survive into the next generation
            (CEM throws them away and keeps only their mean), and the spread grows or shrinks by the one-fifth rule
            (CEM refits it to the best 4). The same linear policy and the same number of episodes a generation as
            CEM: 17 new plus 4 survivors, each played on that generation's 2 seeds, so 42, as CEM's 20 + its best.
  PPO       reward learning: Stable-Baselines3's PPO, a small neural network that learns from every step's reward,
            not only each episode's total. It gets as many agent steps as CEM used (CEM's median over its runs).

CEM and ES only see each episode's total: they are searches. PPO uses every step's reward: it is reward learning.

The learners are each trained 5 times (training seeds 0-4). On a test start, a learner's score is the median
distance of its 5 trained policies, so one lucky or unlucky training run does not decide it. By hand is tuned once:
it has no randomness.

A difference is claimed only from a two-sided sign test over the 40 starts (ties left out), p below 0.05 / 10
(ten pairs: a Bonferroni correction; it was 0.05 / 6 for the first run's four ways).
"""
import collections
import itertools
import math
import random
import statistics
import sys
import time

from funground_physics._exact import cos_sin_radians, gauss
from funground_physics.learn import Crawler, cross_entropy, evaluate, random_search
from funground_physics.learn._learners import LinearPolicy

TEST = range(1, 41)
TUNE = range(1000, 1010)
RUNS = range(5)
P = 0.05 / 10
STEPS_A_SECOND = 30
episodes = collections.Counter()      # episodes played while preparing, by way
steps = collections.Counter()         # agent steps played while preparing, by way


class Crawl(Crawler):
    """Crawler with each seed's own ground and body, counting what `who` plays while preparing."""

    def __init__(self, who=None, unseeded_from=None):
        super().__init__()
        self.who, self.next_seed = who, unseeded_from

    def build(self, world):
        friction, density = self.random.uniform(0.6, 1.2), self.random.uniform(0.8, 1.25)
        line, box = world.line, world.box
        world.line = lambda *a, **k: line(*a, **{**k, "friction": friction})
        world.box = lambda *a, **k: box(*a, **{**k, "density": density})
        try:
            super().build(world)
        finally:
            del world.line, world.box

    def reset(self, seed=None, options=None, **kwargs):
        if seed is None and self.next_seed is not None:   # PPO resets without a seed: carry on from its own range
            seed, self.next_seed = self.next_seed, self.next_seed + 1
        if self.who:
            episodes[self.who] += 1
        return super().reset(seed=seed, options=options, **kwargs)

    def step(self, action):
        if self.who:
            steps[self.who] += 1
        return super().step(action)


def distance(env, policy, seed):
    """Play one episode; the distance covered to the right, in pixels."""
    observation, _ = env.reset(seed=seed)
    start = getattr(policy, "start", None)
    if start:
        start()
    info = {}
    for _ in range(env.max_steps):
        observation, _, terminated, truncated, info = env.step(policy(observation))
        if terminated or truncated:
            break
    return info.get("distance", 0.0)


class Rhythm:
    """By hand: two sine waves, no feedback."""

    def __init__(self, hz, phase):
        self.hz, self.phase, self.t = hz, phase, 0

    def start(self):
        self.t = 0

    def __call__(self, observation):
        angle = 360 * self.hz * self.t / STEPS_A_SECOND
        self.t += 1
        _, s = cos_sin_radians(math.radians(angle))
        _, e = cos_sin_radians(math.radians(angle + self.phase))
        return [s, e]


def by_hand():
    env = Crawl("by hand")
    grid = list(itertools.product((0.5, 1, 1.5, 2, 3), (0, 90, 180, 270)))
    mean = {g: statistics.fmean(distance(env, Rhythm(*g), s) for s in TUNE) for g in grid}
    best = max(grid, key=mean.get)
    return [Rhythm(*best)], f"{best[0]:g} Hz, φ {best[1]}°"


def es(env, generations=10, offspring=17, parents=4, episodes_each=2, spread=1.0, seed=0, check=10):
    """A (parents + offspring) evolution strategy with the one-fifth rule, played on CEM's seeds (FP-96)."""
    rng = random.Random(seed)
    size = LinearPolicy.for_env(env).size
    population = [[0.0] * size]
    for g in range(generations):
        seeds = 1000 + g * 7
        mean = [sum(col) / len(population) for col in zip(*population)]
        children = [[gauss(rng, m, spread) for m in mean] for _ in range(offspring)]
        everyone = population + children
        scored = sorted(((evaluate(env, LinearPolicy.for_env(env, w), episodes_each, seed=seeds), i, w)
                         for i, w in enumerate(everyone)), key=lambda x: (-x[0], x[1]))
        parent_best = max(s for s, i, _ in scored if i < len(population))
        better = sum(1 for s, i, _ in scored if i >= len(population) and s > parent_best)
        spread *= 1.22 if better / offspring > 0.2 else 0.82     # the one-fifth rule
        spread = max(spread, 0.02)
        population = [w for _, _, w in scored[:parents]]
    final = [evaluate(env, LinearPolicy.for_env(env, w), check, seed=1500) for w in population]
    return LinearPolicy.for_env(env, population[max(range(len(population)), key=final.__getitem__)])


def learned(way):
    policies = []
    for run in RUNS:
        env = Crawl(way)
        if way == "random":
            policies.append(random_search(env, tries=219, episodes=2, seed=run))
        elif way == "CEM":
            policies.append(cross_entropy(env, generations=10, population=20, elite=4, episodes=2, seed=run))
        else:
            policies.append(es(env, seed=run))
    return policies, ("219 tries of 2 episodes, 5 runs" if way == "random"
                      else "10 generations, 42 episodes each, 5 runs")


def ppo(budget):
    from stable_baselines3 import PPO
    policies = []
    for run in RUNS:
        env = Crawl("PPO", unseeded_from=100000 + run * 10000)
        model = PPO("MlpPolicy", env.as_gymnasium(), n_steps=1024, batch_size=256, seed=run, verbose=0, device="cpu")
        model.learn(total_timesteps=budget)

        def act(observation, model=model):
            import numpy as np
            action, _ = model.predict(np.array(observation, dtype=np.float32), deterministic=True)
            return [float(a) for a in action]
        policies.append(act)
    return policies, f"{budget:,} agent steps a run, 5 runs"


def scores(policies):
    env = Crawl()
    table = [[distance(env, p, s) for s in TEST] for p in policies]
    return [statistics.median(col) for col in zip(*table)], [statistics.fmean(row) for row in table]


def sign_test(wins, losses):
    n, k = wins + losses, min(wins, losses)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


SKIPPED = ("PPO: skipped. Stable-Baselines3 is not installed, and this repository leaves PPO out for now "
           "(FP-ADR-0049).\n     To run it too, desktop only: docs/learn/06_learning.md, \"Optional: PPO\".")


def ppo_installed():
    """Whether Stable-Baselines3 can be imported; if not, say PPO is skipped and why. Never installs anything."""
    try:
        import stable_baselines3  # noqa: F401
    except ImportError:
        print(SKIPPED, flush=True)
        return False
    return True


def main():
    with_ppo = "--no-ppo" not in sys.argv
    rows, per_start = {}, {}
    for way, prepare in (("by hand", by_hand), ("random", lambda: learned("random")), ("CEM", lambda: learned("CEM")),
                         ("ES", lambda: learned("ES"))):
        start = time.perf_counter()
        policies, how = prepare()
        took = time.perf_counter() - start
        per_start[way], runs = scores(policies)
        rows[way] = (how, took, runs)
        print(f"{way}: ready in {took:.0f} s ({how})", flush=True)
    budget = None
    with_ppo = with_ppo and ppo_installed()
    if with_ppo:
        budget = round(steps["CEM"] / len(RUNS))
        start = time.perf_counter()
        policies, how = ppo(budget)
        took = time.perf_counter() - start
        per_start["PPO"], runs = scores(policies)
        rows["PPO"] = (how, took, runs)
        print(f"PPO: ready in {took:.0f} s ({how})", flush=True)

    print("\n| Way | Episodes before the test | Agent steps before the test | Computer time preparing | "
          "Median distance on the 40 unseen starts | Each run's mean |")
    print("|---|---|---|---|---|---|")
    for way, (how, took, runs) in rows.items():
        d = per_start[way]
        print(f"| {way} | {episodes[way]:,} | {steps[way]:,} | {took:.0f} s | {statistics.median(d):.0f} px "
              f"(from {min(d):.0f} to {max(d):.0f}) | {', '.join(f'{r:.0f}' for r in runs)} |")
    if not with_ppo:
        print("| PPO | skipped: Stable-Baselines3 not installed (left out for now, FP-ADR-0049) | | | | |")

    print(f"\nSign tests, two-sided, fixed in advance at p < 0.05 / 10 = {P:.4f}:")
    for a, b in itertools.combinations(per_start, 2):
        wins = sum(x > y for x, y in zip(per_start[a], per_start[b]))
        losses = sum(x < y for x, y in zip(per_start[a], per_start[b]))
        p = sign_test(wins, losses)
        verdict = (f"{a if wins > losses else b} covers more" if p < P else "no difference shown")
        print(f"  {a} against {b}: {wins} wins, {losses} losses, {40 - wins - losses} ties; p {p:.2g}: {verdict}")


if __name__ == "__main__":
    main()
