"""A spike for SIM-30 (S-463, FP-100): can one scripted step catch a push the ankles and hips cannot?

    python tools/step_spike.py

The pushes: the six seeds where the stand-in with a 6 cm heel, standing still, falls within a second of a push 5
(FP-98: no ankle or hip response catches them). The step, once the torso leans 3° along the feet:
  shift  both hip rolls ROLL° and both ankle rolls -ROLL°, to move the weight onto the right leg (ROLL 0: no shift);
  swing  after T0 s, the left hip pitches H° toward the fall and its knee bends LIFT°, for 0.08 s;
  place  the knee straightens, and the ankle keeps the foot level all along.
At the MG996R's speed, and with servos 4 times faster (a what-if, not a part). About four minutes.
"""
import dataclasses
import itertools
import math

import funground_physics.motors as motors
from funground_physics.learn import Stand

FATAL = (2, 9, 10, 11, 12, 15)
SWING = 0.08


class Stepper(Stand):
    def __init__(self, step, spec, **kw):
        super().__init__(spec=spec, **kw)
        self.roll, self.t0, self.hip, self.lift = step

    def build(self, world):
        super().build(world)
        self.began, self.way = None, 0

    def act(self, action):
        forward, _ = self.lean()
        if self.began is None and abs(forward) > 3:
            self.began, self.way = self.world.time, (1 if forward > 0 else -1)
        if self.began is not None and self.world.steps % self.frame_skip == 0:
            t = self.world.time - self.began
            pose = {f"hip roll {s}": self.roll for s in ("left", "right")}
            pose |= {f"ankle roll {s}": -self.roll for s in ("left", "right")}
            if t >= self.t0:
                hip = -self.way * self.hip                     # negative hip pitch swings the thigh forward
                knee = self.lift if t < self.t0 + SWING else 0.0
                pose |= {"hip pitch left": hip, "knee left": knee, "ankle pitch left": -(hip + knee)}
            self.figure.pose(pose)
        angle = self._pushing()
        if angle is not None and self.push:
            self.torso.thrust((self.push * math.cos(angle), self.push * math.sin(angle), 0.0))


def lasts(step, spec, seed):
    env = Stepper(step, spec, push=5, heel=0.06)
    env.reset(seed=seed)
    while True:
        _, _, terminated, truncated, _ = env.step([0.0] * 4)
        if terminated or truncated:
            return env.steps, truncated and not terminated


def main():
    still = [lasts((0, 99, 0, 0), motors.MG996R, s)[0] for s in FATAL]
    print(f"standing still lasts {still} steps (the push comes at step 60; 30 steps a second)")
    for speedup in (1, 4):
        motors.GAIN = 15.0 * speedup
        spec = dataclasses.replace(motors.MG996R, top_speed=motors.MG996R.top_speed * speedup)
        results = []
        for step in itertools.product((0, -8, 8), (0.0, 0.03), (10, 20, 30), (40, 70)):
            runs = [lasts(step, spec, s) for s in FATAL]
            results.append((sum(ok for _, ok in runs), sum(n for n, _ in runs), step, [n for n, _ in runs]))
        results.sort(reverse=True)
        caught = sum(r[0] > 0 for r in results)
        best = results[0]
        print(f"servos x{speedup}: {len(results)} steps tried; {caught} catch any push; the best "
              f"(roll, shift time, hip, lift) {best[2]} catches {best[0]} of 6 and lasts {best[3]}")
    motors.GAIN = 15.0


if __name__ == "__main__":
    main()
