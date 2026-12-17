"""PPO in numpy, small enough to read: no PyTorch, no Stable-Baselines3 (FP-ADR-0048, Samir's Q-P1, 17 Dec 2026).

PPO (proximal policy optimisation) is reward learning: it plays a batch of steps, then changes its policy a little
towards the actions that did better than expected, never too far in one go (the "clip"). Here:

    policy   a small network (two layers of 64, tanh) gives each action's mean; the spread is one learned number
             per action, as a log ("log_std": -2 is a spread of 0.14)
    value    a second network of the same shape guesses how much reward is still to come from each observation
    update   10 passes over each batch of 4 x 1024 steps, in mini-batches of 256, with Adam; advantages by GAE

The settings are Stable-Baselines3's PPO defaults, which the earlier runs used (bar its orthogonal start, which
is copied too), so a run here answers the same question. It is not bit-for-bit SB3.

    from _ppo import PPO, play                 # tools/ only, needs numpy (the `learn` or `three` extra)
    ppo = PPO(make_env, n_envs=4, seed=0, log_std=-2.0)
    ppo.learn(300_000)
    ppo.act(observation)                       # the mean action, clipped to -1..1: what a test plays

Environments step in worker processes, one each (as SB3's SubprocVecEnv), so 4 cores train about 4 times as fast;
`processes=False` steps them here, for tests. Copy i starts from seed `first_seed + i`; its later episodes follow on
from that seed, unseeded.
"""
from __future__ import annotations

import multiprocessing as mp
import time

import numpy as np


# ---- a small network, by hand ----------------------------------------------------------------------------------
class MLP:
    """Layers of tanh, then a straight (linear) output: forward keeps what backward needs."""

    def __init__(self, sizes, rng, out_gain):
        self.params = []
        for i, (a, b) in enumerate(zip(sizes, sizes[1:])):
            gain = out_gain if i == len(sizes) - 2 else np.sqrt(2)
            self.params += [orthogonal((a, b), gain, rng), np.zeros(b)]

    def forward(self, x):
        self._inputs = []
        n = len(self.params) // 2
        for i in range(n):
            w, b = self.params[2 * i], self.params[2 * i + 1]
            self._inputs.append(x)
            x = x @ w + b
            if i < n - 1:
                x = np.tanh(x)
        return x

    def backward(self, grad_out):
        """Gradients of the parameters, given the gradient of the loss with respect to the output."""
        n = len(self.params) // 2
        grads = [None] * len(self.params)
        g = grad_out
        for i in reversed(range(n)):
            x = self._inputs[i]
            grads[2 * i], grads[2 * i + 1] = x.T @ g, g.sum(axis=0)
            if i > 0:
                g = (g @ self.params[2 * i].T) * (1 - x * x)      # x is tanh's output from the layer before
        return grads


def orthogonal(shape, gain, rng):
    a = rng.standard_normal(shape if shape[0] >= shape[1] else shape[::-1])
    q, r = np.linalg.qr(a)
    q = q * np.sign(np.diag(r))
    return gain * (q if shape[0] >= shape[1] else q.T)


class Adam:
    def __init__(self, params, lr):
        self.params, self.lr, self.t = params, lr, 0
        self.m = [np.zeros_like(p) for p in params]
        self.v = [np.zeros_like(p) for p in params]

    def step(self, grads, b1=0.9, b2=0.999, eps=1e-5):
        self.t += 1
        for p, g, m, v in zip(self.params, grads, self.m, self.v):
            m *= b1
            m += (1 - b1) * g
            v *= b2
            v += (1 - b2) * g * g
            p -= self.lr * (m / (1 - b1 ** self.t)) / (np.sqrt(v / (1 - b2 ** self.t)) + eps)


# ---- environments in worker processes ---------------------------------------------------------------------------
def _worker(conn, make, seed):
    env = make()
    obs, _ = env.reset(seed=seed)
    conn.send(obs)
    while True:
        action = conn.recv()
        if action is None:
            conn.close()
            return
        obs, reward, terminated, truncated, _ = env.step(list(action))
        final = obs
        if terminated or truncated:
            obs, _ = env.reset()
        conn.send((obs, reward, terminated, truncated, final))


