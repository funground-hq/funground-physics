"""SIM-30 path step 1 (FP-101): can one planned, scripted step catch the pushes standing still cannot?

    python tools/scripted_step.py            # the test: seeds 1-40, about 10 s
    python tools/scripted_step.py --sweep    # when to step: the trigger distance, on the tuning seeds, about a minute
    python tools/scripted_step.py --shove    # the rejected test case: a 1 s shove, on its tuning fallers

The test case is SIM-27's: the stand-in with its heel as built (4 cm), pushed at 4 m/s² for 0.1 s at 2, 5 and 8 s.
Standing still, it falls on 27 of seeds 1-40; some falls come about 0.5 s after a push, some 1.1 to 1.4 s after.

The step, run every agent step (30 a second):
  watch    the capture point, the balance point plus its speed divided by sqrt(g / its height): where the figure
           would have to put a foot to stop. Before 1.9 s, note where the balance point rests.
  trigger  once the capture point is more than D from that rest point: one step, for the whole episode.
  shift    both hip rolls R degrees and both ankle rolls -R, to move the weight onto the stance leg (the side the
           fall is not going; the right leg when the fall is straight forward or back).
  lift     after T_SHIFT s, the swing hip pitches toward a target K m from the foot, in the direction the capture
           point moved; the knee bends LIFT degrees for T_LIFT s; the ankle keeps the foot level.
  place    the knee straightens and the foot goes down at the target.
The setting was picked from 192 (R 0|8, T_SHIFT 0|0.05, LIFT 30|50, T_LIFT 0.05|0.1, K 0.04|0.06|0.08,
ROLL_SIGN +1|-1, D 0.005|0.01) on the 29 seeds of 500-539 where standing still falls; seeds 1-40 were not looked at.
"""
import argparse
import dataclasses
import math

import funground_physics.motors as motors
from funground_physics.learn import Stand

LEG = 0.17                 # m, hip to ankle, the stand-in at scale 1
SIDES = ("left", "right")
PUSHES = (60, 150, 240)    # agent steps at which the pushes begin (2, 5 and 8 s)
SETTING = dict(R=8, T_SHIFT=0.05, LIFT=50, T_LIFT=0.1, K=0.06, ROLL_SIGN=1, D=0.005)
TUNE_FALLERS = (500, 502, 504, 506, 507, 508, 510, 512, 513, 515, 516, 517, 518, 519, 520, 522, 523, 524, 525,
                526, 527, 528, 531, 534, 535, 536, 537, 538, 539)
SHOVE_FALLERS = (502, 504, 506, 507, 508, 510, 512, 516, 518, 525, 528, 534, 536)


@dataclasses.dataclass
class Stepper:
    """One planned step, driven by the capture point. See the module's note for the phases."""
    env: Stand
    R: float = 8
    T_SHIFT: float = 0.05
    LIFT: float = 50
    T_LIFT: float = 0.1
    K: float = 0.06
    ROLL_SIGN: int = 1
    D: float = 0.005

    def __post_init__(self):
        self.phase, self.t0, self.last, self.rest, self.began = "idle", 0.0, None, None, None

    def capture(self):
        bx, by, bz = self.env.figure.balance_point
        if self.last is None:
            self.last = (bx, by)
            return bx, by
        dt = self.env.frame_skip * self.env.world.step_size
        vx, vy = (bx - self.last[0]) / dt, (by - self.last[1]) / dt
        self.last = (bx, by)
        w = math.sqrt(9.8 / max(bz, 0.05))
        return bx + vx / w, by + vy / w

    def __call__(self):
        f, t = self.env.figure, self.env.world.time
        cx, cy = self.capture()
        if self.phase == "idle" and t < 1.9:
            self.rest = f.balance_point[:2]
        if self.phase == "idle" and self.rest is not None and self.began is None:
            if math.hypot(cx - self.rest[0], cy - self.rest[1]) > self.D:
                side_fall = cy - f.balance_point[1]
                self.swing = "right" if side_fall < -0.01 else "left"
                self.stance = "right" if self.swing == "left" else "left"
                self.phase, self.t0 = "shift", t
                self.began = t
        if self.phase == "idle":
            return
        side = 1 if self.stance == "right" else -1          # +R hip roll moves the weight to the right foot
        pose = {f"hip roll {s}": side * self.R for s in SIDES} | {f"ankle roll {s}": -side * self.R for s in SIDES}
        dt = t - self.t0
        if dt >= self.T_SHIFT:
            foot = f.bodies[f"foot {self.swing}"].position
            if self.phase == "shift":
                ux, uy = cx - self.rest[0], cy - self.rest[1]
                n = math.hypot(ux, uy) or 1.0
                self.tx, self.ty = foot[0] + self.K * ux / n, foot[1] + self.K * uy / n
                self.phase = "lift"
            dx = max(-0.9, min(0.9, (self.tx - foot[0]) / LEG))
            dy = max(-0.9, min(0.9, (self.ty - foot[1]) / LEG))
            hip = -math.degrees(math.asin(dx))
            roll = self.ROLL_SIGN * math.degrees(math.asin(dy)) + side * self.R
            knee = self.LIFT if dt < self.T_SHIFT + self.T_LIFT else 0.0
            if knee == 0.0:
                self.phase = "place"
            pose |= {f"hip pitch {self.swing}": hip, f"knee {self.swing}": knee,
                     f"ankle pitch {self.swing}": -(hip + knee),
                     f"hip roll {self.swing}": roll, f"ankle roll {self.swing}": -roll}
        f.pose(pose)


