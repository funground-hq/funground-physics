"""FP-85: a physics world as a domain of core's simulation clock (core's ADR-P2, funground PR #40).

The tests run against core's own Clock when funground has it (`funground._simulation`, PR #40), and always against
a stand-in that keeps ADR-P2's contract: add(domain); h and t = n × h; each step calls every domain's
advance_to(t), then publish(); tick(frame) runs at most 8 steps and sets alpha; pause(), resume() and step().
"""
import pytest

from funground_physics import World

H = 1 / 60


class StandIn:
    """ADR-P2's clock, as small as it can be: what a domain sees of it."""

    def __init__(self, step=H):
        self.h, self.n, self.acc, self.alpha, self.paused = float(step), 0, 0.0, 0.0, False
        self.domains, self.published = [], {}

    @property
    def t(self):
        return self.n * self.h

    def add(self, domain):
        self.domains.append(domain)

    def latest(self, domain):
        return self.published.get(id(domain), {})

    def _step(self):
        self.n += 1
        for d in self.domains:
            d.advance_to(self.t)
        for d in self.domains:
            self.published[id(d)] = d.publish()

    def tick(self, frame):
        if self.paused:
            self.acc, self.alpha = 0.0, 1.0
            return 0, 1.0
        self.acc = min(self.acc + frame, 8 * self.h)
        steps = 0
        while self.acc >= self.h - 1e-9:
            self._step()
            self.acc -= self.h
            steps += 1
        self.alpha = min(max(self.acc / self.h, 0.0), 1.0)
        return steps, self.alpha

    def pause(self):
        self.paused, self.acc, self.alpha = True, 0.0, 1.0

    def resume(self):
        self.paused = False

    def step(self):
        self._step()
        self.alpha = 1.0

    def reset(self):                                           # coordination's working default for core's reset
        self.n, self.acc, self.alpha = 0, 0.0, 0.0
        for d in self.domains:
            d.reset()


def core_clock(step=H):
    simulation = pytest.importorskip("funground._simulation", reason="core's Clock is funground PR #40, not merged")
    return simulation.Clock(step=step)


CLOCKS = [pytest.param(StandIn, id="stand-in"), pytest.param(core_clock, id="core")]


def scene():
    w = World()
    w.walls(400, 300)
    w.ball(100, 50, 30).name = "ball"
    w.box(200, 80, 40, 20, angle=20)
    return w


@pytest.mark.parametrize("make", CLOCKS)
def test_on_the_clock_a_world_takes_the_same_steps_as_on_its_own(make):
    alone, joined, clock = scene(), scene(), make()
    joined.join(clock)
    for _ in range(90):
        alone.step()
        clock.tick(H)
    assert joined.steps == clock.n == 90
    assert joined.time == clock.t == 90 * H                    # the clock's time, exactly
    assert joined.state_hash() == alone.state_hash()


@pytest.mark.parametrize("make", CLOCKS)
def test_the_frame_rate_does_not_change_the_world(make):
    hashes = []
    for frame in (1 / 30, 1 / 60, 1 / 144):
        w, clock = scene(), make()
        w.join(clock)
        while clock.n < 120:
            clock.tick(frame)
        assert clock.n == 120                                  # 120 is a whole number of each frame's steps
        hashes.append(w.state_hash())
    assert len(set(hashes)) == 1


@pytest.mark.parametrize("make", CLOCKS)
def test_while_joined_the_world_refuses_what_belongs_to_the_clock(make):
    w, clock = scene(), make()
    snap = w.snapshot()
    w.join(clock)
    for attempt in (lambda: setattr(w, "step_size", 1 / 120), lambda: setattr(w, "time", 3.0), lambda: w.update(H),
                    w.step, lambda: w.restore(snap)):
        with pytest.raises(RuntimeError, match="on the scene's clock"):
            attempt()
    with pytest.raises(RuntimeError, match="one step for the whole run"):
        w.step_size = 1 / 120
    assert w.steps == 0 and w.step_size == H


@pytest.mark.parametrize("make", CLOCKS)
def test_a_joined_world_resets_with_its_clock_and_not_on_its_own(make):
    w, clock = scene(), make()
    start = w.state_hash()
    w.join(clock)
    clock.tick(H * 3)
    with pytest.raises(RuntimeError, match="reset the clock, which resets every world on it"):
        w.reset()
    if not hasattr(clock, "reset"):
        pytest.skip("core's Clock has no reset() yet (an ADR-P2 question with core)")
    clock.reset()
    assert w.steps == 0 and w.time == 0.0 and w.state_hash() == start


def test_a_world_on_its_own_keeps_its_setters():
    w = scene()
    w.step_size = 1 / 120
    w.time = 2.0
    assert w.clock is None and w.time == 2.0


@pytest.mark.parametrize("make", CLOCKS)
def test_a_world_with_another_step_size_says_how_to_agree(make):
    w = World(step_size=1 / 120)
    with pytest.raises(ValueError, match=r"make the world with step_size=0\.01666"):
        w.join(make())
    assert w.clock is None


@pytest.mark.parametrize("make", CLOCKS)
def test_a_world_joins_one_clock_only(make):
    w, clock = scene(), make()
    w.join(clock)
    w.join(clock)                                              # the same clock again changes nothing
    with pytest.raises(RuntimeError, match="one clock only"):
        w.join(make())


@pytest.mark.parametrize("make", CLOCKS)
def test_publish_gives_time_steps_and_named_bodies(make):
    w, clock = scene(), make()
    w.join(clock)
    clock.tick(H)
    published = clock.latest(w)
    assert published["time"] == H and published["steps"] == 1
    assert set(published) == {"time", "steps", "ball"}         # only named bodies
    ball = next(b for b in w.bodies if b.name == "ball")
    assert published["ball"] == (ball.x, ball.y, ball.angle)


@pytest.mark.parametrize("make", CLOCKS)
def test_paused_nothing_moves_and_the_clocks_step_moves_one(make):
    w, clock = scene(), make()
    w.join(clock)
    clock.tick(H)
    clock.pause()
    assert clock.tick(0.5)[0] == 0 and w.steps == 1
    clock.step()
    assert w.steps == 2 and w._alpha == 1.0                    # drawn at the newest step


@pytest.mark.parametrize("make", CLOCKS)
def test_drawing_blends_by_the_clocks_alpha(make):
    w, clock = scene(), make()
    w.join(clock)
    clock.tick(H * 1.5)
    assert w._alpha == pytest.approx(0.5) == pytest.approx(clock.alpha)


@pytest.mark.parametrize("make", CLOCKS)
def test_a_2d_and_a_3d_world_on_one_clock_stay_in_step(make):
    three = pytest.importorskip("funground_physics.three")
    flat, deep, clock = scene(), three.World(), make()
    deep.ground()
    deep.box((0, 0, 1), (0.2, 0.2, 0.2)).name = "crate"
    flat.join(clock)
    deep.join(clock)
    for _ in range(30):
        clock.tick(1 / 50)
    assert flat.steps == deep.steps == clock.n and flat.time == deep.time == clock.t
    assert clock.latest(deep)["crate"] == deep.bodies[0].position
    assert deep.problems() == []
