"""Reproduce DD-009's table: learn to stand (FP-94, the portfolio's SIM-27).

    python tools/train_stand.py [SPREAD] [SEED] [EPISODES] [OUT.json]

Trains a linear policy on Stand(push=4) with the cross-entropy method (12 generations of 24, the best 6 kept,
EPISODES episodes each, 3 by default), then tests it, standing still and a simple hand rule on seeds 1 to 10 at pushes 3 to 6.
About a minute at spread 0.2. Needs the 3D extra (MuJoCo).
"""
import sys
import time

from funground_physics.learn import Stand, cross_entropy
from funground_physics.learn._learners import run_episode

SEEDS = range(1, 11)
PUSHES = (3, 4, 5, 6)


def clip(x):
    return max(-1.0, min(1.0, x))


def still(obs):
    return [0.0, 0.0, 0.0, 0.0]


def hand(obs):
    """Tilt the ankles against the lean: leaning 30° forward sets the ankles 20° back."""
    return [clip(-obs[0]), clip(-obs[1]), 0.0, 0.0]


def upright(policy, push):
    return sum(run_episode(Stand(push=push), policy, seed=s) == Stand.max_steps for s in SEEDS)


def main():
    spread = float(sys.argv[1]) if len(sys.argv) > 1 else 0.2
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    episodes = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    start = time.time()
    trained = cross_entropy(Stand(push=4), generations=12, population=24, elite=6, episodes=episodes, spread=spread,
                            seed=seed)
    print(f"trained in {time.time() - start:.0f} s (spread {spread}, seed {seed}, {episodes} episodes)")
    print("upright out of 10:   " + "  ".join(f"push {p}" for p in PUSHES))
    for name, policy in (("standing still", still), ("hand rule", hand), ("trained", trained)):
        print(f"  {name:16}" + "".join(f"{upright(policy, p):8d}" for p in PUSHES))
    print(*trained.training.lines(), sep="\n")
    if len(sys.argv) > 4:
        trained.save(sys.argv[4])


if __name__ == "__main__":
    main()
