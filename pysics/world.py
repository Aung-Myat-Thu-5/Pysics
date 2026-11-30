import math

from .vector_math import Vector2, as_vector
from .body import Body
from .floor import Floor
from .materials import Material, mix_friction, mix_restitution, mix_rolling_resistance

PIXELS_PER_METER = 50

# Impacts slower than this (px/s) don't bounce: the body just rests on the floor.
# Without it, gravity re-adds a tiny downward speed every step and the body buzzes forever.
RESTING_SPEED = 20.0

class World:

    """Holds the bodies and moves them forward in time.

        ps.World(width=800, height=600)                         # a box with walls
        ps.World(width=800, height=600, floor='wood')           # wooden floor along the bottom
        ps.World(width=800, height=600, floor=ps.Floor(450, 'ice'))  # floor anywhere you like
    """

    def __init__(self, gravity : Vector2 = None, width : float = None, height : float = None,
                 restitution : float = 0.7, floor : Floor | str | Material = None):
        self.bodies : list[Body] = []

        self.gravity = as_vector(gravity, default=(0, 9.81 * PIXELS_PER_METER))

        # Box the bodies stay inside: x in [0, width], y in [0, height].
        # Leave width/height as None for an infinite world with no walls.
        self.width = width
        self.height = height
        self.restitution = restitution  # walls/ceiling: 1.0 = perfect bounce, 0.0 = no bounce
        # optional Floor with its own position, friction, bounce. A material name like 'ice'
        # is shorthand for a floor of that material along the bottom of the world.
        if floor is not None and not isinstance(floor, Floor):
            if height is None:
                raise ValueError(f"floor={floor!r} needs a height to know where the bottom is. "
                                 f"Give World a height, or use floor=ps.Floor(y, {floor!r}).")
            floor = Floor(height, floor)
        self.floor = floor

    def add_body(self, body : Body):
        self.bodies.append(body)
        return body

    def step(self,dt:float):
        for body in self.bodies:
            body.apply_force(self.gravity * body.mass)
            body.integrate(dt)
            if body.inv_mass != 0:          # static bodies never move, so never need correcting
                if self.floor is not None:
                    self._resolve_floor(body)
                self._resolve_bounds(body)

    def _resolve_floor(self, body : Body):
        """Bounce off the floor and apply Coulomb friction while touching it."""
        floor, pos, vel, r = self.floor, body.position, body.velocity, body.radius

        if pos.y + r < floor.y:                     # not touching the floor
            return
        pos.y = floor.y - r                         # push back onto the floor's surface

        if vel.y <= 0:                              # already moving away from the floor
            return

        # Normal (up/down): bounce, unless it's a slow "resting" contact.
        # Mix the floor's material with the body's (if the body has one)
        restitution = mix_restitution(body.restitution, floor.restitution)
        friction = mix_friction(body.friction, floor.friction)
        rolling_resistance = mix_rolling_resistance(body.rolling_resistance, floor.rolling_resistance)

        e = restitution if vel.y > RESTING_SPEED else 0.0
        normal_impulse = (1 + e) * vel.y * body.mass   # how hard the floor pushes back up
        vel.y = -e * vel.y

        contact = Vector2(0, r)                     # from the center down to the floor
        # A sideways push J at the contact changes slip by J * (1/m + r^2/I):
        # 1/m from moving the center, r^2/I from changing the spin.
        effective_inv_mass = body.inv_mass + r * r * body.inv_inertia
        max_friction = friction * normal_impulse  # friction can never beat mu * (normal push)

        # Rolling resistance: the ball and floor squash slightly, so the floor's push lands a
        # little AHEAD of the contact point. That makes a torque  Crr * N * r  against the spin.
        if body.inv_inertia != 0 and rolling_resistance > 0:
            max_angular_impulse = rolling_resistance * normal_impulse * r

            # Nearly stopped? Compare with the ball's angular momentum about the CONTACT point,
            # L = I*w + m*r*v (friction and gravity can't change it, only rolling resistance can).
            # If this step's budget can remove all of it - and friction can kill what's left of the
            # slip - the ball comes to a full stop. Without this, speed shrinks by 2/3 per step
            # forever and never quite reaches zero.
            slip = body.point_velocity(contact).x
            momentum_about_contact = body.inertia * body.angular_velocity + body.mass * r * vel.x
            if (abs(momentum_about_contact) <= max_angular_impulse
                    and abs(slip) <= max_friction * effective_inv_mass):
                vel.x = 0.0
                body.angular_velocity = 0.0
                return

            # Otherwise slow the spin (never reverse it). Friction below then drags the speed
            # down to match - for a rolling disk this gives a = 2/3 * Crr * g.
            stop_spin = abs(body.angular_velocity) / body.inv_inertia   # impulse that would stop it
            angular_impulse = min(max_angular_impulse, stop_spin)
            body.angular_velocity -= math.copysign(angular_impulse, body.angular_velocity) * body.inv_inertia

        # Tangent (sideways): Coulomb friction acts on the CONTACT POINT, not the center.
        # The bottom of the ball moves at  slip = vx - w*r.  Friction pushes against slip,
        # which slows the ball AND spins it up, until slip = 0 (rolling) - then it stops acting.
        # For a sliding body resting under gravity this gives the textbook deceleration a = mu*g.
        slip = body.point_velocity(contact).x
        friction_impulse = -slip / effective_inv_mass   # impulse that would make slip exactly 0
        friction_impulse = max(-max_friction, min(max_friction, friction_impulse))

        body.apply_impulse(Vector2(friction_impulse, 0), contact)

    def _resolve_bounds(self, body : Body):
        """Keep a circle inside the box: push it back out of any wall, then bounce."""
        pos, vel, r = body.position, body.velocity, body.radius
        e = mix_restitution(body.restitution, self.restitution)

        if self.width is not None:
            if pos.x - r < 0:                       # left wall
                pos.x = r
                if vel.x < 0:                       # only bounce if moving INTO the wall
                    vel.x = -vel.x * e
            elif pos.x + r > self.width:            # right wall
                pos.x = self.width - r
                if vel.x > 0:
                    vel.x = -vel.x * e

        if self.height is not None:
            if pos.y - r < 0:                       # ceiling
                pos.y = r
                if vel.y < 0:
                    vel.y = -vel.y * e
            elif pos.y + r > self.height:           # floor
                pos.y = self.height - r
                if vel.y > 0:
                    vel.y = -vel.y * e
