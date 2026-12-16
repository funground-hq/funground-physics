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
    moving = [b for b in world._bodies if b.kind == "dynamic" and b._materials]
    for name, default in (("friction", FRICTION), ("density", DENSITY), ("bounce", BOUNCE)):
        n = sum(1 for b in moving if all(getattr(m, name) == default for m in b._materials))
        note = "" if name != "bounce" else ": it does not bounce back" if n == 1 else ": they do not bounce back"
        if n:
            count = "1 body has" if n == 1 else f"{n} bodies have"
            lines.append(Assumption("model", "typical", f"{count} funground's default {name}, {sig(default)}{note}",
                                    [Value("bodies", n), Value(name, default, source=DEFAULT_SOURCE)], "world"))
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
