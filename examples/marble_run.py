import pysics as ps

# A zig-zag marble run: wooden ramps, an ice ramp, and a bowl at the bottom.
world = ps.World(width=800, height=600)

world.add_segment((40, 110), (560, 170), 'wood', thickness=6)     # ramp 1: down to the right
world.add_segment((760, 220), (240, 290), 'ice', thickness=6)     # ramp 2: ice, down to the left
world.add_segment((40, 340), (560, 400), 'carpet', thickness=6)   # ramp 3: carpet - slow!

# a bowl at the bottom, built from connected segments
world.add_polyline([(20, 420), (200, 560), (600, 560), (780, 420)], 'concrete', thickness=8)

# marbles of different materials, released at the top
for i, (material, fmt) in enumerate([('steel', 'lightgray'), ('rubber', 'r'),
                                     ('superball', 'gold'), ('wood', 'tan'), ('glass', 'c-')]):
    world.add_body(ps.Body((60 + 40 * i, 60), fmt, material=material, radius=12))

ps.show(world)
