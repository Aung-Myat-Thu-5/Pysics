"""Boxes and polygons: geometry, and physics checked against textbook formulas."""

import math

import pytest

import pysics as ps
from pysics import Floor, Vector2, World
from pysics.collision import polygon_polygon, polygon_circle

DT = 1 / 120
G = 9.81             # m/s^2 - everything is in SI units


def simulate(world, seconds):
    for _ in range(round(seconds / DT)):
        world.step(DT)


# ---------------------------------------------------------------- geometry ------------------------

def test_box_mass_and_inertia():
    box = ps.Box((0, 0), 1.2, 0.4, material='wood')            # 1.2 m x 0.4 m
    density = ps.MATERIALS['wood'].density * 1000              # g/cm^3 -> kg/m^3
    assert box.mass == pytest.approx(density * 1.2 * 0.4 * 0.01)   # a 1 cm thick plate
    assert box.inertia == pytest.approx(box.mass * (1.2 ** 2 + 0.4 ** 2) / 12)   # m(w^2+h^2)/12


def test_polygon_center_of_mass_and_area():
    triangle = ps.Polygon([(0, 0), (1.2, 0), (0, 0.6)])
    assert triangle.position.x == pytest.approx(0.4)       # average of the corners
    assert triangle.position.y == pytest.approx(0.2)
    assert triangle.mass == pytest.approx(1000 * (0.5 * 1.2 * 0.6) * 0.01)   # water density * area * 1 cm
    # either winding direction gives the same body
    other = ps.Polygon([(0, 0.6), (1.2, 0), (0, 0)])
    assert other.position == triangle.position and other.mass == pytest.approx(triangle.mass)


def test_world_vertices_follow_position_and_angle():
    box = ps.Box((2, 1), 0.4, 0.2, angle=math.pi / 2)     # turned 90 degrees: now 0.2 wide, 0.4 tall
    xs = [v.x for v in box.world_vertices()]
    ys = [v.y for v in box.world_vertices()]
    assert max(xs) - min(xs) == pytest.approx(0.2)
    assert max(ys) - min(ys) == pytest.approx(0.4)
    assert sum(xs) / 4 == pytest.approx(2) and sum(ys) / 4 == pytest.approx(1)


@pytest.mark.parametrize("points, message", [
    ([(0, 0), (1, 1)], "at least 3"),
    ([(0, 0), (1, 1), (2, 2)], "one line"),
    ([(0, 0), (10, 0), (5, 2), (10, 10), (0, 10)], "convex"),        # a dent
    ([(0, 0), (10, 10), (10, 0), (0, 10)], "convex"),                # edges cross (bow tie)
])
def test_bad_polygons_get_helpful_errors(points, message):
    with pytest.raises(ValueError, match=message):
        ps.Polygon(points)


def test_closed_polyline_for_dented_fixed_shapes():
    world = World()
    segments = world.add_polyline([(0, 0), (10, 0), (5, 2), (10, 10), (0, 10)], closed=True)
    assert len(segments) == 5 and segments[-1].end == segments[0].start


def test_collision_geometry():
    a = ps.Box((0, 0), 0.4, 0.4).world_vertices()
    b = ps.Box((0.36, 0), 0.4, 0.4).world_vertices()        # overlaps a by 4 cm
    normal, contacts = polygon_polygon(a, b)
    assert normal.x == pytest.approx(1) and normal.y == pytest.approx(0)
    assert len(contacts) == 2
    assert all(depth == pytest.approx(0.04) for _, depth in contacts)
    assert polygon_polygon(a, ps.Box((0.5, 0), 0.4, 0.4).world_vertices()) is None
    normal, contacts = polygon_circle(a, Vector2(0, 0.28), 0.1)  # circle overlapping the bottom edge
    assert normal.y == pytest.approx(1) and contacts[0][1] == pytest.approx(0.02)


# ---------------------------------------------------------------- physics -------------------------

def test_box_lands_flat_and_rests_without_spinning():
    world = World(floor=Floor(10, 'wood'))
    box = world.add_body(ps.Box((6, 6), 1.2, 0.6))
    simulate(world, 3)
    assert box.position.y == pytest.approx(9.7, abs=0.002)  # resting on the floor
    assert box.angle == 0 and box.angular_velocity == 0
    assert box.velocity.length() < 1e-8


@pytest.mark.parametrize("mu", [0.2, 0.4, 0.8])
def test_sliding_box_stops_at_v_squared_over_2_mu_g(mu):
    """A box can't roll, so unlike a ball it slides all the way to a stop."""
    world = World(floor=Floor(10, friction=mu, restitution=0.5))
    box = world.add_body(ps.Box((0, 9.7), 1.2, 0.6, velocity=(6, 0)))
    simulate(world, 6 / (mu * G) + 1)
    assert box.position.x == pytest.approx(6 ** 2 / (2 * mu * G), rel=0.015)
    assert abs(box.velocity.x) < 1e-8


def ramp_world(angle_deg, **options):
    world = World()
    th = math.radians(angle_deg)
    down = Vector2(math.cos(th), math.sin(th))
    up = Vector2(math.sin(th), -math.cos(th))
    world.add_segment((0, 0), down * 60, thickness=0.08, **options)
    return world, down, up, th