class StepStand(Stand):
    """Stand, with the scripted step in charge of the servos; the action is ignored."""
    setting = SETTING

    def build(self, world):
        super().build(world)
        self.stepper = Stepper(self, **self.setting)

    def act(self, action):
        if self.world.steps % self.frame_skip == 0:
            self.stepper()
        angle = self._pushing()
        if angle is not None and self.push:
            self.torso.thrust((self.push * math.cos(angle), self.push * math.sin(angle), 0.0))


def run(seed, setting=None, push=4.0, push_seconds=None, spec=None):
    """One episode: (agent steps, fell). Standing still when setting is None."""
    if setting is None:
        env = Stand(push=push, push_seconds=push_seconds, spec=spec)
    else:
        env = type("Stepping", (StepStand,), {"setting": setting})(push=push, push_seconds=push_seconds, spec=spec)
    env.reset(seed=seed)
    while True:
        _, _, done, cut, _ = env.step([0.0] * 4)
        if done or cut:
            return env.steps, bool(done)


def test(setting=SETTING):
    still = {s: run(s) for s in range(1, 41)}
    step = {s: run(s, setting) for s in range(1, 41)}
    fallers = [s for s in still if still[s][1]]
    caught = 0
    for s in fallers:                                   # did the step outlast the push that felled standing still?
        k = max(i for i, p in enumerate(PUSHES) if p < still[s][0])
        end = PUSHES[k + 1] if k + 1 < len(PUSHES) else 300
        caught += step[s][0] >= end or not step[s][1]
    standers = [s for s in still if not still[s][1]]
    print(f"standing still stands on {40 - len(fallers)} of 40; the step on {sum(not f for _, f in step.values())}")
    print(f"of the {len(fallers)} where standing still falls: the step outlasts the fatal push on {caught}, "
          f"stands to the end on {sum(not step[s][1] for s in fallers)} (half would be {len(fallers) / 2:g})")
    print(f"of the {len(standers)} where standing still stands: the step falls on {sum(step[s][1] for s in standers)}")


def sweep():
    standers = [s for s in range(500, 540) if s not in TUNE_FALLERS]
    for d in (0.005, 0.01, 0.02, 0.03, 0.045):
        for k in (0.06, 0.08):
            setting = SETTING | dict(D=d, K=k)
            a = sum(not run(s, setting)[1] for s in TUNE_FALLERS)
            b = sum(not run(s, setting)[1] for s in standers)
            print(f"D {d} m, K {k} m: stands on {a} of {len(TUNE_FALLERS)} fallers and {b} of {len(standers)} standers")


def shove():
    for speed_up in (1, 4):                              # 4: servos four times as fast, a what-if, not a part
        spec = dataclasses.replace(motors.MG996R, top_speed=motors.MG996R.top_speed * speed_up)
        a = sum(not run(s, SETTING, push=1.5, push_seconds=1.0, spec=spec)[1] for s in SHOVE_FALLERS)
        print(f"a 1.5 m/s² shove for 1 s, servos {speed_up}x: the step stands on {a} of the "
              f"{len(SHOVE_FALLERS)} seeds standing still falls on")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sweep", action="store_true")
    p.add_argument("--shove", action="store_true")
    a = p.parse_args()
    sweep() if a.sweep else shove() if a.shove else test()
