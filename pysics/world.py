import math

from .vector_math import Vector2, as_vector
from .body import Body
from .floor import Floor
from .segment import Segment
from .spring import Spring
from .joints import Hinge, DistanceJoint, chain_points
from .materials import Material, mix_friction, mix_restitution, mix_rolling_resistance
from .collision import polygon_polygon, polygon_circle, polygon_halfplane, segment_polygon

# Everything in the engine is in SI units: metres, seconds, kilograms (m/s, m/s^2, N ...).
# Only the viewer turns metres into pixels (see ps.show(scale=...)).

# Impacts slower than this (m/s) don't bounce: the body just rests on the floor.
# Without it, gravity re-adds a tiny downward speed every step and the body buzzes forever.
RESTING_SPEED = 0.4

# Overlap (m) that is allowed to stay, so resting contacts don't flicker in and out
SLOP = 0.001
# Below this speed (m/s) a body counts as held still by friction
STILL_SPEED = 2e-8

class World:

    """Holds the bodies and moves them forward in time.

    All values are in SI units: metres, seconds, kg. y points DOWN (like the screen), so
    gravity is (0, +9.81) m/s^2 and a floor at y = 10 is below one at y = 8.

        ps.World(width=16, height=12)                           # a 16 m x 12 m box with walls
        ps.World(width=16, height=12, floor='wood')             # wooden floor along the bottom
        ps.World(width=16, height=12, floor=ps.Floor(9, 'ice')) # floor anywhere you like
        world.add_segment((2, 6), (10, 9), 'ice')               # a sloped ice ramp
        world.add_spring(ball, (8, 1), stiffness=40)            # hang a ball from a spring
        world.add_hinge(door, (5, 2))                           # pin a body to the world
    """

    def __init__(self, gravity : Vector2 = None, width : float = None, height : float = None,
                 restitution : float = 0.7, floor : Floor | str | Material = None,
                 friction : float = 0.3, iterations : int = 6, joint_iterations : int = 20):
        self.bodies : list[Body] = []
        self.segments : list[Segment] = []
        self.springs : list[Spring] = []
        self.joints : list[Hinge | DistanceJoint] = []

        # Ball-vs-ball defaults, used when neither body has a material
        self.friction = friction
        # How many times per step all contacts are re-solved. A ball in a pile is pushed by
        # its neighbours, which are pushed by theirs... more passes let that settle.
        self.iterations = iterations
        # Velocity passes for joints (cheap; long chains need many for the pull to travel along)
        self.joint_iterations = joint_iterations

        self.gravity = as_vector(gravity, default=(0, 9.81))      # m/s^2

        # Box the bodies stay inside: x in [0, width], y in [0, height] (metres).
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

            world.add_segment((2, 6), (10, 9), 'ice', thickness=0.12)
            world.add_segment(ps.Segment((2, 6), (10, 9)))
        """
        segment = start if isinstance(start, Segment) else Segment(start, end, material, **options)
        self.segments.append(segment)
        return segment

    def add_spring(self, a, b=None, stiffness : float = 50.0, *, damping : float = 0.0,
                   length : float = None, anchor_a = None, anchor_b = None, color = None,
                   coils : int = 8, width : float = 0.2) -> Spring:
        """Connect two bodies, or a body and a fixed point (x, y), with a spring.

            world.add_spring(ball, (8, 1), stiffness=40)             # hang a ball from a point
            world.add_spring(a, b, stiffness=200, damping=2)         # between two bodies
            world.add_spring(box, (8, 1), anchor_a=(0.4, -0.2))      # attached at a corner

        stiffness in N/m, damping in N*s/m, length (rest length) in m - default: the distance
        between the ends right now. See ps.Spring for all the options.
        """
        if isinstance(a, Spring):
            spring = a
        else:
            spring = Spring(a, b, stiffness, damping=damping, length=length, anchor_a=anchor_a,
                            anchor_b=anchor_b, color=color, coils=coils, width=width)
        for end in (spring.a, spring.b):
            if isinstance(end, Body) and not any(end is body for body in self.bodies):
                raise ValueError("Add the body to the world (world.add_body) before attaching "
                                 "a spring to it")
        self.springs.append(spring)
        return spring

    def _add_joint(self, joint):
        for body in joint.bodies():
            if not any(body is b for b in self.bodies):
                raise ValueError("Add the body to the world (world.add_body) before joining it")
        self.joints.append(joint)
        return joint

    def add_hinge(self, a, b=None, point=None, *, collide : bool = False, color = None) -> Hinge:
        """Pin bodies together at a point. They can still turn about it, like a door on a hinge.

            world.add_hinge(door, (5, 2))              # pin a body to the world at (5, 2)
            world.add_hinge(arm1, arm2, (6, 3))        # pin two bodies together at (6, 3)

        collide=True lets the two joined bodies still bump into each other.
        """
        if not isinstance(b, Body) and b is not None:
            if point is not None:
                raise TypeError("add_hinge(body, point) or add_hinge(body1, body2, point)")
            b, point = None, b                         # add_hinge(body, (x, y))
        if point is None:
            raise TypeError("add_hinge needs the point where the pin goes, e.g. add_hinge(door, (5, 2))")
        return self._add_joint(Hinge(a, b, point, collide=collide, color=color))

    def add_rod(self, a, b, length : float = None, *, anchor_a = None, anchor_b = None,
                collide : bool = False, color = None, thickness : float = None) -> DistanceJoint:
        """A rigid, weightless rod: keeps two bodies (or a body and a point) a fixed distance apart.

            world.add_rod(ball, (8, 1))                      # a pendulum: ball on a rod from (8, 1)
            world.add_rod(a, b, anchor_a=(0.5, 0))           # attached at a point on the body

        length defaults to the distance right now. Unlike a very stiff spring, it can't explode.
        """
        return self._add_joint(DistanceJoint(a, b, length, anchor_a=anchor_a, anchor_b=anchor_b,
                                             collide=collide, color=color, thickness=thickness))

    def add_rope(self, a, b, length : float = None, *, anchor_a = None, anchor_b = None,
                 collide : bool = False, color = None, thickness : float = None) -> DistanceJoint:
        """A rope: the ends can't get further apart than `length`, but it goes slack when closer.

            world.add_rope(ball, (8, 1), length=3)
        """
        return self._add_joint(DistanceJoint(a, b, length, rope=True, anchor_a=anchor_a,
                                             anchor_b=anchor_b, collide=collide, color=color,
                                             thickness=thickness))

    def add_chain(self, start, end, links : int = 10, *, length : float = None,
                  width : float = 0.1, attach_start : bool = True, attach_end : bool = True,
                  fmt : str = None, **options) -> list[Body]:
        """A chain of `links` thin boxes from `start` to `end`, hinged together at their ends.

            world.add_chain((2, 1), (10, 1), links=16, length=10)    # hangs between two points
            world.add_chain((8, 1), (8, 5), links=8, attach_end=False)   # hangs from (8, 1), free end

        start, end - fixed points (x, y), or bodies (the chain is pinned at their centers)
        length     - total length in m. Longer than the gap: the chain starts out sagging.
                     Default: the distance between start and end (a straight chain)
        attach_start / attach_end - False leaves that end of the chain free
        width      - thickness of the links (m). fmt and other options (material, color ...)
                     go to every link, like ps.Box.
        Returns the list of links.
        """
        from .shapes import Box
        if links < 1:
            raise ValueError("A chain needs at least 1 link")
        p0 = start.position if isinstance(start, Body) else as_vector(start)
        p1 = end.position if isinstance(end, Body) else as_vector(end)
        total = (p1 - p0).length() if length is None else length
        if total <= 0:
            raise ValueError("A chain needs two different end points (or a length)")
        points = chain_points(p0, p1, total, links)
        made = []
        for q0, q1 in zip(points, points[1:]):
            d = q1 - q0
            link = Box((q0 + q1) / 2, d.length(), width, fmt,
                       angle=math.atan2(d.y, d.x), **options)
            made.append(self.add_body(link))
        for left, right, point in zip(made, made[1:], points[1:-1]):
            self.add_hinge(left, right, point)
        if attach_start:
            self.add_hinge(made[0], start if isinstance(start, Body) else None, points[0])
        if attach_end:
            self.add_hinge(made[-1], end if isinstance(end, Body) else None, points[-1])
        return made

    def add_polyline(self, points, material=None, *, closed=False, **options) -> list[Segment]:
        """Connected segments through a list of points - for stairs, funnels, bowls, tracks.

            world.add_polyline([(2, 2), (6, 8), (10, 8), (14, 2)], 'wood')
            world.add_polyline(points, 'steel', closed=True)    # a fixed outline of any shape
        """
        points = list(points)
        if len(points) < 2:
            raise ValueError("add_polyline needs at least 2 points")
        if closed and tuple(points[0]) != tuple(points[-1]):
            points.append(points[0])
        return [self.add_segment(a, b, material, **options) for a, b in zip(points, points[1:])]

    def step(self,dt:float):
        self._dt = dt   # the surface solver needs it to undo creep (see _resolve_surface)
        # Polygon contacts: normal push and friction used so far this step, per touching pair
        # (friction may total at most mu * normal push - see _solve_contacts)
        self._contact_budget = {}
        self._creep = {}                # polygon creep fix: speed along each surface at first touch

        # 1. Forces, then move everything. Springs pull with the positions at the START of the
        #    step, so both ends of a spring see the same stretch.
        for spring in self.springs:
            spring.apply()
        if not self.joints:
            for body in self.bodies:
                body.apply_force(self.gravity * body.mass)
                body.integrate(dt)
        else:
            # With joints: update velocities, let the joints fix them (so a hanging chain
            # doesn't first fall a little every step), and only then move. Like Box2D.
            # See joints._Joint for the two velocity phases.
            for joint in self.joints:
                joint.prepare(turn=True)
            for _ in range(self.joint_iterations):
                for joint in self.joints:
                    joint.solve_velocity()
            for body in self.bodies:
                body.apply_force(self.gravity * body.mass)
                body.integrate_velocity(dt)
            for joint in self.joints:
                joint.warm_start()
                joint.prepare()
            for _ in range(self.joint_iterations):
                for joint in self.joints:
                    joint.solve_velocity()
            for joint in self.joints:
                joint.remember_shape()
            for body in self.bodies:
                body.integrate_position(dt)

        # 2. Find pairs of bodies that might be touching (checked once per step)
        pairs = self._find_pairs()
        joints = self.joints
        dynamic = [body for body in self.bodies if body.inv_mass != 0]  # static bodies never need correcting

        # 3. Solve all contacts, several passes. Each pass fixes overlaps a bit and the effects
        #    travel through piles: the top ball pushes the middle one, which pushes the bottom one
        #    into the floor, which pushes back up...
        for _ in range(self.iterations):
            for joint in joints:                    # joints first, contacts last: nothing may
                joint.solve_position()              # end a pass sunk into the floor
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
        # bodies joined by a hinge or rod don't collide (chain links would jam at their pins)
        joined = set()
        for joint in self.joints:
            if not joint.collide and isinstance(joint.a, Body) and isinstance(joint.b, Body):
                joined.add((id(joint.a), id(joint.b)))
                joined.add((id(joint.b), id(joint.a)))
        margin = 0.02  # m - include pairs that are about to touch, so later passes can catch them
        for i in range(len(bodies)):
            a = bodies[i]
            ax, ay, ar = a.position.x, a.position.y, a.radius
            for j in range(i + 1, len(bodies)):
                b = bodies[j]
                if a.inv_mass == 0 and b.inv_mass == 0:
                    continue                            # two static bodies can't affect each other
                if joined and (id(a), id(b)) in joined:
                    continue
                dx, dy = b.position.x - ax, b.position.y - ay
                reach = ar + b.radius + margin
                if dx * dx + dy * dy < reach * reach:   # compare squared distances: no sqrt needed
                    pairs.append((a, b))
        return pairs

    def _resolve_pair(self, a : Body, b : Body):
        if a.vertices is None and b.vertices is None:
            self._resolve_circles(a, b)
            return
        # At least one polygon: find the contact points, then use the general solver
        if a.vertices is not None and b.vertices is not None:
            corners_a, normals_a = a.world_shape()
            corners_b, normals_b = b.world_shape()
            manifold = polygon_polygon(corners_a, corners_b, normals_a, normals_b)
        elif a.vertices is not None:
            corners, normals = a.world_shape()
            manifold = polygon_circle(corners, b.position, b.radius, normals)
        else:
            corners, normals = b.world_shape()
            manifold = polygon_circle(corners, a.position, a.radius, normals)
            if manifold is not None:
                manifold = (-manifold[0], manifold[1])      # make it point from a to b
        if manifold is None:
            return
        restitution = _mix_pair(a.restitution, b.restitution, mix_restitution, self.restitution)
        friction = _mix_pair(a.friction, b.friction, mix_friction, self.friction)
        self._solve_contacts(a, b, manifold[0], manifold[1], restitution, friction, (id(a), id(b)))

    def _resolve_circles(self, a : Body, b : Body):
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
        correction = normal * (max(penetration - SLOP, 0.0) * 0.8 / total_inv_mass)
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
        if slide_speed < 2e-11:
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
        if body.vertices is not None:
            if body.position.y + body.radius < self.floor.y:
                return                              # even the farthest corner can't reach it
            up = Vector2(0, -1)
            contacts = polygon_halfplane(body.world_vertices(), up, -self.floor.y)
            self._resolve_polygon_surface(body, up, contacts, self.floor)
            return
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
        if body.vertices is not None:               # polygon: exact test against the thick line
            if getattr(segment, "_corners", None) is None:     # segments never move: compute once
                segment._corners = segment_polygon(segment.start, segment.end, segment.thickness)
            corners, normals = body.world_shape()
            manifold = polygon_polygon(segment._corners, corners, None, normals)
            if manifold is not None:
                self._resolve_polygon_surface(body, manifold[0], manifold[1], segment)
            return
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
        penetration - how far the body has sunk into the surface (m)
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
        if abs(body.velocity.dot(tangent)) < STILL_SPEED and abs(body.angular_velocity) < 1e-6:
            self._undo_creep(body, tangent, along_before)

    def _undo_creep(self, body : Body, tangent : Vector2, along_before : float):
        """A body that friction holds still shouldn't move at all - but it already did, a tiny bit.

        Each step `integrate` first moves bodies, THEN contacts are solved. On a slope, gravity
        gives a resting body a small speed down the slope, it moves by speed*dt, and only then
        does friction cancel the speed. That's  g*sin(angle)*dt^2  per step - invisible once,
        but a box on a ramp would creep almost a metre a minute. So when friction holds a body, we take
        back this step's slide along the surface too.
        """
        body.position = body.position - tangent * (along_before * self._dt)

    def _resolve_bounds(self, body : Body):
        """Keep a circle inside the box: push it back out of any wall, then bounce."""
        pos, vel, r = body.position, body.velocity, body.radius
        e = mix_restitution(body.restitution, self.restitution)
        if body.vertices is not None:
            self._resolve_polygon_bounds(body, e)
            return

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


    def _resolve_polygon_bounds(self, body : Body, e : float):
        """Polygon vs the four walls. Walls are frictionless, as they are for circles."""
        pos, r = body.position, body.radius
        walls = []          # (normal pointing into the world, offset)
        if self.width is not None:
            if pos.x - r < 0:
                walls.append((Vector2(1, 0), 0.0))
            if pos.x + r > self.width:
                walls.append((Vector2(-1, 0), -self.width))
        if self.height is not None:
            if pos.y - r < 0:
                walls.append((Vector2(0, 1), 0.0))
            if pos.y + r > self.height:
                walls.append((Vector2(0, -1), -self.height))
        for normal, offset in walls:
            contacts = polygon_halfplane(body.world_vertices(), normal, offset)
            if contacts:
                self._solve_contacts(None, body, normal, contacts, e, 0.0, None)

    def _resolve_polygon_surface(self, body : Body, normal : Vector2, contacts, surface):
        """A polygon touching a fixed surface (floor or segment). `normal` points towards the body."""
        if not contacts:
            return
        restitution = mix_restitution(body.restitution, surface.restitution)
        friction = mix_friction(body.friction, surface.friction)
        tangent = normal.perp()
        key = (id(surface), id(body))
        # Same creep fix as for circles. The speed along the surface is remembered from the
        # first pass of this step: a box only ends up exactly still after a few passes.
        creep = self._creep.setdefault(key, [body.velocity.dot(tangent), False])
        self._solve_contacts(None, body, normal, contacts, restitution, friction, key)
        if (not creep[1] and abs(body.velocity.dot(tangent)) < STILL_SPEED
                and abs(body.angular_velocity) < 1e-6):
            self._undo_creep(body, tangent, creep[0])
            creep[1] = True                         # only once per step

    def _solve_contacts(self, a, b, normal : Vector2, contacts, restitution : float, friction : float,
                        key):
        """General contact solver for shapes that touch at 1 or 2 points.

        a, b     - the two bodies, or None for an immovable surface (floor, segment, wall)
        normal   - unit vector from a towards b
        contacts - [(point, penetration), ...] in world coordinates
        key      - identifies this touching pair within the step (for the friction budget)

        Same idea as for circles - push apart, bounce, friction - but the contact points are
        not in line with the centers, so every push also turns the bodies:
        a push J at offset r changes the spin by (r x J) / I.
        """
        inv_ma = a.inv_mass if a else 0.0
        inv_mb = b.inv_mass if b else 0.0
        inv_ia = a.inv_inertia if a else 0.0
        inv_ib = b.inv_inertia if b else 0.0
        total_inv_mass = inv_ma + inv_mb
        if total_inv_mass == 0:
            return

        # 1. Push apart by the deepest overlap (keep a tiny slop so resting contacts stay put)
        deepest = max(depth for _, depth in contacts)
        correction = normal * (max(deepest - SLOP, 0.0) * 0.8 / total_inv_mass)
        if a:
            a.position = a.position - correction * inv_ma
        if b:
            b.position = b.position + correction * inv_mb

        # Offsets from each center to each contact point, and how fast the surfaces approach there
        zero = Vector2(0, 0)
        ra = [(p - a.position) if a else zero for p, _ in contacts]
        rb = [(p - b.position) if b else zero for p, _ in contacts]

        def relative_velocity(i):
            vb = b.point_velocity(rb[i]) if b else zero
            va = a.point_velocity(ra[i]) if a else zero
            return vb - va

        approach = [relative_velocity(i).dot(normal) for i in range(len(contacts))]
        if min(approach) >= 0:
            return                                  # separating everywhere - nothing to do

        # 2. Normal impulses. Target speed after the hit: bounce back at e * approach speed,
        #    or just stop (0) for slow, resting contacts.
        #    A corner that isn't touching yet (negative depth, see collision.CONTACT_MARGIN) may
        #    still move in, just not further than its gap within this step.
        touching = [v for v, (_, depth) in zip(approach, contacts) if depth >= 0]
        e = restitution if touching and -min(touching) > RESTING_SPEED else 0.0
        targets = [-e * min(v, 0.0) if depth >= 0 else depth / self._dt
                   for v, (_, depth) in zip(approach, contacts)]
        # K[i][j]: how much a unit push at contact j changes the approach speed at contact i
        rna = [r.cross(normal) for r in ra]
        rnb = [r.cross(normal) for r in rb]

        def k(i, j):
            return total_inv_mass + rna[i] * rna[j] * inv_ia + rnb[i] * rnb[j] * inv_ib

        impulses = _solve_normal_impulses(approach, targets, k)
        for i, j in enumerate(impulses):
            if j > 0:
                if a:
                    a.apply_impulse(normal * -j, ra[i])
                if b:
                    b.apply_impulse(normal * j, rb[i])

        # 3. Friction at each point, against sliding. Coulomb: the total friction this step can't
        #    exceed mu * (total normal push this step). The budget is shared by all solver passes:
        #    the first pass does most of the work, later passes clean up the small slip that the
        #    tilt corrections bring back (without it, a box on a slope slowly creeps downhill).
        if friction <= 0 or key is None:
            return
        used = self._contact_budget.setdefault(key, [0.0, 0.0])    # [normal push, friction]
        used[0] += sum(impulses)
        for i in range(len(contacts)):
            budget = friction * used[0] - used[1]
            if budget <= 0:
                break
            relative = relative_velocity(i)
            sliding = relative - normal * relative.dot(normal)
            slide_speed = sliding.length()
            if slide_speed < 2e-11:
                continue
            tangent = sliding / slide_speed
            rta, rtb = ra[i].cross(tangent), rb[i].cross(tangent)
            kt = total_inv_mass + rta * rta * inv_ia + rtb * rtb * inv_ib
            jt = min(slide_speed / kt, budget)
            used[1] += jt
            if a:
                a.apply_impulse(tangent * jt, ra[i])
            if b:
                b.apply_impulse(tangent * -jt, rb[i])


def _solve_normal_impulses(approach, targets, k):
    """Pushes (>= 0) that bring each contact's approach speed to its target.

    With two contacts - a box lying flat - solving them one after the other makes the box
    spin (the first push tilts it before the second is computed). Instead solve both at once,
    like Box2D's block solver: try "both push", then "only one pushes", and keep the first
    answer where no push is negative and no point is left moving into the surface.
    """
    n = len(approach)
    if n == 1:
        return [max((targets[0] - approach[0]) / k(0, 0), 0.0)]

    v1, v2 = approach
    t1, t2 = targets
    k11, k12, k22 = k(0, 0), k(0, 1), k(1, 1)
    det = k11 * k22 - k12 * k12
    if k11 * k11 < 1000 * det:                     # well-conditioned: points not on top of each other
        x1 = (k22 * (t1 - v1) - k12 * (t2 - v2)) / det
        x2 = (k11 * (t2 - v2) - k12 * (t1 - v1)) / det
        if x1 >= 0 and x2 >= 0:
            return [x1, x2]                        # both push
    x1 = (t1 - v1) / k11
    if x1 >= 0 and v2 + k12 * x1 >= t2 - 2e-11:
        return [x1, 0.0]                           # only the first pushes; the second lifts off
    x2 = (t2 - v2) / k22
    if x2 >= 0 and v1 + k12 * x2 >= t1 - 2e-11:
        return [0.0, x2]
    if v1 >= t1 and v2 >= t2:
        return [0.0, 0.0]
    # Shouldn't happen - fall back to one at a time
    x1 = max((t1 - v1) / k11, 0.0)
    x2 = max((t2 - v2 - k12 * x1) / k22, 0.0)
    return [x1, x2]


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