def test_box_slides_down_ramp_at_g_sin_minus_mu_cos():
    world, down, up, th = ramp_world(30, friction=0.2)
    box = world.add_body(ps.Box(down * 4 + up * 0.341, 1.2, 0.6, angle=th))
    simulate(world, 1)
    assert box.velocity.dot(down) == pytest.approx(G * (math.sin(th) - 0.2 * math.cos(th)), rel=0.005)
    assert abs(box.angle - th) < 0.01                       # slides flat, doesn't tumble


def test_friction_holds_box_on_gentle_slope():
    world, down, up, th = ramp_world(10, friction=0.5)      # mu = 0.5 > tan(10 deg)
    box = world.add_body(ps.Box(down * 4 + up * 0.341, 1.2, 0.6, angle=th))
    simulate(world, 0.5)
    start = Vector2(box.position.x, box.position.y)
    simulate(world, 2)
    assert (box.position - start).length() < 2e-4           # no rocking, no creeping (< 0.2 mm)


@pytest.mark.parametrize("angle_deg, tips", [(12, False), (25, True)])
def test_tall_box_tips_over_when_tan_theta_exceeds_width_over_height(angle_deg, tips):
    """With enough friction to stop sliding, a box tips once its center of mass passes the
    downhill corner: tan(theta) > width / height  (here 0.4/1.2 = 0.33, i.e. 18.4 degrees)."""
    world, down, up, th = ramp_world(angle_deg, friction=0.9)
    box = world.add_body(ps.Box(down * 4 + up * 0.641, 0.4, 1.2, angle=th))
    simulate(world, 2)
    tilt = abs(math.degrees(box.angle - th))
    assert (tilt > 45) == tips


def test_stack_of_boxes_stays_still():
    world = World(floor=Floor(10, 'wood'))
    stack = [world.add_body(ps.Box((6, 9.7 - 0.62 * i), 1.2, 0.6)) for i in range(5)]
    simulate(world, 5)
    before = [(s.position.x, s.position.y) for s in stack]
    simulate(world, 1)
    for s, (x0, y0) in zip(stack, before):
        assert abs(s.position.x - x0) + abs(s.position.y - y0) < 2e-5
        assert abs(s.angle) < 1e-6
    assert stack[-1].position.y == pytest.approx(10 - 0.3 - 4 * 0.6, abs=0.02)


def test_equal_boxes_swap_velocities():
    world = World(gravity=(0, 0), restitution=1.0)
    a = world.add_body(ps.Box((0, 0), 0.6, 0.6, velocity=(2, 0)))
    b = world.add_body(ps.Box((1, 0), 0.6, 0.6))
    simulate(world, 1)
    assert a.velocity.x == pytest.approx(0, abs=1e-9)
    assert b.velocity.x == pytest.approx(2)
    assert a.angular_velocity == 0 and b.angular_velocity == 0


def test_ball_hitting_box_off_center_conserves_momentum_angular_momentum_and_energy():
    world = World(gravity=(0, 0), restitution=1.0, friction=0)
    ball = world.add_body(ps.Body((0, 0.2), velocity=(4, 0), radius=0.1))
    box = world.add_body(ps.Box((1.2, 0), 0.8, 0.8))
    bodies = (ball, box)

    def momentum():
        return Vector2(sum(b.mass * b.velocity.x for b in bodies), sum(b.mass * b.velocity.y for b in bodies))

    def angular_momentum():   # about the origin: spin + "orbit"
        return sum(b.inertia * b.angular_velocity + b.mass * b.position.cross(b.velocity) for b in bodies)

    def energy():
        return sum(0.5 * b.mass * b.velocity.length_sq() + 0.5 * b.inertia * b.angular_velocity ** 2
                   for b in bodies)

    p0, l0, e0 = momentum(), angular_momentum(), energy()
    simulate(world, 1)
    assert box.angular_velocity != 0                         # hit below the middle: it spins
    assert momentum().x == pytest.approx(p0.x) and momentum().y == pytest.approx(p0.y, abs=1e-9)
    assert angular_momentum() == pytest.approx(l0)
    assert energy() == pytest.approx(e0)                     # e = 1: nothing lost


def test_tilted_triangle_falls_onto_a_side():
    world = World(floor=Floor(10, 'wood'))
    tri = world.add_body(ps.Polygon([(6, 6), (6.8, 4.6), (5.2, 4.6)], angle=0.2))
    simulate(world, 5)
    lowest = sorted(v.y for v in tri.world_vertices())
    assert lowest[-1] == pytest.approx(10, abs=0.004)
    assert lowest[-2] == pytest.approx(10, abs=0.004)       # two corners down: lying on a side
    assert abs(tri.angular_velocity) < 1e-6


def test_static_box_is_an_obstacle():
    world = World(floor=Floor(10, 'wood'))
    wall = world.add_body(ps.Box((6, 9), 0.8, 2, static=True))
    ball = world.add_body(ps.Body((2, 9.8), velocity=(6, 0), material='rubber'))
    simulate(world, 2)
    assert wall.position == Vector2(6, 9)
    assert ball.position.x < 5.6                             # bounced back off the wall


def test_box_stays_inside_walls():
    world = World(width=8, height=6, restitution=0.5)
    box = world.add_body(ps.Box((4, 2), 0.8, 0.8, velocity=(16, -6), angular_velocity=5))
    simulate(world, 4)
    for v in box.world_vertices():
        assert -0.02 < v.x < 8.02 and -0.02 < v.y < 6.02
