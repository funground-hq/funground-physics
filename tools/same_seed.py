"""SIM-3 (FP-105): same seed, same result, on every machine. A fingerprint of five runs, each a short digest.

    python tools/same_seed.py            # this machine's fingerprint, checked against tests/same_seed_reference.json
    python tools/same_seed.py --write    # make this machine's fingerprint the reference (Linux, CPython)
    python tools/same_seed.py --diverge T.json   # where this machine's runs part from T.json's (TRACE_OUT below)
    node tools/same_seed.mjs             # the same fingerprint in Pyodide (WebAssembly), checked against the reference
                                         # (with TRACE_OUT=T.json it also writes the runs step by step)

The runs, each from a fixed seed, with nothing read from the clock on the wall:
  world           a 2D world, 20 balls falling for 10 s (600 fixed steps, world.step()): Box2D alone
  balance clock   Balance joined to core's Clock: 300 agent steps of fixed random actions, episodes restarting
  balance step    the same, by step() and reset(): the same numbers as on the clock (SIM-1's contract)
  learned         the cross-entropy method, 3 generations of 10, on Balance: its weights
  reach3d clock   Reach3D (MuJoCo) on core's Clock, 100 agent steps (only where MuJoCo is installed); bound to
                  the machine: MuJoCo's C code uses the C maths library, so this one may differ on another machine

Each digest is the first 16 hex digits of SHA-256 over the run's numbers written exactly (`repr` of a float gives
back the same bits). Two machines agree when every digest is equal: the same bits, not "close enough".
"""
import hashlib
import json
import random
import sys
from pathlib import Path

REFERENCE = Path(__file__).resolve().parent.parent / "tests" / "same_seed_reference.json"


def digest(values) -> str:
    return hashlib.sha256(repr(values).encode()).hexdigest()[:16]


def chooser(env, seed=5):
    rng = random.Random(seed)
    return lambda observation: env.action_space.sample(rng)


def world_run():
    from funground_physics import World
    world = World(gravity=9.8, scale=50)
    world.walls(600, 400)
    for i in range(20):
        world.ball(40 + i * 25, 60 + (i % 5) * 20, 20, bounce=0.6)
    for _ in range(600):
        world.step()
    return world.state_hash()


def on_clock(env, agent_steps, seed=11):
    try:
        from funground.core_contracts import Clock       # core's Clock, as core's main ships it
    except ImportError:
        from funground._simulation import Clock          # before core moved it to core_contracts
    clock = Clock(step=env.world.step_size if getattr(env, "world", None) else 1 / 60)
    env.join(clock, chooser(env), seed=seed)
    trace = []
    while len(trace) < agent_steps:
        clock.step()
        if clock.n % env.frame_skip == 0:
            p = clock.latest(env)
            trace.append((p["observation"], p["reward"], p["done"]))
    return trace


def by_step(env, agent_steps, seed=11):
    policy = chooser(env)
    obs, _ = env.reset(seed=seed)
    trace, ended = [], 0
    while len(trace) < agent_steps:
        obs, reward, terminated, truncated, _ = env.step(policy(obs))
        trace.append((obs, reward, terminated or truncated))
        if terminated or truncated:
            ended += 1
            obs, _ = env.reset(seed=seed + ended)
    return trace


def fingerprints(mujoco=None) -> dict:
    from funground_physics.learn import Balance, cross_entropy
    out = {"world": digest(world_run())}
    clock = on_clock(Balance(), 300)
    out["balance clock"] = digest(clock)
    out["balance step"] = digest(by_step(Balance(), 300))
    out["first observation"] = repr(clock[0][0])
    out["learned"] = digest(cross_entropy(Balance(), generations=3, population=10, elite=3).weights)
    if mujoco is None:
        try:
            import mujoco  # noqa: F401
            mujoco = True
        except ImportError:
            mujoco = False
    if mujoco:
        from funground_physics.learn import Reach3D
        out["reach3d clock"] = digest(on_clock(Reach3D(), 100, seed=5))
    return out


