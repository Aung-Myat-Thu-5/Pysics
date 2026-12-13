"""Readable report of the physics checks (all values in SI units: m, m/s, s).

    python tests/physics_checks.py
"""

from pysics import Body, Box, Floor, Vector2, World


world = World()
# spaced apart along x - bodies collide now, so they can't all start at the same point
light = world.add_body(Body((0, 0), mass=1))
heavy = world.add_body(Body((2, 0), mass = 10))
floor = world.add_body(Body((4, 0), mass = 0))

dt = 1/ 120
for _ in range(120):
    world.step(dt)

print('light : ', light.position)
print('heavy : ', heavy.position)
print('floor : ', floor.position)
print('expected y = 1/2 g t^2 = ', 0.5 * world.gravity.y * 1**2)

# Bounce test: drop a ball in a 12 m tall box and print the peak height after each bounce
print('\n--- bounce test (restitution 0.7) ---')
box = World(width=16, height=12, restitution=0.7)
ball = box.add_body(Body(position=Vector2(8, 2), radius=0.2))
floor_y = box.height - ball.radius
print(f'start height above floor: {floor_y - ball.position.y:.3f} m')

for _ in range(120 * 6):                # 6 seconds
    prev_vy = ball.velocity.y
    box.step(dt)
    if prev_vy < 0 <= ball.velocity.y:  # was rising, now falling -> at the top of a bounce
        print(f'peak height above floor: {floor_y - ball.position.y:.3f} m')

# Sliding test: a puck (fixed_rotation, can't spin) slides at 6 m/s and stops.
# Theory: deceleration a = mu*g, stopping distance d = v^2 / (2*mu*g)
for mu in (0.1, 0.4, 0.8):
    print(f'\n--- sliding puck test (mu = {mu}) ---')
    w = World(floor=Floor(y=10, friction=mu, restitution=0.5))
    slider = w.add_body(Body(position=Vector2(0, 10 - 0.2), velocity=Vector2(6, 0), radius=0.2,
                             fixed_rotation=True))
    t = 0.0
    while slider.velocity.x > 0 and t < 10:
        w.step(dt)
        t += dt
    expected = 6**2 / (2 * mu * w.gravity.y)
    print(f'stopped after {t:.2f} s, slid {slider.position.x:.3f} m (theory: {expected:.3f} m)')
    print(f'resting at y = {slider.position.y:.4f}, vy = {slider.velocity.y:.4f} (should be 9.8, ~0)')

# Rolling test: a ball (CAN spin) starts sliding at 6 m/s with no spin.
# Friction slows it and spins it up until the bottom stops slipping (v = w*r), then it rolls.
# Theory for a solid disk (I = 1/2 m r^2):
#   final rolling speed = 2/3 * v0       (independent of mu!)
#   time to start rolling = v0 / (3*mu*g)
import math
for mu in (0.1, 0.4, 0.8):
    print(f'\n--- rolling ball test (mu = {mu}) ---')
    w = World(floor=Floor(y=10, friction=mu, restitution=0.5, rolling_resistance=0))
    ball = w.add_body(Body(position=(0, 9.8), velocity=(6, 0), radius=0.2))
    t = 0.0
    while ball.velocity.x - ball.angular_velocity * ball.radius > 2e-8 and t < 10:  # still slipping
        w.step(dt)
        t += dt
    for _ in range(120):            # then roll for one more second - speed should stay the same
        w.step(dt)
    g = w.gravity.y
    print(f'rolling after {t:.3f} s (theory: {6 / (3 * mu * g):.3f} s)')
    print(f'speed {ball.velocity.x:.3f} m/s (theory: 4.000), w*r = {ball.angular_velocity * ball.radius:.3f} '
          f'(rolling: should equal speed)')
    print(f'turned {math.degrees(ball.angle):.0f} degrees clockwise')

