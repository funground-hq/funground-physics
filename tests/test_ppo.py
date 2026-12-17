"""FP-97 (the backlog's FP-54): PPO in numpy (tools/_ppo.py), with no PyTorch (FP-ADR-0048).
Training on the figure takes minutes (tools/train_stand_ppo.py), so this checks the parts and a small task."""
import pathlib
import random
import sys

import pytest

np = pytest.importorskip("numpy")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))

from _ppo import MLP, PPO  # noqa: E402


def test_the_networks_gradients_match_small_nudges():
    rng = np.random.default_rng(0)
    net = MLP((3, 5, 4, 2), rng, 1.0)
    x = rng.standard_normal((6, 3))
    weights = rng.standard_normal((6, 2))
    loss = lambda: float((net.forward(x) * weights).sum())       # noqa: E731
    loss()
    grads = net.backward(weights)
    for p, g in zip(net.params, grads):
        for index in [(0,) * p.ndim, tuple(s - 1 for s in p.shape)]:
            keep = p[index]
            p[index] = keep + 1e-6
            up = loss()
            p[index] = keep - 1e-6
            down = loss()
            p[index] = keep
            assert (up - down) / 2e-6 == pytest.approx(g[index], rel=1e-4, abs=1e-7)


class Space:
    def __init__(self, n):
        self.shape = (n,)


class Copy:
    """A small task: the best action is 0.8 times what it sees. Episodes of 20 steps."""
    observation_space, action_space = Space(2), Space(1)

    def __init__(self):
        self.random = random.Random()

    def reset(self, seed=None):
        if seed is not None:
            self.random.seed(seed)
        self.t, self.x = 0, self.random.uniform(-1, 1)
        return [self.x, 0.0], {}

    def step(self, action):
        reward = -(action[0] - 0.8 * self.x) ** 2
        self.t, self.x = self.t + 1, self.random.uniform(-1, 1)
        return [self.x, 0.0], reward, False, self.t >= 20, {}


def test_ppo_learns_a_small_task_and_repeats_itself():
    runs = []
    for _ in range(2):
        ppo = PPO(Copy, n_envs=2, n_steps=256, batch=64, seed=1, processes=False).learn(40_000)
        runs.append([ppo.act([x, 0.0])[0] for x in (-0.9, 0.0, 0.9)])
    low, middle, high = runs[0]
    assert low == pytest.approx(-0.72, abs=0.08) and middle == pytest.approx(0, abs=0.05)
    assert high == pytest.approx(0.72, abs=0.08)
    assert runs[0] == runs[1]                     # a seed gives the same policy


def test_ppo_plays_stand_as_it_is():
    pytest.importorskip("funground_physics.three")
    from funground_physics.learn import Stand
    ppo = PPO(lambda: Stand(push=5, heel=0.06), n_envs=1, n_steps=64, batch=32, epochs=1, hidden=(16,),
              log_std=-2.0, processes=False).learn(64)
    action = ppo.act(Stand(push=5, heel=0.06).reset(seed=1)[0])
    assert len(action) == 4 and all(-1 <= a <= 1 for a in action)
    assert ppo.lengths or ppo.steps == 64
