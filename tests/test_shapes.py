"""Boxes and polygons: geometry, and physics checked against textbook formulas."""

import math

import pytest

import pysics as ps
from pysics import Floor, Vector2, World
from pysics.collision import polygon_polygon, polygon_circle

DT = 1 / 120
G = 490.5


def simulate(world, seconds):
    for _ in range(round(seconds / DT)):
        world.step(DT)


# ---------------------------------------------------------------- geometry ------------------------

def test_box_mass_and_inertia():
    box = ps.Box((0, 0), 60, 20, material='wood')
    density = ps.MATERIALS['wood'].density
    assert box.mass == pytest.approx(density * 60 * 20)
    assert box.inertia == pytest.approx(box.mass * (60 ** 2 + 20 ** 2) / 12)   # m(w^2+h^2)/12


def test_polygon_center_of_mass_and_area():
    triangle = ps.Polygon([(0, 0), (60, 0), (0, 30)])
    assert triangle.position == Vector2(20, 10)            # average of the corners
    assert triangle.mass == pytest.approx(0.5 * 60 * 30)   # density 1 * area
    # either winding direction gives the same body
    other = ps.Polygon([(0, 30), (60, 0), (0, 0)])
    assert other.position == triangle.position and other.mass == pytest.approx(triangle.mass)


def test_world_vertices_follow_position_and_angle():
    box = ps.Box((100, 50), 20, 10, angle=math.pi / 2)    # turned 90 degrees: now 10 wide, 20 tall
    xs = [v.x for v in box.world_vertices()]
    ys = [v.y for v in box.world_vertices()]
    assert max(xs) - min(xs) == pytest.approx(10)
    assert max(ys) - min(ys) == pytest.approx(20)
    assert sum(xs) / 4 == pytest.approx(100) and sum(ys) / 4 == pytest.approx(50)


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
    a = ps.Box((0, 0), 20, 20).world_vertices()
    b = ps.Box((18, 0), 20, 20).world_vertices()            # overlaps a by 2 px
    normal, contacts = polygon_polygon(a, b)
    assert normal.x == pytest.approx(1) and normal.y == pytest.approx(0)
    assert len(contacts) == 2
    assert all(depth == pytest.approx(2) for _, depth in contacts)
    assert polygon_polygon(a, ps.Box((25, 0), 20, 20).world_vertices()) is None
    normal, contacts = polygon_circle(a, Vector2(0, 14), 5)  # circle overlapping the bottom edge
    assert normal.y == pytest.approx(1) and contacts[0][1] == pytest.approx(1)


# ---------------------------------------------------------------- physics -------------------------

def test_box_lands_flat_and_rests_without_spinning():
    world = World(floor=Floor(500, 'wood'))
    box = world.add_body(ps.Box((300, 300), 60, 30))
    simulate(world, 3)
    assert box.position.y == pytest.approx(485, abs=0.1)   # resting on the floor
    assert box.angle == 0 and box.angular_velocity == 0
    assert box.velocity.length() < 1e-6


@pytest.mark.parametrize("mu", [0.2, 0.4, 0.8])
def test_sliding_box_stops_at_v_squared_over_2_mu_g(mu):
    """A box can't roll, so unlike a ball it slides all the way to a stop."""
    world = World(floor=Floor(500, friction=mu, restitution=0.5))
    box = world.add_body(ps.Box((0, 485), 60, 30, velocity=(300, 0)))
    simulate(world, 300 / (mu * G) + 1)
    assert box.position.x == pytest.approx(300 ** 2 / (2 * mu * G), rel=0.015)
    assert abs(box.velocity.x) < 1e-6


def ramp_world(angle_deg, **options):
    world = World()
    th = math.radians(angle_deg)
    down = Vector2(math.cos(th), math.sin(th))
    up = Vector2(math.sin(th), -math.cos(th))
    world.add_segment((0, 0), down * 3000, thickness=4, **options)
    return world, down, up, th


def test_box_slides_down_ramp_at_g_sin_minus_mu_cos():
    world, down, up, th = ramp_world(30, friction=0.2)
    box = world.add_body(ps.Box(down * 200 + up * 17.05, 60, 30, angle=th))
    simulate(world, 1)
    assert box.velocity.dot(down) == pytest.approx(G * (math.sin(th) - 0.2 * math.cos(th)), rel=0.005)
    assert abs(box.angle - th) < 0.01                       # slides flat, doesn't tumble


