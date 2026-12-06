"""Physics checks: every simulated number is compared with the textbook formula.

    python -m pytest            (from the project folder)

The same experiments, printed as a readable report: python tests/physics_checks.py
"""

import math

import pytest

import pysics as ps
from pysics import Body, Floor, Vector2, World

DT = 1 / 120
G = 9.81             # default gravity, m/s^2 (everything is in SI units)


def simulate(world, seconds):
    for _ in range(round(seconds / DT)):
        world.step(DT)


def momentum(*bodies):
    return Vector2(sum(b.mass * b.velocity.x for b in bodies), sum(b.mass * b.velocity.y for b in bodies))


# ---------------------------------------------------------------- gravity ---------------------

def test_free_fall_matches_half_g_t_squared():
    world = World()
    light = world.add_body(Body((0, 0), mass=1))
    heavy = world.add_body(Body((2, 0), mass=10))
    simulate(world, 1)
    # Semi-implicit Euler gives exactly  g*dt^2 * n(n+1)/2  after n steps ...
    n = 120
    assert light.position.y == pytest.approx(G * DT ** 2 * n * (n + 1) / 2)
    # ... which is within 1 % of the exact 1/2 g t^2 (the error shrinks as dt does)
    assert light.position.y == pytest.approx(0.5 * G * 1 ** 2, rel=0.01)
    # Galileo: mass doesn't matter
    assert heavy.position.y == light.position.y


def test_static_body_never_moves():
    world = World()
    rock = world.add_body(Body((4, 0), static=True))
    simulate(world, 1)
    assert rock.position == Vector2(4, 0)
    assert rock.velocity == Vector2(0, 0)


# ---------------------------------------------------------------- bouncing --------------------

def test_bounce_height_shrinks_by_e_squared():
    """Bounce speed is e * impact speed, and height ~ speed^2, so each peak is e^2 of the last."""
    e = 0.7
    world = World(width=16, height=12, restitution=e)
    ball = world.add_body(Body((8, 2), radius=0.2))
    floor_y = 12 - 0.2
    peaks = [floor_y - ball.position.y]
    for _ in range(round(6 / DT)):
        before = ball.velocity.y
        world.step(DT)
        if before < 0 <= ball.velocity.y:          # top of a bounce
            peaks.append(floor_y - ball.position.y)
    assert len(peaks) >= 4
    for previous, peak in zip(peaks, peaks[1:]):
        assert peak / previous == pytest.approx(e ** 2, abs=0.02)


def test_horizontal_segment_bounces_like_a_floor():
    def first_peak(use_segment):
        world = World(floor=None if use_segment else Floor(10, 'wood'))
        if use_segment:
            world.add_segment((-10, 10.04), (10, 10.04), 'wood', thickness=0.08)   # top at y=10
        ball = world.add_body(Body((0, 2), material='rubber'))
        for _ in range(600):
            before = ball.velocity.y
            world.step(DT)
            if before < 0 <= ball.velocity.y:
                return 9.8 - ball.position.y
    assert first_peak(True) == pytest.approx(first_peak(False), abs=2e-4)


# ---------------------------------------------------------------- friction ---------------------

@pytest.mark.parametrize("mu", [0.1, 0.4, 0.8])
def test_sliding_puck_stops_at_v_squared_over_2_mu_g(mu):
    world = World(floor=Floor(10, friction=mu, restitution=0.5))
    puck = world.add_body(Body((0, 9.8), velocity=(6, 0), radius=0.2, fixed_rotation=True))
    t = 0.0
    while puck.velocity.x > 0 and t < 10:
        world.step(DT)
        t += DT
    assert puck.position.x == pytest.approx(6 ** 2 / (2 * mu * G), rel=0.015)
    assert t == pytest.approx(6 / (mu * G), abs=2 * DT)
    assert puck.position.y == pytest.approx(9.8)      # resting on the floor, not sinking
    assert puck.velocity.y == pytest.approx(0)


