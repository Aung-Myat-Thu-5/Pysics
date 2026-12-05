"""Boxes and custom shapes: a steel ball knocks over a tower, crates slide down an ice ramp,
and a rubber triangle and pentagon tumble into a steel cup.

    python examples/boxes.py
"""

import pysics as ps

world = ps.World(width=800, height=600, floor=ps.Floor(560, 'wood'))

# Fixed scenery
world.add_segment((40, 200), (380, 330), 'ice', thickness=6)                         # ice ramp
world.add_polyline([(560, 380), (600, 470), (700, 470), (740, 380)], 'steel',
                   thickness=6)                                                     # cup
world.add_body(ps.Box((470, 505), 60, 110, 'lightgray', static=True))               # pillar

# A tower of wooden planks standing in the cup
for i in range(5):
    world.add_body(ps.Box((650, 452 - 30 * i), 70, 30, 'tab:blue', material='wood'))

# Plastic crates that slide down the ice
for i in range(4):
    world.add_body(ps.Box((100 + 50 * i, 100 - 20 * i), 34, 34, 'tab:orange',
                          material='plastic', angle=0.3 * i))

# Custom shapes: list the corners
world.add_body(ps.Polygon([(420, 60), (470, 60), (445, 15)], 'gold', material='rubber'))
world.add_body(ps.Polygon([(300, 20), (350, 30), (360, 70), (320, 90), (290, 60)],
                          'tab:green', material='rubber'))

# The wrecking ball, and a row of rubber balls on the floor
world.add_body(ps.Body((480, 180), 'r', material='steel', radius=18, velocity=(220, 0)))
for i in range(6):
    world.add_body(ps.Body((150 + 40 * i, 540), 'c', material='rubber', radius=10))

ps.show(world)
