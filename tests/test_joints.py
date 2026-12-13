"""Joints: hinges, rods, ropes and chains, checked against the textbook formulas."""

import math

import pytest

import pysics as ps
from pysics import Body, Box, World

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


def energy(bodies, gravity=G):
    """Kinetic (moving + spinning) plus potential energy; y points down, so PE = -m g y."""
    return sum(0.5 * b.mass * b.velocity.length_sq() + 0.5 * b.inertia * b.angular_velocity ** 2
               - b.mass * gravity * b.position.y for b in bodies)


# --- Pendulums --------------------------------------------------------------------------------

def test_ball_on_a_rod_swings_with_period_2_pi_sqrt_L_over_g():
    L, angle = 2.0, math.radians(5)
    world = World()
    ball = world.add_body(Body((L * math.sin(angle), L * math.cos(angle))))
    rod = world.add_rod(ball, (0, 0))
    measured = periods(world, lambda: ball.position.x, 20)
    assert len(measured) >= 6
    theory = 2 * math.pi * math.sqrt(L / G) * (1 + angle ** 2 / 16)   # small-angle correction
    assert sum(measured) / len(measured) == pytest.approx(theory, rel=1e-4)
    assert rod.length == pytest.approx(L)
    assert rod.current_length() == pytest.approx(L, abs=1e-6)        # the rod doesn't stretch


def test_hinged_bar_swings_like_a_physical_pendulum():
    """A bar pinned at one end: T = 2 pi sqrt(I / (m g d)), I about the pin (parallel axis)."""
    L, angle = 2.0, math.radians(5)
    world = World()
    bar = world.add_body(Box((L / 2 * math.sin(angle), L / 2 * math.cos(angle)), 0.05, L,
                             angle=-angle))
    hinge = world.add_hinge(bar, (0, 0))
    measured = periods(world, lambda: bar.position.x, 20)
    pivot_inertia = bar.inertia + bar.mass * (L / 2) ** 2
    theory = (2 * math.pi * math.sqrt(pivot_inertia / (bar.mass * G * L / 2))
              * (1 + angle ** 2 / 16))
    assert sum(measured) / len(measured) == pytest.approx(theory, rel=1e-4)
    assert hinge.gap() < 1e-6                                          # the pin holds


def test_big_swing_keeps_its_energy():
    """60 degrees, 30 s (about 10 swings): no joint loses or adds energy (within 1.5 %)."""
    L = 2.0
    world = World()
    ball = world.add_body(Body((L * math.sin(math.radians(60)), L * math.cos(math.radians(60)))))
    world.add_rod(ball, (0, 0))
    swing = ball.mass * G * L * (1 - math.cos(math.radians(60)))     # KE at the bottom
    start, worst = energy([ball]), 0.0
    for _ in range(round(30 / DT)):
        world.step(DT)
        worst = max(worst, abs(energy([ball]) - start))
    assert worst < 0.015 * swing


def test_rod_without_gravity_keeps_a_steady_circle():
    """Rope-and-ball whirled in space: speed stays constant (no energy lost turning)."""
    world = World(gravity=(0, 0))
    ball = world.add_body(Body((2, 0), velocity=(0, 4)))
    rod = world.add_rod(ball, (0, 0))
    simulate(world, 10)
    assert ball.velocity.length() == pytest.approx(4, rel=1e-6)
    assert rod.current_length() == pytest.approx(2, abs=1e-4)


# --- Conservation -----------------------------------------------------------------------------

