"""PPO on learning to stand (FP-97, the backlog's FP-54): does a neural network beat standing still?

    python tools/train_stand_ppo.py [--shaped] [--noise=LOG_STD] [STEPS] [SEED]

numpy only: PPO is tools/_ppo.py, about 200 lines, no PyTorch (FP-ADR-0048). It needs numpy and MuJoCo, which the
`three` extra brings.

The test is DD-009's: the stand-in with a 6 cm heel, pushed at 5 m/s², on seeds 1 to 10, never trained on.
Standing still stands 4 of 10 there. --noise is where PPO's exploration starts, as a log of the spread of its
actions: -2 (the default here) is a spread of 0.14, about 3° of joint; 0 (Stable-Baselines3's default) is 1.0,
about 20°, and throws the figure over before it learns anything.

Training plays 4 copies at once, in 4 processes, seeded 10000 to 10003; each copy's later episodes follow on from
its seed, so none is a test seed's start.
"""
import sys
from functools import partial

from _ppo import PPO, play, timed

from funground_physics.learn import Stand

SHAPED = "--shaped" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
PUSH, HEEL = 5, 0.06
SEEDS = range(1, 11)
NOISE = next((float(a.split("=")[1]) for a in sys.argv if a.startswith("--noise=")), -2.0)


def main():
    steps = int(float(ARGS[0])) if ARGS else 200_000
    seed = int(ARGS[1]) if len(ARGS) > 1 else 0
    ppo = PPO(partial(Stand, push=PUSH, heel=HEEL, shaped=SHAPED), n_envs=4, first_seed=10000, seed=seed,
              log_std=NOISE)
    took = timed(ppo, steps)

    def test(policy, seeds=SEEDS):
        return sum(play(Stand(push=PUSH, heel=HEEL), policy, s) for s in seeds)

    still, learned = test(lambda obs: [0.0] * 4), test(ppo.act)
    still40, learned40 = test(lambda obs: [0.0] * 4, range(1, 41)), test(ppo.act, range(1, 41))
    reward = "shaped" if SHAPED else "plain"
    print(f"PPO, {ppo.steps} steps, {reward} reward, noise {NOISE}, seed {seed}: trained in {took:.0f} s")
    print(f"upright out of 10 (6 cm heel, push {PUSH}, seeds 1 to 10): standing still {still}, PPO {learned}")
    print(f"upright out of 40 (seeds 1 to 40): standing still {still40}, PPO {learned40}")


if __name__ == "__main__":
    main()
