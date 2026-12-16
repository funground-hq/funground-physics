"""The 3D world's honest model (FP-78, FP-79; core's ADR-P3 with physics' answers in §6).

A body's label comes from how it collides against how it is drawn: `ideal` when it collides as exactly what is
drawn, `simplified` when it collides as a hull, boxes or given pieces. Contact and the step size are the world's,
one line each, first in `world.assumptions()`. Numbers nobody gave are `typical`, "funground's default", listed
once per world. Every number in a line is in its values, to three significant figures.
"""
from __future__ import annotations

from ..honest import DEFAULT_SOURCE, Assumption, Value, mass_text, sig, step_line, volume_text, worst
from . import _mujoco as engine

FRICTION, DENSITY, BOUNCE, GROUND_FRICTION = 0.8, 1.0, 0.0, 1.0
STRENGTH = {"hinge": (10.0, "N·m"), "slider": (100.0, "N")}
SINK_MM = 0.1            # measured for the review of 16 Dec: a 20 cm box resting on the ground sits 0.1 mm into it
CONVEX = 0.001           # a mesh whose hull holds within 0.1 % of its own volume collides as itself


def subject(body) -> str:
    return body.name or f"{body.parts[0].kind if body.parts else 'body'} #{body.id}"


def _solid_volume(body) -> float | None:
    """The solid's own volume: as given, else the drawn mesh's, if it is closed."""
    if body._volume is not None:
        return float(body._volume)
    v = abs(body._collision[1]["mesh"].volume)
    return v if v > 0 else None


def body_lines(body) -> tuple[Assumption, ...]:
    """The body's own lines: how it collides, and what it weighs, when that differs from what is drawn."""
    if body._collision is None:
        return ()
    how, info = body._collision
    mesh, density, who = info["mesh"], info["density"], subject(body)
    solid = _solid_volume(body)
    lines = []
    if how == "hull":
        held = engine.hull_volume(mesh)
        if solid is not None and abs(held - solid) <= CONVEX * held:
            return _mass_lines(body, held, solid, who, collides_as_itself=True) + solid_lines(body, who)
        held_text, held_value = volume_text(held, "hull's volume")
        text = f"collides as its convex hull, {held_text}: dents and hollows are filled in"
        values = [held_value]
        if solid is not None:
            solid_text, solid_value = volume_text(solid, "solid's volume")
            text += f"; the solid itself is {solid_text}"
            values.append(solid_value)
        lines.append(Assumption("collision", "simplified", text, values, who))
    elif how == "pieces":
        held = sum(info["volumes"])
        cell_mm = info["cell"] * 1000
        n = len(info["volumes"])
        text = (f"collides as {n} boxes that fill it, from cells of {sig(cell_mm)} mm (voxel pieces): its edges are "
                f"steps of up to one cell")
        values = [Value("boxes", n), Value("cell", float(sig(cell_mm)), "mm", si=info["cell"])]
        held_text, held_value = volume_text(held, "boxes' volume")
        text += f"; the boxes hold {held_text}"
        values.append(held_value)
        if solid is not None:
            solid_text, solid_value = volume_text(solid, "solid's volume")
            text += f", the solid {solid_text}"
            values.append(solid_value)
        lines.append(Assumption("collision", "simplified", text, values, who))
    else:
        held = sum(info["volumes"])
        n = len(info["volumes"])
        lines.append(Assumption("collision", "simplified", f"collides as the {n} convex pieces given",
                                [Value("pieces", n)], who))
    return tuple(lines) + _mass_lines(body, held, solid, who) + solid_lines(body, who)


def solid_lines(body, who) -> tuple[Assumption, ...]:
    """A solid resource's own approximations (FP-75), passed on as it gives them: `model` lines, `simplified`.
    Solids gives them as sentences for now. A line with `.text` and `.values` (ADR-P3's Assumption, when solids
    adopts it) keeps its values, label and `about`."""
    lines = []
    for item in body._solid_lines:
        if hasattr(item, "text") and hasattr(item, "values"):
            lines.append(Assumption(getattr(item, "about", "model"), getattr(item, "label", "simplified"),
                                    item.text, tuple(item.values), who))
        else:
            lines.append(Assumption("model", "simplified", str(item), (), who))
    return tuple(lines)


def _mass_lines(body, held, solid, who, collides_as_itself=False) -> tuple[Assumption, ...]:
    density = body._collision[1]["density"]
    density_value = Value("density", float(sig(density)), "g/cm³",
                          source=DEFAULT_SOURCE if density == DENSITY else None, si=density * engine.WATER)
    if body._volume is not None:
        m_text, m_value = mass_text(density * engine.WATER * float(body._volume))
        v_text, v_value = volume_text(float(body._volume), "solid's volume")
        label = "typical" if density == DENSITY else "ideal"
        return (Assumption("model", label, f"it weighs {m_text}: its exact volume, {v_text}, times its density, "
                                           f"{sig(density)} g/cm³", [m_value, v_value, density_value], who),)
    if collides_as_itself:
        return ()
    m_text, m_value = mass_text(density * engine.WATER * held)
    what = {"hull": "its hull holds", "pieces": "its boxes hold", "given": "the pieces given hold"}[body._collision[0]]
    text, values = f"it weighs what {what}, {m_text}", [m_value]
    if solid is not None:
        s_text, s_value = mass_text(density * engine.WATER * solid)
        if s_text != m_text:
            text += f", not what the solid would, {s_text}"
            values.append(Value("solid's mass", s_value.value, s_value.unit, si=s_value.si))
    return (Assumption("model", "simplified", text, values, who),)


def body_label(body) -> str:
    return worst(line.label for line in body_lines(body))


