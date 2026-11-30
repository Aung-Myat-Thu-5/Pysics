import pysics as ps

print("materials:", ps.materials())

# A wooden floor 100px above the bottom. Try 'ice', 'carpet', 'sand', ...
world = ps.World(width=800, height=600, floor=ps.Floor(500, 'wood'))

# Format strings work like matplotlib:  color + style  ('-' outline only, '.' no spin spoke)
world.add_body(ps.Body((150, 80), 'r',  velocity=(300, 0), material='rubber',    radius=10))
world.add_body(ps.Body((300, 80), 'tab:green', material='superball', radius=20))
world.add_body(ps.Body((450, 80), 'b-', material='steel',     radius=30))   # blue outline
world.add_body(ps.Body((600, 80), 'lightgray.', static=True,  radius=25))   # never moves

ps.show(world)