class _Here:
    """The same as a worker, in this process."""

    def __init__(self, make, seed):
        self.env = make()
        self.first = self.env.reset(seed=seed)[0]

    def step(self, action):
        obs, reward, terminated, truncated, _ = self.env.step(list(action))
        final = obs
        if terminated or truncated:
            obs, _ = self.env.reset()
        return obs, reward, terminated, truncated, final


class Envs:
    def __init__(self, make, n, first_seed, processes=True):
        self.processes = processes
        if processes:
            ctx = mp.get_context("spawn")             # the same on Linux, Mac and Windows
            self.conns = []
            for i in range(n):
                parent, child = ctx.Pipe()
                ctx.Process(target=_worker, args=(child, make, first_seed + i), daemon=True).start()
                self.conns.append(parent)
            self.obs = np.array([c.recv() for c in self.conns], dtype=float)
        else:
            self.envs = [_Here(make, first_seed + i) for i in range(n)]
            self.obs = np.array([e.first for e in self.envs], dtype=float)

    def step(self, actions):
        if self.processes:
            for c, a in zip(self.conns, actions):
                c.send([float(x) for x in a])
            out = [c.recv() for c in self.conns]
        else:
            out = [e.step([float(x) for x in a]) for e, a in zip(self.envs, actions)]
        obs, rewards, terms, truncs, finals = zip(*out)
        return (np.array(obs, dtype=float), np.array(rewards, dtype=float), np.array(terms), np.array(truncs),
                np.array(finals, dtype=float))

    def close(self):
        if self.processes:
            for c in self.conns:
                c.send(None)


