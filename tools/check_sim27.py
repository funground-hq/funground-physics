"""SIM-27's done line, checked (FP-99): "At push 4, with the stand-in as built, on unseen seeds 1 to 10, the trained
policy stands more episodes than standing still (3), with honest lines." Then the same on seeds 1 to 40.

    python tools/check_sim27.py [RUNS]

Fixed before running (FP-99):
- trains RUNS cross-entropy runs (seeds 0, 1, ...; 3 by default, about a minute each) on Stand(push=4);
- picks one on seeds 500 to 539, which neither training nor the test uses; it never looks at the test seeds;
- tests the pick and standing still on seeds 1 to 10, then 1 to 40;
- "clearly better" on 40 means a one-sided sign test below 0.05: of the seeds where exactly one of the two stands,
  the trained policy must win enough that chance alone (a fair coin) would do as well less than 5% of the time.
"""
import math
import sys
import time

from funground_physics.learn import Stand, cross_entropy

VALIDATE, TEST = range(500, 540), range(1, 41)


def stood(policy, seed):
    env = Stand(push=4)
    obs, _ = env.reset(seed=seed)
    while True:
        obs, _, terminated, truncated, _ = env.step(policy(obs))
        if terminated or truncated:
            return truncated and not terminated


def still(obs):
    return [0.0, 0.0, 0.0, 0.0]


def sign_test(wins, losses):
    """One-sided: the chance of `wins` or more of `wins + losses` fair coin tosses."""
    n = wins + losses
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else 1.0


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    trained = []
    for seed in range(runs):
        start = time.time()
        policy = cross_entropy(Stand(push=4), generations=12, population=24, elite=6, episodes=3, spread=0.2,
                               seed=seed)
        score = sum(stood(policy, s) for s in VALIDATE)
        print(f"run {seed}: trained in {time.time() - start:.0f} s; seeds 500 to 539: {score} of 40", flush=True)
        trained.append((score, -seed, policy))
    score, seed, pick = max(trained, key=lambda item: item[:2])
    print(f"picked run {-seed} on seeds 500 to 539 (standing still there: {sum(stood(still, s) for s in VALIDATE)})")
    print(*pick.training.lines(), sep="\n")
    base = [stood(still, s) for s in TEST]
    mine = [stood(pick, s) for s in TEST]
    wins = sum(a and not b for a, b in zip(mine, base))
    losses = sum(b and not a for a, b in zip(mine, base))
    p = sign_test(wins, losses)
    print(f"seeds 1 to 10: standing still {sum(base[:10])}, trained {sum(mine[:10])}")
    print(f"seeds 1 to 40: standing still {sum(base)}, trained {sum(mine)}; it alone stands on {wins}, "
          f"standing still alone on {losses}: sign test {p:.3f}, {'clearly better' if p < 0.05 else 'not clear'}")


if __name__ == "__main__":
    main()
