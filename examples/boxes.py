"""Boxes and custom shapes: a steel ball knocks over a tower, crates slide down an ice ramp,
and a rubber triangle and pentagon tumble into a steel cup.

    python examples/boxes.py

All sizes are in metres: the world is 16 m x 12 m.
"""

import pysics as ps

world = ps.World(width=16, height=12, floor=ps.Floor(11.2, 'wood'))

# Fixed scenery
world.add_segment((0.8, 4), (7.6, 6.6), 'ice', thickness=0.12)                     # ice ramp
world.add_polyline([(11.2, 7.6), (12, 9.4), (14, 9.4), (14.8, 7.6)], 'steel',
                   thickness=0.12)                                                 # cup
world.add_body(ps.Box((9.4, 10.1), 1.2, 2.2, 'lightgray', static=True))           # pillar

# A tower of wooden planks (1.4 m x 0.6 m) standing in the cup
for i in range(5):
    world.add_body(ps.Box((13, 9.04 - 0.6 * i), 1.4, 0.6, 'tab:blue', material='wood'))

# Plastic crates that slide down the ice
for i in range(4):
    world.add_body(ps.Box((2 + i, 2 - 0.4 * i), 0.68, 0.68, 'tab:orange',
                          material='plastic', angle=0.3 * i))

# Custom shapes: list the corners
world.add_body(ps.Polygon([(8.4, 1.2), (9.4, 1.2), (8.9, 0.3)], 'gold', material='rubber'))
world.add_body(ps.Polygon([(6, 0.4), (7, 0.6), (7.2, 1.4), (6.4, 1.8), (5.8, 1.2)],
                          'tab:green', material='rubber'))

# The wrecking ball (4.4 m/s), and a row of rubber balls on the floor
world.add_body(ps.Body((9.6, 3.6), 'r', material='steel', radius=0.36, velocity=(4.4, 0)))
for i in range(6):
    world.add_body(ps.Body((3 + 0.8 * i, 10.8), 'c', material='rubber', radius=0.2))

ps.show(world)
