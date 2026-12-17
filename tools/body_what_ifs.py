"""SIM-30 path step 4 (FP-102), an explore: which small change to the body lets one scripted step catch half the falls?

    python tools/body_what_ifs.py                 # every what-if, one change at a time; about 15 minutes on 4 cores
    python tools/body_what_ifs.py "foot width" 0.07  # one what-if
    python tools/body_what_ifs.py --combinations     # two pairs of the changes that helped the step most

Every body here is a WHAT-IF, NOT THE BUILT FIGURE: a stand-in changed in code, one thing at a time, and its lines say
so. None is adopted: changing the real figure changes printed parts, and that is the maintainer's call.

The test case is FP-101's: SIM-27's push 4 (0.1 s at 4 m/s², at 2, 5 and 8 s), seeds 1-40 to test, 500-539 to tune.
For each body:
  1. standing still, on both seed sets: how many fall;
  2. the scripted step of tools/scripted_step.py, its setting picked again for this body from 48 (R 0|8,
     LIFT 30|50, T_LIFT 0.05|0.1 s, K 4|6|8 cm, D 5|10 mm; T_SHIFT 0.05 s, roll sign +1), by how many of the tuning
     seeds' falls it stands through to the end, then how many of their standers it keeps;
  3. that setting on seeds 1-40: of the seeds where standing still falls, how many the step stands through.
The done line (DD-010): at least half of them.
"""
import dataclasses
import itertools
import json
import multiprocessing
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import scripted_step  # noqa: E402

import funground_physics.motors as motors  # noqa: E402
from funground_physics.figure import HEEL, Figure, stand_in  # noqa: E402
from funground_physics.honest import Value, sig  # noqa: E402
from funground_physics.learn import Stand  # noqa: E402

AS_BUILT = {"heel": HEEL, "foot width": 0.05, "leg spacing": 0.045, "torso mass": 0.35, "torso height": 0.10,
            "servo speed": 1.0}
UNITS = {"heel": ("cm", 100), "foot width": ("cm", 100), "leg spacing": ("cm", 100), "torso mass": ("kg", 1),
         "torso height": ("cm", 100), "servo speed": ("x the MG996R's", 1)}
WHAT_IFS = [("as built", None), ("heel", 0.05), ("heel", 0.06), ("foot width", 0.06), ("foot width", 0.07),
            ("foot width", 0.08), ("leg spacing", 0.055), ("leg spacing", 0.065), ("torso mass", 0.25),
            ("torso mass", 0.15), ("torso height", 0.075), ("torso height", 0.05), ("servo speed", 2.0),
            ("servo speed", 4.0)]
COMBINATIONS = [("foot width + leg spacing", (0.08, 0.055)), ("foot width + heel", (0.08, 0.05))]
GRID = [dict(R=r, T_SHIFT=0.05, LIFT=lift, T_LIFT=tl, K=k, ROLL_SIGN=1, D=d) for r, lift, tl, k, d in
        itertools.product((0, 8), (30, 50), (0.05, 0.1), (0.04, 0.06, 0.08), (0.005, 0.01))]
TUNE, TEST = range(500, 540), range(1, 41)


def rig(what, value):
    """The stand-in with one thing changed, and a line saying so. A combination is "a + b", with a tuple of values."""
    if what == "as built":
        return stand_in()
    whats, values = what.split(" + "), value if isinstance(value, (tuple, list)) else (value,)
    r = stand_in(heel=values[whats.index("heel")]) if "heel" in whats else stand_in()
    for w, v in zip(whats, values):
        r = _change(r, w, v)
    return r