def traces(mujoco=False) -> dict:
    """The runs' numbers step by step, to find where two machines part (`--diverge`)."""
    from funground_physics import World
    from funground_physics.learn import Balance
    world = World(gravity=9.8, scale=50)
    world.walls(600, 400)
    balls = [world.ball(40 + i * 25, 60 + (i % 5) * 20, 20, bounce=0.6) for i in range(20)]
    steps = []
    for _ in range(600):
        world.step()
        steps.append([v for b in balls for v in (b.x, b.y, b.angle)])
    out = {"world": steps, "balance clock": [list(o) + [r] for o, r, _ in on_clock(Balance(), 300)]}
    if mujoco:
        from funground_physics.learn import Reach3D
        env, states = Reach3D(), []
        original = env.publish

        def publish():                       # MuJoCo's own state too, at every agent step
            built = env.world._ensure()
            states.append([float(v) for v in built.data.qpos] + [float(v) for v in built.data.qvel])
            return original()
        env.publish = publish
        out["reach3d clock"] = [list(o) + [r] for o, r, _ in on_clock(env, 100, seed=5)]
        out["reach3d state"] = states
    return out


def diverge(mine: dict, theirs: dict) -> dict:
    """For each run: the first step where any number differs, how many numbers differ there, and the largest
    difference, absolute and relative, at that step and over the whole run."""
    out = {}
    for run in mine:
        if run not in theirs:
            continue
        first, worst = None, 0.0
        for n, (a, b) in enumerate(zip(mine[run], theirs[run])):
            gaps = [abs(x - y) for x, y in zip(a, b)]
            if first is None and any(gaps):
                k = max(range(len(gaps)), key=gaps.__getitem__)
                first = {"step": n, "numbers differing": sum(g > 0 for g in gaps), "of": len(gaps),
                         "largest": gaps[k], "relative": gaps[k] / max(abs(a[k]), 1e-300)}
            worst = max(worst, max(gaps))
        out[run] = {"first": first, "largest over the run": worst, "steps": min(len(mine[run]), len(theirs[run]))}
    return out


# MuJoCo's C code takes sin, cos and the like from the C maths library, which rounds differently in the last bit
# from one platform to another, and even between two Linux x86-64 machines with the same glibc (FP-105, DD-014):
# its runs replay on the machine that made them, not across machines.
PLATFORM_BOUND = ("reach3d clock",)


def compare(mine: dict, reference: dict) -> tuple[list[str], list[str]]:
    """(runs that must match and do not, platform-bound runs that do not); a run either side lacks is not counted."""
    differ = [k for k in reference if k in mine and mine[k] != reference[k]]
    return [k for k in differ if k not in PLATFORM_BOUND], [k for k in differ if k in PLATFORM_BOUND]


if __name__ == "__main__":
    if "--diverge" in sys.argv:              # --diverge TRACES.json: from same_seed.mjs with TRACE_OUT set
        theirs = json.loads(Path(sys.argv[sys.argv.index("--diverge") + 1]).read_text(encoding="utf-8"))
        print(json.dumps(diverge(traces(mujoco="reach3d clock" in theirs), theirs), indent=1))
        sys.exit(0)
    import platform
    mine = fingerprints()
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():       # Linux names its processor here, not in platform.processor()
        cpu = next((line.split(":", 1)[1].strip() for line in open("/proc/cpuinfo") if line.startswith("model name")),
                   cpu)
    print(platform.system(), platform.machine(), cpu, "Python", platform.python_version())
    print(json.dumps(mine, indent=1))
    if "--write" in sys.argv:
        REFERENCE.write_text(json.dumps(mine, indent=1) + "\n", encoding="utf-8")
        print("written:", REFERENCE)
    else:
        differ, bound = compare(mine, json.loads(REFERENCE.read_text(encoding="utf-8")))
        print("same as the reference" if not differ else f"DIFFERENT from the reference: {differ}")
        if bound:
            print(f"bound to the machine, and different here (expected on another machine): {bound}")
        sys.exit(1 if differ else 0)
