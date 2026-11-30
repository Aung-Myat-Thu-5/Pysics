from vector_math import Vector2
from body import Body

PIXELS_PER_METER = 50

class World:

    def __init__(self, gravity : Vector2 = None):
        self.bodies : list[Body] = []

        self.gravity = gravity if gravity is not None else Vector2(0,9.81 * PIXELS_PER_METER)

    def add_body(self, body : Body):
        self.bodies.append(body)
        return body

    def step(self,dt:float):
        for body in self.bodies:
            body.apply_force(self.gravity * body.mass)
            body.integrate(dt)

if __name__ == "__main__":
    world = World()
    light = world.add_body(Body(mass=1))
    heavy = world.add_body(Body(mass = 10))
    floor = world.add_body(Body(mass = 0))

    dt = 1/ 120
    for _ in range(120):
        world.step(dt)

    print('light : ', light.position)
    print('heavy : ', heavy.position)
    print('floor : ', floor.position)
    print('expected y = 1/2 g t^2 = ', 0.5 * world.gravity.y * 1**2)

