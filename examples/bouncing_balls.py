import pysics as ps

print("materials:", ps.materials())

# A 16 m x 12 m world with a wooden floor 2 m above the bottom. Try 'ice', 'carpet', 'sand', ...
world = ps.World(width=16, height=12, floor=ps.Floor(10, 'wood'))

# Format strings work like matplotlib:  color + style  ('-' outline only, '.' no spin spoke)
# Positions in metres, velocities in m/s, radius in metres.
world.add_body(ps.Body((3, 1.6), 'r',  velocity=(6, 0), material='rubber', radius=0.2))
world.add_body(ps.Body((6, 1.6), 'tab:green', material='superball', radius=0.4))
world.add_body(ps.Body((9, 1.6), 'b-', material='steel',    radius=0.6))   # blue outline
world.add_body(ps.Body((12, 1.6), 'lightgray.', static=True, radius=0.5))  # never moves

ps.show(world)
