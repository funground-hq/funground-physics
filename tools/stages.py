"""SIM-21 (FP-104): learn in stages, easy first, against learning the hard task directly for the same budget.

    python tools/stages.py           # 5 runs of each, about a minute on 4 cores
    python tools/stages.py --more    # the follow-up: 20 more runs of each, compared run by run, about 4 minutes

The task is lane B1's balance (`Balance`, as in SIM-11), in three stages:
  stage 1  the start leans up to 3° (Balance as it is), no kicks
  stage 2  the start leans up to 12°, no kicks
  stage 3  the start leans up to 12°, and the pole is kicked 240 °/s, left or right, at 2, 6 and 10 s
Stage 3 is the task both learners are tested on: seeds 1-40, which neither trained on (training uses 1000 onwards,
the learner's own check 1500 onwards).

In stages: the cross-entropy method starts on stage 1. After each generation it is told its best policy's score on
that generation's episodes (FP-96: the best so far is re-played on them); when that score is at least 475 of 500
steps, the next generation plays the next stage. The learner's state (its mean and spread) carries on unchanged.
Directly: the same method, the same size, on stage 3 from the start. Both play exactly the same number of episodes.

The kick was chosen before the comparison, from the direct way alone: at 60 °/s both ways held every test start, so
the direct way was trained once (training seed 0) at 100 to 250 °/s, and 240 °/s, where it held about half, was
kept. Fixed before the comparison: the threshold (475 of 500 steps), the stages, the kick, the size (15 generations
of 30, 3 episodes each), 5 runs of each (training seeds 10-14), and the comparison: for each test start, the two ways' total steps over
their 5 runs; a two-sided sign test on the starts where they differ, a difference claimed below 0.05.
"""
import math
import multiprocessing

from funground_physics.honest import Explanation, Value, sig
from funground_physics.learn import Balance, cross_entropy

THRESHOLD = 475
GENERATIONS, POPULATION, ELITE, EPISODES = 15, 30, 6, 3
RUNS = range(10, 15)            # not 0: run 0 of the direct way was used to choose the kick
TEST = range(1, 41)
KICK = 240.0                    # °/s; at 60 both ways held every test start (see DD-013)


class Staged(Balance):
    """Balance in stages: how far the start may lean, and whether the pole is kicked. It counts its episodes."""
    LEANS = {1: 3.0, 2: 12.0, 3: 12.0}
    KICK_STEPS = (60, 180, 300)        # agent steps: 2, 6 and 10 s

    def __init__(self, stage: int = 1) -> None:
        super().__init__()
        self.stage, self.episodes = stage, 0

    def reset(self, seed=None, options=None):
        self.episodes += 1
        return super().reset(seed=seed, options=options)

    def build(self, world) -> None:
        w, y = self.width, 300
        self.middle = w / 2
        world.line(20, y + 14, w - 20, y + 14)
        self.cart = world.box(self.middle, y, 70, 24, friction=0.0)
        self.cart.fill = "steelblue"
        world.slider(self.cart, None, self.middle, y, direction=0, limits=(-self.TRACK - 10, self.TRACK + 10))
        most = self.LEANS[self.stage]
        lean = self.random.uniform(-most, most)
        self.kicks = [self.random.choice((-1, 1)) * KICK for _ in self.KICK_STEPS]
        top, length, a = y - 12, 130, math.radians(lean)
        self.pole = world.box(self.middle + math.sin(a) * length / 2, top - math.cos(a) * length / 2, 8, length,
                              angle=lean, density=0.5)
        self.pole.fill = "darkorange"
        self.hinge = world.hinge(self.pole, self.cart, self.middle, top)

    def act(self, action) -> None:
        if self.stage == 3 and self.steps in self.KICK_STEPS and self.world.steps % self.frame_skip == 0:
            self.pole.spin = self.pole.spin + self.kicks[self.KICK_STEPS.index(self.steps)]
        super().act(action)


def train(way, seed):
    """One run: the policy, its stage log [(generation, stage played, best score, moved on)], its episodes."""
    env = Staged(1 if way == "in stages" else 3)
    log = []

    def progress(generation, best_score, best):
        moved = way == "in stages" and best_score >= THRESHOLD and env.stage < 3
        log.append((generation, env.stage, best_score, moved))
        if moved:
            env.stage += 1

    policy = cross_entropy(env, generations=GENERATIONS, population=POPULATION, elite=ELITE, episodes=EPISODES,
                           seed=seed, progress=progress)
    return policy, log, env.episodes


def test(policy):
    env = Staged(3)
    steps = []
    for seed in TEST:
        observation, _ = env.reset(seed=seed)
        while True:
            observation, _, fell, cut, _ = env.step(policy(observation))
            if fell or cut:
                steps.append(env.steps)
                break
    return steps


