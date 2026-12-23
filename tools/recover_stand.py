"""Can the stand-in recover from a push at all? Hand-written controllers, not learning (FP-98).

    python tools/recover_stand.py

DD-009 asked a learner to beat standing still with a 6 cm heel at push 5. Before asking again, this asks the body:
1. an ankle-then-hip recovery controller, built from FP-88's PIDs, tuned on seeds 500 to 519 and tested on 1 to 40;
2. the strongest response there is: when the figure leans 3°, ankles and hips go at once to the ends of their
   travel (ankles 45°, hips 60°), in every combination of directions, on the pushes standing still does not survive.
It also runs the recovery controller at push 4 with the heel as built (4 cm), for a fair done line.
About two minutes. Needs the 3D extra (MuJoCo).
"""
import itertools
import math

from funground_physics.control import PID
from funground_physics.learn import Stand

TUNE, TEST = range(500, 520), range(1, 41)


def recovery(env, ankle_kp, ankle_kd, hip_kp, hip_from):
    """Ankles first: a PID on each lean (degrees in, action out). Past `hip_from` degrees, the hips join in."""
    pids = [PID(kp=k, kd=d, limits=(-1, 1)) for k, d in ((ankle_kp, ankle_kd),) * 2 + ((hip_kp, 0.0),) * 2]

    def rule(obs):
        if env.steps == 0:
            for pid in pids:
                pid.reset()
        forward, sideways = obs[0] * 30, obs[1] * 30
        ankles = [pids[0](forward, 1 / 30), pids[1](sideways, 1 / 30)]
        hips = [pids[2](forward, 1 / 30), pids[3](sideways, 1 / 30)]
        return ankles + (hips if max(abs(forward), abs(sideways)) > hip_from else [0.0, 0.0])
    return rule


def still(env):
    return lambda obs: [0.0, 0.0, 0.0, 0.0]


class FullTravel(Stand):
    RANGE = 60.0                     # an action of 1 asks 60°; each joint stops at its own limit (ankles 45°)


def episode(make_rule, seed, push, heel, env_class=Stand):
    env = env_class(push=push, heel=heel)
    rule = make_rule(env)
    obs, _ = env.reset(seed=seed)
    while True:
        obs, _, terminated, truncated, _ = env.step(rule(obs))
        if terminated or truncated:
            return env, truncated and not terminated


def upright(make_rule, seeds, push=5, heel=0.06):
    return sum(episode(make_rule, s, push, heel)[1] for s in seeds)


def strongest(ankle, hip, at=3.0):
    def make(env):
        def rule(obs):
            lean = obs[0] * 30
            way = (1 if lean > 0 else -1) if abs(lean) > at else 0
            return [ankle * way, 0.0, hip * way, 0.0]
        return rule
    return make


def main():
    grid = list(itertools.product((0.02, 0.05, 0.1), (0.0, 0.003, 0.01), (-0.06, -0.02, 0.0, 0.02, 0.06), (0.0, 5.0)))
    scored = sorted(((upright(lambda env, p=p: recovery(env, *p), TUNE), p) for p in grid), reverse=True)
    base = upright(still, TUNE)
    print(f"1. tuned on seeds 500 to 519 (6 cm heel, push 5): standing still {base} of 20; "
          f"the best of {len(grid)} controllers {scored[0][0]}; {sum(n > base for n, _ in scored)} beat standing still")
    best = scored[0][1]
    for name, make in (("standing still", still), (f"recovery {best}", lambda env: recovery(env, *best))):
        print(f"   {name:40} seeds 1 to 10: {upright(make, range(1, 11))} of 10;  1 to 40: {upright(make, TEST)} of 40")

    fallen = [s for s in TEST if not episode(still, s, 5, 0.06)[1]]
    fatal = [s for s in fallen if episode(still, s, 5, 0.06)[0].steps < 100][:6]
    angles = [round(math.degrees(episode(still, s, 5, 0.06)[0].pushes[0])) % 360 for s in fatal]
    print(f"2. standing still falls on {len(fallen)} of 40; within a second of the first push on {len(fatal)} "
          f"shown (first push from {angles}°: 0° pushes it forward, 180° backward, along its feet)")
    lasted = {s: episode(still, s, 5, 0.06)[0].steps for s in fatal}
    print(f"   standing still lasts {lasted} steps")
    for ankle, hip in itertools.product((-1, 0, 1), repeat=2):
        runs = [episode(strongest(ankle, hip), s, 5, 0.06, FullTravel) for s in fatal]
        print(f"   ankles {ankle:+d}, hips {hip:+d} at full travel: lasts {[env.steps for env, _ in runs]}, "
              f"upright {sum(ok for _, ok in runs)}")

    print("3. push 4, heel as built (4 cm), seeds 1 to 10:")
    for name, make in (("standing still", still), (f"recovery {best}", lambda env: recovery(env, *best)),
                       ("hand rule (ankles against the lean)", lambda env: lambda o: [max(-1, min(1, -o[0])),
                                                                                  max(-1, min(1, -o[1])), 0, 0])):
        print(f"   {name:40} {upright(make, range(1, 11), push=4, heel=None)} of 10")


if __name__ == "__main__":
    main()
