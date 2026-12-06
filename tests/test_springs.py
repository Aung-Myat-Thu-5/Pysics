"""Springs: Hooke's law and damping, checked against the textbook formulas."""

import math

import pytest

import pysics as ps
from pysics import Body, World

DT = 1 / 120
G = 9.81


def simulate(world, seconds):
    for _ in range(round(seconds / DT)):
        world.step(DT)


def periods(world, value, seconds):
    """Times between upward zero crossings of value() - the period of an oscillation."""
    t, previous, crossings = 0.0, value(), []
    for _ in range(round(seconds / DT)):
        world.step(DT)
        t += DT
        current = value()
        if previous < 0 <= current:      # crossed zero going up: interpolate the exact moment
            crossings.append(t - DT * current / (current - previous))
        previous = current
    return [b - a for a, b in zip(crossings, crossings[1:])]


def test_mass_on_a_spring_oscillates_with_period_2_pi_sqrt_m_over_k():
    world = World(gravity=(0, 0))
    ball = world.add_body(Body((5, 0)))
    world.add_spring(ball, (0, 0), stiffness=40, length=4)        # stretched by 1 m
    measured = periods(world, lambda: ball.position.x - 4, 10)
    assert len(measured) >= 7
    for period in measured:
        assert period == pytest.approx(2 * math.pi * math.sqrt(ball.mass / 40), rel=1e-3)


def test_hanging_spring_stretches_by_m_g_over_k():
    world = World()
    ball = world.add_body(Body((0, 2)))
    spring = world.add_spring(ball, (0, 0), stiffness=40, damping=3)
    assert spring.length == pytest.approx(2)                     # rest length = starting distance
    simulate(world, 20)                                          # damping lets it settle
    assert ball.position.y - 2 == pytest.approx(ball.mass * G / 40, rel=1e-6)
    assert ball.position.x == 0 and abs(ball.velocity.y) < 1e-6


def test_damping_shrinks_each_swing_by_exp_minus_c_t_over_2m():
    world = World(gravity=(0, 0))
    ball = world.add_body(Body((5, 0)))
    m, k, c = ball.mass, 40, 0.5
    world.add_spring(ball, (0, 0), stiffness=k, damping=c, length=4)
    peaks, previous = [], ball.velocity.x
    for _ in range(round(8 / DT)):
        world.step(DT)
        if previous > 0 >= ball.velocity.x:                      # turning point on the far side
            peaks.append(ball.position.x - 4)
        previous = ball.velocity.x
    damped_period = 2 * math.pi / math.sqrt(k / m - (c / (2 * m)) ** 2)
    expected = math.exp(-c / (2 * m) * damped_period)
    ratios = [b / a for a, b in zip(peaks, peaks[1:])]
    assert len(ratios) >= 4
    assert sum(ratios) / len(ratios) == pytest.approx(expected, rel=0.005)


def test_pendulum_on_a_stiff_spring_has_period_2_pi_sqrt_l_over_g():
    length, angle = 2.0, math.radians(5)
    world = World()
    ball = world.add_body(Body((length * math.sin(angle), length * math.cos(angle))))
    world.add_spring(ball, (0, 0), stiffness=5000 * ball.mass, damping=20 * ball.mass)   # nearly a rod
    measured = periods(world, lambda: ball.position.x, 20)
    stretched = length + G / 5000                                # the rod's tiny stretch: m g / k
    expected = 2 * math.pi * math.sqrt(stretched / G) * (1 + angle ** 2 / 16)   # + amplitude term
    assert sum(measured) / len(measured) == pytest.approx(expected, rel=1e-3)


def test_energy_is_conserved_without_damping():
    """Kinetic + gravity + spring energy stays constant (to within the time-step error)."""
    world = World()
    ball = world.add_body(Body((0, 2)))
    world.add_spring(ball, (0, 0), stiffness=40)
    hist = ps.run(world, 10)
    assert max(hist.elastic_energy) > 0
    drift = max(hist.energy) - min(hist.energy)
    assert drift < 0.02 * max(hist.elastic_energy)


def test_spring_between_two_bodies_conserves_momentum():
    world = World(gravity=(0, 0))
    a = world.add_body(Body((0, 0), velocity=(1, 2)))
    b = world.add_body(Body((3, 0), mass=3))
    world.add_spring(a, b, stiffness=30, damping=1, length=2)

    def momentum():
        return (a.mass * a.velocity.x + b.mass * b.velocity.x,
                a.mass * a.velocity.y + b.mass * b.velocity.y)
    before = momentum()
    simulate(world, 5)
    assert momentum() == pytest.approx(before, abs=1e-12)        # equal and opposite forces
    assert a.velocity.x != pytest.approx(1)                      # ... that really did act


def test_box_hung_from_a_corner_swings_with_its_center_under_the_hook():
    world = World()
    box = world.add_body(ps.Box((0, 3), 1.2, 0.6))
    world.add_spring(box, (0, 1), stiffness=2000, damping=20, anchor_a=(0.6, -0.3))  # top-right corner
    hist = ps.run(world, 20)
    assert sum(hist[box].x) / len(hist[box].x) == pytest.approx(0, abs=0.01)   # on average below the hook
    assert min(hist[box].angle) < -1                             # off-center pull turned it


def test_spring_options_and_errors():
    world = World()
    ball = world.add_body(Body((3, 4)))
    spring = world.add_spring(ball, (0, 0))                      # default stiffness 50 N/m
    assert spring.length == pytest.approx(5) and spring.stiffness == 50
    assert spring.energy == pytest.approx(0)
    assert world.add_spring(ball, (0, 0), length=3).energy == pytest.approx(0.5 * 50 * 2 ** 2)
    assert isinstance(spring, ps.Spring) and world.springs[0] is spring
    with pytest.raises(ValueError, match="add_body"):
        world.add_spring(Body((0, 0)), (1, 1))                   # body not in the world
    with pytest.raises(ValueError, match="at least one end"):
        world.add_spring((0, 0), (1, 1))
    with pytest.raises(ValueError, match="negative"):
        world.add_spring(ball, (0, 0), stiffness=-5)


def test_springs_on_static_bodies_and_fixed_rotation():
    world = World(gravity=(0, 0))
    anchor = world.add_body(Body((0, 0), static=True))
    ball = world.add_body(Body((2, 0), fixed_rotation=True))
    world.add_spring(anchor, ball, stiffness=10, length=1, anchor_b=(0, 0.1))   # off-center pull
    simulate(world, 1)
    assert anchor.position == ps.Vector2(0, 0)                   # a static end never moves
    assert ball.angle == 0                                       # fixed_rotation: never turns
    assert ball.position.x < 2


def test_springs_are_drawn(tmp_path, monkeypatch):
    pytest.importorskip("pygame")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    world = World(width=4, height=3)
    ball = world.add_body(Body((2, 2), 'r'))
    world.add_spring(ball, (2, 0.2), stiffness=20)
    ps.savefig(world, str(tmp_path / "spring.png"), t=0.2)
    assert (tmp_path / "spring.png").stat().st_size > 0
