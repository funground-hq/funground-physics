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


def stand_in(scale: float = 1.0) -> Rig:
    """A small two-legged robot, about 33 cm tall and 0.97 kg, built in code: a stand-in until ANI-21's rigs.

    Each leg: hip (roll, then pitch), knee, ankle (pitch, then roll), as hobby bipeds put their servos; the
    brackets between two servos are bones of their own. x is forward, y is left, z is up.
    """
    s = scale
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
        bone("foot", "ankle", "box", (0.01 * s, y, 0), (0.01 * s, y, 0.012 * s), (0.10 * s, 0.05 * s, 0.012 * s), 0.05)
        joint("hip roll", "hip", 0.23, (1, 0, 0), (-30, 30))
        joint("hip pitch", "thigh", 0.21, (0, 1, 0), (-60, 60))
        joint("knee", "shin", 0.12, (0, 1, 0), (0, 120))
        joint("ankle pitch", "ankle", 0.035, (0, 1, 0), (-45, 45))
        joint("ankle roll", "foot", 0.015, (1, 0, 0), (-30, 30))
    return Rig("stand-in biped", tuple(bones), tuple(joints), source="a stand-in built in code, until the animation tools make rigs",
               notes=("its shapes are boxes and capsules, and its masses are given in code, not measured from a "
                      "solid",))


class Figure:
    """A rig made physical in a 3D world: `bodies` and `joints` by name, the rig's limits on every hinge."""

    def __init__(self, world, rig: Rig, at=(0.0, 0.0, 0.0)) -> None:
        rig.check()
        self.world, self.rig = world, rig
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
        return self.world.hinge(child, parent, self._move(j.point), j.axis, limits=j.limits)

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
        out.append(Assumption("model", "simplified", "a joint's limits are soft, as MuJoCo makes them: pushed hard, "
                              "a joint can go a little past them", (), rig.name))
        return out
