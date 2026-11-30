from .vector_math import Vector2, as_vector

class Body:
    """A solid disk.

    position / velocity accept a Vector2 or a plain (x, y) tuple.
    mass=0 makes the body static (it never moves).
    angle is in radians. y points down, so a positive angle / angular_velocity
    turns CLOCKWISE on screen - a ball rolling to the right has angular_velocity > 0.
    fixed_rotation=True stops the body from ever spinning (it slides like a puck).
    """

    def __init__(self,position : Vector2 | tuple = None, velocity : Vector2 | tuple = None  , mass : float = 1.0 , radius : float = 10,
                 color : tuple[int, int, int] = (255, 255, 255),
                 angle : float = 0.0, angular_velocity : float = 0.0, fixed_rotation : bool = False):

        self.position = as_vector(position)
        self.velocity = as_vector(velocity)
        self.mass = mass
        self.inv_mass = 1/self.mass if self.mass != 0 else 0
        self.force = Vector2() #for accumulating forces on the body
        self.radius = radius
        self.color = color  # (R, G, B), 0-255 - only used for drawing

        # Rotation - the angular versions of position, velocity, mass and force
        self.angle = angle                          # radians
        self.angular_velocity = angular_velocity    # radians per second
        self.inertia = 0.5 * mass * radius ** 2     # moment of inertia of a solid disk: I = 1/2 m r^2
        self.inv_inertia = 1 / self.inertia if (self.inertia != 0 and not fixed_rotation) else 0
        self.torque = 0.0                           # for accumulating torques on the body


    def apply_force(self, force : Vector2):
        self.force = self.force + force

    def apply_torque(self, torque : float):
        self.torque += torque

    def apply_impulse(self, impulse : Vector2, contact : Vector2):
        """Instant push at a point. `contact` is the offset from the center to that point.

        Changes velocity by impulse/m, and spin by (contact x impulse)/I -
        pushing off-center makes things rotate.
        """
        self.velocity = self.velocity + impulse * self.inv_mass
        self.angular_velocity += contact.cross(impulse) * self.inv_inertia

    def point_velocity(self, contact : Vector2) -> Vector2:
        """Velocity of a point on the body: v + w x r (in 2D, w x r = w * perp(r))."""
        return self.velocity + contact.perp() * self.angular_velocity

    def integrate(self, dt:float): #Semi-implicit Euler
        if self.inv_mass == 0:
            self.force = Vector2()
            self.torque = 0.0
            return
        acceleration = self.force * self.inv_mass
        self.velocity = self.velocity + acceleration * dt
        self.position = self.position + self.velocity * dt

        angular_acceleration = self.torque * self.inv_inertia
        self.angular_velocity += angular_acceleration * dt
        self.angle += self.angular_velocity * dt

        self.force = Vector2()
        self.torque = 0.0
