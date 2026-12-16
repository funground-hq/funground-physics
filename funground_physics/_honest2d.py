"""The 2D world's honest model (FP-78; core's ADR-P3 with physics' answers in §6).

Every 2D body collides as exactly what is drawn: Box2D's shapes are circles, convex polygons, capsules and
lines, and a dented polygon is refused. So 2D bodies are `ideal`, and the world says the rest: soft contact, the
step size, how it is drawn, and numbers nobody gave.
"""
from __future__ import annotations

from . import _box2d as engine
from .honest import DEFAULT_SOURCE, Assumption, Value, sig, step_line

FRICTION, DENSITY, BOUNCE = 0.6, 1.0, 0.0


def world_lines(world) -> list[Assumption]:
    hz = engine.CONTACT_HERTZ
    lines = [Assumption("model", "simplified", f"contact is soft: touching bodies are held apart by stiff springs "
                        f"of {sig(hz)} Hz, so they press a little into each other",
                        [Value("contact stiffness", hz, "Hz", source="Box2D's default")], "world"),
             step_line(world.step_size)]
    if world.smooth:
        lines.append(Assumption("view", "simplified", "bodies are drawn between the last two steps, so motion looks "
                                "smooth; the numbers you read are the latest step's", (), "world"))
    lines.extend(touch_lines(world))
    moving = [b for b in world._bodies if b.kind == "dynamic" and b._materials]
    fixed = [b for b in world._bodies if b.kind != "dynamic" and b._materials]   # a fixed ramp's friction counts too

    def given(bodies, name, default):
        return sum(1 for b in bodies if all(getattr(m, name) == default for m in b._materials))

    for name, default in (("friction", FRICTION), ("density", DENSITY), ("bounce", BOUNCE)):
        n = given(moving, name, default)
        m = given(fixed, name, default) if name != "density" else 0      # a fixed body's weight does nothing
        if not (n or m):
            continue
        if n and m:
            count = f"{n} moving {'body' if n == 1 else 'bodies'} and {m} fixed {'one' if m == 1 else 'ones'} have"
        elif n:
            count = "1 body has" if n == 1 else f"{n} bodies have"
        else:
            count = "1 fixed body has" if m == 1 else f"{m} fixed bodies have"
        note = ""
        if name == "bounce" and n and not m:
            note = ": it does not bounce back" if n == 1 else ": they do not bounce back"
        values = [Value("bodies", n)] if n else []
        values += [Value("fixed bodies", m)] if m else []
        lines.append(Assumption("model", "typical", f"{count} funground's default {name}, {sig(default)}{note}",
                                [*values, Value(name, default, source=DEFAULT_SOURCE)], "world"))
    return lines


def touch_lines(world) -> list[Assumption]:
    """How two touching bodies share their numbers, and what slows nothing down (FP-83): the lines a learner needs
    to explain a ramp or a bounce that does not do what their own numbers predict."""
    still = engine.BOUNCE_THRESHOLD
    lines = [Assumption("model", "simplified", "two bodies that touch share friction as √(a × b) of their two "
                        "frictions, and bounce as the larger of their two bounces", (), "world"),
             Assumption("model", "simplified", f"a body that hits slower than {sig(still)} m/s does not bounce at all",
                        [Value("slowest bounce", still, "m/s", source="Box2D's default")], "world")]
    moving = [b for b in world._bodies if b.kind == "dynamic"]
    if any(engine.get_damping(b.native)[0] == 0 for b in moving):
        lines.append(Assumption("model", "ideal", "there is no air: nothing slows a moving body down unless you set "
                                "its drag", (), "world"))
    return lines


def check(world) -> None:
    """Once a frame (FP-80): Box2D gives no status, so physics checks the poses itself. A pose that is not a
    number is an engine failure: what Box2D could not do, with no guessed cause."""
    import math
    from .honest import Explanation
    for i, body in enumerate(world._bodies):
        if body.kind != "dynamic":
            continue
        x, y, angle = engine.get_pose(body.native)
        if not all(math.isfinite(v) for v in (x, y, angle)):
            who = body.name or f"{body.parts[0][0] if body.parts else 'body'} #{i + 1}"
            n = world.steps
            world._watch.report(world, ("failure", "pose", i), Explanation(
                "engine failure", f"Box2D's step {n} gave {who} a position that is not a number",
                [Value("step", n)], who, n))