def test_hinged_pair_in_space_conserves_momentum_angular_momentum_and_energy():
    world = World(gravity=(0, 0))
    a = world.add_body(Box((0, 0), 1, 0.2, velocity=(1, 0.5), angular_velocity=2))
    b = world.add_body(Box((1, 0), 1, 0.2, velocity=(-0.5, 1), mass=3))
    hinge = world.add_hinge(a, b, (0.5, 0))
    pair = (a, b)

    def momentum():
        return (sum(x.mass * x.velocity.x for x in pair), sum(x.mass * x.velocity.y for x in pair))

    def angular_momentum():   # spin + orbit about the origin
        return sum(x.inertia * x.angular_velocity + x.mass * x.position.cross(x.velocity) for x in pair)

    p0, l0 = momentum(), angular_momentum()
    world.step(DT)              # the first step removes the start velocities that break the pin,
    e1 = energy(pair, 0)        # like a sticky collision - after that, energy must stay
    simulate(world, 10)
    assert momentum() == pytest.approx(p0, abs=1e-9)
    assert angular_momentum() == pytest.approx(l0, rel=1e-4)
    assert energy(pair, 0) == pytest.approx(e1, rel=1e-4)
    assert hinge.gap() < 1e-5


# --- Ropes ------------------------------------------------------------------------------------

def test_slack_rope_lets_the_ball_fall_freely_then_catches_it():
    world = World()
    ball = world.add_body(Body((0, 1)))
    rope = world.add_rope(ball, (0, 0), length=3)
    assert rope.rope and rope.length == 3
    simulate(world, 0.5)
    assert rope.is_slack()
    assert ball.position.y == pytest.approx(1 + 0.5 * G * 0.5 ** 2, rel=0.02)   # free fall
    simulate(world, 3)
    assert not rope.is_slack()
    assert rope.current_length() == pytest.approx(3, abs=1e-4)       # caught at the full length
    assert ball.position.x == pytest.approx(0, abs=1e-9)


def test_rope_only_pulls_but_a_rod_also_pushes():
    """Throw a ball at the anchor: a rope goes slack and lets it come closer, a rod stops it."""
    results = {}
    for kind in ("rope", "rod"):
        world = World(gravity=(0, 0))
        ball = world.add_body(Body((2, 0), velocity=(-3, 0)))
        joint = (world.add_rope if kind == "rope" else world.add_rod)(ball, (0, 0))
        simulate(world, 0.3)
        results[kind] = joint.current_length()
    assert results["rope"] == pytest.approx(2 - 3 * 0.3, abs=1e-6)  # just kept flying
    assert results["rod"] == pytest.approx(2, abs=1e-6)


def test_rope_holds_a_weight_without_stretching():
    world = World()
    weight = world.add_body(Body((0, 2), mass=20))
    world.add_rope(weight, (0, 0))
    simulate(world, 3)
    assert weight.position.y == pytest.approx(2, abs=1e-6)          # a spring would sag m g / k
    assert weight.velocity.length() < 1e-6


# --- Chains -----------------------------------------------------------------------------------

def test_chain_builds_hinged_links_from_start_to_end():
    world = World()
    links = world.add_chain((2, 1), (10, 1), links=8, length=9, width=0.1, color='tab:brown')
    assert len(links) == 8 and all(link in world.bodies for link in links)
    assert len(world.joints) == 9                     # 7 between links + both ends
    total = sum(link.vertices[1].x - link.vertices[0].x for link in links)  # link lengths
    # straight links along the curve (chords): a little shorter than the 9 m curve itself
    assert 8.95 < total < 9                           # longer than the 8 m gap ...
    assert max(link.position.y for link in links) > 2  # ... so it starts out sagging
    for joint in world.joints:
        assert joint.gap() == pytest.approx(0, abs=1e-9)   # links meet exactly at the pins
    world.add_chain((12, 1), (12, 4), links=3, attach_end=False)
    assert len(world.joints) == 9 + 3                 # 2 between links + the top


def test_hanging_chain_holds_a_heavy_weight():
    world = World()
    links = world.add_chain((0, 0), (0, 6), links=20, attach_end=False)
    weight = world.add_body(Body((0, 6.3), radius=0.3, mass=5))
    world.add_hinge(links[-1], weight, (0, 6))
    simulate(world, 5)
    worst_gap = max((pa - pb).length() for pa, pb in (j.end_points() for j in world.joints))
    assert worst_gap < 1e-3                           # every pin within 1 mm
    assert weight.position.y == pytest.approx(6.3, abs=0.01)
    assert weight.velocity.length() < 1e-2


