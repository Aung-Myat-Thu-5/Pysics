"""Joints: a wrecking ball on a rope, a chaotic double pendulum, and a chain bridge.

    python examples/joints.py

A joint is rigid: unlike a spring it doesn't stretch, however heavy the load.
"""

import math

import pysics as ps

world = ps.World(width=16, height=12, floor=ps.Floor(11.2, 'wood'))

# 1. A wrecking ball: a heavy steel ball on a 6.5 m rope, let go from 45 degrees.
#    It swings down and knocks over a tower of crates. A rope only pulls: watch it go slack.
pivot, rope = (5.2, 0.4), 6.5
start = (pivot[0] - rope * math.sin(math.pi / 4), pivot[1] + rope * math.cos(math.pi / 4))
ball = world.add_body(ps.Body(start, 'lightgray', material='steel', radius=0.45))
world.add_rope(ball, pivot, length=rope)
world.add_body(ps.Box((6.6, 9.6), 3, 3.2, 'tab:gray', static=True))         # a table for the tower
for row in range(5):
    for col in range(2):
        world.add_body(ps.Box((5.9 + 0.62 * col, 7.7 - 0.6 * row), 0.6, 0.6, 'tab:orange',
                              material='wood'))

# 2. A double pendulum: two bars hinged end to end. Tiny changes in the start give a totally
#    different motion (chaos).
top = (12.2, 1.0)
arm1 = world.add_body(ps.Box((top[0] + 0.75, top[1]), 1.5, 0.12, 'tab:cyan'))
arm2 = world.add_body(ps.Box((top[0] + 1.5, top[1] + 0.75), 0.12, 1.5, 'tab:pink'))
world.add_hinge(arm1, top)                                  # pinned to the world
world.add_hinge(arm1, arm2, (top[0] + 1.5, top[1]))         # pinned to each other

# 3. A chain bridge between two posts: 10 hinged planks, a bit longer than the gap so it sags.
#    Two crates fall onto it.
for x in (9, 15.6):
    world.add_body(ps.Box((x, 9.6), 0.3, 3.2, 'tan', static=True))
world.add_chain((9.15, 8), (15.45, 8), links=10, length=6.6, width=0.12, color='tab:brown',
                material='wood')
for i, x in enumerate([10.6, 13.8]):
    world.add_body(ps.Box((x, 5.5 + 0.8 * i), 0.6, 0.6, 'tab:orange', material='wood', angle=0.4))

ps.show(world)
