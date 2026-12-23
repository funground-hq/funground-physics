"""Reproduce DD-009's table: learn to stand (FP-94, the portfolio's SIM-27).

    python tools/train_stand.py [--knees] [--shaped] [--heel=METRES] [--forty] [SPREAD] [SEED] [EPISODES] [OUT.json]

--knees adds the crouch as a fifth action (FP-95 step 2); standing still is then a 15° crouch.
--shaped trains on the shaped reward (FP-95 step 3); every test still counts only who stays up all 10 s.
--heel=0.06 gives the stand-in a longer heel (FP-95 step 4): a change to the figure, for training and tests.
--forty also tests push 4 on seeds 1 to 40 (FP-99).

Trains a linear policy on Stand(push=4) with the cross-entropy method (12 generations of 24, the best 6 kept,
EPISODES episodes each, 3 by default), then tests it, standing still and a simple hand rule on seeds 1 to 10
at pushes 3 to 6.
About a minute at spread 0.2. Needs the 3D extra (MuJoCo).
"""
import sys
import time

from funground_physics.learn import Stand, cross_entropy
from funground_physics.learn._learners import run_episode

KNEES = "--knees" in sys.argv
SHAPED = "--shaped" in sys.argv
HEEL = next((float(a.split("=")[1]) for a in sys.argv if a.startswith("--heel=")), None)
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
ACTIONS = 5 if KNEES else 4
SEEDS = range(1, 11)
WIDE = range(1, 41)
PUSHES = (3, 4, 5, 6)


def clip(x):
    return max(-1.0, min(1.0, x))


def still(obs):
    return [0.0] * ACTIONS


def hand(obs):
    """Tilt the ankles against the lean: leaning 30° forward sets the ankles 20° back."""
    return [clip(-obs[0]), clip(-obs[1])] + [0.0] * (ACTIONS - 2)


def stood(policy, push, seed):
    env = Stand(push=push, knees=KNEES, heel=HEEL)
    run_episode(env, policy, seed=seed)
    return env.steps == Stand.max_steps and not env.done()


def upright(policy, push):
    return sum(stood(policy, push, s) for s in SEEDS)


def main():
    spread = float(ARGS[0]) if len(ARGS) > 0 else 0.2
    seed = int(ARGS[1]) if len(ARGS) > 1 else 0
    episodes = int(ARGS[2]) if len(ARGS) > 2 else 3
    start = time.time()
    trained = cross_entropy(Stand(push=4, knees=KNEES, shaped=SHAPED, heel=HEEL), generations=12, population=24,
                            elite=6, episodes=episodes, spread=spread, seed=seed)
    knees = (", knees" if KNEES else "") + (", shaped" if SHAPED else "") + (f", heel {HEEL} m" if HEEL else "")
    print(f"trained in {time.time() - start:.0f} s (spread {spread}, seed {seed}, {episodes} episodes{knees})")
    print("upright out of 10:   " + "  ".join(f"push {p}" for p in PUSHES))
    for name, policy in (("standing still", still), ("hand rule", hand), ("trained", trained)):
        print(f"  {name:16}" + "".join(f"{upright(policy, p):8d}" for p in PUSHES))
    if "--forty" in sys.argv:
        print(f"push 4, seeds 1 to 40: standing still {sum(stood(still, 4, s) for s in WIDE)}, "
              f"trained {sum(stood(trained, 4, s) for s in WIDE)}")
    print(*trained.training.lines(), sep="\n")
    if len(ARGS) > 3:
        trained.save(ARGS[3])


if __name__ == "__main__":
    main()