def test_chain_bridge_carries_a_crate():
    world = World()
    world.add_chain((0, 4), (6, 4), links=10, length=6.5, width=0.12)
    crate = world.add_body(Box((3, 2), 0.6, 0.6, material='wood'))
    for _ in range(10):                               # nothing damps the swing, so it keeps
        simulate(world, 1)                            # rocking - but stays on the bridge
        assert 4 < crate.position.y < 6 and 1 < crate.position.x < 5


# --- Collisions between joined bodies ---------------------------------------------------------

def test_joined_bodies_dont_collide_unless_asked():
    def overlapping_pair(collide):
        world = World(gravity=(0, 0))
        a = world.add_body(Box((0, 0), 1, 1))
        b = world.add_body(Box((0.5, 0), 1, 1))           # half inside a
        world.add_hinge(a, b, (0.25, 0), collide=collide)
        simulate(world, 0.5)
        return (b.position - a.position).length()
    assert overlapping_pair(False) == pytest.approx(0.5, abs=1e-6)   # left alone
    assert overlapping_pair(True) > 0.55                             # pushed apart


# --- API and errors ---------------------------------------------------------------------------

def test_add_hinge_forms():
    world = World()
    door = world.add_body(Box((5, 3), 0.2, 2))
    arm = world.add_body(Box((6, 3), 2, 0.2))
    pinned = world.add_hinge(door, (5, 2))
    joined = world.add_hinge(door, arm, (5, 3))
    assert isinstance(pinned, ps.Hinge) and isinstance(joined, ps.Hinge)
    assert pinned.bodies() == [door] and joined.bodies() == [door, arm]
    assert pinned.gap() == pytest.approx(0) and joined.gap() == pytest.approx(0)
    with pytest.raises(TypeError, match="point"):
        world.add_hinge(door)
    with pytest.raises(TypeError):
        world.add_hinge(door, (5, 2), (5, 3))


def test_rod_anchors_and_default_length():
    world = World()
    a = world.add_body(Box((0, 0), 1, 0.2))
    b = world.add_body(Box((3, 0), 1, 0.2))
    rod = world.add_rod(a, b, anchor_a=(0.5, 0), anchor_b=(-0.5, 0))
    assert isinstance(rod, ps.DistanceJoint) and not rod.rope
    assert rod.length == pytest.approx(2)             # between the two inner ends
    assert world.add_rod(a, b, length=5).length == 5


def test_joint_errors():
    world = World()
    ball = Body((0, 1))
    with pytest.raises(ValueError, match="add_body"):
        world.add_rod(ball, (0, 0))                   # not in the world yet
    world.add_body(ball)
    with pytest.raises(ValueError, match="at least one"):
        world.add_rod((0, 0), (1, 1))                 # two fixed points
    with pytest.raises(ValueError, match="negative"):
        world.add_rope(ball, (0, 0), length=-1)
    with pytest.raises(ValueError, match="at least 1 link"):
        world.add_chain((0, 0), (1, 0), links=0)
    with pytest.raises(ValueError, match="two different"):
        world.add_chain((0, 0), (0, 0))


def test_world_without_joints_is_unchanged():
    """Adding joint support must not change worlds that have none."""
    world = World()
    ball = world.add_body(Body((0, 0)))
    simulate(world, 1)
    assert world.joints == []
    assert ball.position.y == pytest.approx(0.5 * G * 1 ** 2, rel=0.01)


def test_joints_are_drawn(tmp_path, monkeypatch):
    pytest.importorskip("pygame")
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    world = World(width=8, height=6)
    ball = world.add_body(Body((2, 1)))
    world.add_rope(ball, (2, 0), length=3)            # starts slack: drawn sagging
    bob = world.add_body(Body((5, 3)))
    world.add_rod(bob, (4, 1))
    world.add_chain((5, 4), (7.5, 4), links=4, length=3)
    ps.savefig(world, str(tmp_path / "joints.png"))
    ps.savefig(world, str(tmp_path / "joints.gif"), duration=0.3, fps=10)
    assert (tmp_path / "joints.png").stat().st_size > 0
    assert (tmp_path / "joints.gif").stat().st_size > 0