def test_friction_holds_box_on_gentle_slope():
    world, down, up, th = ramp_world(10, friction=0.5)      # mu = 0.5 > tan(10 deg)
    box = world.add_body(ps.Box(down * 200 + up * 17.05, 60, 30, angle=th))
    simulate(world, 0.5)
    start = Vector2(box.position.x, box.position.y)
    simulate(world, 2)
    assert (box.position - start).length() < 0.01           # no rocking, no creeping


@pytest.mark.parametrize("angle_deg, tips", [(12, False), (25, True)])
def test_tall_box_tips_over_when_tan_theta_exceeds_width_over_height(angle_deg, tips):
    """With enough friction to stop sliding, a box tips once its center of mass passes the
    downhill corner: tan(theta) > width / height  (here 20/60 = 0.33, i.e. 18.4 degrees)."""
    world, down, up, th = ramp_world(angle_deg, friction=0.9)
    box = world.add_body(ps.Box(down * 200 + up * 32.05, 20, 60, angle=th))
    simulate(world, 2)
    tilt = abs(math.degrees(box.angle - th))
    assert (tilt > 45) == tips


def test_stack_of_boxes_stays_still():
    world = World(floor=Floor(500, 'wood'))
    stack = [world.add_body(ps.Box((300, 485 - 31 * i), 60, 30)) for i in range(5)]
    simulate(world, 5)
    before = [(s.position.x, s.position.y) for s in stack]
    simulate(world, 1)
    for s, (x0, y0) in zip(stack, before):
        assert abs(s.position.x - x0) + abs(s.position.y - y0) < 1e-3
        assert abs(s.angle) < 1e-6
    assert stack[-1].position.y == pytest.approx(500 - 15 - 4 * 30, abs=1)


def test_equal_boxes_swap_velocities():
    world = World(gravity=(0, 0), restitution=1.0)
    a = world.add_body(ps.Box((0, 0), 30, 30, velocity=(100, 0)))
    b = world.add_body(ps.Box((50, 0), 30, 30))
    simulate(world, 1)
    assert a.velocity.x == pytest.approx(0, abs=1e-9)
    assert b.velocity.x == pytest.approx(100)
    assert a.angular_velocity == 0 and b.angular_velocity == 0


def test_ball_hitting_box_off_center_conserves_momentum_angular_momentum_and_energy():
    world = World(gravity=(0, 0), restitution=1.0, friction=0)
    ball = world.add_body(ps.Body((0, 10), velocity=(200, 0), radius=5))
    box = world.add_body(ps.Box((60, 0), 40, 40))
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
    assert momentum().x == pytest.approx(p0.x) and momentum().y == pytest.approx(p0.y, abs=1e-6)
    assert angular_momentum() == pytest.approx(l0)
    assert energy() == pytest.approx(e0)                     # e = 1: nothing lost


def test_tilted_triangle_falls_onto_a_side():
    world = World(floor=Floor(500, 'wood'))
    tri = world.add_body(ps.Polygon([(300, 300), (340, 230), (260, 230)], angle=0.2))
    simulate(world, 5)
    lowest = sorted(v.y for v in tri.world_vertices())
    assert lowest[-1] == pytest.approx(500, abs=0.2)
    assert lowest[-2] == pytest.approx(500, abs=0.2)        # two corners down: lying on a side
    assert abs(tri.angular_velocity) < 1e-6


def test_static_box_is_an_obstacle():
    world = World(floor=Floor(500, 'wood'))
    wall = world.add_body(ps.Box((300, 450), 40, 100, static=True))
    ball = world.add_body(ps.Body((100, 490), velocity=(300, 0), material='rubber'))
    simulate(world, 2)
    assert wall.position == Vector2(300, 450)
    assert ball.position.x < 280                             # bounced back off the wall


def test_box_stays_inside_walls():
    world = World(width=400, height=300, restitution=0.5)
    box = world.add_body(ps.Box((200, 100), 40, 40, velocity=(800, -300), angular_velocity=5))
    simulate(world, 4)
    for v in box.world_vertices():
        assert -1 < v.x < 401 and -1 < v.y < 301