def world_lines(world) -> list[Assumption]:
    """The world's own lines (contact, step size, drawing, defaults), then each body's (ADR-P3 §6, P1)."""
    lines = [Assumption("model", "simplified", f"contact is soft: resting bodies sink about {SINK_MM} mm into each "
                        "other", [Value("sink", SINK_MM, "mm", source="measured: a 20 cm box resting on the ground")],
                        "world")]
    lines.append(step_line(world.step_size))
    if world.smooth:
        lines.append(Assumption("view", "simplified", "bodies are drawn between the last two steps, so motion looks "
                                "smooth; the numbers you read are the latest step's", (), "world"))
    lines.extend(touch_lines(world))
    lines.extend(default_lines(world))
    for source in world._line_sources:
        lines.extend(source())
    for body in world._bodies:
        lines.extend(body_lines(body))
    return lines


BOUNCE_BANDS = ((1 / 60, 0.07), (1 / 30, 0.13))   # (largest step, speed kept is the bounce give or take this)


def bounce_line(h: float) -> Assumption:
    """How exactly a bounce keeps its share of the speed, as measured for this step size (FP-84): a 20 cm ball and
    box dropped 0.3 to 3 m, bounces 0.3 to 0.9, at 30, 60 and 240 steps a second."""
    for largest, band in BOUNCE_BANDS:
        if h <= largest + 1e-12:
            return Assumption("model", "simplified", f"a bounce is a spring with a damper, not a rule: a body keeps its "
                              f"bounce of its speed, give or take {sig(band)}, for bounces 0.3 to 0.9",
                              [Value("give or take", band, source="measured: a 20 cm ball and box dropped 0.3 to 3 m"),
                               Value("from bounce", 0.3), Value("to bounce", 0.9)], "world")
    return Assumption("model", "simplified", "a bounce is a spring with a damper, not a rule; at fewer than 30 steps a "
                      "second, how much of its speed a body keeps has not been measured",
                      [Value("steps a second", 30, "/s", si=30)], "world")


def touch_lines(world) -> list[Assumption]:
    """How two touching bodies share their numbers, how a bounce is made, and that there is no air (FP-84): the
    3D world's side of what the 2D world says (FP-83). MuJoCo's rules, each measured before it was written."""
    lines = [Assumption("model", "simplified", "two bodies that touch share friction as the larger of their two "
                        "frictions, and bounce as the smaller of their two bounces; a bounce of zero counts as none given",
                        (), "world")]
    if any(p.bounce > 0 for b in world._bodies for p in b.parts if p.collide) or \
            any(p.bounce > 0 for p in world._ground_parts):           # only where something bounces
        lines.append(bounce_line(world.step_size))
    if any(b.kind == "free" for b in world._bodies) and engine.no_air(world):
        lines.append(Assumption("model", "ideal", "there is no air: nothing slows a moving body down but what it "
                                "touches", (), "world"))
    return lines


def _count(n: int) -> str:
    return "1 body has" if n == 1 else f"{n} bodies have"


def default_lines(world) -> list[Assumption]:
    """Numbers nobody gave, once per world: `typical`, from funground's default."""
    moving = [b for b in world._bodies if b.kind == "free"]

    def parts(body):
        return [p for p in body.parts if p.collide]

    fixed = [b for b in world._bodies if b.kind != "free"]      # a fixed ramp's friction counts too (FP-84)
    bouncy = any(p.bounce > 0 for b in world._bodies for p in parts(b)) or \
        any(p.bounce > 0 for p in world._ground_parts)                 # then a default bounce can still come back
    lines = []
    for name, default, unit, test in (
            ("friction", FRICTION, "", lambda p: p.friction == FRICTION),
            ("density", DENSITY, "g/cm³", lambda p: p.density == DENSITY and p.mass is None),
            ("bounce", BOUNCE, "", lambda p: p.bounce == BOUNCE)):
        n = sum(1 for b in moving if parts(b) and all(test(p) for p in parts(b)))
        m = 0 if name == "density" else \
            sum(1 for b in fixed if parts(b) and all(test(p) for p in parts(b)))   # a fixed body's weight does nothing
        if not (n or m):
            continue
        shown = f"{sig(default)} {unit}".strip()
        if n and m:
            count = f"{n} moving {'body' if n == 1 else 'bodies'} and {m} fixed {'one' if m == 1 else 'ones'} have"
        elif n:
            count = _count(n)
        else:
            count = "1 fixed body has" if m == 1 else f"{m} fixed bodies have"
        note = {"friction": "", "density": " (as water)", "bounce": ""}[name]
        if name == "bounce" and n and not bouncy:        # nothing in the world bounces
            note = ": it does not bounce back" if n == 1 and not m else ": they do not bounce back"
        values = ([Value("bodies", n)] if n else []) + ([Value("fixed bodies", m)] if m else [])
        lines.append(Assumption("model", "typical", f"{count} funground's default {name}, {shown}{note}",
                                [*values, Value(name, default, unit, source=DEFAULT_SOURCE)], "world"))
    if any(p.friction == GROUND_FRICTION for p in world._ground_parts):
        lines.append(Assumption("model", "typical", f"the ground has funground's default friction, "
                                f"{sig(GROUND_FRICTION)}", [Value("friction", GROUND_FRICTION, source=DEFAULT_SOURCE)],
                                "world"))
    for kind, (default, unit) in STRENGTH.items():
        n = sum(1 for j in world._joints if j.kind == kind and j.motor is not None and j.strength == default)
        if n:
            joints = "1 motor has" if n == 1 else f"{n} motors have"
            lines.append(Assumption("model", "typical", f"{joints} funground's default strength, {sig(default)} {unit}",
                                    [Value("motors", n), Value("strength", default, unit, source=DEFAULT_SOURCE)],
                                    "world"))
    return lines
