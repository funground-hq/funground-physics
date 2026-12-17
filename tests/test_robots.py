"""Three robots to start from (FP-118, PHY-17): each does its task, and its check says so honestly."""
import pytest

from funground_physics import World
from funground_physics.honest import untraced
from funground_physics.robots import Arm, Car, Walker


def arm_world():
    world = World(scale=1000)
    return world, Arm(world, 200, 300)


def car_world(wall: bool = False, **options):
    world = World(scale=200)
    world.ground([(0, 330), (1400, 330)], friction=0.9)
    if wall:
        world.box(510, 260, 20, 140, fixed=True)
    return world, Car(world, 90, 330, **options)


def traced(robot, check):
    for line in robot.lines() + [check.line()]:
        assert untraced(line) == [], (line.text, untraced(line))


# ---- the arm
@pytest.mark.parametrize("point", [(300, 200), (330, 330), (340, 260), (200, 140)])
def test_the_arm_puts_its_tip_within_1_cm_of_a_point_in_reach(point):
    world, arm = arm_world()
    assert arm.reach(*point)                               # (200, 140), straight above, bends elbow up
    check = arm.run(2.0)
    assert check.done, check.text
    assert check.measured.value < 0.2                     # cm: it gets much nearer than it needs to
    traced(arm, check)


def test_a_point_past_a_servos_travel_is_out_of_reach_and_the_check_says_so():
    world, arm = arm_world()
    assert arm.angles_for(280, 360) is None                # the elbow would bend 114°; an SG90 stops at 90°
    assert not arm.reach(280, 360)
    check = arm.run(2.0)
    assert not check.done and "more than 1 cm" in check.text


def test_too_far_and_too_near_are_out_of_reach():
    world, arm = arm_world()
    assert arm.angles_for(200 + 181, 300) is None          # the links are 18 cm end to end
    assert arm.angles_for(200 + 19, 300) is None           # and cannot fold nearer than 2 cm
    with pytest.raises(ValueError):
        arm.check()                                        # no point yet


def test_the_arm_is_inspectable_by_name():
    world, arm = arm_world()
    assert set(arm.parts) == {"base", "upper link", "lower link"}
    assert set(arm.joints) == {"shoulder", "elbow"}
    text = arm.describe()
    assert "shoulder, elbow" in text and arm.task in text


# ---- the car
@pytest.mark.parametrize("mark", [40, 100, 200])
def test_the_car_stops_within_5_cm_of_the_mark_by_counting_wheel_turns(mark):
    world, car = car_world()
    car.drive_to(mark)
    check = car.run(12.0)
    assert check.done, check.text
    assert car.braked_for == "the mark" and not car.bumped
    assert car.counted() >= mark                           # it stopped when its count said so ...
    assert car.travelled() < car.counted()                 # ... and the wheels slipped a little: the count ran ahead
    traced(car, check)


def test_with_noise_the_car_still_gets_there():
    world, car = car_world(noise=True, seed=4)
    car.drive_to(120)
    assert car.run(12.0).done


def test_a_wall_in_the_way_stops_the_car_before_it_hits_and_the_check_fails():
    world, car = car_world(wall=True)
    car.drive_to(250)
    check = car.run(15.0)
    assert car.braked_for == "something ahead"
    assert not car.bumped
    assert not check.done and "braked for something nearer than 25 cm" in check.text
    traced(car, check)


def test_the_car_carries_the_four_sensors_and_their_lines():
    world, car = car_world()
    assert set(car.sensors) == {"distance", "bumper", "wheel", "tilt"}
    texts = " ".join(line.text for line in world.assumptions())
    assert "HC-SR04" in texts and "20-slot wheel" in texts and "MPU-6050" in texts


def test_the_car_runs_the_same_twice():
    runs = []
    for _ in range(2):
        world, car = car_world(noise=True, seed=2)
        car.drive_to(80)
        car.run(6.0)
        runs.append((car.travelled(), car.counted(), car.parts["chassis"].angle))
    assert runs[0] == runs[1]


# ---- the walker (3D)
def walker_world():
    three = pytest.importorskip("funground_physics.three")
    pytest.importorskip("mujoco")
    world = three.World()
    world.ground(size=40, tiles=20)
    return world, Walker(world)


def test_the_walker_walks_a_metre_in_10_seconds_upright():
    world, walker = walker_world()
    check = walker.run()
    assert check.done, check.text
    assert walker.walked() >= 1.0 and walker.lowest_up >= 0.9
    assert abs(walker.parts["body"].y) < 0.2                # roughly straight
    traced(walker, check)


def test_a_walker_that_does_not_step_does_not_pass():
    world, walker = walker_world()
    walker.HZ = 0.0                                         # its legs stand still
    check = walker.run(3.0)
    assert not check.done and "short of the 1 m needed" in check.text


def test_the_walker_is_inspectable_by_name():
    world, walker = walker_world()
    assert len(walker.parts) == 9 and len(walker.joints) == 8
    assert "front left hip" in walker.joints and "back right shin" in walker.parts