def job(args):
    way, seed = args
    policy, log, episodes = train(way, seed)
    return way, seed, log, episodes, test(policy)


def two_sided(wins, losses):
    n = wins + losses
    if not n:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(max(wins, losses), n + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def stage_log(log):
    """The stage log, one row a generation, with a bar for the best score."""
    rows = []
    for generation, stage, score, moved in log:
        bar = "█" * round(score / 500 * 30)
        rows.append(f"  gen {generation:2d}  stage {stage}  best {score:5.1f} {bar:<30}"
                    + ("  ≥ 475: on to the next stage" if moved else ""))
    return rows


def main():
    with multiprocessing.Pool() as pool:
        done = pool.map(job, [(way, seed) for way in ("in stages", "directly") for seed in RUNS])
    lines = []
    for way in ("in stages", "directly"):
        print(f"\n{way}:")
        for _, seed, log, episodes, steps in (d for d in done if d[0] == way):
            reached = max(stage for _, stage, _, _ in log)
            print(f" training seed {seed}: {episodes} episodes; reached stage {reached}; on stage 3's 40 test starts "
                  f"{sum(steps) / len(steps) / 30:.1f} s up on average, the whole 16.7 s on {sum(s == 500 for s in steps)}")
            if way == "in stages":
                print(*stage_log(log), sep="\n")
    totals = {way: [sum(d[4][i] for d in done if d[0] == way) for i in range(len(TEST))]
              for way in ("in stages", "directly")}
    wins = sum(a > b for a, b in zip(totals["in stages"], totals["directly"]))
    losses = sum(a < b for a, b in zip(totals["in stages"], totals["directly"]))
    p = two_sided(wins, losses)
    means = {way: sum(t) / len(t) / len(RUNS) / 30 for way, t in totals.items()}
    whole = {way: sum(s == 500 for d in done if d[0] == way for s in d[4]) for way in totals}
    print(f"\nover 5 runs each, on the same 40 unseen stage-3 starts: in stages {means['in stages']:.1f} s up on "
          f"average, directly {means['directly']:.1f} s; the whole episode on {whole['in stages']} and "
          f"{whole['directly']} of 200")
    print(f"per start (total over the 5 runs): in stages longer on {wins}, directly longer on {losses}, "
          f"the same on {len(TEST) - wins - losses}; two-sided sign test p {sig(p, 2)}")
    verdict = ("a difference" if p < 0.05 else "no difference shown")
    lines.append(Explanation("result", (
        f"on the same 40 unseen starts of stage 3, learning in stages kept the pole up {means['in stages']:.1f} s on "
        f"average over 5 runs, learning directly {means['directly']:.1f} s, for the same number of episodes; in "
        f"stages was longer on {wins} starts and shorter on {losses}: {verdict} (two-sided sign test, p "
        f"{sig(p, 2)}, threshold 0.05)"), (
            Value("starts", 40), Value("in stages", round(means["in stages"], 1), "s"), Value("runs", 5),
            Value("directly", round(means["directly"], 1), "s"), Value("longer", wins), Value("shorter", losses),
            Value("p", float(sig(p, 2))), Value("threshold", 0.05), Value("stage", 3))))
    for line in lines:
        print(line.text)
    return done, lines


MORE = range(15, 35)


def more():
    """The follow-up, fixed after the main comparison and before running it: 20 more runs of each (training seeds
    15-34). Each run scores the number of test starts it holds for the whole episode; runs are paired by training
    seed; a two-sided sign test, a difference claimed below 0.05."""
    with multiprocessing.Pool() as pool:
        done = pool.map(job, [(way, seed) for way in ("in stages", "directly") for seed in MORE])
    held = {way: {seed: sum(s == 500 for s in steps) for w, seed, _, _, steps in done if w == way}
            for way in ("in stages", "directly")}
    stuck = {way: sum(max(st for _, st, _, _ in log) < 3 for w, _, log, _, _ in done if w == way)
             for way in held}
    for way in held:
        counts = sorted(held[way].values())
        print(f"{way}: whole episodes per run, of 40, sorted: {counts}; all 40 on "
              f"{sum(c == 40 for c in counts)} of 20 runs; never reached stage 3: {stuck[way]}")
    wins = sum(held["in stages"][s] > held["directly"][s] for s in MORE)
    losses = sum(held["in stages"][s] < held["directly"][s] for s in MORE)
    p = two_sided(wins, losses)
    print(f"paired by training seed: in stages better on {wins}, directly on {losses}, the same on "
          f"{len(MORE) - wins - losses}; two-sided sign test p {sig(p, 2)}: "
          + ("a difference" if p < 0.05 else "no difference shown"))
    return held, stuck, (wins, losses, p)


if __name__ == "__main__":
    import sys
    more() if "--more" in sys.argv else main()
