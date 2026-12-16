"""PPO on learning to stand (FP-97, the backlog's FP-54): does a neural network beat standing still?

    python tools/train_stand_ppo.py [--shaped] [--noise=LOG_STD] [STEPS] [SEED] [OUT.zip]

Desktop only: it needs Stable-Baselines3 and PyTorch (about 4 GB with PyTorch's CUDA libraries from PyPI), which
do not run in Pyodide. `pip install stable-baselines3`.

The test is DD-009's: the stand-in with a 6 cm heel, pushed at 5 m/s², on seeds 1 to 10, never trained on.
Standing still stands 4 of 10 there. --noise is where PPO's exploration starts, as a log of the spread of its
actions: -2 (the default here) is a spread of 0.14, about 3° of joint; SB3's own default, 0, is 1.0, about 20°,
and throws the figure over before it learns anything.

Training plays 4 copies at once, seeded 10000 to 10003; each copy's later episodes follow on from its seed, so none
is a test seed's start.
"""
import sys
import time

from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv

from funground_physics.learn import Stand

SHAPED = "--shaped" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
PUSH, HEEL = 5, 0.06
SEEDS = range(1, 11)
NOISE = next((float(a.split("=")[1]) for a in sys.argv if a.startswith("--noise=")), -2.0)


def make():
    return Stand(push=PUSH, heel=HEEL, shaped=SHAPED).as_gymnasium()


class Curve(BaseCallback):
    """Every 50 000 steps, the mean length of the last 100 training episodes (300 = it stayed up)."""

    def _on_step(self):
        if self.num_timesteps % 50_000 < self.training_env.num_envs and self.model.ep_info_buffer:
            lengths = [e["l"] for e in self.model.ep_info_buffer]
            print(f"  {self.num_timesteps:>8} steps: episodes last {sum(lengths) / len(lengths):.0f} steps", flush=True)
        return True


def stood(policy, seed):
    env = Stand(push=PUSH, heel=HEEL)
    obs, _ = env.reset(seed=seed)
    while True:
        obs, _, terminated, truncated, _ = env.step(policy(obs))
        if terminated or truncated:
            return truncated and not terminated


def main():
    steps = int(float(ARGS[0])) if ARGS else 200_000
    seed = int(ARGS[1]) if len(ARGS) > 1 else 0
    venv = make_vec_env(make, n_envs=4, seed=10000, vec_env_cls=SubprocVecEnv)
    model = PPO("MlpPolicy", venv, n_steps=1024, batch_size=256, learning_rate=3e-4, gamma=0.99, seed=seed,
                policy_kwargs={"net_arch": [64, 64], "log_std_init": NOISE}, verbose=0, device="cpu")
    start = time.time()
    model.learn(total_timesteps=steps, callback=Curve())
    took = time.time() - start
    venv.close()

    def trained(obs):
        action, _ = model.predict(obs, deterministic=True)
        return [float(a) for a in action]

    still = sum(stood(lambda obs: [0.0] * 4, s) for s in SEEDS)
    learned = sum(stood(trained, s) for s in SEEDS)
    reward = "shaped" if SHAPED else "plain"
    print(f"PPO, {steps} steps, {reward} reward, noise {NOISE}, seed {seed}: trained in {took:.0f} s")
    print(f"upright out of 10 (6 cm heel, push {PUSH}, seeds 1 to 10): standing still {still}, PPO {learned}")
    if len(ARGS) > 2:
        model.save(ARGS[2])


if __name__ == "__main__":
    main()