# Landing test: the example's red ball - falls from y=1.6 m with vx=6 m/s onto mu=0.4
print('\n--- landing test ---')
w = World(floor=Floor(y=10, friction=0.4, restitution=0.6, rolling_resistance=0))
ball = w.add_body(Body(position=(3, 1.6), velocity=(6, 0), radius=0.2))
for _ in range(120 * 6):
    w.step(dt)
print(f'after 6 s: vx = {ball.velocity.x:.3f} m/s, w*r = {ball.angular_velocity * ball.radius:.3f} '
      f'(it should roll on at 4 m/s)')

# Rolling resistance test: a ball already rolling at 4 m/s (w*r = v) on floors of different Crr.
# The floor's push sits slightly ahead of the contact point -> torque Crr*N*r against the spin.
# Theory for a solid disk: deceleration a = 2/3 * Crr * g   (the 2/3 is the disk's spin inertia)
#                          stopping distance d = v^2 / (2a)
for crr in (0.01, 0.05, 0.2):
    print(f'\n--- rolling resistance test (Crr = {crr}) ---')
    w = World(floor=Floor(y=10, friction=0.5, restitution=0.5, rolling_resistance=crr))
    ball = w.add_body(Body(position=(0, 9.8), velocity=(4, 0), radius=0.2, angular_velocity=20))
    t = 0.0
    while ball.velocity.x > 0 and t < 120:
        w.step(dt)
        t += dt
    a = 2 / 3 * crr * w.gravity.y
    print(f'stopped after {t:.2f} s (theory: {4 / a:.2f} s), rolled {ball.position.x:.2f} m '
          f'(theory: {4**2 / (2 * a):.2f} m)')
    print(f'at rest: vx = {ball.velocity.x:.2f}, spin = {ball.angular_velocity:.2f} (both should be 0)')

# ---------------- Ball-vs-ball collisions (no gravity, so only the collision acts) ----------------
def run(w, seconds):
    for _ in range(int(seconds / dt)):
        w.step(dt)

print('\n--- collision: equal masses, head-on, e=1 -> velocities swap (Newton\'s cradle) ---')
w = World(gravity=(0, 0), restitution=1.0)
a = w.add_body(Body((0, 0), velocity=(2, 0))); b = w.add_body(Body((1, 0)))
run(w, 1)
print(f'a.vx = {a.velocity.x:.3f} (theory 0),  b.vx = {b.velocity.x:.3f} (theory 2)')

print('\n--- collision: mass 1 hits mass 3, e=1 ---')
# theory: va' = (m1-m2)/(m1+m2) * v = -1,  vb' = 2*m1/(m1+m2) * v = +1
w = World(gravity=(0, 0), restitution=1.0)
a = w.add_body(Body((0, 0), velocity=(2, 0), mass=1)); b = w.add_body(Body((1, 0), mass=3))
run(w, 1)
print(f'a.vx = {a.velocity.x:.3f} (theory -1),  b.vx = {b.velocity.x:.3f} (theory 1),  '
      f'momentum = {a.mass * a.velocity.x + b.mass * b.velocity.x:.3f} kg m/s (theory 2)')

print('\n--- collision: e=0.5 -> separating speed is half the approach speed ---')
w = World(gravity=(0, 0), restitution=0.5)
a = w.add_body(Body((0, 0), velocity=(2, 0))); b = w.add_body(Body((1, 0)))
run(w, 1)
print(f'a.vx = {a.velocity.x:.3f} (theory 0.5),  b.vx = {b.velocity.x:.3f} (theory 1.5)')

print('\n--- collision: glancing hit with friction -> momentum conserved, both balls spin ---')
w = World(gravity=(0, 0), restitution=0.8, friction=0.5)
a = w.add_body(Body((0, 0), velocity=(4, 0))); b = w.add_body(Body((1.2, 0.28)))
p0 = (a.mass * a.velocity.x + b.mass * b.velocity.x, a.mass * a.velocity.y + b.mass * b.velocity.y)
run(w, 1)
p1 = (a.mass * a.velocity.x + b.mass * b.velocity.x, a.mass * a.velocity.y + b.mass * b.velocity.y)
print(f'momentum before ({p0[0]:.4f}, {p0[1]:.4f})  after ({p1[0]:.4f}, {p1[1]:.4f}) kg m/s')
# Rubbing surfaces spin both balls the SAME way - like rubbing your palms together
print(f'spin: a = {a.angular_velocity:.2f}, b = {b.angular_velocity:.2f} rad/s (same sign)')

