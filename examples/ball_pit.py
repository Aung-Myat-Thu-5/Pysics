import random
import pysics as ps

# 80 balls of mixed materials dropped into a box. Watch them collide, spin and settle.
world = ps.World(width=800, height=600, floor=ps.Floor(560, 'wood'))

materials = ['rubber', 'steel', 'wood', 'superball', 'plastic']
for _ in range(80):
    world.add_body(ps.Body((random.uniform(30, 770), random.uniform(20, 300)),
                           velocity=(random.uniform(-150, 150), 0),
                           radius=random.uniform(10, 22),
                           material=random.choice(materials)))

# a few static pegs to bounce off
for x in (200, 400, 600):
    world.add_body(ps.Body((x, 400), 'lightgray.', static=True, radius=18))

ps.show(world)