@pytest.mark.parametrize("mu", [0.1, 0.4, 0.8])
def test_sliding_ball_starts_rolling_at_two_thirds_speed(mu):
    """A solid disk thrown sliding ends up rolling at 2/3 v0 - whatever the friction."""
    world = World(floor=Floor(10, friction=mu, restitution=0.5, rolling_resistance=0))
    ball = world.add_body(Body((0, 9.8), velocity=(6, 0), radius=0.2))
    t = 0.0
    while ball.velocity.x - ball.angular_velocity * ball.radius > 2e-8 and t < 10:
        world.step(DT)
        t += DT
    assert t == pytest.approx(6 / (3 * mu * G), abs=2 * DT)
    simulate(world, 1)                                 # keeps rolling at the same speed
    assert ball.velocity.x == pytest.approx(4)
    assert ball.angular_velocity * ball.radius == pytest.approx(4)   # rolling: v = w r


def test_ball_landing_with_sideways_speed_ends_up_rolling():
    world = World(floor=Floor(10, friction=0.4, restitution=0.6, rolling_resistance=0))
    ball = world.add_body(Body((3, 1.6), velocity=(6, 0), radius=0.2))
    simulate(world, 6)
    assert ball.velocity.x == pytest.approx(4, abs=0.002)
    assert ball.angular_velocity * ball.radius == pytest.approx(ball.velocity.x, abs=0.002)


@pytest.mark.parametrize("crr", [0.01, 0.05, 0.2])
def test_rolling_resistance_deceleration_two_thirds_crr_g(crr):
    world = World(floor=Floor(10, friction=0.5, restitution=0.5, rolling_resistance=crr))
    ball = world.add_body(Body((0, 9.8), velocity=(4, 0), radius=0.2, angular_velocity=20))
    t = 0.0
    while ball.velocity.x > 0 and t < 120:
        world.step(DT)
        t += DT
    a = 2 / 3 * crr * G
    assert t == pytest.approx(4 / a, rel=0.01)
    assert ball.position.x == pytest.approx(4 ** 2 / (2 * a), rel=0.01)
    assert ball.velocity.x == 0 and ball.angular_velocity == 0     # truly stopped, not creeping


# ---------------------------------------------------------------- collisions -------------------

def test_equal_masses_swap_velocities():
    world = World(gravity=(0, 0), restitution=1.0)
    a = world.add_body(Body((0, 0), velocity=(2, 0)))
    b = world.add_body(Body((1, 0)))
    simulate(world, 1)
    assert a.velocity.x == pytest.approx(0, abs=1e-9)
    assert b.velocity.x == pytest.approx(2)


def test_elastic_collision_unequal_masses():
    # v1' = (m1-m2)/(m1+m2) v = -1,  v2' = 2 m1/(m1+m2) v = 1
    world = World(gravity=(0, 0), restitution=1.0)
    a = world.add_body(Body((0, 0), velocity=(2, 0), mass=1))
    b = world.add_body(Body((1, 0), mass=3))
    simulate(world, 1)
    assert a.velocity.x == pytest.approx(-1)
    assert b.velocity.x == pytest.approx(1)
    assert momentum(a, b).x == pytest.approx(2)


def test_restitution_half_separates_at_half_speed():
    world = World(gravity=(0, 0), restitution=0.5)
    a = world.add_body(Body((0, 0), velocity=(2, 0)))
    b = world.add_body(Body((1, 0)))
    simulate(world, 1)
    assert a.velocity.x == pytest.approx(0.5)
    assert b.velocity.x == pytest.approx(1.5)


def test_glancing_hit_conserves_momentum_and_spins_both_balls():
    world = World(gravity=(0, 0), restitution=0.8, friction=0.5)
    a = world.add_body(Body((0, 0), velocity=(4, 0)))
    b = world.add_body(Body((1.2, 0.28)))
    before = momentum(a, b)
    simulate(world, 1)
    after = momentum(a, b)
    assert after.x == pytest.approx(before.x)
    assert after.y == pytest.approx(before.y, abs=1e-9)
    # rubbing surfaces turn both balls the same way (like rubbing your palms together)
    assert a.angular_velocity != 0
    assert a.angular_velocity == pytest.approx(b.angular_velocity)


