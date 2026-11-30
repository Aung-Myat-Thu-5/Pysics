from vector_math import Vector2

class Body:
    def __init__(self,position : Vector2  = None, velocity : Vector2 = None  , mass : float = 1.0 , radius : float = 10):
        
        self.position = position if position is not None else Vector2()
        self.velocity = velocity if velocity is not None else Vector2()
        self.mass = mass
        self.inv_mass = 1/self.mass if self.mass != 0 else 0
        self.force = Vector2() #for accumulating forces on the body
        self.radius = radius


    def apply_force(self, force : Vector2):
        self.force = self.force + force

    def integrate(self, dt:float): #Semi-implicit Euler
        if self.inv_mass == 0:
            self.force = Vector2()
            return
        acceleration = self.force * self.inv_mass
        self.velocity = self.velocity + acceleration * dt
        self.position = self.position + self.velocity * dt
        self.force = Vector2()

if __name__ == "__main__":
    body = Body(mass = 2)
    print(body.inv_mass)