# 5. Three dimensions

<p><img src="../images/10_first_3d_world.png" width="32%"> <img src="../images/11_printed_parts.png" width="32%">
<img src="../images/12_robot_arm.png" width="32%"></p>

Examples: `10_first_3d_world.py`, `11_printed_parts.py`, `12_robot_arm.py`. Needs
`pip install "funground-physics[three]"`.

The 3D world has the same shape as the 2D one - make bodies, `update()`, `draw()` - with a different
engine underneath (MuJoCo, built for robots) and three differences.

## 1. Metres, and z is up

Everything is in metres, kilograms and seconds. Positions are three numbers, `(x, y, z)`: x and y lie along
the floor, z points up.

```
          z (up)
          │
          │    ● ball at (1, 0.5, 2): 1 m along x, 0.5 m along y, 2 m up
          │
          └────────── x
         ╱
        y
```

## 2. Shapes

```python
from funground_physics.three import World
world = World(gravity=9.8)
world.ground(size=8, tiles=16)                              # a floor at z = 0
world.ball((0, 0, 2), 0.5)                                  # centre, diameter
world.box((1, 0, 1), (0.4, 0.4, 0.2), rotation=(0, 0, 30))  # centre, size along x/y/z, turned
world.capsule((0, 0, 1), (1, 0, 1), 0.2)                    # from one end's centre to the other's
world.cylinder((0, 0, 0), (0, 0, 0.3), 0.5)                 # likewise
world.mesh((0, 0, 1), solid)                                # any solid: see below
```

A `rotation` is three angles in degrees: about x, then about y, then about z. Materials are as in 2D:
`density` (1 is water, 1000 kg per cubic metre), `friction`, `bounce` (the share of its speed it keeps); plus `fixed=True` or
`scripted=True` and a `color`.

## 3. A camera

You see a 3D world through `world.view`: it looks at `target` from `distance` metres away, `around`
degrees round and `above` degrees up. `world.look_with_mouse()` in `draw()` lets you drag to walk round and
zoom with the arrow keys; `world.view.follow = body` keeps a body in view.

The picture is drawn with ordinary FunGround shapes (each face of each solid is a filled polygon, nearest
drawn last, shaded by how directly it faces the light), so it works wherever FunGround does, with shadows
on the floor. `world.body_at(f.mouse_x, f.mouse_y)` tells what is under the mouse, and
`world.drag(f.mouse_x, f.mouse_y, f.is_mouse_pressed)` (called before `look_with_mouse`) lets you pick a
body up and throw it: it is pulled towards the point under the mouse, at the depth where you grabbed it.

## Printed parts: solids from Manifold