print('\n--- stack of 5 balls on a floor -> settles without sinking or wobbling ---')
w = World(floor=Floor(10, 'wood'))
stack = [w.add_body(Body((6, 9.6 - 0.8 * i), radius=0.4)) for i in range(5)]
run(w, 5)
before = [s.position.y for s in stack]
run(w, 1)
overlaps = [0.8 - (stack[i].position - stack[i + 1].position).length() for i in range(4)]
print('overlaps (mm):', ', '.join(f'{o * 1000:.2f}' for o in overlaps), '(tiny = good)')
print(f'moved in the last second: {max(abs(s.position.y - y0) for s, y0 in zip(stack, before)) * 1000:.4f} mm (0 = still)')

# ---------------- Segments (ramps / walls) ----------------
import math

def ramp_world(angle_deg, material=None, **seg_options):
    """A long ramp going down to the right at angle_deg. Returns world, ramp direction, and a
    function that places a body resting on the ramp surface."""
    w = World(floor=None)
    th = math.radians(angle_deg)
    down = Vector2(math.cos(th), math.sin(th))          # along the ramp, downhill (y points down)
    w.add_segment((0, 0), down * 60, material, thickness=0.08, **seg_options)
    up_normal = Vector2(math.sin(th), -math.cos(th))    # out of the ramp's top surface
    def place(body):
        body.position = down * 4 + up_normal * (body.radius + 0.04)
        return w.add_body(body)
    return w, down, place

def speed_along(body, direction):
    return body.velocity.dot(direction)

print('\n--- ramp: ball ROLLS down a 30 deg ramp (mu=0.5, no rolling resistance) ---')
# theory for a rolling solid disk: a = 2/3 * g * sin(angle)
w, down, place = ramp_world(30, friction=0.5, rolling_resistance=0)
ball = place(Body(radius=0.2))
run(w, 1)
g = w.gravity.y
print(f'speed after 1 s: {speed_along(ball, down):.3f} m/s (theory {2/3 * g * math.sin(math.radians(30)):.3f}), '
      f'rolling: w*r = {ball.angular_velocity * ball.radius:.3f}')

print('\n--- ramp: puck SLIDES down a 30 deg ice ramp ---')
# theory: a = g * (sin - mu * cos)
w, down, place = ramp_world(30, 'ice')
puck = place(Body(radius=0.2, fixed_rotation=True))
run(w, 1)
mu = 0.03
print(f'speed after 1 s: {speed_along(puck, down):.3f} m/s '
      f'(theory {g * (math.sin(math.radians(30)) - mu * math.cos(math.radians(30))):.3f})')

print('\n--- ramp: puck on a gentle 10 deg slope with mu=0.5 stays put (mu > tan 10 = 0.18) ---')
w, down, place = ramp_world(10, friction=0.5)
puck = place(Body(radius=0.2, fixed_rotation=True))
start = Vector2(puck.position.x, puck.position.y)
run(w, 2)
print(f'moved {(puck.position - start).length() * 1000:.3f} mm in 2 s (theory 0)')

print('\n--- ramp: horizontal segment bounces exactly like a floor of the same material ---')
def first_bounce(surface):
    w = World(floor=Floor(10, 'wood') if surface == 'floor' else None)
    if surface == 'segment':
        w.add_segment((-10, 10.04), (10, 10.04), 'wood', thickness=0.08)   # top surface at y = 10
    b = w.add_body(Body((0, 2), material='rubber'))
    for _ in range(600):
        prev = b.velocity.y
        w.step(dt)
        if prev < 0 <= b.velocity.y:
            return 9.8 - b.position.y
print(f'floor: {first_bounce("floor"):.4f} m   segment: {first_bounce("segment"):.4f} m (should match)')

