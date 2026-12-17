"""FP-114: a trained stand-in controller as a plain file, run with no physics. Simulation; real hardware not tested."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from funground_physics.learn import Gaps, LinearPolicy, ServoStand
from funground_physics.stand_in_controller import Controller, export, tick

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "examples" / "controllers" / "stand_in.json"


def recorded(env, policy, seed):
    """One episode in the simulation: the raw (lean, lean speed) the sensor read before each decision, and the
    servo angle the in-sim controller asked for."""
    readings, asked = [], []
    read = env._read

    def recording():
        value = read()
        readings.append(value)
        return value

    env._read = recording
    try:
        obs, _ = env.reset(seed=seed)
        while True:
            action = policy(obs)
            obs, _, terminated, truncated, _ = env.step(action)
            asked.append(env.asked)
            if terminated or truncated:
                break
    finally:
        env._read = read
    return readings[:len(asked)], asked


@pytest.mark.parametrize("gaps", [None, Gaps()], ids=["gaps off", "gaps on"])
def test_the_runner_gives_the_simulations_servo_angles_bit_for_bit(gaps):
    controller = Controller.load(str(FILE))
    env = ServoStand(gaps=gaps)
    policy = LinearPolicy.for_env(env, controller.weights)
    decisions = 0
    for seed in (1, 2, 3, 4, 5, 6, 7, 8):                   # with the gaps off it falls sooner: 8 episodes, not 4
        readings, asked = recorded(env, policy, seed)
        controller.reset()
        out = [controller.step(lean, speed) for lean, speed in readings]
        assert out == asked                                  # exact float equality, every decision
        decisions += len(out)
    assert decisions > 300


def test_the_file_says_what_goes_in_and_out_and_how_often():
    data = json.loads(FILE.read_text())
    assert data["format"] == "funground stand-in controller" and data["version"] == 1
    assert data["honest"] == "simulation; real hardware not tested"
    assert data["decisions_per_second"] == 30
    assert [i["unit"] for i in data["inputs"]] == ["degrees", "degrees per second", "degrees"]
    assert data["output"]["unit"] == "degrees" and len(data["weights"]) == 4
    assert export(LinearPolicy.for_env(ServoStand(), data["weights"]), ServoStand(), trained=data["trained"]) == data


def test_the_runner_needs_no_physics_engine():
    code = ("import sys\n"
            "for name in ('box2d', 'mujoco', 'funground', 'numpy'): sys.modules[name] = None\n"
            "from funground_physics.stand_in_controller import Controller\n"
            f"c = Controller.load({str(FILE)!r})\n"
            "print(c.step(2.0, -10.0))\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
    assert float(out.stdout) == Controller.load(str(FILE)).step(2.0, -10.0)


class Link:
    """A link that never waits: the newest reading, or None; sends are kept."""

    def __init__(self):
        self.reading, self.sent = None, []

    def latest_lean(self):
        return self.reading

    def send_servo(self, degrees):
        self.sent.append(degrees)


def test_tick_reads_the_latest_and_never_waits():
    controller, link = Controller.load(str(FILE)), Link()
    assert tick(controller, link) is None and link.sent == []        # no reading yet: nothing sent, no waiting
    link.reading = (1.5, 20.0)
    first = tick(controller, link)
    again = tick(controller, link)                                   # the same old reading is used again
    alone = Controller.load(str(FILE))
    assert link.sent == [first, again] == [alone.step(1.5, 20.0), alone.step(1.5, 20.0)]


def test_a_wrong_file_is_refused_in_a_sentence():
    with pytest.raises(ValueError, match="not a stand-in controller file"):
        Controller({"format": "something else"})
    data = json.loads(FILE.read_text())
    data["weights"] = data["weights"][:3]
    with pytest.raises(ValueError, match="3 inputs need 4 weights, not 3"):
        Controller(data)
