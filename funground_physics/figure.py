"""A figure in 3D physics: each bone a body, each joint a hinge with its limits (FP-92, the portfolio's PHY-23).

A **rig** is what a figure is made of, before physics: its bones (each with a parent), and the joints between them
(where each one turns, about which axis, and how far). The portfolio's ANI-21 will make rigs in the animation
tools; until then `stand_in()` builds one in code, a small two-legged robot, and says so in its lines.

    from funground_physics import three
    from funground_physics.figure import Figure, stand_in

    world = three.World()
    world.ground()
    figure = Figure(world, stand_in())          # each bone a body, each joint a hinge with its limits
    figure.mass, figure.balance_point           # kg, and the point its weight acts at
    figure.angles()                             # each joint's angle, degrees from the rig's straight pose

The rig is the only thing physics reads, so another rig (ANI-21's) plugs in by giving the same five things per
bone and joint:

    Bone(name, parent, shape, start, end, size, mass)          where it is in the straight pose, z up, metres
    RigJoint(name, bone, point, axis, limits)                  the joint that holds `bone` to its parent

Every bone but one (the root) has exactly one joint to its parent: a chain, as MuJoCo's body tree needs. A joint
that turns two ways (a hip) is two joints with a small bone between them, as servo brackets are on a real robot.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .honest import Assumption, Value, sig


@dataclass(frozen=True)
class Bone:
    name: str
    parent: str | None                  # None: the root, which is free in the world
    shape: str                          # "capsule" (from start to end, `size` across) or "box" (`size` = x, y, z)
    start: tuple[float, float, float]   # metres, in the straight pose, z up, the feet on z = 0
    end: tuple[float, float, float]
    size: float | tuple[float, float, float]
    mass: float                         # kg


@dataclass(frozen=True)
class RigJoint:
    name: str
    bone: str                           # the bone it holds to that bone's parent
    point: tuple[float, float, float]   # where it turns, in the straight pose
    axis: tuple[float, float, float]    # which way: the right hand's thumb, fingers curl to positive angles
    limits: tuple[float, float]         # degrees from the straight pose, lowest first


@dataclass(frozen=True)
class Rig:
    name: str
    bones: tuple[Bone, ...]
    joints: tuple[RigJoint, ...]
    source: str                         # where it comes from: "a stand-in built in code", a rig file, ...
    label: str = "simplified"           # how far to trust its shapes and masses (core's ADR-P3 labels)
    notes: tuple[str, ...] = field(default=())
    changes: tuple = field(default=())        # (text, values): a stated change from the rig as it came (FP-95)

    def check(self) -> None:
        """Refuse a rig physics cannot build, saying why."""
        names = [b.name for b in self.bones]
        if len(set(names)) != len(names):
            raise ValueError(f"rig {self.name!r}: two bones share a name")
        roots = [b.name for b in self.bones if b.parent is None]
        if len(roots) != 1:
            raise ValueError(f"rig {self.name!r}: one bone has no parent (the root), not {len(roots)}: {roots}")
        held = {}
        for j in self.joints:
            if j.bone not in names:
                raise ValueError(f"joint {j.name!r} holds {j.bone!r}, which is not a bone of the rig")
            if j.bone in held:
                raise ValueError(f"bone {j.bone!r} has two joints ({held[j.bone]}, {j.name}): make it two bones")
            if not j.limits[0] < j.limits[1]:
                raise ValueError(f"joint {j.name!r}: limits are (lowest, highest), lowest first")
            held[j.bone] = j.name
        for b in self.bones:
            if b.parent is not None and b.parent not in names:
                raise ValueError(f"bone {b.name!r}: its parent {b.parent!r} is not a bone of the rig")
            if b.parent is not None and b.name not in held:
                raise ValueError(f"bone {b.name!r} has a parent but no joint to it")
            if b.mass <= 0:
                raise ValueError(f"bone {b.name!r} needs a mass above zero")


class Timeline:
    """Poses at times, as an animation timeline keys them (a stand-in until the animation tools' own timeline):
    `at(t)` blends the two keys either side of t, joint by joint, in a straight line; past the last key it holds it,
    or, with `loop=True`, starts again from the first."""

    def __init__(self, keys: list[tuple[float, dict[str, float]]], loop: bool = False) -> None:
        if not keys or any(b[0] <= a[0] for a, b in zip(keys, keys[1:])):
            raise ValueError("a timeline needs keys, each at a later time than the one before")
        self.keys, self.loop = list(keys), loop

    @property
    def length(self) -> float:
        return self.keys[-1][0]

    def at(self, t: float) -> dict[str, float]:
        if self.loop and self.length > 0:
            t = t % self.length
        if t <= self.keys[0][0]:
            return dict(self.keys[0][1])
        for (t0, a), (t1, b) in zip(self.keys, self.keys[1:]):
            if t <= t1:
                share = (t - t0) / (t1 - t0)
                return {name: a.get(name, b[name]) + (b[name] - a.get(name, b[name])) * share for name in b} | \
                    {name: angle for name, angle in a.items() if name not in b}
        return dict(self.keys[-1][1])


HEEL, TOE = 0.04, 0.06                 # metres: how far the foot reaches behind and in front of the ankle


def stand_in(scale: float = 1.0, heel: float = HEEL) -> Rig:
    """A small two-legged robot, about 33 cm tall and 0.97 kg, built in code: a stand-in until ANI-21's rigs.

    Each leg: hip (roll, then pitch), knee, ankle (pitch, then roll), as hobby bipeds put their servos; the
    brackets between two servos are bones of their own. x is forward, y is left, z is up.

    heel: how far each foot reaches behind the ankle, in metres (4 cm as built; the toe reaches 6 cm). A different
    heel is a stated change to the figure, and its lines say so (FP-95); the foot's mass stays 0.05 kg.
    """
    s = scale
    middle, length = (TOE - heel) / 2, TOE + heel
    bones = [Bone("torso", None, "box", (0, 0, 0.235 * s), (0, 0, 0.335 * s), (0.08 * s, 0.12 * s, 0.10 * s), 0.35)]
    joints = []
    for side, y in (("left", 0.045 * s), ("right", -0.045 * s)):
        def bone(name, parent, shape, start, end, size, mass):
            bones.append(Bone(f"{name} {side}", parent and f"{parent} {side}", shape, start, end, size, mass))

        def joint(name, bone_name, z, axis, limits):
            joints.append(RigJoint(f"{name} {side}", f"{bone_name} {side}", (0, y, z * s), axis, limits))

        bones.append(Bone(f"hip {side}", "torso", "box", (0, y, 0.21 * s), (0, y, 0.23 * s),
                          (0.03 * s, 0.03 * s, 0.02 * s), 0.06))
        bone("thigh", "hip", "capsule", (0, y, 0.205 * s), (0, y, 0.12 * s), 0.03 * s, 0.07)
        bone("shin", "thigh", "capsule", (0, y, 0.12 * s), (0, y, 0.035 * s), 0.03 * s, 0.07)
        bone("ankle", "shin", "box", (0, y, 0.015 * s), (0, y, 0.035 * s), (0.03 * s, 0.03 * s, 0.02 * s), 0.06)
        bone("foot", "ankle", "box", (middle * s, y, 0), (middle * s, y, 0.012 * s), (length * s, 0.05 * s, 0.012 * s),
             0.05)
        joint("hip roll", "hip", 0.23, (1, 0, 0), (-30, 30))
        joint("hip pitch", "thigh", 0.21, (0, 1, 0), (-60, 60))
        joint("knee", "shin", 0.12, (0, 1, 0), (0, 120))
        joint("ankle pitch", "ankle", 0.035, (0, 1, 0), (-45, 45))
        joint("ankle roll", "foot", 0.015, (1, 0, 0), (-30, 30))
    return Rig("stand-in biped", tuple(bones), tuple(joints), source="a stand-in built in code, until the animation tools make rigs",
               notes=("its shapes are boxes and capsules, and its masses are given in code, not measured from a "
                      "solid",),
               changes=() if heel == HEEL else (
                   (f"each heel reaches {sig(heel * 100)} cm behind the ankle, not {sig(HEEL * 100)} cm; the foot's "
                    "mass is unchanged", (Value("heel", heel * 100, "cm"), Value("heel as built", HEEL * 100, "cm"))),))


class Figure:
    """A rig made physical in a 3D world: `bodies` and `joints` by name, the rig's limits on every hinge."""

    def __init__(self, world, rig: Rig, at=(0.0, 0.0, 0.0), *, servos=None) -> None:
        """servos: a MotorSpec for every joint, or {joint name: MotorSpec} for some (FP-93). A joint with a servo
        turns to its target (`pose`), within the rig's limits; the others turn freely."""
        rig.check()
        self.world, self.rig = world, rig
        names = {j.name for j in rig.joints}
        if servos is None:
            self._specs = {}
        elif isinstance(servos, dict):
            unknown = set(servos) - names
            if unknown:
                raise ValueError(f"the rig has no joint called {sorted(unknown)}")
            self._specs = dict(servos)
        else:
            self._specs = {name: servos for name in names}
        self.servos = {}
        ox, oy, oz = at
        self._move = lambda p: (p[0] + ox, p[1] + oy, p[2] + oz)        # noqa: E731
        self.bodies, self.joints = {}, {}
        for bone in rig.bones:
            start, end = self._move(bone.start), self._move(bone.end)
            if bone.shape == "capsule":
                body = world.capsule(start, end, bone.size, color="goldenrod")
            elif bone.shape == "box":
                centre = tuple((a + b) / 2 for a, b in zip(start, end))
                body = world.box(centre, bone.size, color="steelblue")
            else:
                raise ValueError(f"bone {bone.name!r}: shape is 'capsule' or 'box', not {bone.shape!r}")
            body.parts[0].mass = bone.mass          # the rig's mass, not the shape's volume times a density
            body.name = bone.name
            self.bodies[bone.name] = body
        parents = {b.name: b.parent for b in rig.bones}
        for j in rig.joints:
            self.joints[j.name] = self._hinge(j, self.bodies[j.bone], self.bodies[parents[j.bone]])

    def _hinge(self, j: RigJoint, child, parent):
        spec = self._specs.get(j.name)
        if spec is None:
            return self.world.hinge(child, parent, self._move(j.point), j.axis, limits=j.limits)
        from dataclasses import replace

        from .motors import Servo
        hinge = self.world.hinge(child, parent, self._move(j.point), j.axis, limits=j.limits, motor="speed",
                                 strength=spec.stall_torque, damping=0.0)
        hinge._driven = True                                 # the servo says when it stalls (FP-90)
        # mounted to fit its joint: the servo's travel is the joint's limits from the rig
        self.servos[j.name] = Servo(self.world, hinge, replace(spec, travel=j.limits), name=j.name)
        return hinge

    # ---- driving it (FP-93)
    def pose(self, angles: dict[str, float]) -> dict[str, float]:
        """Send each named joint's servo to an angle, degrees from the straight pose. A target past the rig's limits
        stops at the limit; the ones that did are returned, with the angle they were asked for."""
        clamped = {}
        for name, angle in angles.items():
            if name not in self.servos:
                raise ValueError(f"joint {name!r} has no servo" if name in self.joints else
                                 f"the rig has no joint called {name!r}")
            servo = self.servos[name]
            servo.target = angle
            if servo.target != angle:
                clamped[name] = angle
        return clamped

    @property
    def stalled(self) -> list[str]:
        """The joints whose servos are stalled now: asked for more turning force than they have."""
        return [name for name, servo in self.servos.items() if servo.stalled]

    @property
    def root(self):
        return next(self.bodies[b.name] for b in self.rig.bones if b.parent is None)

    @property
    def mass(self) -> float:
        """kg: the bones' masses added up."""
        return sum(body.mass for body in self.bodies.values())

    @property
    def balance_point(self) -> tuple[float, float, float]:
        """The whole figure's centre of mass, metres: each bone's, weighted by its mass."""
        total = self.mass
        points = [(body.mass, body.balance_point) for body in self.bodies.values()]
        return tuple(sum(m * p[i] for m, p in points) / total for i in range(3))

    def angles(self) -> dict[str, float]:
        """Each joint's angle, degrees from the rig's straight pose."""
        return {name: joint.angle for name, joint in self.joints.items()}

    def past_limits(self, tolerance: float = 2.0) -> dict[str, float]:
        """The joints past a limit by more than `tolerance` degrees, and by how much (MuJoCo's limits are soft)."""
        out = {}
        for j in self.rig.joints:
            angle = self.joints[j.name].angle
            over = max(j.limits[0] - angle, angle - j.limits[1])
            if over > tolerance:
                out[j.name] = over
        return out

    def lines(self) -> list[Assumption]:
        """What the figure rests on: where its rig comes from, and what its shapes and masses leave out."""
        rig = self.rig
        n, k = len(rig.bones), len(rig.joints)
        out = [Assumption("model", rig.label, f"the figure {rig.name!r} has {n} bones and {k} joints, from "
                          f"{rig.source}; each joint turns one way only, within its limits",
                          (Value("bones", n), Value("joints", k)), rig.name)]
        out += [Assumption("model", rig.label, f"{note}: {sig(self.mass)} kg in all", (Value("mass", self.mass,
                           "kg"),), rig.name) for note in rig.notes]
        out += [Assumption("model", rig.label, f"a stated change to the figure: {text}", values, rig.name)
                for text, values in rig.changes]
        out.append(Assumption("model", "simplified", "a joint's limits are soft, as MuJoCo makes them: pushed hard, "
                              "a joint can go a little past them", (), rig.name))
        if self.servos:
            parts = sorted({s.spec.name for s in self.servos.values()})
            n = len(self.servos)
            out.append(Assumption("model", "simplified", f"{n} joint{'s' if n != 1 else ''} driven by servos "
                                  f"({', '.join(parts)}), each mounted to fit its joint: its travel is the joint's "
                                  "limits from the rig, whatever the servo's own", (Value("servos", n),), rig.name))
            first = next(iter(self.servos.values()))
            out += [line for line in first.lines() if "travel" not in line.text and "reaches from" not in line.text]
        return out
