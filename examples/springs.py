"""Springs: three bouncing weights, a wobbly jelly, and a rope bridge that catches falling crates.

    python examples/springs.py

All in SI units: stiffness in N/m, damping in N*s/m, sizes in metres.
"""

import pysics as ps

world = ps.World(width=16, height=12, floor=ps.Floor(11.2, 'wood'))

# 1. Three weights on springs: stiffer spring -> faster bounce (period = 2 pi sqrt(m / k))
for i, (stiffness, color) in enumerate([(15, 'tab:green'), (40, 'gold'), (120, 'tab:red')]):
    weight = world.add_body(ps.Body((0.8 + 1.1 * i, 2.5), color, radius=0.3))
    world.add_spring(weight, (0.8 + 1.1 * i, 0.4), stiffness=stiffness)   # starts unstretched

# 2. A jelly: a 3 x 3 grid of balls, every neighbour joined by a damped spring.
#    It lands on a ramp and tumbles off.
world.add_segment((8.4, 7.2), (4.2, 9.4), 'wood', thickness=0.12)
grid = {}
for row in range(3):
    for col in range(3):
        grid[row, col] = world.add_body(ps.Body((5.4 + 0.7 * col, 1 + 0.7 * row), 'magenta',
                                                material='rubber', radius=0.2))
for (row, col), ball in grid.items():
    for dr, dc in [(0, 1), (1, 0), (1, 1), (1, -1)]:          # right, down and both diagonals
        other = grid.get((row + dr, col + dc))
        if other is not None:
            world.add_spring(ball, other, stiffness=400, damping=3, color='pink', coils=4, width=0.12)

# 3. A rope bridge: wooden planks joined edge to edge by stiff springs, between two posts
posts = [(9.2, 6), (15.6, 6)]
for x, y in posts:
    world.add_body(ps.Box((x, y + 2.6), 0.3, 5.2, 'tan', static=True))
planks, width, gap = [], 0.62, 0.1
for i in range(9):
    x = posts[0][0] + 0.15 + gap + width / 2 + i * (width + gap)
    planks.append(world.add_body(ps.Box((x, posts[0][1]), width, 0.12, 'tab:brown', material='wood')))
bridge = dict(stiffness=1000, damping=8, coils=3, width=0.12)   # stiffer makes light planks unstable
world.add_spring((posts[0][0] + 0.15, 6), planks[0], anchor_b=(-width / 2, 0), **bridge)
for left, right in zip(planks, planks[1:]):
    world.add_spring(left, right, anchor_a=(width / 2, 0), anchor_b=(-width / 2, 0), **bridge)
world.add_spring(planks[-1], (posts[1][0] - 0.15, 6), anchor_a=(width / 2, 0), **bridge)

# ... and three crates that fall onto it
for i, x in enumerate([10.6, 12.4, 14]):
    world.add_body(ps.Box((x, 1 + 1.2 * i), 0.6, 0.6, 'tab:orange', material='wood', angle=0.3 * i))

ps.show(world)
