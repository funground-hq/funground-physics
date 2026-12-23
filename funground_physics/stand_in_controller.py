"""A trained stand-in controller as a small plain file, and a runner that needs no physics (FP-114, SIM-32's slice).

**Simulation; real hardware not tested.** A controller trained on `learn.ServoStand` is a few numbers. This module
writes them to a JSON file with everything needed to use them outside the simulation: what goes in (the lean and
how fast it changes, in degrees and degrees a second), what comes out (the servo's angle, in degrees), how each is
scaled, and how often to decide (30 times a second). `Controller` reads the file and runs it with plain Python: no
Box2D, no MuJoCo, no FunGround, no numpy. Its answers are the simulation's, bit for bit, on the same inputs.

    from funground_physics.stand_in_controller import Controller

    controller = Controller.load("stand_in.json")
    servo = controller.step(lean=3.2, lean_speed=-14.0)     # degrees and °/s in, degrees out

    ┌───────────────┐  latest lean, lean speed   ┌──────────────┐  servo angle  ┌──────────────────┐
    │ link: sensor  │ ─────────────────────────► │  Controller  │ ────────────► │ link: the servo  │
    │ (never waits) │   30 times a second        │  .step()     │               │  (never waits)   │
    └───────────────┘                            └──────────────┘               └──────────────────┘

**The seam** (`Link`, `tick`): where the board link (FunGround's fg_link, DEV-26, being built) plugs in later. A link
has two methods, and **neither waits**: `latest_lean()` gives the newest reading already there (or `None` before the
first), never waiting for a fresh one; `send_servo(degrees)` hands the angle over and returns at once. `tick` is one
decision: read the latest, step, send. The caller's clock calls it 30 times a second; nothing here sleeps.

Signs, as in `ServoStand`, seen from the side with forward to the right: the lean is positive when the body leans
forward (the way a forward push tips it); the servo angle is the body's angle against the foot, positive when the
body is turned forward.
"""
from __future__ import annotations

import json
from typing import Protocol

from ._exact import tanh

FORMAT = "funground stand-in controller"
VERSION = 1
UNTESTED = "simulation; real hardware not tested"


def export(policy, env, path: str | None = None, *, trained: str = "") -> dict:
    """Write a LinearPolicy trained on a ServoStand to `path` (if given) as the file's dictionary, and return it."""
    if env.name != "servo stand":
        raise ValueError(f"this file format is for the servo stand, not {env.name!r}")
    if len(policy.weights) != 4:
        raise ValueError(f"a stand-in controller has 4 weights (3 inputs and a constant), not {len(policy.weights)}")
    low, high = env.action_space.low[0], env.action_space.high[0]
    data = {
        "format": FORMAT,
        "version": VERSION,
        "honest": UNTESTED,
        "environment": env.name,
        "decisions_per_second": round(1 / (env.physics_step * env.frame_skip)),
        "inputs": [
            {"name": "lean", "unit": "degrees", "divide_by": 30.0,
             "meaning": "the body's lean from upright, positive forward, as the sensor reads it"},
            {"name": "lean speed", "unit": "degrees per second", "divide_by": 200.0,
             "meaning": "how fast the lean changes, positive leaning further forward"},
            {"name": "servo angle asked", "unit": "degrees", "divide_by": float(env.RANGE),
             "meaning": "the controller's own last output; 0 before the first decision"},
        ],
        "output": {"name": "servo angle", "unit": "degrees", "low": low, "high": high,
                   "multiply_by": float(env.RANGE),
                   "meaning": "the body's angle against the foot, positive with the body turned forward",
                   "how": "low + (tanh(sum) + 1) / 2 × (high - low), then × multiply_by"},
        "weights": list(policy.weights),
        "weights_mean": "sum = weights[3] + weights[0] × input 0 + weights[1] × input 1 + weights[2] × input 2, "
                        "each input divided by its divide_by first",
        "trained": trained,
    }
    if path is not None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
            fh.write("\n")
    return data


class Controller:
    """A stand-in controller from its file. `step(lean, lean_speed)` gives the servo angle in degrees."""

    def __init__(self, data: dict) -> None:
        if data.get("format") != FORMAT:
            raise ValueError(f"not a stand-in controller file (its format is {data.get('format')!r})")
        if data.get("version") != VERSION:
            raise ValueError(f"this runner reads version {VERSION} files, not version {data.get('version')!r}")
        self.data = data
        self.weights = [float(w) for w in data["weights"]]
        self.divide_by = [float(i["divide_by"]) for i in data["inputs"]]
        out = data["output"]
        self.low, self.high, self.multiply_by = float(out["low"]), float(out["high"]), float(out["multiply_by"])
        self.decisions_per_second = int(data["decisions_per_second"])
        if len(self.weights) != len(self.divide_by) + 1:
            raise ValueError(f"{len(self.divide_by)} inputs need {len(self.divide_by) + 1} weights, "
                             f"not {len(self.weights)}")
        self.reset()

    @classmethod
    def load(cls, path: str) -> "Controller":
        with open(path, encoding="utf-8") as fh:
            return cls(json.load(fh))

    def reset(self) -> None:
        """Back to the start of an episode: no angle asked yet."""
        self.asked = 0.0

    def step(self, lean: float, lean_speed: float) -> float:
        """One decision: the lean (degrees) and lean speed (degrees a second) in, the servo angle (degrees) out.

        The arithmetic is the simulation's, step for step (ServoStand.observe, then LinearPolicy), so the same
        inputs give the same angle to the last bit, on any computer."""
        inputs = [lean / self.divide_by[0], lean_speed / self.divide_by[1], self.asked / self.divide_by[2]]
        w = self.weights
        total = w[-1] + sum(wi * xi for wi, xi in zip(w, inputs))
        action = self.low + (tanh(total) + 1) / 2 * (self.high - self.low)
        action = min(max(action, self.low), self.high)
        self.asked = float(action) * self.multiply_by
        return self.asked


class Link(Protocol):
    """The seam where a board link plugs in (fg_link, DEV-26, later). Neither method may wait."""

    def latest_lean(self) -> tuple[float, float] | None:
        """The newest (lean in degrees, lean speed in degrees a second) already received, or None before the first.
        Never waits for a fresh reading: an old one is given again until a new one arrives."""

    def send_servo(self, degrees: float) -> None:
        """Hand the servo angle over and return at once: never waits for the board to take it."""


def tick(controller: Controller, link: Link) -> float | None:
    """One decision through a link: read the latest lean, step, send. None (and nothing sent) before the first
    reading. Call it `controller.decisions_per_second` times a second from your own clock; it never sleeps."""
    reading = link.latest_lean()
    if reading is None:
        return None
    servo = controller.step(*reading)
    link.send_servo(servo)
    return servo