[Manifold](https://github.com/elalish/manifold) builds solids by adding and cutting simple ones -
*constructive solid geometry* (CSG) - and always gives a watertight solid a 3D printer can use:

```python
from manifold3d import Manifold
cup = Manifold.cylinder(0.5, 0.3, 0.34, 32) - Manifold.cylinder(0.5, 0.25, 0.29, 32).translate((0, 0, 0.06))
world.mesh((0, 0, 1), cup, color="tomato")
```

It is drawn exactly as built. How it **collides** is your choice:

```
   the solid             collide="hull" (default)        collide="pieces"
   │       │               ┌───────┐                       ┌┐     ┌┐
   │   ●   │               │   ●   │ ← the ball sits       ││  ●  ││ ← the ball falls in
   └───────┘               └───────┘   on an invisible lid └┴─────┴┘
```

- **`collide="hull"`**, the default: it collides as its *convex hull*, the shape cling film would make if
  stretched round it. That is fast and fine for nuts, gears and blocks, but a cup collides as if it were full.
- **`collide="pieces"`**: it is split into boxes that fill it, so a cup holds a ball:

  ```python
  world.mesh((0, 0, 0.3), cup, collide="pieces")
  ```

  The split lays a grid of small cubes (*voxels*, the 3D cousin of pixels) over the solid, keeps the cubes
  whose centres are inside, and merges them into at most 64 boxes. It takes a few milliseconds and gives the
  same result on every computer and in the browser. `detail=24` is how many cubes span the solid's longest
  side. Raise it if thin walls go missing; lower it for speed. A curved inside, like a bowl's, feels slightly
  stepped, one cube high.
- **`collide=[piece, piece, ...]`**: your own convex pieces, for example made with Manifold, or with
  `three.convex_pieces(cup, method="coacd")` when the CoACD library is installed. CoACD fits curved shapes
  closely but takes seconds and is not available in the browser, so make the pieces once, save them, and
  pass them in:

  ```python
  pieces = three.convex_pieces(cup, method="coacd")                 # on a computer with CoACD: seconds
  three.save_pieces(pieces, "cup_pieces.json", made_by="coacd, threshold 0.05, seed 0")
  world.mesh((0, 0, 0), cup, collide=three.load_pieces("cup_pieces.json"))     # anywhere, the browser too
  ```

  How the three compare, measured on a cup and a ring over a peg: [DD-008](../design/DD-008-concave-shapes-bake-off.md).

Example 11 drops balls into a cup with `collide="pieces"`.

![Example 11: a cup made with Manifold holds balls](../images/11_printed_parts.png)

### From funground's solid library: real weight, and an honest label

funground's solid library (`funground_solid`, not released yet) makes solids in **millimetres**, as for printing.
`solid.mesh_resource(s)` hands one over in metres, ready for `world.mesh`:

```python
import funground_solid as solid

cup = solid.revolve([(0, 0), (30, 0), (32, 60), (28, 60), (26, 4), (0, 4)], sides=48)   # a profile, in mm
body = world.mesh((0, 0, 0.005), solid.mesh_resource(cup), collide="pieces",
                  density=1.24, volume=cup.volume / 1e9)          # PLA plastic; mm³ → m³
print(body.mass)               # 0.0654 kg: what the printed cup will weigh
print(body.label)              # "simplified": it collides as boxes, not as the round cup you see
for line in world.assumptions():
    print(line.label, "·", line)
```

- **`volume=`**: without it, a body weighs what its collision shape holds (the hull, or the boxes). With
  it, the body weighs exactly `density × 1000 × volume` kg, whatever it collides as.
- **`body.approximations`**: one sentence for each way the body differs from what it looks like. Here: "collides
  as 47 boxes…", and from the solid, "a revolved shape of radius 32 mm turns in 48 steps: at most 0.0685 mm
  inside the true curve". Nothing is hidden; the picture, the physics and the printer each see a slightly
  different cup, and you are told how. The next section says how to read all of these.

Example 20 drops a steel ball into a printed cup, and saves it for a slicer.

**Will it tip?** Every body has a **balance point**, its *centre of mass*: it behaves as if all its weight were
there. `body.balance_point` gives it, in metres, in the world. A cup standing on its base goes over once its
balance point passes beyond the edge of the base. To find the angle, tilt the floor, not the cup:

```python
table = world.tilt_table(body)       # a board under the cup turns slowly about the edge of its base
# every frame, after world.update():
table.update()
if table.tipped_at is not None:
    print(table.result())            # "it went over at 50.4°; its balance point predicts 49°"
```

The cup is never moved by hand: physics alone decides when it goes over. A low stop at the edge keeps it from
sliding, and the floor turns at 2° a second. That is a choice of model, and `world.assumptions()` says so. In
example 20, press **t**.

## How far to trust it

A simulation always leaves something out. FunGround tells you what, with numbers, so you can judge a result for
yourself. Three things to ask a world:

```python
print(body.label)                  # how far to trust this body: "ideal" or "simplified"
for line in world.assumptions():   # what the whole world leaves out, a line each
    print(line.label, line.about, "·", line)
for problem in world.problems():   # what went wrong, or is not known
    print(problem.kind, "·", problem)
```

**Labels.** Every body has one of four:

| Label | Means | For example |
|---|---|---|
| `ideal` | it collides as exactly what you see | a ball, a box, a capsule; a mesh with no dents |
| `simplified` | something is left out on purpose, and a line says what and by how much | a cup that collides as its hull: "collides as its convex hull, 800 cm³ … the solid itself is 352 cm³" |
| `typical` | a number nobody gave, from a common material or funground's default | "2 bodies have funground's default friction, 0.8" |
| `datasheet` | a number from one named part's datasheet | (none yet) |

**The world's own lines come first**, because they apply to every body:

- "contact is soft: resting bodies sink about 0.1 mm into each other". No real engine has perfectly hard contact.
- "time moves in 60 steps a second; anything quicker than a step is not seen".
- "bodies are drawn between the last two steps…". The picture is smoothed; the numbers are not.
- the defaults in use: friction, density, bounce, motor strength. Give your own to make them yours.

Each line has `about`: `model` (what is solved), `collision` (the shape contacts are found with), `view` (only the
picture). Every number in a line is in `line.values`, with its unit.

**Problems** are sentences of three kinds:

| Kind | Means | For example |
|---|---|---|
| diagnostic | physics checked a rule and it broke | "ball #3 moves 33.3 cm in one step, more than its own size, 2 cm: it may pass through thin things" |
| engine failure | the engine could not go on; its own words, no guessed cause | "MuJoCo could not continue at step 812: its speeds were not numbers (mjWARN_BADQVEL)…" |
| unknown | something physics cannot check | "physics cannot check that the 6 pieces given cover the solid" |

`world.on_problem = print` prints each one as it is found. A 2D world has the same `assumptions()` and
`problems()`; its bodies are all `ideal`, because Box2D's shapes are exactly what is drawn.

## Joints and motors in 3D

A 3D hinge turns about an *axis* (a direction): `(0, 0, 1)` turns like a turntable, `(0, 1, 0)` lifts like
an elbow. Also `slider`, `ball_joint` (turns every way, like a shoulder) and `weld`.

```python
elbow = world.hinge(lower_arm, upper_arm, (0.5, 0, 0.45), (0, 1, 0),
                    motor="angle", strength=40, limits=(-150, 150))
elbow.target = 45          # degrees: drive there
```

| `motor=` | `target` means |
|---|---|
| `"speed"` | degrees a second to turn at |
| `"angle"` | the angle to drive to (and hold) |
| `"torque"` | the turning force to apply, in newton-metres |

`strength` is the most force the motor may use. `joint.angle`, `joint.speed` and `joint.force` read it.

## A figure: bones and joints

A **rig** is what a figure is made of: **bones**, each with a parent, and **joints** between them that turn one
way, within **limits**. `Figure(world, rig)` makes each bone a body and each joint a hinge:

```python
from funground_physics.figure import Figure, stand_in

figure = Figure(world, stand_in(), at=(0, 0, 0.15))   # a small two-legged robot, built in code
figure.mass, figure.balance_point                     # 0.97 kg, and where its weight acts
figure.angles()                                       # each joint's angle, degrees
```

The stand-in is there until FunGround's animation tools make rigs; its lines say so. Nothing drives its joints
yet, so dropped, it folds and falls, but no knee bends the wrong way. [Example 26](../../examples/26_figure_falls.py).

Give every joint a servo and it can hold itself up, and move: `Figure(world, stand_in(), servos=MG996R)`, then
`figure.pose({"knee left": 40, ...})`. A `Timeline` of poses moves it smoothly; [example 27](../../examples/27_figure_servos.py)
squats it, and shows which servos are strong enough, and that a pose reached too fast knocks it over.

## In the browser

The same 3D world runs in a web page: Python (Pyodide) steps it in the background, and three.js draws it with
the phone's or computer's graphics chip. A browser sketch is a file with `setup()` and, if you like,
`update(world, seconds)`:

```python
from funground_physics import three

def setup():
    world = three.World()
    world.ground()
    world.ball((0, 0, 2), 0.4, bounce=0.7)
    return world                       # the page draws it: no world.draw() here

def update(world, seconds):
    world.update(seconds)              # in the browser, update() is told how much time passed
```

To see it first, open the demo at https://funground-hq.github.io/funground-physics/ (on a phone too).
Put your sketch next to `web/demo.html` and open `demo.html?sketch=my_world.py` ([web/README.md](../../web/README.md)
says how to start the local server). Things to know:
- The first load takes about 4 seconds: Python itself is being downloaded and started.
- For phones, keep to about **10 moving bodies** for smooth motion. That was measured on a budget Android phone; a newer phone manages more. Up to 30 still move at the right speed, but less smoothly.
- **Hands on, for free.** With a mouse: drag a body to pick it up, drag empty space to walk the camera round,
  turn the wheel to come closer. On a phone: one finger drags or turns the same way, two fingers pinch to zoom.
  The page sends where the pointer is with every tick, and `world.handle_pointer(...)` does the rest.
- To handle the pointer yourself, add `pointer(world, x, y, pressed, width, height, zoom)` to the sketch:
  `x, y` are pixels from the picture's top-left corner, `pressed` is whether a button or finger is down, and
  `zoom` is how much the wheel or pinch asked for since last time (1 means none). Keys do not reach the
  world yet.

```python
def pointer(world, x, y, pressed, width, height, zoom):
    world.handle_pointer(x, y, pressed, width, height)   # pick up and look, but no zooming
```

![The browser demo: Python runs the physics, three.js draws it](../images/browser_demo.png)

## Things to try

1. In example 10, set `world.gravity = (0, 0, -1.6)` (the Moon) or `(2, 0, -9.8)` (a sideways wind).
2. In example 11, make your own part: a ring is a cylinder minus a thinner one.
3. In example 12, make the elbow motor `"speed"` and drive it with keys.

**In short:** metres, z up, positions as (x, y, z); balls, boxes, capsules, cylinders and any Manifold
solid (a dented one collides as it looks with `collide="pieces"`); a camera to look through; hinges about an
axis with speed, angle or torque motors; and the same world runs in a web page, drawn by three.js, where mouse and fingers pick things up and look round.
