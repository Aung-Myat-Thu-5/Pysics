import pysics as ps

# A zig-zag marble run: a wooden ramp, an ice ramp, and a concrete bowl at the bottom.
world = ps.World(width=16, height=12)       # metres

world.add_segment((0, 1.8), (11.6, 5.4), 'wood', thickness=0.12)   # ramp 1: down to the right
world.add_segment((16, 6), (4.4, 9), 'ice', thickness=0.12)        # ramp 2: ice, down to the left

# a bowl at the bottom, built from connected segments
world.add_polyline([(0, 9.6), (3.6, 11.6), (12.4, 11.6), (16, 9.6)], 'concrete', thickness=0.16)

# marbles of different materials, given a small push (2.4 m/s) at the top
for i, (material, fmt) in enumerate([('steel', 'lightgray'), ('rubber', 'r'),
                                     ('superball', 'gold'), ('wood', 'tan'), ('glass', 'c-')]):
    world.add_body(ps.Body((0.6 + 0.6 * i, 1.2), fmt, velocity=(2.4, 0), material=material,
                           radius=0.24))

ps.show(world)
