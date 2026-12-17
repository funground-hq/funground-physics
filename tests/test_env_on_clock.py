"""FP-87 (the portfolio's SIM-1): one environment contract on core's clock (ADR-P2).

An environment joined to the scene's clock is a domain: each clock step is one physics step, every frame_skip
steps an agent step, and publish() gives the agent step's observation, never a blend. Driven by the clock or by
step(), the same seed and policy give the same episodes, bit for bit: so physics' environment tests hold on it.
"""
import os
import random

os.environ.setdefault("FUNGROUND_HEADLESS", "1")

import pytest

from funground_physics.learn import ENVIRONMENTS, Balance, evaluate, make
from test_clock_domain import CLOCKS, H


def chooser(env, seed=5):
    """A fixed policy that does not look: the same random actions in the same order, on any driver."""
    rng = random.Random(seed)
    return lambda observation: env.action_space.sample(rng)


def by_step(name, agent_steps, seed=11):
    env = make(name)
    policy = chooser(env)
    obs, _ = env.reset(seed=seed)
    trace = []
    for _ in range(agent_steps):
        obs, reward, terminated, truncated, _ = env.step(policy(obs))
        trace.append((obs, reward, terminated, truncated))
        if terminated or truncated:
            obs, _ = env.reset(seed=seed + len([t for t in trace if t[2] or t[3]]))
    return trace


@pytest.mark.parametrize("make_clock", CLOCKS)
@pytest.mark.parametrize("name", list(ENVIRONMENTS))
def test_the_clock_and_step_give_the_same_episodes(name, make_clock):
    env = make(name)
    clock = make_clock(env.step_size)                         # the environment's own physics step
    env.join(clock, chooser(env), seed=11)
    on_clock = []
    for _ in range(60 * env.frame_skip):                      # 60 agent steps, one clock step at a time
        clock.step()
        if clock.n % env.frame_skip == 0:
            p = clock.latest(env)
            on_clock.append((p["observation"], p["reward"], p["done"]))
    alone = [(o, r, t or u) for o, r, t, u in by_step(name, 60)]
    assert on_clock == alone


@pytest.mark.parametrize("make_clock", CLOCKS)
def test_the_frame_rate_does_not_change_an_episode(make_clock):
    ends = []
    for frame in (1 / 30, 1 / 60, 1 / 144):
        env, clock = Balance(), make_clock()
        env.join(clock, chooser(env), seed=2)
        while clock.n < 240:
            clock.tick(frame)
        assert clock.n == 240
        ends.append((clock.latest(env)["observation"], env.world.state_hash(), env.episode))
    assert ends[0] == ends[1] == ends[2]


@pytest.mark.parametrize("make_clock", CLOCKS)
def test_observations_never_blend(make_clock):
    env, clock = Balance(), make_clock()
    env.join(clock, chooser(env), seed=4)
    clock.tick(H * (env.frame_skip + 0.5))                     # one agent step and a half physics step owed
    assert 0 < clock.alpha < 1                                 # drawing would blend here ...
    published = clock.latest(env)["observation"]
    assert published == env.observe()                          # ... the observation is the step's own state
    clock.tick(H)                                              # a physics step that is not an agent step
    assert clock.n % env.frame_skip == 1
    assert clock.latest(env)["observation"] == published       # mid agent step: unchanged
    assert env.observe() != published                          # though the world has moved


@pytest.mark.parametrize("make_clock", CLOCKS)
def test_an_ended_episode_starts_again_with_the_next_seed(make_clock):
    env, clock = make("reacher"), make_clock()
    env.join(clock, lambda o: [0.0, 0.0], seed=20)
    first = env.observation
    for _ in range(env.max_steps * env.frame_skip):
        clock.step()
    assert clock.latest(env)["done"] and env.truncated and env.episode == 0
    clock.step()
    assert env.episode == 1 and env.steps == 0
    assert env.observation == make("reacher").reset(seed=21)[0] != first     # the next seed's start


def test_the_rule_that_balances_by_step_balances_on_the_clock():
    def rule(o):
        x, v, a, s = o
        return 2 if 3 * a + s + 0.3 * x + 0.5 * v > 0 else 0
    from test_clock_domain import StandIn
    env, clock = Balance(), StandIn()
    env.join(clock, rule, seed=0)
    for _ in range(500 * env.frame_skip):
        clock.step()
    assert env.total_reward == evaluate(Balance(), rule, episodes=1, seed=0) == 500


def test_reach3d_on_the_clock():
    pytest.importorskip("mujoco")
    from funground_physics.learn import Reach3D
    from test_clock_domain import StandIn

    def by_hand(o):
        clip = lambda v: max(-1.0, min(1.0, v))
        return [clip(4 * o[6]), clip(-3 * o[8]), clip(3 * o[7])]

    env, clock = Reach3D(), StandIn()
    env.join(clock, by_hand, seed=5)
    start = env.info()["distance"]
    for _ in range(150 * env.frame_skip):
        clock.step()
    assert env.info()["distance"] < min(0.2, start)


@pytest.mark.parametrize("make_clock", CLOCKS)
def test_while_joined_the_environment_refuses_its_own_step_and_reset(make_clock):
    env, clock = Balance(), make_clock()
    env.join(clock, chooser(env), seed=1)
    clock.step()
    with pytest.raises(RuntimeError, match="the scene's clock steps it"):
        env.step(1)
    with pytest.raises(RuntimeError, match="reset the clock, which resets every domain on it"):
        env.reset()
    if hasattr(clock, "reset"):
        clock.reset()
        assert env.episode == 0 and env.steps == 0 and env.observation == Balance().reset(seed=1)[0]


def test_a_world_with_another_step_says_so():
    from test_clock_domain import StandIn
    env = Balance()
    with pytest.raises(ValueError, match="must agree"):
        env.join(StandIn(step=1 / 120), lambda o: 1)