def test_stack_of_balls_settles_and_stays_still():
    world = World(floor=Floor(10, 'wood'))
    stack = [world.add_body(Body((6, 9.6 - 0.8 * i), radius=0.4)) for i in range(5)]
    simulate(world, 5)
    before = [s.position.y for s in stack]
    simulate(world, 1)
    for lower, upper in zip(stack, stack[1:]):
        overlap = 0.8 - (lower.position - upper.position).length()
        assert overlap < 0.01                           # not sinking into each other (1 cm)
    assert max(abs(s.position.y - y0) for s, y0 in zip(stack, before)) < 2e-5


# ---------------------------------------------------------------- ramps --------------------------

def ramp_world(angle_deg, material=None, **options):
    """A long ramp going down to the right. Returns the world, the downhill direction and a
    function that puts a body resting on the ramp."""
    world = World()
    th = math.radians(angle_deg)
    down = Vector2(math.cos(th), math.sin(th))
    world.add_segment((0, 0), down * 60, material, thickness=0.08, **options)
    up = Vector2(math.sin(th), -math.cos(th))

    def place(body):
        body.position = down * 4 + up * (body.radius + 0.04)
        return world.add_body(body)
    return world, down, place


def test_ball_rolls_down_ramp_at_two_thirds_g_sin():
    world, down, place = ramp_world(30, friction=0.5, rolling_resistance=0)
    ball = place(Body(radius=0.2))
    simulate(world, 1)
    expected = 2 / 3 * G * math.sin(math.radians(30))
    assert ball.velocity.dot(down) == pytest.approx(expected, rel=0.005)
    assert ball.angular_velocity * ball.radius == pytest.approx(expected, rel=0.005)


def test_puck_slides_down_ice_ramp_at_g_sin_minus_mu_cos():
    world, down, place = ramp_world(30, 'ice')
    puck = place(Body(radius=0.2, fixed_rotation=True))
    simulate(world, 1)
    mu, th = ps.MATERIALS['ice'].friction, math.radians(30)
    assert puck.velocity.dot(down) == pytest.approx(G * (math.sin(th) - mu * math.cos(th)), rel=0.005)


def test_friction_holds_puck_on_gentle_slope():
    world, down, place = ramp_world(10, friction=0.5)      # mu = 0.5 > tan(10 deg) = 0.18
    puck = place(Body(radius=0.2, fixed_rotation=True))
    start = Vector2(puck.position.x, puck.position.y)
    simulate(world, 2)
    assert (puck.position - start).length() < 2e-4        # less than 0.2 mm


def test_ball_bounces_off_rounded_segment_end():
    world = World()
    world.add_segment((0, 6), (4, 6), thickness=0.08)
    ball = world.add_body(Body((4.1, 2), radius=0.2))
    simulate(world, 2)
    assert ball.velocity.x > 0          # knocked off to the right
    assert ball.position.y > 6          # and fell past the segment


# ---------------------------------------------------------------- energy --------------------------

def test_energy_in_free_flight_drifts_only_by_the_known_euler_error():
    """Semi-implicit Euler loses exactly 1/2 m g^2 dt^2 of energy per step under gravity
    (v grows first, then x moves with the NEW v). Small - under 1 % here - and predictable."""
    world = World(gravity=(0, G))
    ball = world.add_body(Body((0, 0), velocity=(2, -6)))
    hist = ps.run(world, 2)
    steps = len(hist.t) - 1
    expected_loss = steps * 0.5 * ball.mass * G ** 2 * DT ** 2
    assert hist.energy[0] - hist.energy[-1] == pytest.approx(expected_loss, rel=1e-6)
    assert expected_loss < 0.01 * max(hist[ball].kinetic_energy)


def test_bounces_lose_energy_and_never_gain_it():
    world = World(width=16, height=12, restitution=0.8)
    ball = world.add_body(Body((8, 2), velocity=(3, 0)))
    hist = ps.run(world, 5)
    scale = max(hist[ball].kinetic_energy)
    assert hist.energy[-1] < hist.energy[0] - 0.5 * scale     # bounces really took energy out
    worst_gain = max(later - earlier for earlier, later in zip(hist.energy, hist.energy[1:]))
    assert worst_gain <= 1e-9 * scale                          # ... and never put any in
