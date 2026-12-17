# 28 · Your own environment, without a class: keep the ball in the cup.
#
# Example 17 subclasses Environment. Here nothing is subclassed: you build a scene, then say four things about it.
#   scene(world, random)  make the world (a new one each episode); use random for anything random; return the parts
#   sees    what the agent sees: a name and a number for each, roughly between -1 and 1
#   does    what it can do: a name and what one number from -1 to 1 does (a motor speed, a push...)
#   score   how it is scored, as a sentence AND a function. Every number in the sentence must be a Value: the
#           training lines repeat the sentence, and a reward nobody can read is how agents learn the wrong thing
#   ends    (optional) when an episode is over early, also as a sentence
# A ball is thrown in from above, somewhere left or right, drifting. The agent slides the cup to catch it and keep
# it in. The script trains it with the cross-entropy method (about 10 s), then shows the result.
# Ideas: make the cup narrower, throw the ball harder, pay less for a cup that moves a lot.

import funground as f
from funground_physics.honest import Value
from funground_physics.learn import Ends, Player, Score, YourEnvironment, cross_entropy, evaluate

SPEED = 300                  # the cup's fastest slide, pixels a second
FLOOR = 360                  # the ball "reached the floor" below this


def scene(world, random):
    world.walls(600, 400, top=False)
    cup = world.box(300, 330, 90, 10, scripted=True)     # scripted: it moves only as the agent says
    cup.add_box(-40, -20, 10, 40)                        # its left side
    cup.add_box(40, -20, 10, 40)                         # its right side
    cup.fill = "peru"
    ball = world.ball(300 + random.uniform(-200, 200), 60, 24, bounce=0.3)
    ball.velocity = (random.uniform(-150, 150), 0)
    ball.fill = "tomato"
    return {"cup": cup, "ball": ball}


def in_the_cup(it):
    return abs(it.ball.x - it.cup.x) < 35 and it.cup.y - 45 < it.ball.y < it.cup.y


env = YourEnvironment(
    "cup", scene,
    sees={"ball left or right of the cup": lambda it: (it.ball.x - it.cup.x) / 100,
          "ball above the cup": lambda it: (it.cup.y - it.ball.y) / 100,
          "ball's sideways speed": lambda it: it.ball.velocity[0] / 300,
          "ball's falling speed": lambda it: it.ball.velocity[1] / 300,
          "cup's speed": lambda it: it.cup.velocity[0] / SPEED},
    does={"slide the cup": lambda it, a: setattr(it.cup, "velocity", (a * SPEED, 0))},
    score=Score("+1 for every step the ball is in the cup", lambda it: 1.0 if in_the_cup(it) else 0.0,
                Value("reward a step", 1)),
    ends=Ends("the ball reached the floor", lambda it: it.ball.y > FLOOR),
    max_steps=240)                                       # 8 s at 30 decisions a second

print("doing nothing, on 20 new episodes:", evaluate(env, lambda seen: [0.0], episodes=20, seed=1))
policy = cross_entropy(env, generations=10, population=20, elite=4, episodes=3,
                       progress=lambda g, best, p: print(f"generation {g + 1}: best {best:.0f}"))
print(*policy.training.lines(), sep="\n")               # the reward's sentence is the first line
print("learned, on the same 20 new episodes:", evaluate(env, policy, episodes=20, seed=1))
player = Player(env, policy, seed=1)


def setup():
    f.size(env.width, env.height)


def draw():
    player.draw()


f.run()
