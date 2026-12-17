"""What a 3D world reports as going wrong or not known (FP-80; core's ADR-P3 §2, with physics' list in §6 P4).

- **Engine failures** name MuJoCo's own status and say what MuJoCo could not do, never a guessed cause:
  mjWARN_BADQACC, BADQPOS, BADQVEL, CONTACTFULL, CNSTRFULL, BADCTRL, and a failed compile.
- **Diagnostics** come from physics' own rules, checked once a frame on the latest step: a body moving more than its
  own size in one step, bodies touching with masses over 1,000 times apart, a motor at its full strength for half
  a second without reaching its target, and mjWARN_INERTIA (the model is the cause, so it can be named).
- **Unknowns** say what physics cannot check: convex pieces given from outside.

Each is reported once (the first time), in world.problems(), and to world.on_problem if it is set.
"""
from __future__ import annotations

import numpy as np

from .._watch import Watch
from ..honest import Explanation, Value, mass_text, sig
from . import _mujoco as engine
from ._honest3d import STRENGTH, subject

FAILURE_TEXT = {
    "mjWARN_BADQACC": "its accelerations were not numbers",
    "mjWARN_BADQPOS": "its positions were not numbers",
    "mjWARN_BADQVEL": "its speeds were not numbers",
}
MASS_RATIO = 1000
SATURATED_STEPS = 30                    # half a second at 60 steps a second


def _distance(metres: float, name: str) -> tuple[str, Value]:
    if metres < 1:
        return f"{sig(metres * 100)} cm", Value(name, float(sig(metres * 100)), "cm", si=metres)
    return f"{sig(metres)} m", Value(name, float(sig(metres)), "m", si=metres)


def after_step(world, built) -> None:
    """Every step: MuJoCo's warning counters (cheap: one read of seven numbers)."""
    watch = world._watch
    counts = engine.warning_counts(built)
    if watch._data is not built.data:       # a new build: its counters start afresh, or are copied over
        watch._data, watch._counts = built.data, counts
        return
    if not (counts > watch._counts).any():
        return
    n = world.steps
    for name, count, before in zip(engine.WARNINGS, counts, watch._counts):
        if count <= before:
            continue
        if name in FAILURE_TEXT:
            text = (f"MuJoCo could not continue at step {n}: {FAILURE_TEXT[name]} ({name}). MuJoCo put the world "
                    "back to its start")
        elif name == "mjWARN_CONTACTFULL":
            text = f"MuJoCo ran out of room for contacts at step {n}; some touches were left out ({name})"
        elif name == "mjWARN_CNSTRFULL":
            text = f"MuJoCo ran out of room for constraints at step {n}; some were left out ({name})"
        elif name == "mjWARN_BADCTRL":
            text = f"MuJoCo was given a motor command that is not a number at step {n}, and used zero ({name})"
        else:
            light = min((b for b in world._bodies if b.kind == "free"), key=lambda b: b.mass, default=None)
            text = f"MuJoCo found a body too light for its solver at step {n} ({name})"
            values = [Value("step", n)]
            if light is not None:
                m_text, m_value = mass_text(light.mass)
                text += f": the lightest is {subject(light)}, {m_text}"
                values.append(m_value)
            watch.report(world, ("diagnostic", name), Explanation("diagnostic", text, values, "world", n, name))
            continue
        watch.report(world, ("failure", name), Explanation("engine failure", text, [Value("step", n)], "world", n,
                                                           name))
    watch._counts = counts


def compile_failed(world, error) -> None:
    world._watch.report(world, ("failure", "compile", error.status),
                        Explanation("engine failure", str(error), (), "world", world.steps, "compile"))


def _size(body) -> float | None:
    """The body's smallest width, metres: what it may not move past in one step without risk. A mesh body's is its
    drawn mesh's (not one of its collision pieces'); a body of primitives takes its largest part's."""
    for p in body.parts:
        if p.kind == "mesh" and p.mesh is not None and p.visible:
            lo, hi = p.mesh.bounds()
            return float(np.min(hi - lo))
    sizes = []
    for p in body.parts:
        if not p.collide:
            continue
        if p.kind == "ball":
            sizes.append(p.size[0])
        elif p.kind == "box":
            sizes.append(min(p.size))
        elif p.kind in ("capsule", "cylinder"):
            sizes.append(p.size[1])
        elif p.kind == "mesh" and p.mesh is not None:
            lo, hi = p.mesh.bounds()
            sizes.append(float(np.min(hi - lo)))
    return max(sizes) if sizes else None


def after_update(world, built, steps: int) -> None:
    """Once a frame, on the latest step: physics' own rules."""
    watch = world._watch
    h = world.step_size
    free = [b for b in world._bodies if b.kind == "free"]
    if free:
        speeds = engine.free_speeds(built, free)
        for body, speed in zip(free, speeds):
            size = body.__dict__.get("_size")
            if size is None or body.__dict__.get("_size_parts") != len(body.parts):
                size = body.__dict__["_size"] = _size(body) or 0.0
                body.__dict__["_size_parts"] = len(body.parts)
            moved = float(speed) * h
            if size and moved > size:
                d_text, d_value = _distance(moved, "moved")
                s_text, s_value = _distance(size, "size")
                who = subject(body)
                watch.report(world, ("fast", body.id), Explanation(
                    "diagnostic", f"{who} moves {d_text} in one step, more than its own size, {s_text}: it may "
                    f"pass through thin things", [d_value, s_value], who, world.steps))
    for a, b in world._touching:            # the latest step's contacts, as on_touch saw them
        if getattr(b, "kind", None) != "free" or a.kind != "free" or a.id > b.id:   # not the ground
            continue
        heavy, light = (a, b) if a.mass >= b.mass else (b, a)
        if light.mass > 0 and heavy.mass / light.mass > MASS_RATIO:
            ratio = heavy.mass / light.mass
            watch.report(world, ("ratio", heavy.id, light.id), Explanation(
                "diagnostic", f"{subject(heavy)} is {sig(ratio)} times heavier than {subject(light)}, which it "
                f"touches: the lighter one may shake or sink in", [Value("ratio", ratio)], subject(heavy),
                world.steps))
    for joint in world._joints:
        if joint.motor not in ("angle", "speed") or getattr(joint, "_driven", False):    # a servo says it itself
            continue
        full = abs(joint.force) >= 0.999 * joint.strength
        watch._saturated[joint] = watch._saturated.get(joint, 0) + steps if full else 0
        if watch._saturated[joint] >= SATURATED_STEPS:
            unit = STRENGTH[joint.kind][1]
            who = f"{joint.kind} #{joint.id}"
            watch.report(world, ("motor", joint.id), Explanation(
                "diagnostic", f"the motor of {who} has pushed with all its strength, {sig(joint.strength)} {unit}, "
                f"for half a second and still not reached its target: give it more strength, or ask less",
                [Value("strength", joint.strength, unit)], who, world.steps))


def unknowns(world) -> list[Explanation]:
    """What physics cannot check, said every time it is asked (not found while running)."""
    found = []
    for body in world._bodies:
        if body._collision is not None and body._collision[0] == "given":
            n = len(body._collision[1]["volumes"])
            who = subject(body)
            found.append(Explanation("unknown", f"physics cannot check that the {n} pieces given cover the solid; "
                                     "compare them with it to be sure", [Value("pieces", n)], who))
    return found
