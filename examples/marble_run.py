import pysics as ps

# A zig-zag marble run: a wooden ramp, an ice ramp, and a concrete bowl at the bottom.
world = ps.World(width=800, height=600)

world.add_segment((0, 90), (580, 270), 'wood', thickness=6)      # ramp 1: down to the right
world.add_segment((800, 300), (220, 450), 'ice', thickness=6)    # ramp 2: ice, down to the left

# a bowl at the bottom, built from connected segments
world.add_polyline([(0, 480), (180, 580), (620, 580), (800, 480)], 'concrete', thickness=8)

# marbles of different materials, given a small push at the top
for i, (material, fmt) in enumerate([('steel', 'lightgray'), ('rubber', 'r'),
                                     ('superball', 'gold'), ('wood', 'tan'), ('glass', 'c-')]):
    world.add_body(ps.Body((30 + 30 * i, 60), fmt, velocity=(120, 0), material=material, radius=12))

ps.show(world)
