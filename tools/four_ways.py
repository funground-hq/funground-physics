"""SIM-11 (FP-103): the same task four ways, compared fairly. Balance a pole on a cart: by hand, on-off, PID, learned.

    python tools/four_ways.py        # about a minute

The task is example 24's (lane B1, SIM-7): `Balance`, 500 steps (16.7 s) at most, a start leaning up to 3°.
Every way is tested on the same 40 starts, seeds 1-40. None of them tried those starts before the test: tuning
and training use seeds from 1000.

  by hand   a MODEL of a person at the keys, not a person: they notice a lean once it passes 2°, react 0.2 s
            later, and push toward the lean until it is back under 2°. A person's own row comes from example 24.
  on-off    full push one way or the other, from the lean: the band (no switch until the lean passes ±band/2)
            tuned from 0, 1, 2, 4 and 8°.
  PID       example 24's controller, push from the lean and its speed: KP from 2, 4, 8, 16, 32 and KD from 0,
            0.25, 0.5, 1, 2, tuned.
  learned   the cross-entropy method, example 24's size: 12 generations of 30.
And a floor to measure them against, not a way: doing nothing at all.

Each start is scored twice. First, how long the pole stays up. Then, since two ways can both last the whole
episode, the kick test of example 24: the pole is kicked 2 s in, 10 °/s harder each time, and the score is the
hardest kick it survives for 8 s. One way beats another on a start if it lasts longer, or lasts as long and
survives a harder kick.

A difference is claimed only with a one-sided sign test on the starts where the two differ, p below 0.05 / 6
(six pairs: a Bonferroni correction). The threshold was fixed before the run.
"""
import collections
import itertools
import math
import time

from funground_physics.control import PID, OnOff
from funground_physics.honest import Explanation, Value, sig, traceable
from funground_physics.learn import Balance, cross_entropy

TEST = range(1, 41)
TUNE = range(1000, 1010)
STEPS_A_SECOND = 30
LIMIT = Balance.max_steps
P = 0.05 / 6
tries = collections.Counter()           # episodes played, by whoever was preparing


class Counted(Balance):
    """Balance, counting the episodes it starts for `who`."""
    who = None

    def reset(self, seed=None, options=None):
        if self.who:
            tries[self.who] += 1
        return super().reset(seed=seed, options=options)


def degrees(observation):
    return observation[2] * 30


def by_hand(env, notice=2.0, react=0.2):
    seen = collections.deque(maxlen=round(react * STEPS_A_SECOND) + 1)

    def rule(observation):
        if env.steps == 0:
            seen.clear()
        seen.append(degrees(observation))
        lean = seen[0] if len(seen) == seen.maxlen else 0.0      # what they see now happened 0.2 s ago
        return 2 if lean > notice else 0 if lean < -notice else 1
    return rule


def on_off(band):
    def make(env):
        switch = OnOff(target=0.0, on=1.0, off=-1.0, band=band)

        def rule(observation):
            if env.steps == 0:
                switch.reset()
            return 2 if switch(-degrees(observation), 1 / STEPS_A_SECOND) > 0 else 0
        return rule
    return make


def pid(kp, kd):
    def make(env):
        lean = PID(target=0.0, kp=kp, kd=kd)

        def rule(observation):
            if env.steps == 0:
                lean.reset()
            push = -lean(degrees(observation), 1 / STEPS_A_SECOND)
            return 2 if push > 0 else 0 if push < 0 else 1
        return rule
    return make


def nothing(env):
    return lambda observation: 1


def lasts(make, seed, who=None):
    env = Counted()
    env.who = who
    rule = make(env)
    observation, _ = env.reset(seed=seed)
    while True:
        observation, _, fell, cut, _ = env.step(rule(observation))
        if fell or cut:
            return env.steps


def hardest_kick(make, seed, who=None):
    survived = 0
    for kick in range(10, 310, 10):
        env = Counted()
        env.who = who
        rule = make(env)
        observation, _ = env.reset(seed=seed)
        for step in range(10 * STEPS_A_SECOND):
            if step == 2 * STEPS_A_SECOND:
                env.pole.spin = env.pole.spin + kick
            observation, _, fell, _, _ = env.step(rule(observation))
            if fell:
                return survived
        survived = kick
    return survived


def score(make, seed, who=None):
    steps = lasts(make, seed, who)
    return steps, (hardest_kick(make, seed, who) if steps == LIMIT else 0)


def tune(who, settings):
    """The setting with the best mean time on the tuning starts, then the best mean kick."""
    def mean(setting):
        results = [score(setting[1], s, who) for s in TUNE]
        return tuple(sum(r[i] for r in results) / len(results) for i in (0, 1))
    return max(settings, key=mean)


def sign_test(wins, losses):
    n = wins + losses
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else 1.0


