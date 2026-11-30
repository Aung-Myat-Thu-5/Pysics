from pysics import Body, Floor, Vector2, World


world = World()
# spaced apart along x - bodies collide now, so they can't all start at the same point
light = world.add_body(Body((0, 0), mass=1))
heavy = world.add_body(Body((100, 0), mass = 10))
floor = world.add_body(Body((200, 0), mass = 0))

dt = 1/ 120
for _ in range(120):
    world.step(dt)

print('light : ', light.position)
print('heavy : ', heavy.position)
print('floor : ', floor.position)
print('expected y = 1/2 g t^2 = ', 0.5 * world.gravity.y * 1**2)

# Bounce test: drop a ball in a 600px-tall box and print the peak height after each bounce
print('\n--- bounce test (restitution 0.7) ---')
box = World(width=800, height=600, restitution=0.7)
ball = box.add_body(Body(position=Vector2(400, 100), radius=10))
floor_y = box.height - ball.radius
print(f'start height above floor: {floor_y - ball.position.y:.1f} px')

for _ in range(120 * 6):                # 6 seconds
    prev_vy = ball.velocity.y
    box.step(dt)
    if prev_vy < 0 <= ball.velocity.y:  # was rising, now falling -> at the top of a bounce
        print(f'peak height above floor: {floor_y - ball.position.y:.1f} px')

# Sliding test: a puck (fixed_rotation, can't spin) slides at 300 px/s and stops.
# Theory: deceleration a = mu*g, stopping distance d = v^2 / (2*mu*g)
for mu in (0.1, 0.4, 0.8):
    print(f'\n--- sliding puck test (mu = {mu}) ---')
    w = World(floor=Floor(y=500, friction=mu, restitution=0.5))
    slider = w.add_body(Body(position=Vector2(0, 500 - 10), velocity=Vector2(300, 0), radius=10,
                             fixed_rotation=True))
    t = 0.0
    while slider.velocity.x > 0 and t < 10:
        w.step(dt)
        t += dt
    expected = 300**2 / (2 * mu * w.gravity.y)
    print(f'stopped after {t:.2f} s, slid {slider.position.x:.1f} px (theory: {expected:.1f} px)')
    print(f'resting at y = {slider.position.y:.2f}, vy = {slider.velocity.y:.2f} (should be 490, ~0)')

# Rolling test: a ball (CAN spin) starts sliding at 300 px/s with no spin.
# Friction slows it and spins it up until the bottom stops slipping (v = w*r), then it rolls.
# Theory for a solid disk (I = 1/2 m r^2):
#   final rolling speed = 2/3 * v0       (independent of mu!)
#   time to start rolling = v0 / (3*mu*g)
import math
for mu in (0.1, 0.4, 0.8):
    print(f'\n--- rolling ball test (mu = {mu}) ---')
    w = World(floor=Floor(y=500, friction=mu, restitution=0.5, rolling_resistance=0))
    ball = w.add_body(Body(position=(0, 490), velocity=(300, 0), radius=10))
    t = 0.0
    while ball.velocity.x - ball.angular_velocity * ball.radius > 1e-6 and t < 10:  # still slipping
        w.step(dt)
        t += dt
    for _ in range(120):            # then roll for one more second - speed should stay the same
        w.step(dt)
    g = w.gravity.y
    print(f'rolling after {t:.3f} s (theory: {300 / (3 * mu * g):.3f} s)')
    print(f'speed {ball.velocity.x:.1f} px/s (theory: 200.0), w*r = {ball.angular_velocity * ball.radius:.1f} '
          f'(rolling: should equal speed)')
    print(f'turned {math.degrees(ball.angle):.0f} degrees clockwise')

# Landing test: the example's red ball - falls from y=80 with vx=300 onto mu=0.4
print('\n--- landing test ---')
w = World(floor=Floor(y=500, friction=0.4, restitution=0.6, rolling_resistance=0))
ball = w.add_body(Body(position=(150, 80), velocity=(300, 0), radius=10))
for _ in range(120 * 6):
    w.step(dt)