# ---- PPO --------------------------------------------------------------------------------------------------------
class PPO:
    def __init__(self, make, *, n_envs=4, first_seed=10000, seed=0, hidden=(64, 64), log_std=0.0, lr=3e-4,
                 n_steps=1024, batch=256, epochs=10, gamma=0.99, lam=0.95, clip=0.2, value_weight=0.5,
                 max_grad=0.5, processes=True):
        self.make, self.n_envs, self.first_seed, self.processes = make, n_envs, first_seed, processes
        probe = make()
        self.n_obs, self.n_act = probe.observation_space.shape[0], probe.action_space.shape[0]
        self.rng = np.random.default_rng(seed)
        self.pi = MLP((self.n_obs, *hidden, self.n_act), self.rng, 0.01)
        self.vf = MLP((self.n_obs, *hidden, 1), self.rng, 1.0)
        self.log_std = np.full(self.n_act, float(log_std))
        self.opt = Adam(self.pi.params + self.vf.params + [self.log_std], lr)
        self.n_steps, self.batch, self.epochs = n_steps, batch, epochs
        self.gamma, self.lam, self.clip, self.value_weight, self.max_grad = gamma, lam, clip, value_weight, max_grad
        self.steps = 0
        self.lengths: list[int] = []                   # every finished training episode's length, in order

    def act(self, observation) -> list[float]:
        """The policy's mean action, clipped to -1..1: what a trained policy plays in a test."""
        mean = self.pi.forward(np.asarray(observation, dtype=float)[None])[0]
        return [float(a) for a in np.clip(mean, -1, 1)]

    def _value(self, obs):
        return self.vf.forward(obs)[:, 0]

    def learn(self, total_steps, progress=None):
        """Train for about `total_steps` agent steps (whole batches). progress(ppo) is called after each batch."""
        envs = Envs(self.make, self.n_envs, self.first_seed, self.processes)
        running = np.zeros(self.n_envs, dtype=int)
        try:
            while self.steps < total_steps:
                self._batch(envs, running)
                if progress:
                    progress(self)
        finally:
            envs.close()
        return self

    def _batch(self, envs, running):
        T, N = self.n_steps, self.n_envs
        obs_b = np.zeros((T, N, self.n_obs))
        act_b = np.zeros((T, N, self.n_act))
        logp_b, rew_b, val_b, start_b = (np.zeros((T, N)) for _ in range(4))
        std = np.exp(self.log_std)
        starts = np.ones(N, dtype=bool) if self.steps == 0 else self._starts
        for t in range(T):
            obs = envs.obs
            mean = self.pi.forward(obs)
            value = self._value(obs)
            action = mean + std * self.rng.standard_normal(mean.shape)
            new_obs, reward, term, trunc, final = envs.step(np.clip(action, -1, 1))
            for i in np.flatnonzero(trunc & ~term):          # cut short by the clock: the future still counts
                reward[i] += self.gamma * self._value(final[i][None])[0]
            obs_b[t], act_b[t], val_b[t], rew_b[t], start_b[t] = obs, action, value, reward, starts
            logp_b[t] = self._logp(action, mean)
            envs.obs = new_obs
            starts = term | trunc
            running += 1
            for i in np.flatnonzero(starts):
                self.lengths.append(int(running[i]))
                running[i] = 0
        self._starts = starts
        self.steps += T * N
        # GAE: how much better than expected each step turned out, looking ahead with weight lam
        last = self._value(envs.obs)
        adv = np.zeros((T, N))
        gae = np.zeros(N)
        for t in reversed(range(T)):
            nxt_start = starts if t == T - 1 else start_b[t + 1]
            nxt_value = last if t == T - 1 else val_b[t + 1]
            alive = 1.0 - nxt_start
            delta = rew_b[t] + self.gamma * nxt_value * alive - val_b[t]
            gae = delta + self.gamma * self.lam * alive * gae
            adv[t] = gae
        ret = adv + val_b
        flat = lambda a: a.reshape(T * N, *a.shape[2:])        # noqa: E731
        obs_f, act_f, logp_f, adv_f, ret_f = map(flat, (obs_b, act_b, logp_b, adv, ret))
        for _ in range(self.epochs):
            order = self.rng.permutation(T * N)
            for k in range(0, T * N, self.batch):
                i = order[k:k + self.batch]
                self._update(obs_f[i], act_f[i], logp_f[i], adv_f[i], ret_f[i])

    def _logp(self, action, mean):
        z = (action - mean) / np.exp(self.log_std)
        return (-0.5 * z * z - self.log_std - 0.5 * np.log(2 * np.pi)).sum(axis=-1)

    def _update(self, obs, act, old_logp, adv, ret):
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        n = len(obs)
        mean = self.pi.forward(obs)
        std = np.exp(self.log_std)
        z = (act - mean) / std
        logp = (-0.5 * z * z - self.log_std - 0.5 * np.log(2 * np.pi)).sum(axis=-1)
        ratio = np.exp(logp - old_logp)
        inside = np.abs(ratio - 1) <= self.clip
        # loss = -mean(min(ratio * adv, clip(ratio) * adv)); its gradient flows only where the unclipped term is the min
        use = (ratio * adv <= np.clip(ratio, 1 - self.clip, 1 + self.clip) * adv) | inside
        d_logp = -(adv * ratio * use) / n                       # d loss / d logp
        d_mean = d_logp[:, None] * (z / std)                     # d logp / d mean = z / std
        d_log_std = (d_logp[:, None] * (z * z - 1)).sum(axis=0)  # d logp / d log_std = z^2 - 1
        g_pi = self.pi.backward(d_mean)
        value = self._value(obs)
        d_value = self.value_weight * 2 * (value - ret) / n
        g_vf = self.vf.backward(d_value[:, None])
        grads = g_pi + g_vf + [d_log_std]
        norm = np.sqrt(sum(float((g * g).sum()) for g in grads))
        if norm > self.max_grad:
            grads = [g * (self.max_grad / norm) for g in grads]
        self.opt.step(grads)


def play(env, policy, seed) -> bool:
    """One test episode from `seed`: True if it lasted to the end without failing."""
    obs, _ = env.reset(seed=seed)
    while True:
        obs, _, terminated, truncated, _ = env.step(policy(obs))
        if terminated or truncated:
            return truncated and not terminated


def timed(ppo, steps, every=50_000):
    """learn() with a line every `every` steps: the mean length of the last 100 training episodes."""
    start, mark = time.time(), [every]

    def report(p):
        if p.steps >= mark[0] and p.lengths:
            last = p.lengths[-100:]
            print(f"  {p.steps:>8} steps: episodes last {sum(last) / len(last):.0f} steps", flush=True)
            mark[0] += every
    ppo.learn(steps, report)
    return time.time() - start
