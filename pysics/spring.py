"""Springs: Hooke's law with damping, between two bodies or a body and a fixed point.

    world.add_spring(ball, (8, 1), stiffness=40)               # hang a ball from a fixed point
    world.add_spring(a, b, stiffness=200, damping=2)           # connect two bodies
    world.add_spring(box, (8, 1), anchor_a=(0.4, -0.2))        # attach at a corner of the box

All in SI units: stiffness in N/m, damping in N*s/m, lengths in metres.
"""

import math

from .vector_math import Vector2, as_vector
from .colors import to_rgb
from .body import Body
from .shapes import rotate

DEFAULT_COLOR = (200, 200, 215)


class Spring:
    """A spring between `a` and `b`. Each end is a ps.Body or a fixed point (x, y).

    stiffness - k in N/m. The pull is  F = k * (length now - rest length)  (Hooke's law).
    damping   - c in N*s/m. Adds  c * (how fast the ends move apart)  against the motion,
                so a bouncing spring settles. 0 = bounces forever.
    length    - rest length in metres. Default: the distance between the ends right now.
    anchor_a, anchor_b - where the spring is attached, as an offset from the body's center,
                in the body's own frame (it turns with the body). Default: the center.
    color, coils, width - only for drawing.

    Very stiff springs can become unstable: the body would vibrate faster than the time step
    (1/120 s) can follow, and it shoots off. Keep  stiffness / mass  below about 10,000.
    A spring on the tip of a light, thin plank also makes it spin back and forth fast - keep
    stiffness * (anchor distance)^2 / (moment of inertia)  below about 10,000 too.
    If something explodes: lower the stiffness, or make the body heavier.
    """

    def __init__(self, a, b, stiffness : float = 50.0, *, damping : float = 0.0,
                 length : float = None, anchor_a = None, anchor_b = None,
                 color = None, coils : int = 8, width : float = 0.2):
        if stiffness < 0 or damping < 0:
            raise ValueError(f"stiffness and damping can't be negative, got {stiffness} and {damping}")
        if not isinstance(a, Body) and not isinstance(b, Body):
            raise ValueError("A spring needs a body on at least one end - "
                             "between two fixed points it would never do anything")
        self.a = a if isinstance(a, Body) else as_vector(a)
        self.b = b if isinstance(b, Body) else as_vector(b)
        self.anchor_a = as_vector(anchor_a)
        self.anchor_b = as_vector(anchor_b)
        self.stiffness = stiffness
        self.damping = damping
        pa, pb = self.end_points()
        self.length = (pb - pa).length() if length is None else length
        if self.length < 0:
            raise ValueError(f"length can't be negative, got {length}")
        self.color = to_rgb(color if color is not None else DEFAULT_COLOR)
        self.coils = coils
        self.width = width

    def _end(self, end, anchor):
        """(point in the world, offset from the body's center, body or None)."""
        if isinstance(end, Body):
            offset = rotate(anchor, math.cos(end.angle), math.sin(end.angle))
            return end.position + offset, offset, end
        return end + anchor, None, None

    def end_points(self) -> tuple[Vector2, Vector2]:
        """Where the two ends of the spring are right now."""
        return self._end(self.a, self.anchor_a)[0], self._end(self.b, self.anchor_b)[0]

    def current_length(self) -> float:
        pa, pb = self.end_points()
        return (pb - pa).length()

    @property
    def energy(self) -> float:
        """Elastic energy stored in the spring: 1/2 k x^2 (joules)."""
        return 0.5 * self.stiffness * (self.current_length() - self.length) ** 2

    def apply(self):
        """Add this spring's force to both bodies (World.step calls this every step)."""
        pa, ra, a = self._end(self.a, self.anchor_a)
        pb, rb, b = self._end(self.b, self.anchor_b)
        d = pb - pa
        dist = d.length()
        if dist < 1e-12:
            return                          # ends on top of each other: no direction to pull in
        n = d / dist                        # unit vector from a's end towards b's end
        pull = self.stiffness * (dist - self.length)    # > 0 stretched (pulls the ends together)
        if self.damping:
            va = a.point_velocity(ra) if a else Vector2()
            vb = b.point_velocity(rb) if b else Vector2()
            pull += self.damping * (vb - va).dot(n)     # moving apart -> pull harder, and back
        force = n * pull                    # on a, towards b; b gets the opposite (Newton's 3rd law)
        # Attached off-center, the force also turns the body: torque = r x F
        if a:
            a.apply_force(force)
            a.apply_torque(ra.cross(force))
        if b:
            b.apply_force(-force)
            b.apply_torque(rb.cross(-force))