print(f'after 6 s: vx = {ball.velocity.x:.1f} px/s, w*r = {ball.angular_velocity * ball.radius:.1f} '
      f'(was 0.0 before rotation - now it should roll on at 200)')

# Rolling resistance test: a ball already rolling at 200 px/s (w*r = v) on floors of different Crr.
# The floor's push sits slightly ahead of the contact point -> torque Crr*N*r against the spin.
# Theory for a solid disk: deceleration a = 2/3 * Crr * g   (the 2/3 is the disk's spin inertia)
#                          stopping distance d = v^2 / (2a)
for crr in (0.01, 0.05, 0.2):
    print(f'\n--- rolling resistance test (Crr = {crr}) ---')
    w = World(floor=Floor(y=500, friction=0.5, restitution=0.5, rolling_resistance=crr))
    ball = w.add_body(Body(position=(0, 490), velocity=(200, 0), radius=10, angular_velocity=20))
    t = 0.0
    while ball.velocity.x > 0 and t < 120:
        w.step(dt)
        t += dt
    a = 2 / 3 * crr * w.gravity.y
    print(f'stopped after {t:.2f} s (theory: {200 / a:.2f} s), rolled {ball.position.x:.0f} px '
          f'(theory: {200**2 / (2 * a):.0f} px)')
    print(f'at rest: vx = {ball.velocity.x:.2f}, spin = {ball.angular_velocity:.2f} (both should be 0)')

# ---------------- Ball-vs-ball collisions (no gravity, so only the collision acts) ----------------
def run(w, seconds):
    for _ in range(int(seconds / dt)):
        w.step(dt)

print('\n--- collision: equal masses, head-on, e=1 -> velocities swap (Newton\'s cradle) ---')
w = World(gravity=(0, 0), restitution=1.0)
a = w.add_body(Body((0, 0), velocity=(100, 0))); b = w.add_body(Body((50, 0)))
run(w, 1)
print(f'a.vx = {a.velocity.x:.2f} (theory 0),  b.vx = {b.velocity.x:.2f} (theory 100)')

print('\n--- collision: mass 1 hits mass 3, e=1 ---')
# theory: va' = (m1-m2)/(m1+m2) * v = -50,  vb' = 2*m1/(m1+m2) * v = +50
w = World(gravity=(0, 0), restitution=1.0)
a = w.add_body(Body((0, 0), velocity=(100, 0), mass=1)); b = w.add_body(Body((50, 0), mass=3))
run(w, 1)
print(f'a.vx = {a.velocity.x:.2f} (theory -50),  b.vx = {b.velocity.x:.2f} (theory 50),  '
      f'momentum = {a.mass * a.velocity.x + b.mass * b.velocity.x:.2f} (theory 100)')

print('\n--- collision: e=0.5 -> separating speed is half the approach speed ---')
w = World(gravity=(0, 0), restitution=0.5)
a = w.add_body(Body((0, 0), velocity=(100, 0))); b = w.add_body(Body((50, 0)))
run(w, 1)
print(f'a.vx = {a.velocity.x:.2f} (theory 25),  b.vx = {b.velocity.x:.2f} (theory 75)')

print('\n--- collision: glancing hit with friction -> momentum conserved, both balls spin ---')
w = World(gravity=(0, 0), restitution=0.8, friction=0.5)
a = w.add_body(Body((0, 0), velocity=(200, 0))); b = w.add_body(Body((60, 14)))
p0 = (a.mass * a.velocity.x + b.mass * b.velocity.x, a.mass * a.velocity.y + b.mass * b.velocity.y)
run(w, 1)
p1 = (a.mass * a.velocity.x + b.mass * b.velocity.x, a.mass * a.velocity.y + b.mass * b.velocity.y)
print(f'momentum before ({p0[0]:.1f}, {p0[1]:.1f})  after ({p1[0]:.1f}, {p1[1]:.1f})')
# Rubbing surfaces spin both balls the SAME way - like rubbing your palms together
print(f'spin: a = {a.angular_velocity:.2f}, b = {b.angular_velocity:.2f} rad/s (same sign)')

