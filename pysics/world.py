import math

from .vector_math import Vector2, as_vector
from .body import Body
from .floor import Floor
from .segment import Segment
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
        world.add_segment((100, 300), (500, 450), 'ice')        # a sloped ice ramp
    """

    def __init__(self, gravity : Vector2 = None, width : float = None, height : float = None,
                 restitution : float = 0.7, floor : Floor | str | Material = None,
                 friction : float = 0.3, iterations : int = 6):
        self.bodies : list[Body] = []
        self.segments : list[Segment] = []

        # Ball-vs-ball defaults, used when neither body has a material
        self.friction = friction
        # How many times per step all contacts are re-solved. A ball in a pile is pushed by
        # its neighbours, which are pushed by theirs... more passes let that settle.
        self.iterations = iterations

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

    def add_segment(self, start, end=None, material=None, **options) -> Segment:
        """Add a static wall/ramp. Takes the same arguments as ps.Segment, or a ready-made one:

            world.add_segment((100, 300), (500, 450), 'ice', thickness=6)
            world.add_segment(ps.Segment((100, 300), (500, 450)))
        """
        segment = start if isinstance(start, Segment) else Segment(start, end, material, **options)
        self.segments.append(segment)
        return segment

    def add_polyline(self, points, material=None, **options) -> list[Segment]:
        """Connected segments through a list of points - for stairs, funnels, bowls, tracks.

            world.add_polyline([(100, 100), (300, 400), (500, 400), (700, 100)], 'wood')
        """
        points = list(points)
        if len(points) < 2:
            raise ValueError("add_polyline needs at least 2 points")
        return [self.add_segment(a, b, material, **options) for a, b in zip(points, points[1:])]

    def step(self,dt:float):
        self._dt = dt   # the surface solver needs it to undo creep (see _resolve_surface)

        # 1. Move everything
        for body in self.bodies:
            body.apply_force(self.gravity * body.mass)
            body.integrate(dt)

        # 2. Find pairs of bodies that might be touching (checked once per step)
        pairs = self._find_pairs()
        dynamic = [body for body in self.bodies if body.inv_mass != 0]  # static bodies never need correcting

        # 3. Solve all contacts, several passes. Each pass fixes overlaps a bit and the effects
        #    travel through piles: the top ball pushes the middle one, which pushes the bottom one
        #    into the floor, which pushes back up...
        for _ in range(self.iterations):
            for a, b in pairs:
                self._resolve_pair(a, b)
            for body in dynamic:
                for segment in self.segments:
                    self._resolve_segment(body, segment)
                if self.floor is not None:
                    self._resolve_floor(body)
                self._resolve_bounds(body)

    def _find_pairs(self) -> list[tuple[Body, Body]]:
        """Every pair of bodies that overlaps (or nearly does). Simple O(n^2) check -
        fine for a few hundred bodies; a grid or sweep would be the next upgrade."""
        pairs = []
        bodies = self.bodies
        margin = 1.0   # px - include pairs that are about to touch, so later passes can catch them
        for i in range(len(bodies)):
            a = bodies[i]
            ax, ay, ar = a.position.x, a.position.y, a.radius
            for j in range(i + 1, len(bodies)):
                b = bodies[j]
                if a.inv_mass == 0 and b.inv_mass == 0:
                    continue                            # two static bodies can't affect each other
                dx, dy = b.position.x - ax, b.position.y - ay
                reach = ar + b.radius + margin
                if dx * dx + dy * dy < reach * reach:   # compare squared distances: no sqrt needed
                    pairs.append((a, b))
        return pairs

    def _resolve_pair(self, a : Body, b : Body):
        """Collision between two circles: push apart, bounce, and apply friction."""
        delta = b.position - a.position
        dist_sq = delta.length_sq()
        radii = a.radius + b.radius
        if dist_sq >= radii * radii:
            return                                      # not touching (anymore)

        dist = math.sqrt(dist_sq)
        # Collision normal: unit vector from a's center towards b's
        normal = delta / dist if dist > 1e-9 else Vector2(0, -1)   # exactly on top: push b up
        penetration = radii - dist
        total_inv_mass = a.inv_mass + b.inv_mass

        # Position fix: move them apart along the normal. Light bodies move more, static ones not
        # at all. Leave a tiny overlap (slop) so resting contacts don't flicker in and out.
        slop, percent = 0.05, 0.8
        correction = normal * (max(penetration - slop, 0.0) * percent / total_inv_mass)
        a.position = a.position - correction * a.inv_mass
        b.position = b.position + correction * b.inv_mass

        # Contact point, as offsets from each center
        contact_a = normal * a.radius
        contact_b = normal * -b.radius

        # How fast are the two surfaces approaching at the contact point?
        relative = b.point_velocity(contact_b) - a.point_velocity(contact_a)
        approach = relative.dot(normal)
        if approach >= 0:
            return                                      # already separating - no impulse needed

        # Mix the two materials (falls back to the world's defaults for bodies without one)
        restitution = _mix_pair(a.restitution, b.restitution, mix_restitution, self.restitution)
        friction = _mix_pair(a.friction, b.friction, mix_friction, self.friction)
        e = restitution if -approach > RESTING_SPEED else 0.0

        # Normal impulse: the classic collision formula  j = -(1+e) * v_approach / (1/ma + 1/mb).
        # (For circles the contact offset is parallel to the normal, so spin doesn't enter here.)
        j = -(1 + e) * approach / total_inv_mass
        a.apply_impulse(normal * -j, contact_a)
        b.apply_impulse(normal * j, contact_b)

        # Friction impulse: against the sideways sliding of the two surfaces, at most mu * j.
        # Unlike the normal impulse this one is off-center, so it changes spin - that's what
        # makes glancing hits spin the balls.
        relative = b.point_velocity(contact_b) - a.point_velocity(contact_a)
        tangent = relative - normal * relative.dot(normal)
        slide_speed = tangent.length()
        if slide_speed < 1e-9:
            return
        tangent = tangent / slide_speed
        # A push J along the tangent changes the sliding speed by J * (this):
        effective_inv_mass = (total_inv_mass + a.radius ** 2 * a.inv_inertia
                              + b.radius ** 2 * b.inv_inertia)
        jt = min(slide_speed / effective_inv_mass, friction * j)   # Coulomb limit
        a.apply_impulse(tangent * jt, contact_a)
        b.apply_impulse(tangent * -jt, contact_b)

    def _resolve_floor(self, body : Body):
        """The floor is just a flat surface whose normal points straight up."""
        penetration = body.position.y + body.radius - self.floor.y
        if penetration < 0:                         # not touching the floor
            return
        self._resolve_surface(body, Vector2(0, -1), penetration, self.floor)

    def _resolve_segment(self, body : Body, segment : Segment):
        """Circle vs segment: find the nearest point on the segment, and if the circle reaches
        it, treat that spot as a flat surface facing the circle."""
        closest = segment.closest_point(body.position)
        offset = body.position - closest
        dist_sq = offset.length_sq()
        reach = body.radius + segment.thickness / 2
        if dist_sq >= reach * reach:
            return                                  # not touching
        dist = math.sqrt(dist_sq)
        if dist > 1e-9:
            normal = offset / dist                  # from the segment towards the ball's center
        else:                                       # center exactly on the line: pick a side
            normal = (segment.end - segment.start).perp().normalized()
        self._resolve_surface(body, normal, reach - dist, segment)

    def _resolve_surface(self, body : Body, normal : Vector2, penetration : float, surface):
        """A body touching a static flat surface (floor, segment, ...): push it out, bounce,
        and apply rolling resistance and friction.

        normal      - unit vector pointing out of the surface, towards the body's center
        penetration - how far the body has sunk into the surface (px)
        surface     - anything with friction, restitution and rolling_resistance
        """
        r = body.radius
        body.position = body.position + normal * penetration   # push back onto the surface

        # Speed along the normal: negative = moving into the surface
        normal_speed = body.velocity.dot(normal)
        if normal_speed >= 0:                       # already moving away from the surface
            return
        approach = -normal_speed

        # Mix the surface's material with the body's (if the body has one)
        restitution = mix_restitution(body.restitution, surface.restitution)
        friction = mix_friction(body.friction, surface.friction)
        rolling_resistance = mix_rolling_resistance(body.rolling_resistance, surface.rolling_resistance)

        # Normal: bounce, unless it's a slow "resting" contact.
        e = restitution if approach > RESTING_SPEED else 0.0
        normal_impulse = (1 + e) * approach * body.mass        # how hard the surface pushes back
        body.velocity = body.velocity + normal * ((1 + e) * approach)

        contact = normal * -r                       # from the center to the touching point
        # Direction along the surface. For the floor (normal pointing up) this is +x, to the right.
        tangent = normal.perp()
        # Speed along the surface when we got here - includes the slide gravity added this step
        along_before = body.velocity.dot(tangent)
        # A push J along the surface at the contact changes slip by J * (1/m + r^2/I):
        # 1/m from moving the center, r^2/I from changing the spin.
        effective_inv_mass = body.inv_mass + r * r * body.inv_inertia
        max_friction = friction * normal_impulse    # friction can never beat mu * (normal push)

        # Rolling resistance: the ball and surface squash slightly, so the push lands a
        # little AHEAD of the contact point. That makes a torque  Crr * N * r  against the spin.
        if body.inv_inertia != 0 and rolling_resistance > 0:
            max_angular_impulse = rolling_resistance * normal_impulse * r

            # Nearly stopped? Compare with the ball's angular momentum about the CONTACT point,
            # L = I*w + m*r*v (friction and gravity can't change it, only rolling resistance can).
            # If this step's budget can remove all of it - and friction can kill what's left of the
            # slip - the ball comes to a full stop. Without this, speed shrinks by 2/3 per step
            # forever and never quite reaches zero.
            along = body.velocity.dot(tangent)
            slip = body.point_velocity(contact).dot(tangent)
            momentum_about_contact = body.inertia * body.angular_velocity + body.mass * r * along
            if (abs(momentum_about_contact) <= max_angular_impulse
                    and abs(slip) <= max_friction * effective_inv_mass):
                body.velocity = body.velocity - tangent * along    # stop moving along the surface
                body.angular_velocity = 0.0
                self._undo_creep(body, tangent, along_before)
                return

            # Otherwise slow the spin (never reverse it). Friction below then drags the speed
            # down to match - for a rolling disk this gives a = 2/3 * Crr * g.
            stop_spin = abs(body.angular_velocity) / body.inv_inertia   # impulse that would stop it
            angular_impulse = min(max_angular_impulse, stop_spin)
            body.angular_velocity -= math.copysign(angular_impulse, body.angular_velocity) * body.inv_inertia

        # Friction acts on the CONTACT POINT, not the center. The touching point slides at
        # slip = v_along - w*r. Friction pushes against slip, which slows the ball AND spins it
        # up, until slip = 0 (rolling) - then it stops acting.
        # For a sliding body resting on a flat floor this gives the textbook a = mu*g.
        slip = body.point_velocity(contact).dot(tangent)
        friction_impulse = -slip / effective_inv_mass   # impulse that would make slip exactly 0
        friction_impulse = max(-max_friction, min(max_friction, friction_impulse))

        body.apply_impulse(tangent * friction_impulse, contact)

        # Held completely still by friction? (not sliding, not rolling)
        if abs(body.velocity.dot(tangent)) < 1e-6 and abs(body.angular_velocity) < 1e-6:
            self._undo_creep(body, tangent, along_before)

    def _undo_creep(self, body : Body, tangent : Vector2, along_before : float):
        """A body that friction holds still shouldn't move at all - but it already did, a tiny bit.

        Each step `integrate` first moves bodies, THEN contacts are solved. On a slope, gravity
        gives a resting body a small speed down the slope, it moves by speed*dt, and only then
        does friction cancel the speed. That's  g*sin(angle)*dt^2  per step - invisible once,
        but a box on a ramp would creep ~40 px a minute. So when friction holds a body, we take
        back this step's slide along the surface too.
        """
        body.position = body.position - tangent * (along_before * self._dt)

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


def _mix_pair(a, b, mix, default):
    """Combine two bodies' material values. Missing on one side -> use the other's;
    missing on both -> use the world's default."""
    if a is None and b is None:
        return default
    if a is None:
        return b
    if b is None:
        return a
    return mix(a, b)
