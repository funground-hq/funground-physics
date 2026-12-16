"""FP-97 (the backlog's FP-54): Stand plugs into Stable-Baselines3 as it is. Desktop only; skipped without it.
Training itself takes minutes (tools/train_stand_ppo.py), so this checks the plumbing, not a result."""
import pytest

pytest.importorskip("funground_physics.three")
pytest.importorskip("stable_baselines3")

from stable_baselines3 import PPO  # noqa: E402
from stable_baselines3.common.env_checker import check_env  # noqa: E402

from funground_physics.learn import Stand  # noqa: E402


def test_stand_passes_stable_baselines3s_checks_and_trains_a_few_steps():
    env = Stand(push=5, heel=0.06).as_gymnasium()
    check_env(env, warn=False)
    model = PPO("MlpPolicy", env, n_steps=64, batch_size=32, n_epochs=1, seed=0, device="cpu",
                policy_kwargs={"net_arch": [16], "log_std_init": -2.0})
    model.learn(total_timesteps=128)
    action, _ = model.predict(env.reset(seed=1)[0], deterministic=True)
    assert action.shape == (4,) and all(-1 <= a <= 1 for a in action)