def result_line(who, r, played):
    """One way's result on the test starts, as an honest line: every number in it is in its values."""
    up = round(sum(steps for steps, _ in r) / len(r) / STEPS_A_SECOND, 1)
    whole = sum(steps == LIMIT for steps, _ in r)
    kick = round(sum(k for _, k in r) / len(r))
    return Explanation("result", (
        f"{who}: on the same {len(r)} unseen starts it kept the pole up {up:.1f} s on average, the whole "
        f"episode on {whole}, and survived kicks of {kick} °/s on average; it played {played} episodes before "
        "the test"), (Value("starts", len(r)), Value("time up", up, "s"), Value("whole episodes", whole),
                      Value("kick", kick, "°/s"), Value("tries", played)))


def difference_line(better, worse, wins, losses, p):
    """A claimed difference, as an honest line. A p below 0.001 is said so, not in e-notation."""
    shown = (f"below {sig(0.001)}", Value("p at most", 0.001)) if p < 0.001 else (sig(p, 2), Value("p", float(sig(p, 2))))
    return Explanation("result", (
        f"{better} beats {worse} on {wins} of the {wins + losses} starts where they differ and loses on {losses}: "
        f"a one-sided sign test gives p {shown[0]}, under the 0.05 / 6 fixed before the run"), (
            Value("wins", wins), Value("differ", wins + losses), Value("losses", losses), shown[1],
            Value("threshold", 0.05), Value("pairs", 6)))


def main():
    ways = {}
    start = time.time()
    ways["by hand"] = ("a model of a person: notices 2°, reacts in 0.2 s", by_hand, time.time() - start)
    start = time.time()
    band, make = tune("on-off", [(b, on_off(b)) for b in (0, 1, 2, 4, 8)])
    ways["on-off"] = (f"band {sig(band)}°", make, time.time() - start)
    start = time.time()
    (kp, kd), make = tune("PID", [((p, d), pid(p, d)) for p in (2, 4, 8, 16, 32) for d in (0, 0.25, 0.5, 1, 2)])
    ways["PID"] = (f"KP {sig(kp)}, KD {sig(kd)}", make, time.time() - start)
    start = time.time()
    env = Counted()
    env.who = "learned"
    policy = cross_entropy(env, generations=12, population=30, elite=6)
    ways["learned"] = ("cross-entropy, 12 generations of 30", lambda e: policy, time.time() - start)

    results = {who: [score(make, s) for s in TEST] for who, (_, make, _) in ways.items()}
    floor = [score(nothing, s) for s in TEST]
    rows, lines = [], []
    print("| Way | Setting | Tries before the test | Preparing, s | Mean time up, s | Whole episode, of 40 "
          "| Mean hardest kick, °/s |")
    print("|---|---|---|---|---|---|---|")
    for who, (setting, _, seconds) in ways.items():
        r = results[who]
        up = sum(steps for steps, _ in r) / len(r) / STEPS_A_SECOND
        whole = sum(steps == LIMIT for steps, _ in r)
        kick = sum(k for _, k in r) / len(r)
        print(f"| {who} | {setting} | {tries[who]} | {seconds:.1f} | {up:.1f} | {whole} | {kick:.0f} |")
        lines.append(result_line(who, r, tries[who]))
    up = sum(steps for steps, _ in floor) / len(floor) / STEPS_A_SECOND
    print(f"| *(floor) doing nothing* | – | 0 | 0 | {up:.1f} | {sum(st == LIMIT for st, _ in floor)} | "
          f"{sum(k for _, k in floor) / len(floor):.0f} |")
    lines.append(result_line("doing nothing", floor, 0))
    print()
    print("| A against B | A better on | B better on | Same on | p (one-sided) | A difference? |")
    print("|---|---|---|---|---|---|")
    for a, b in itertools.combinations(ways, 2):
        wins = sum(x > y for x, y in zip(results[a], results[b]))
        losses = sum(x < y for x, y in zip(results[a], results[b]))
        better, worse = (a, b) if wins >= losses else (b, a)
        p = sign_test(max(wins, losses), min(wins, losses))
        claim = f"yes: {better} is better" if p < P else "no"
        print(f"| {a} against {b} | {wins} | {losses} | {40 - wins - losses} | {'below 0.001' if p < 0.001 else sig(p, 2)} | {claim} |")
        if p < P:
            lines.append(difference_line(better, worse, max(wins, losses), min(wins, losses), p))
    print()
    print("The model of a person, with other numbers: mean time up, s (whole episodes, of 40)")
    for notice in (0.5, 1, 2):
        row = []
        for react in (0.1, 0.15, 0.2, 0.3):
            r = [lasts(lambda env: by_hand(env, notice, react), s) for s in TEST]
            row.append(f"react {react} s: {sum(r) / len(r) / STEPS_A_SECOND:.1f} ({sum(x == LIMIT for x in r)})")
        print(f"  notices {notice}°:", " · ".join(row))
    print()
    for line in lines:
        assert traceable(line) == [], traceable(line)
        print(line.text)
    return ways, results, lines


if __name__ == "__main__":
    main()
