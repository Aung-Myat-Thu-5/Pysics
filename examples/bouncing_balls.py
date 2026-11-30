import pysics as ps

# A floor 100px above the bottom. Try friction 0.0 (ice) up to 1.0 (rubber).
world = ps.World(width=800, height=600, restitution=0.7,
                 floor=ps.Floor(y=500, friction=0.4, restitution=0.6, rolling_resistance=0.02))

world.add_body(ps.Body(position=(150, 80), velocity=(300, 0), mass=1,  radius=10, color=(235, 90, 90)))
world.add_body(ps.Body(position=(300, 80),                    mass=5,  radius=20, color=(90, 200, 120)))
world.add_body(ps.Body(position=(450, 80),                    mass=10, radius=30, color=(90, 150, 235)))
world.add_body(ps.Body(position=(600, 80),                    mass=0,  radius=25, color=(200, 200, 200)))  # static

ps.show(world)
