"""Learn to stand: the stand-in figure keeps its balance when pushed (FP-94, the portfolio's SIM-27).

The figure from FP-92 with a servo at every joint (FP-93) stands on the ground. Three times in an episode it is
pushed, each time from a direction its seed chooses. The agent sees how the torso leans and how fast, and moves the
ankles and hips: the same four offsets on both legs.

    observation  torso lean forward and sideways (in 30°s), how fast each changes (in 100°/s), torso speed
                 forward and sideways (in m/s), and the four offsets it set last (so it knows where its legs are)
    action       four numbers from -1 to 1: ankle pitch, ankle roll, hip pitch, hip roll; each × 20° from straight
    reward       +1 for every step it stays up; an episode ends when the torso leans past 45° or sinks below 20 cm
    episode      10 s at most (300 agent steps); pushes at 2, 5 and 8 s, each for 0.1 s

Needs the 3D extra (MuJoCo).
"""
from __future__ import annotations

import math

from ..honest import Value
from ._env import Environment
from ._envs import ENVIRONMENTS
from ._spaces import Box

SIDES = ("left", "right")


class Stand(Environment):
    name = "stand"
    max_steps = 300
    width, height = 640, 480
    reward_text = ("+1 for every step the figure stays up", (Value("reward a step", 1),))
    failure_text = ("the torso leaned past 45° or sank below 20 cm", (Value("lean", 45, "°"), Value("height", 20, "cm")))
    RANGE = 20.0                         # degrees: an action of 1 sets a joint 20° from straight
    PUSH_TIMES = (2.0, 5.0, 8.0)         # seconds
    PUSH_SECONDS = 0.1

    def __init__(self, push: float = 15.0, spec=None) -> None:
        """push: the torso's acceleration during a push, m/s², for 0.1 s: a change of speed of push / 10 m/s."""
        super().__init__()
        self.push = float(push)
        self._spec = spec
        self.action_space = Box(-1, 1, 4, names=("ankle pitch", "ankle roll", "hip pitch", "hip roll"))
        self.observation_space = Box(-5, 5, 10, names=(
            "lean forward", "lean sideways", "leaning forward speed", "leaning sideways speed", "speed forward",
            "speed sideways", "ankle pitch set", "ankle roll set", "hip pitch set", "hip roll set"))

    def make_world(self):
        from ..three import World as World3D
        return World3D(gravity=9.8)

    def build(self, world) -> None:
        from ..figure import Figure, stand_in
        from ..motors import MG996R
        world.ground(size=4, tiles=16)
        world.view.target, world.view.distance, world.view.above, world.view.around = (0, 0, 0.15), 1.2, 15, 35
        self.figure = Figure(world, stand_in(), servos=self._spec or MG996R)
        self.torso = self.figure.root
        self.pushes = [self.random.uniform(0, 2 * math.pi) for _ in self.PUSH_TIMES]
        self._set = [0.0, 0.0, 0.0, 0.0]
        self._last = (0.0, 0.0)

    # ---- how the torso leans: from its up direction
    def lean(self) -> tuple[float, float]:
        """Degrees the torso leans forward (towards +x) and sideways (towards +y)."""
        ux, uy, uz = self.torso.up
        return math.degrees(math.atan2(ux, uz)), math.degrees(math.atan2(uy, uz))

    def _pushing(self):
        t = self.world.time
        for at, angle in zip(self.PUSH_TIMES, self.pushes):
            if at <= t < at + self.PUSH_SECONDS:
                return angle
        return None

    def act(self, action) -> None:
        if self.world.steps % self.frame_skip == 0:            # once an agent step, not every physics step
            self._set = [float(a) for a in action]
            ankle_pitch, ankle_roll, hip_pitch, hip_roll = (a * self.RANGE for a in self._set)
            pose = {}
            for side in SIDES:
                pose |= {f"ankle pitch {side}": ankle_pitch, f"ankle roll {side}": ankle_roll,
                         f"hip pitch {side}": hip_pitch, f"hip roll {side}": hip_roll}
            self.figure.pose(pose)
        angle = self._pushing()
        if angle is not None and self.push:
            self.torso.thrust((self.push * math.cos(angle), self.push * math.sin(angle), 0.0))

    def observe(self) -> list[float]:
        forward, sideways = self.lean()
        dt = self.frame_skip * self.world.step_size
        rate = ((forward - self._last[0]) / dt, (sideways - self._last[1]) / dt)
        self._last = (forward, sideways)
        vx, vy, _ = self.torso.velocity
        return [forward / 30, sideways / 30, rate[0] / 100, rate[1] / 100, vx, vy, *self._set]

    def reward(self) -> float:
        return 1.0

    def done(self) -> bool:
        forward, sideways = self.lean()
        return math.hypot(forward, sideways) > 45 or self.torso.position[2] < 0.20

    def info(self) -> dict:
        forward, sideways = self.lean()
        return {"lean": math.hypot(forward, sideways), "pushed": self._pushing() is not None}


ENVIRONMENTS["stand"] = Stand
