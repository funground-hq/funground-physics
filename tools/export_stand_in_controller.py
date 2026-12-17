"""FP-114: train a stand-in controller with the gaps on and write it to a plain file. Simulation; real hardware not
tested.

    python tools/export_stand_in_controller.py                     # writes examples/controllers/stand_in.json
    python tools/export_stand_in_controller.py --full              # trained at the full gaps only (the first file)
    python tools/export_stand_in_controller.py --check FILE        # its score on starts 1-40, gaps at 0, 0.5 and 1

The learner is DD-017's: the package's cross_entropy, 25 generations of 20, the best 5 kept, 5 episodes each,
training seed 0, with the gaps drawn afresh each episode, their size too (`Gaps.drawn_scale(0, 1)`: each episode
draws a scale from 0 to 1, then the knobs at that scale; DD-017's drawn-scale comparison). `--full` trains with the
gaps always at the full guessed ranges (`Gaps()`), as the first file was. The file is
`funground_physics.stand_in_controller`'s format; `Controller` runs it with no physics.
"""
import statistics
import sys
from pathlib import Path

from funground_physics.learn import Gaps, ServoStand, cross_entropy, run_episode
from funground_physics.stand_in_controller import Controller, export

OUT = Path(__file__).resolve().parent.parent / "examples" / "controllers" / "stand_in.json"
TEST = range(1, 41)


def check(path):
    controller = Controller.load(str(path))
    for name, env in (("gaps off", ServoStand()), ("gaps at half", ServoStand(gaps=Gaps.scaled(0.5))),
                      ("gaps on", ServoStand(gaps=Gaps()))):
        scores = []
        for seed in TEST:
            controller.reset()
            # the runner gets the lean and lean speed in degrees, as a sensor would give them (rebuilt from the
            # scaled observation here, so to within rounding: tests/test_stand_in_controller.py checks the bits)
            scores.append(run_episode(env, lambda obs: [controller.step(obs[0] * 30, obs[1] * 200) / 60],
                                      seed=seed))
        print(f"{name}: median {statistics.median(scores):g} of {env.max_steps} steps, "
              f"{sum(s >= env.max_steps for s in scores)} of {len(scores)} starts held all of it")


def main():
    if "--check" in sys.argv:
        return check(sys.argv[sys.argv.index("--check") + 1])
    full = "--full" in sys.argv
    gaps, said = (Gaps(), "Gaps()") if full else (Gaps.drawn_scale(0.0, 1.0), "Gaps.drawn_scale(0, 1)")
    env = ServoStand(gaps=gaps)
    policy = cross_entropy(env, generations=25, population=20, elite=5, episodes=5, seed=0)
    export(policy, env, str(OUT), trained=f"cross_entropy on ServoStand(gaps={said}): 25 generations of 20, the best "
           "5 kept, 5 episodes each, training seed 0 (tools/export_stand_in_controller.py, FP-114). Simulation; real "
           "hardware not tested")
    print(f"wrote {OUT.relative_to(OUT.parent.parent.parent)}")
    check(OUT)


if __name__ == "__main__":
    main()
