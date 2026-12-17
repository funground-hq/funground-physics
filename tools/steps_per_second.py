"""SIM-5 (FP-106): training steps per second, for a 2D task (Balance) and the 3D task (Reach3D).

    python tools/steps_per_second.py [--runs 5]     # this machine, desktop CPython
    node tools/steps_per_second.mjs                 # the same in Pyodide under Node (see that file)

Two measures for each task, each run `--runs` times; the median and the range are printed:
  stepping   env.step() with fixed random actions, restarting episodes as they end: the environment alone
  training   cross_entropy() at a small size; every env.step() it makes is counted: the environment and the learner
An agent step is `frame_skip` physics steps; both rates are printed. Wall-clock time (time.perf_counter), one
process, one thread, nothing else asked of the machine on purpose. Results go in RESULTS.md.
"""
import json
import platform
import statistics
import sys
import time

SIZES = {"balance": {"stepping": 5000, "training": dict(generations=3, population=10, elite=3)},
         "reach3d": {"stepping": 1000, "training": dict(generations=2, population=5, elite=2, episodes=1)}}


def make(name):
    from funground_physics.learn import Balance, Reach3D
    return {"balance": Balance, "reach3d": Reach3D}[name]()


def counted(env):
    """Count every env.step() the learner makes, without changing what it does."""
    env.steps_taken = 0
    step = env.step

    def counting(action):
        env.steps_taken += 1
        return step(action)
    env.step = counting
    return env


def stepping(name) -> float:
    import random
    env, rng, n = make(name), random.Random(5), SIZES[name]["stepping"]
    env.reset(seed=1)
    start = time.perf_counter()
    for i in range(n):
        _, _, terminated, truncated, _ = env.step(env.action_space.sample(rng))
        if terminated or truncated:
            env.reset(seed=2 + i)
    return n / (time.perf_counter() - start)


def training(name) -> float:
    from funground_physics.learn import cross_entropy
    env = counted(make(name))
    start = time.perf_counter()
    cross_entropy(env, **SIZES[name]["training"])
    return env.steps_taken / (time.perf_counter() - start)


def machine() -> str:
    from pathlib import Path
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":", 1)[1].strip() for line in open("/proc/cpuinfo") if line.startswith("model name")),
                   cpu)
    return f"{platform.system()} {platform.machine()}, {cpu or 'processor not named'}"


def measure(runs=5, mujoco=None) -> dict:
    if mujoco is None:
        try:
            import mujoco  # noqa: F401
            mujoco = True
        except ImportError:
            mujoco = False
    out = {"python": f"{platform.python_implementation()} {platform.python_version()}", "machine": machine(),
           "runs": runs, "tasks": {}}
    for name in ["balance"] + (["reach3d"] if mujoco else []):
        env = make(name)
        make_one = {"frame_skip": env.frame_skip}
        stepping(name)                                   # once untimed: imports, MuJoCo's first compile
        for measure_name, fn in (("stepping", stepping), ("training", training)):
            rates = [fn(name) for _ in range(runs)]
            make_one[measure_name] = {"median": statistics.median(rates), "low": min(rates), "high": max(rates)}
        out["tasks"][name] = make_one
    return out


def table(result: dict, where: str) -> str:
    lines = [f"{where}: {result['python']}, {result['machine']}, {result['runs']} runs each",
             "| Task | Measure | Agent steps a second (median) | Range | Physics steps a second |",
             "|---|---|---|---|---|"]
    for name, t in result["tasks"].items():
        for m in ("stepping", "training"):
            r = t[m]
            lines.append(f"| {name} | {m} | {r['median']:,.0f} | {r['low']:,.0f} to {r['high']:,.0f} | "
                         f"{r['median'] * t['frame_skip']:,.0f} |")
    return "\n".join(lines)


if __name__ == "__main__":
    runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 5
    result = measure(runs)
    print(json.dumps(result, indent=1))
    print(table(result, "desktop"))