def _change(r, what, value):
    if what == "servo speed":
        return r
    bones, joints = list(r.bones), list(r.joints)
    if what == "foot width":
        bones = [dataclasses.replace(b, size=(b.size[0], value, b.size[2])) if b.name.startswith("foot") else b
                 for b in bones]
    elif what == "leg spacing":
        def y(p):
            return (p[0], value if p[1] > 0 else -value, p[2]) if abs(abs(p[1]) - 0.045) < 1e-9 else p
        bones = [dataclasses.replace(b, start=y(b.start), end=y(b.end)) for b in bones]
        joints = [dataclasses.replace(j, point=y(j.point)) for j in joints]
    elif what == "torso mass":
        bones = [dataclasses.replace(b, mass=value) if b.name == "torso" else b for b in bones]
    elif what == "torso height":
        bones = [dataclasses.replace(b, end=(0, 0, 0.235 + value), size=(0.08, 0.12, value)) if b.name == "torso"
                 else b for b in bones]
    unit, k = UNITS[what]
    line = (f"what-if, not the built figure: the {what} is {sig(value * k)} {unit}, not {sig(AS_BUILT[what] * k)} "
            f"{unit}", (Value(what, value * k, unit), Value(f"{what} as built", AS_BUILT[what] * k, unit)))
    return dataclasses.replace(r, bones=tuple(bones), joints=tuple(joints), changes=r.changes + (line,))


class Body(Stand):
    """Stand, on a what-if body; with a scripted step in charge when `setting` is given."""

    def __init__(self, what, value, setting=None):
        self.what, self.value, self.setting = what, value, setting
        whats = what.split(" + ")
        values = value if isinstance(value, (tuple, list)) else (value,)
        speed = values[whats.index("servo speed")] if "servo speed" in whats else 1.0
        super().__init__(push=4, spec=dataclasses.replace(motors.MG996R, top_speed=motors.MG996R.top_speed * speed))

    def build(self, world):
        world.ground(size=4, tiles=16)
        self.figure = Figure(world, rig(self.what, self.value), servos=self._spec)
        self.torso = self.figure.root
        self.pushes = [self.random.uniform(0, 6.283185307179586) for _ in self.PUSH_TIMES]
        self._set = [0.0] * self.action_space.shape[0]
        self._last = (0.0, 0.0)
        if self.setting is not None:
            self.stepper = scripted_step.Stepper(self, **self.setting)

    def act(self, action):
        if self.setting is None:
            return super().act(action)
        return scripted_step.StepStand.act(self, action)


def fell(args):
    what, value, setting, seed = args
    env = Body(what, value, setting)
    env.reset(seed=seed)
    while True:
        _, _, done, cut, _ = env.step([0.0] * 4)
        if done or cut:
            return bool(done)


def study(what, value, pool):
    def falls(setting, seeds):
        return pool.map(fell, [(what, value, setting, s) for s in seeds])

    still_tune, still_test = falls(None, TUNE), falls(None, TEST)
    tune_fallers = [s for s, f in zip(TUNE, still_tune) if f]
    tune_standers = [s for s, f in zip(TUNE, still_tune) if not f]
    test_fallers = [s for s, f in zip(TEST, still_test) if f]
    out = dict(what=what, value=value, still_falls_tune=len(tune_fallers), still_falls_test=len(test_fallers))
    if not tune_fallers or not test_fallers:
        return out | dict(note="standing still does not fall: nothing for a step to catch")
    scores = []
    for g in GRID:
        caught = len(tune_fallers) - sum(falls(g, tune_fallers))
        kept = len(tune_standers) - sum(falls(g, tune_standers))
        scores.append((caught, kept, g))
    caught, kept, best = max(scores, key=lambda c: (c[0], c[1]))
    step_test = falls(best, TEST)
    stood = sum(not s for s, f in zip(step_test, still_test) if f)
    toppled = sum(s for s, f in zip(step_test, still_test) if not f)
    return out | dict(best=best, tune_caught=caught, tune_kept=kept, test_caught=stood,
                      half=len(test_fallers) / 2, reaches_half=stood >= len(test_fallers) / 2,
                      test_toppled=toppled, test_standers=40 - len(test_fallers),
                      stands_still=40 - len(test_fallers), stands_step=sum(not s for s in step_test))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        values = tuple(float(v) for v in sys.argv[2:])
        todo = [(sys.argv[1], values[0] if len(values) == 1 else values)]
    else:
        todo = WHAT_IFS + (COMBINATIONS if "--combinations" in sys.argv else [])
    if sys.argv[1:] == ["--combinations"]:
        todo = COMBINATIONS
    with multiprocessing.Pool() as pool:
        for what, value in todo:
            print(json.dumps(study(what, value, pool)), flush=True)
