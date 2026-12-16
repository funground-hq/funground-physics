# 20 · Print and drop: a solid from funground's solid library, falling with its real weight.
#
# The flagship path (draw a profile → make a solid → drop it → print it). The profile is a cup's wall, drawn
# as (radius, height) points in millimetres, as for printing. solid.revolve() spins it round like a potter's wheel.
# solid.mesh_resource() hands the triangles over in metres, and world.mesh() drops the cup into the world:
# - collide="pieces": the cup holds what falls into it (boxes that fill it, from a grid of small cubes)
# - volume=: it weighs what the printed cup will weigh (PLA plastic: 1.24 times water), not what its pieces hold
#
# Its approximations are printed: how it collides, and how its faces approximate the round cup. That is the
# honest part: the picture, the physics and the printer each see a slightly different cup, and you are told how.
# b drops a steel ball into the cup · s saves cup.3mf for a slicer.
#
# Needs funground's solid library (funground_solid). Until it is released, it is on funground's
# fs-scene-resources branch; its names may still change (D-222).

import funground as f
import funground_solid as solid
from funground_physics.three import World

PROFILE = [(0, 0), (30, 0), (32, 60), (28, 60), (26, 4), (0, 4)]     # mm: outside down, rim, inside up, floor
PLA = 1.24                                                             # times as dense as water

cup = solid.revolve(PROFILE, sides=48)
world = World()


def setup():
    f.size(640, 480)
    world.ground(size=1, tiles=10)
    world.view.target, world.view.distance, world.view.above = (0, 0, 0.03), 0.35, 35
    body = world.mesh((0, 0, 0.005), solid.mesh_resource(cup), collide="pieces", color="darkorange",
                      density=PLA, volume=cup.volume / 1e9)            # mm³ to m³
    print(f"the cup weighs {body.mass * 1000:.1f} g; it is {body.label}")
    for line in world.assumptions():             # what the world leaves out, and how far off (the honest model)
        print(f"· {line.label}: {line}")
    world.on_problem = lambda problem: print(f"! {problem.kind}: {problem}")


def drop_ball():
    world.ball((f.random(-0.006, 0.006), f.random(-0.006, 0.006), 0.2), 0.03, density=7.8, color="steelblue")


def draw():
    world.drag(f.mouse_x, f.mouse_y, f.is_mouse_pressed)
    world.look_with_mouse()
    world.update()
    world.draw()
    f.fill("black")
    f.text_size(14)
    f.text("b: drop a steel ball · s: save cup.3mf · drag to lift or look round", 16, 26)


def key_pressed():
    if f.key == "b":
        drop_ball()
    elif f.key == "s":
        cup.save("cup.3mf")
        print("saved cup.3mf")


f.run()
