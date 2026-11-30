from pysics import Body, Floor, Vector2, World


world = World()
light = world.add_body(Body(mass=1))
heavy = world.add_body(Body(mass = 10))
floor = world.add_body(Body(mass = 0))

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