print('\n--- stack of 5 balls on a floor -> settles without sinking or wobbling ---')
w = World(floor=Floor(500, 'wood'))
stack = [w.add_body(Body((300, 480 - 40 * i), radius=20)) for i in range(5)]
run(w, 5)
before = [s.position.y for s in stack]
run(w, 1)
overlaps = [40 - (stack[i].position - stack[i + 1].position).length() for i in range(4)]
print('overlaps (px):', ', '.join(f'{o:.2f}' for o in overlaps), '(tiny = good)')
print(f'moved in the last second: {max(abs(s.position.y - y0) for s, y0 in zip(stack, before)):.4f} px (0 = still)')

# ---------------- Segments (ramps / walls) ----------------
import math

def ramp_world(angle_deg, material=None, **seg_options):
    """A long ramp going down to the right at angle_deg. Returns world, ramp direction, and a
    function that places a body resting on the ramp surface."""
    w = World(floor=None)
    th = math.radians(angle_deg)
    down = Vector2(math.cos(th), math.sin(th))          # along the ramp, downhill (y points down)
    w.add_segment((0, 0), down * 3000, material, thickness=4, **seg_options)
    up_normal = Vector2(math.sin(th), -math.cos(th))    # out of the ramp's top surface
    def place(body):
        body.position = down * 200 + up_normal * (body.radius + 2)
        return w.add_body(body)
    return w, down, place

def speed_along(body, direction):
    return body.velocity.dot(direction)

print('\n--- ramp: ball ROLLS down a 30 deg ramp (mu=0.5, no rolling resistance) ---')
# theory for a rolling solid disk: a = 2/3 * g * sin(angle)
w, down, place = ramp_world(30, friction=0.5, rolling_resistance=0)
ball = place(Body(radius=10))
run(w, 1)
g = w.gravity.y
print(f'speed after 1 s: {speed_along(ball, down):.1f} px/s (theory {2/3 * g * math.sin(math.radians(30)):.1f}), '
      f'rolling: w*r = {ball.angular_velocity * ball.radius:.1f}')

print('\n--- ramp: puck SLIDES down a 30 deg ice ramp ---')
# theory: a = g * (sin - mu * cos)
w, down, place = ramp_world(30, 'ice')
puck = place(Body(radius=10, fixed_rotation=True))
run(w, 1)
mu = 0.03
print(f'speed after 1 s: {speed_along(puck, down):.1f} px/s '
      f'(theory {g * (math.sin(math.radians(30)) - mu * math.cos(math.radians(30))):.1f})')

print('\n--- ramp: puck on a gentle 10 deg slope with mu=0.5 stays put (mu > tan 10 = 0.18) ---')
w, down, place = ramp_world(10, friction=0.5)
puck = place(Body(radius=10, fixed_rotation=True))
start = Vector2(puck.position.x, puck.position.y)
run(w, 2)
print(f'moved {(puck.position - start).length():.3f} px in 2 s (theory 0)')

print('\n--- ramp: horizontal segment bounces exactly like a floor of the same material ---')
def first_bounce(surface):
    w = World(floor=Floor(500, 'wood') if surface == 'floor' else None)
    if surface == 'segment':
        w.add_segment((-500, 502), (500, 502), 'wood', thickness=4)   # top surface at y = 500
    b = w.add_body(Body((0, 100), material='rubber'))
    for _ in range(600):
        prev = b.velocity.y
        w.step(dt)
        if prev < 0 <= b.velocity.y:
            return 490 - b.position.y
print(f'floor: {first_bounce("floor"):.2f} px   segment: {first_bounce("segment"):.2f} px (should match)')

print('\n--- ramp: ball dropped just past the end of a segment rolls off the rounded end ---')
w = World(floor=None)
w.add_segment((0, 300), (200, 300), thickness=4)
b = w.add_body(Body((205, 100), radius=10))
run(w, 1)
print(f'vx = {b.velocity.x:.1f} px/s (should be > 0: knocked off to the right), y = {b.position.y:.0f} (below the segment)')