print('\n--- ramp: ball dropped just past the end of a segment rolls off the rounded end ---')
w = World(floor=None)
w.add_segment((0, 6), (4, 6), thickness=0.08)
b = w.add_body(Body((4.1, 2), radius=0.2))
run(w, 2)
print(f'vx = {b.velocity.x:.2f} m/s (should be > 0: knocked off to the right), y = {b.position.y:.1f} m (below the segment at 6)')

def periods(w, value, seconds):
    """Times between upward zero crossings of value()."""
    t, prev, crossings = 0.0, value(), []
    for _ in range(round(seconds / dt)):
        w.step(dt)
        t += dt
        cur = value()
        if prev < 0 <= cur:
            crossings.append(t - dt * cur / (cur - prev))
        prev = cur
    p = [b - a for a, b in zip(crossings, crossings[1:])]
    return sum(p) / len(p)

print('\n--- springs ---')
w = World(gravity=(0, 0))
b = w.add_body(Body((5, 0)))
w.add_spring(b, (0, 0), stiffness=40, length=4)
print(f'mass on a spring: period {periods(w, lambda: b.position.x - 4, 10):.4f} s '
      f'(theory 2 pi sqrt(m/k) = {2 * math.pi * math.sqrt(b.mass / 40):.4f})')
w = World()
b = w.add_body(Body((0, 2)))
w.add_spring(b, (0, 0), stiffness=40, damping=3)
run(w, 20)
print(f'hanging spring stretches {b.position.y - 2:.4f} m (theory mg/k = {b.mass * w.gravity.y / 40:.4f})')

print('\n--- joints ---')
L, th = 2.0, math.radians(5)
small_angle = 1 + th ** 2 / 16
w = World()
b = w.add_body(Body((L * math.sin(th), L * math.cos(th))))
rod = w.add_rod(b, (0, 0))
print(f'pendulum on a rod: period {periods(w, lambda: b.position.x, 20):.5f} s '
      f'(theory 2 pi sqrt(L/g)(1 + th^2/16) = {2 * math.pi * math.sqrt(L / w.gravity.y) * small_angle:.5f}), '
      f'rod length {rod.current_length():.6f} m')
w = World()
bar = w.add_body(Box((L / 2 * math.sin(th), L / 2 * math.cos(th)), 0.05, L, angle=-th))
hinge = w.add_hinge(bar, (0, 0))
I = bar.inertia + bar.mass * (L / 2) ** 2
print(f'bar hinged at one end: period {periods(w, lambda: bar.position.x, 20):.5f} s '
      f'(theory 2 pi sqrt(I/(m g d)) = {2 * math.pi * math.sqrt(I / (bar.mass * w.gravity.y * L / 2)) * small_angle:.5f}), '
      f'pin gap {hinge.gap() * 1000:.4f} mm')
w = World()
b = w.add_body(Body((L * math.sin(math.radians(60)), L * math.cos(math.radians(60)))))
w.add_rod(b, (0, 0))
energy = lambda: 0.5 * b.mass * b.velocity.length_sq() - b.mass * w.gravity.y * b.position.y
e0, worst = energy(), 0.0
for _ in range(round(30 / dt)):
    w.step(dt)
    worst = max(worst, abs(energy() - e0))
print(f'60 deg swing on a rod, 30 s: energy within {100 * worst / (b.mass * w.gravity.y * L / 2):.2f} % '
      f'of the swing energy (theory 0)')
w = World()
links = w.add_chain((0, 0), (0, 6), links=20, attach_end=False)
weight = w.add_body(Body((0, 6.3), radius=0.3, mass=5))
w.add_hinge(links[-1], weight, (0, 6))
run(w, 5)
gap = max((pa - pb).length() for pa, pb in (j.end_points() for j in w.joints))
print(f'chain of 20 links holding 5 kg: worst pin gap {gap * 1000:.2f} mm, '
      f'weight at y = {weight.position.y:.4f} m (6.3 = no stretch)')
