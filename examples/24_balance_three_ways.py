# 24 · Balance three ways: by hand, with a controller, then trained. One 3-hour exploration
# (docs/learn/ladder/3_hours_balance.md walks through it).
#
# The pole on a cart from example 13, balanced by three players in turn. Press a key to switch:
#   1  you         the left and right arrows push the cart
#   2  controller  a PID controller (example 23) that you tune: KP and KD below
#   3  trained     a policy the computer learned by trying (example 15), before the window opened
# Every player starts its episodes from the same seeds (1, 2, 3, ...), so episode 3 is the same start for all
# three. The scoreboard compares them only on the episodes both have played: a fair race, not a lucky one.
# A perfect episode lasts 500 steps, 16.7 s. Press a for what the trained policy's score rests on.

import textwrap

import funground as f
from funground_physics.control import PID
from funground_physics.learn import Balance, Player, cross_entropy

KP = 8.0                     # how hard the controller pushes for the lean
KD = 0.5                     # how hard it brakes for how fast the pole is falling: try 0 first
GENERATIONS = 12             # how long the computer trains: more is slower, and (usually) better
SEED = 1                     # the first episode's seed, for every player
STEPS_A_SECOND = 30          # the agent decides 30 times a second

lean = PID(target=0.0, kp=KP, kd=KD)            # brings the lean (degrees) back to 0: upright
balance = Balance()                              # the controller's own cart and pole


def controller(observation):
    """The PID's output brings the lean back to 0. A pole leaning right comes back when its foot moves right,
    under it: so the cart is pushed the opposite way to the output. Only three pushes exist: left, none, right."""
    position, speed, angle, spin = observation
    if balance.steps == 0:
        lean.reset()                             # a new episode: forget the last one's falling speed
    push = -lean(angle * 30, 1 / STEPS_A_SECOND)  # the angle comes in thirtieths of 30°: × 30 makes degrees
    return 2 if push > 0 else 0 if push < 0 else 1


print("training: the computer plays", GENERATIONS, "generations of 30 policies ...")
trained = cross_entropy(Balance(), generations=GENERATIONS, population=30, elite=6)
lines = [str(line) for line in trained.training.lines()]
print(*lines, sep="\n")

players = {
    "you": Player(Balance(), None, seed=SEED, show_numbers=True),
    "controller": Player(balance, controller, seed=SEED),
    "trained": Player(Balance(), trained, seed=SEED),
}
COLOURS = {"you": "steelblue", "controller": "darkorange", "trained": "seagreen"}
playing = "you"
show_lines = False


def seconds(steps: float) -> float:
    return steps / STEPS_A_SECOND


def fair(a: str, b: str) -> tuple[int, float, float]:
    """The episodes both have played (the same seeds), and each one's mean time over just those, in seconds."""
    both = min(len(players[a].results), len(players[b].results))
    if both == 0:
        return 0, 0.0, 0.0
    mean = lambda who: seconds(sum(players[who].results[:both]) / both)
    return both, mean(a), mean(b)


def verdict() -> str:
    both, you, them = fair("you", "trained")
    if both == 0:
        return "play an episode yourself (1), and watch one trained (3): then they can be compared"
    word = "longer than" if them > you else "as long as" if them == you else "less long than"
    return (f"on the same {both} start{'s' if both > 1 else ''}, the trained policy balances {word} you: "
            f"{them:.1f} s against {you:.1f} s")


def setup():
    f.size(600, 560)


def draw():
    players[playing].draw()
    f.no_stroke()
    f.fill(0, 0, 0, 170)
    f.text_size(13)
    f.text(f"now playing: {playing}     keys: 1 you · 2 controller · 3 trained · a: the training's lines",
           12, 385)
    draw_scores(400)
    if show_lines:
        draw_lines()


def draw_scores(top: float) -> None:
    """One row per player: how many episodes, the best and the mean time, and a bar per episode."""
    f.fill(250, 250, 245)
    f.rect(0, top, f.width, f.height - top)
    f.fill(0)
    f.text_size(12)
    f.text("time balanced per episode (a full bar is 16.7 s, a perfect episode)", 12, top + 16)
    for row, (who, player) in enumerate(players.items()):
        y = top + 44 + row * 32
        times = [seconds(r) for r in player.results]
        summary = (f"{len(times)} episodes · best {max(times):.1f} s · mean {sum(times) / len(times):.1f} s"
                   if times else "no episodes yet")
        f.fill(0)
        f.text(who, 12, y)
        f.text(summary, 90, y)
        f.fill(COLOURS[who])
        for i, t in enumerate(times[-40:]):
            h = 22 * t / seconds(500)
            f.rect(350 + i * 6, y + 4 - h, 4, h)
    f.fill(0)
    f.text(verdict(), 12, top + 148)


def draw_lines() -> None:
    rows = [row for line in lines for row in textwrap.wrap(line, 92, subsequent_indent="    ")]
    f.fill(255, 255, 255, 240)
    f.rect(10, 70, f.width - 20, 16 * len(rows) + 16)
    f.fill(0)
    f.text_size(11)
    for i, row in enumerate(rows):
        f.text(row, 18, 86 + 16 * i)


def key_pressed():
    global playing, show_lines
    if f.key in ("1", "2", "3"):
        playing = ("you", "controller", "trained")[int(f.key) - 1]
    elif f.key == "a":
        show_lines = not show_lines


f.run()
