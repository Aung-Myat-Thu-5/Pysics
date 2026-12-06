import random
import pysics as ps

# 80 balls of mixed materials dropped into a 16 m x 12 m box. Watch them collide, spin and settle.
world = ps.World(width=16, height=12, floor=ps.Floor(11.2, 'wood'))

materials = ['rubber', 'steel', 'wood', 'superball', 'plastic']
for _ in range(80):
    world.add_body(ps.Body((random.uniform(0.6, 15.4), random.uniform(0.4, 6)),   # metres
                           velocity=(random.uniform(-3, 3), 0),                     # m/s
                           radius=random.uniform(0.2, 0.44),
                           material=random.choice(materials)))

# a few static pegs to bounce off
for x in (4, 8, 12):
    world.add_body(ps.Body((x, 8), 'lightgray.', static=True, radius=0.36))

ps.show(world)
