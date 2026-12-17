"""FP-113: why randomisation matters, before any real hardware. **Simulation; real hardware not tested.**

    python tools/servo_stand_gaps.py            # the comparison, about 20 minutes on a laptop
    python tools/servo_stand_gaps.py --each-gap # the gaps-off learners against each gap alone, about 6 minutes
    python tools/servo_stand_gaps.py --full-only  # the full gap size only (scale 1), the same threshold: 8 minutes
    python tools/servo_stand_gaps.py --quick    # a small run of every step, for the tests (numbers mean nothing)

Everything below was fixed before the comparison was run.

The task: `ServoStand`, the 3-week outline's one-servo stand-in: a stiff printed body on an SG90 at the ankle, on a
rocker foot, pushed three times in 6 s (180 agent steps; +1 for each step it stays up).

The gaps (`Gaps`): the servo slower and weaker, a dead band, the target sent only on the servo's 50 Hz pulses, the
sensor noisy and late, the masses and the foot's friction different. Every range is a guess, not a measurement. Two
sizes are tested: the guessed ranges (`Gaps()`, scale 1) and half of each (`Gaps.scaled(0.5)`).

  gaps off   CEM trained on the stand-in as simulated: one stand-in, exact.
  gaps on    CEM trained with the gaps drawn afresh for every episode: randomisation. Trained once per gap size,
             at that size.
  still      the servo held at 0°: no controller. For reference only; no claim is made about it.

Both learners are the package's cross_entropy with the same budget: 25 generations of 20, the best 5 kept, 5
episodes each. Each is trained 5 times (training seeds 0-4). Training uses seeds from 1000 (and CEM's check from
1500); the test uses starts 1-40, which training never saw, **with the gaps on**, at the size being tested. On a test
start, a learner's score is the median of its 5 trained policies, so one lucky training run does not decide it.

A difference is claimed only from a two-sided sign test over the 40 starts (ties left out), p below 0.05 / 2 (two
comparisons, one per gap size: a Bonferroni correction).

--each-gap describes, and claims nothing: the gaps-off learners tested on starts 1-40 with one gap at a time open
to its full range (scale 1), every other closed, and with all of them open.
"""
import math
import statistics
import sys
import time

from dataclasses import fields, replace

from funground_physics.learn import cross_entropy, run_episode
from funground_physics.learn._servo_stand import Gaps, ServoStand

QUICK = "--quick" in sys.argv
TEST = range(1, 5) if QUICK else range(1, 41)
RUNS = range(2) if QUICK else range(5)
CEM = dict(generations=2, population=6, elite=2, episodes=1, check=2) if QUICK else \
    dict(generations=25, population=20, elite=5, episodes=5)
SCALES = (1.0, 0.5)
P = 0.05 / len(SCALES)                  # fixed for both sizes, also when --full-only runs one of them
RUN_SCALES = SCALES[:1] if "--full-only" in sys.argv else SCALES
UNTESTED = "simulation; real hardware not tested"


def still(observation):
    return [0.0]


def score(env, policy, seed):
    return run_episode(env, policy, seed=seed)


def train(env):
    policies, took = [], 0.0
    for run in RUNS:
        start = time.perf_counter()
        policies.append(cross_entropy(env, seed=run, **CEM))
        took += time.perf_counter() - start
    return policies, took


def per_start(env, policies):
    """Each test start's score: the median over the trained policies."""
    return [statistics.median(score(env, p, seed) for p in policies) for seed in TEST]


def sign_test(wins, losses):
    n, k = wins + losses, min(wins, losses)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def each_gap():
    print(f"FP-113: the gaps-off learners against each gap alone. {UNTESTED}.\n", flush=True)
    exact = ServoStand()
    off, took = train(exact)
    print(f"gaps off: {len(off)} runs trained in {took:.0f} s\n", flush=True)
    closed, full = Gaps.scaled(0), Gaps()
    print("| Open | Its range | Median steps held (of 180) | Starts held all 180 |")
    print("|---|---|---|---|")
    rows = [("none", "", ServoStand())]
    rows += [(f.name.replace("_", " "), getattr(full, f.name),
              ServoStand(gaps=replace(closed, **{f.name: getattr(full, f.name)}))) for f in fields(Gaps)]
    rows.append(("all", "", ServoStand(gaps=full)))
    for name, its, env in rows:
        s = per_start(env, off)
        print(f"| {name} | {its} | {statistics.median(s):g} | {sum(x >= env.max_steps for x in s)} of {len(s)} |",
              flush=True)
    print(f"\nAll of it: {UNTESTED}.")


def main():
    if "--each-gap" in sys.argv:
        return each_gap()
    print(f"FP-113: CEM trained with the gaps off against on, tested with them on. {UNTESTED}.\n", flush=True)
    exact = ServoStand()
    off, took_off = train(exact)
    print(f"gaps off: {len(off)} runs trained in {took_off:.0f} s", flush=True)
    as_built = per_start(exact, off)
    results = []
    for scale in RUN_SCALES:
        gapped = ServoStand(gaps=Gaps.scaled(scale))
        on, took_on = train(gapped)
        print(f"gaps on, scale {scale:g}: {len(on)} runs trained in {took_on:.0f} s", flush=True)
        results.append((scale, per_start(gapped, off), per_start(gapped, on),
                        [score(gapped, still, seed) for seed in TEST], per_start(exact, on), took_on))

    steps = ServoStand.max_steps
    print(f"\nOn the stand-in as simulated (gaps off), starts {TEST[0]}-{TEST[-1]}: trained with the gaps off "
          f"holds a median {statistics.median(as_built):g} of {steps} steps.\n")
    print("| Gap size | Tested with the gaps on | Median steps held (of 180) | Starts held all 180 | Mean |")
    print("|---|---|---|---|---|")
    for scale, s_off, s_on, s_still, _, _ in results:
        for name, s in (("trained with the gaps off", s_off), ("trained with the gaps on", s_on),
                        ("still (no controller)", s_still)):
            print(f"| {scale:g} | {name} | {statistics.median(s):g} | {sum(x >= steps for x in s)} of {len(s)} | "
                  f"{statistics.mean(s):.1f} |")
    print("\nThe gaps-on learners, tested back on the stand-in as simulated (gaps off): medians "
          + ", ".join(f"{statistics.median(r[4]):g} (scale {r[0]:g})" for r in results))
    print(f"\nSign tests, two-sided, fixed in advance at p < 0.05 / {len(SCALES)} = {P:.3f}:")
    for scale, s_off, s_on, _, _, _ in results:
        wins = sum(a > b for a, b in zip(s_on, s_off))
        losses = sum(a < b for a, b in zip(s_on, s_off))
        p = sign_test(wins, losses)
        verdict = (("trained with the gaps on holds longer" if wins > losses else "trained with the gaps off holds "
                    "longer") if p < P else "no difference shown")
        print(f"  scale {scale:g}, gaps on against gaps off: {wins} wins, {losses} losses, "
              f"{len(TEST) - wins - losses} ties; p {p:.2g}: {verdict}")
    print(f"\nAll of it: {UNTESTED}.")


if __name__ == "__main__":
    main()
