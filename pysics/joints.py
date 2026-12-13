"""Joints: hinges, rods and ropes - rigid connections, solved as constraints.

    world.add_hinge(door, (5, 2))                 # pin a body to the world: it swings around (5, 2)
    world.add_hinge(arm1, arm2, (6, 3))           # pin two bodies together at a point
    world.add_rod(ball, (8, 1))                   # keep a fixed distance: a rigid, weightless rod
    world.add_rope(ball, (8, 1), length=3)        # at most 3 m apart: goes slack when closer
    world.add_chain((2, 1), (10, 1), links=16)    # a chain of hinged links

A spring pulls with a force, so a very stiff one becomes unstable. A joint is different: in every
solver pass it moves the two bodies back together and removes any velocity that would pull them
apart (an impulse, like a collision). So it stays rigid however heavy the load.
"""

import math

from .vector_math import Vector2, as_vector
from .colors import to_rgb
from .body import Body
from .shapes import rotate

DEFAULT_COLOR = (225, 225, 235)


# Position correction per solver pass: fix this fraction of the error, and move a body at most
# this far (m) in one pass. Correcting everything at once overshoots when a heavy body hangs on
# light ones (a weight on a chain): the light links get swung by big angles and it blows up.
POSITION_FRACTION = 0.5
MAX_CORRECTION = 0.05


def _local_anchor(end, point):
    """A world point -> the same point in the body's own frame (fixed ends keep the world point)."""
    if isinstance(end, Body):
        c, s = math.cos(end.angle), math.sin(end.angle)
        return rotate(point - end.position, c, -s)     # undo the body's rotation
    return as_vector(point)


def _anchor(end, local, angle=None):
    """(point in the world, offset from the body's center, body or None) for one end.
    `angle` overrides the body's angle (used for the mid-step direction)."""
    if isinstance(end, Body):
        a = end.angle if angle is None else angle
        offset = rotate(local, math.cos(a), math.sin(a))
        return end.position + offset, offset, end
    return local, Vector2(), None


def _masses(body):
    if body is None:
        return 0.0, 0.0
    return body.inv_mass, body.inv_inertia


def _check_ends(a, b):
    if not isinstance(a, Body) and not isinstance(b, Body):
        raise ValueError("A joint needs a body on at least one end - "
                         "between two fixed points it would never do anything")
    return (a if isinstance(a, Body) else as_vector(a)), (b if isinstance(b, Body) else as_vector(b))


def _clamp(push, inv_mass_sum):
    """Limit a position push so no body moves more than MAX_CORRECTION in one pass."""
    move = push.length() * inv_mass_sum
    return push * (MAX_CORRECTION / move) if move > MAX_CORRECTION else push


def _move(body, push, offset, sign):
    """Position version of an impulse: shift and turn the body as a push at `offset` would."""
    if body is None:
        return
    body.position = body.position + push * (sign * body.inv_mass)
    body.angle += sign * body.inv_inertia * offset.cross(push)


def _kick(body, impulse, offset, sign):
    if body is not None:
        body.apply_impulse(impulse * sign, offset)


def _kick_xy(body, ix, iy, rx, ry):
    """Impulse (ix, iy) at offset (rx, ry) - plain numbers, for the fast velocity passes."""
    if body is not None:
        v = body.velocity
        body.velocity = Vector2(v.x + ix * body.inv_mass, v.y + iy * body.inv_mass)
        body.angular_velocity += (rx * iy - ry * ix) * body.inv_inertia


def _point_velocity_xy(body, rx, ry):
    """Velocity of the point at offset (rx, ry): v + w * perp(r), as plain numbers."""
    if body is None:
        return 0.0, 0.0
    v, w = body.velocity, body.angular_velocity
    return v.x - w * ry, v.y + w * rx


def _velocity_change(body, impulse_offset, measure_offset, direction):
    """How a unit impulse along `direction`, applied at `impulse_offset`, changes the velocity of
    the point at `measure_offset` (both offsets from the body's center)."""
    if body is None:
        return Vector2()
    return (direction * body.inv_mass
            + measure_offset.perp() * (body.inv_inertia * impulse_offset.cross(direction)))


class _Joint:
    """What hinges and distance joints share.

    Each step (see World.step):
      1. prepare(turn=True), then solve_velocity() - the velocity still fits where the bodies were LAST step.
            Turn it to fit the shape now: push along the direction HALFWAY between the two
            shapes. That turns the velocity without shrinking it, like the real pull of a rod.
            (Simply removing what doesn't fit would cut a little off the speed every step: a big
            pendulum would lose most of its swing in 20 s.)
      2. forces (gravity, springs) change the velocities
      3. warm_start()     - push again with last step's total impulse: a hanging chain already
                            carries its weight, instead of sagging and being pulled back up
      4. prepare(), solve_velocity() - (many passes) remove what the forces added that would pull the
                            joint apart, along the joint's direction now
      5. remember_shape(), the bodies move, and solve_position() closes any small gap left

    The bodies don't move during the velocity passes, so prepare() works out the offsets,
    directions and masses once and solve_velocity() only does a little arithmetic.
    """

    def bodies(self):
        return [end for end in (self.a, self.b) if isinstance(end, Body)]

    def end_points(self):
        return _anchor(self.a, self.local_a)[0], _anchor(self.b, self.local_b)[0]

    def remember_shape(self):
        self._last = (self.a.angle if isinstance(self.a, Body) else 0.0,
                      self.b.angle if isinstance(self.b, Body) else 0.0,
                      *self.end_points())

    def _mid_offsets(self):
        """Anchor offsets halfway between the last shape and now (for where impulses push)."""
        last = getattr(self, "_last", None)
        def mid(end, local, a0):
            if not isinstance(end, Body):
                return Vector2()
            angle = end.angle if last is None else (a0 + end.angle) / 2
            return _anchor(end, local, angle)[1]
        a0, b0 = (last[0], last[1]) if last is not None else (0.0, 0.0)
        return mid(self.a, self.local_a, a0), mid(self.b, self.local_b, b0)

    def _ends(self):
        pa, ra, a = _anchor(self.a, self.local_a)
        pb, rb, b = _anchor(self.b, self.local_b)
        return pa, ra, a, pb, rb, b


class Hinge(_Joint):
    """Pins `a` and `b` together at one point; they can still turn freely about it.

    a, b  - bodies, or one body and None to pin it to the world
    point - where the pin is, in world coordinates (metres)
    collide - whether the two joined bodies still collide with each other (default False)
    """

    def __init__(self, a, b, point, *, collide : bool = False, color = None):
        if b is None:
            b = as_vector(point)                       # pinned to the world, at the point itself
        self.a, self.b = _check_ends(a, b)
        point = as_vector(point)
        self.local_a = _local_anchor(self.a, point)
        self.local_b = _local_anchor(self.b, point)
        self.collide = collide
        self.color = to_rgb(color if color is not None else DEFAULT_COLOR)
        self.impulse = Vector2()                       # total impulse last step (warm start)

    def gap(self) -> float:
        """How far apart the two pin points are (should be ~0)."""
        pa, pb = self.end_points()
        return (pb - pa).length()

    @staticmethod
    def _solve2(k, rhs):
        k11, k12, k21, k22 = k
        det = k11 * k22 - k12 * k21
        if abs(det) <= 1e-12:
            return Vector2()
        return Vector2((k22 * rhs.x - k12 * rhs.y) / det, (k11 * rhs.y - k21 * rhs.x) / det)

    @staticmethod
    def _k(a, b, ra_push, rb_push, ra_measure, rb_measure):
        """2x2 matrix: unit impulse (x, y) at the pin -> change of the pins' relative velocity."""
        ex, ey = Vector2(1, 0), Vector2(0, 1)
        cx = _velocity_change(b, rb_push, rb_measure, ex) + _velocity_change(a, ra_push, ra_measure, ex)
        cy = _velocity_change(b, rb_push, rb_measure, ey) + _velocity_change(a, ra_push, ra_measure, ey)
        return cx.x, cy.x, cx.y, cy.y

    def warm_start(self):
        _, ra, a, _, rb, b = self._ends()
        _kick(a, self.impulse, ra, -1)
        _kick(b, self.impulse, rb, +1)

    def prepare(self, turn : bool = False):
        """Work out what the velocity passes need. turn=True: push at the mid-step offsets."""
        self._prep = None
        _, ra, a, _, rb, b = self._ends()
        if _masses(a)[0] + _masses(b)[0] == 0:
            return
        ra_push, rb_push = self._mid_offsets() if turn else (ra, rb)
        k11, k12, k21, k22 = self._k(a, b, ra_push, rb_push, ra, rb)
        det = k11 * k22 - k12 * k21
        if abs(det) <= 1e-12:
            return
        inverse = (k22 / det, -k12 / det, -k21 / det, k11 / det)
        self._prep = (turn, a, b, ra.x, ra.y, rb.x, rb.y,
                      ra_push.x, ra_push.y, rb_push.x, rb_push.y, *inverse)

    def solve_velocity(self):
        """One pass: the impulse that makes both pin points move together."""
        if self._prep is None:
            return
        turn, a, b, rax, ray, rbx, rby, pax, pay, pbx, pby, i11, i12, i21, i22 = self._prep
        vax, vay = _point_velocity_xy(a, rax, ray)
        vbx, vby = _point_velocity_xy(b, rbx, rby)
        dx, dy = vax - vbx, vay - vby
        jx, jy = i11 * dx + i12 * dy, i21 * dx + i22 * dy
        _kick_xy(a, -jx, -jy, pax, pay)
        _kick_xy(b, jx, jy, pbx, pby)
        if not turn:
            self.impulse = Vector2(self.impulse.x + jx, self.impulse.y + jy)

    def solve_position(self):
        pa, ra, a, pb, rb, b = self._ends()
        ima, imb = _masses(a)[0], _masses(b)[0]
        if ima + imb == 0:
            return
        push = self._solve2(self._k(a, b, ra, rb, ra, rb), (pa - pb) * POSITION_FRACTION)
        push = _clamp(push, ima + imb)
        _move(a, push, ra, -1)
        _move(b, push, rb, +1)


class DistanceJoint(_Joint):
    """Keeps two points a fixed distance apart (a rod), or at most that far apart (a rope).

    a, b      - bodies or fixed points (x, y); at least one must be a body
    length    - in metres. Default: the distance between the ends right now
    rope      - False: a rigid rod (pushes and pulls). True: a rope (only pulls, goes slack)
    anchor_a, anchor_b - attach points as offsets from the body's center, in the body's own
                frame (default: the center)
    collide   - whether the two bodies still collide with each other (default False)
    """

    def __init__(self, a, b, length : float = None, *, rope : bool = False, anchor_a = None,
                 anchor_b = None, collide : bool = False, color = None, thickness : float = None):
        self.a, self.b = _check_ends(a, b)
        # anchors: offsets on bodies; a fixed end's "anchor" is just its point
        self.local_a = as_vector(anchor_a) if isinstance(self.a, Body) else self.a + as_vector(anchor_a)
        self.local_b = as_vector(anchor_b) if isinstance(self.b, Body) else self.b + as_vector(anchor_b)
        pa, pb = self.end_points()
        self.length = (pb - pa).length() if length is None else length
        if self.length < 0:
            raise ValueError(f"length can't be negative, got {length}")
        self.rope = rope
        self.collide = collide
        self.color = to_rgb(color if color is not None else DEFAULT_COLOR)
        self.thickness = thickness if thickness is not None else (0.03 if rope else 0.06)
        self.impulse = 0.0                             # total impulse last step (warm start)

    def current_length(self) -> float:
        pa, pb = self.end_points()
        return (pb - pa).length()

    def is_slack(self) -> bool:
        return self.rope and self.current_length() < self.length - 1e-6

    def _directions(self):
        """(line now, line halfway between last step's shape and now)."""
        pa, pb = self.end_points()
        n = (pb - pa).normalized()
        last = getattr(self, "_last", None)
        if last is None:
            return n, n
        n_last = (last[3] - last[2]).normalized()
        mid = (n_last + n).normalized()
        return n, (mid if mid.length_sq() > 0 else n)

    def warm_start(self):
        if self.is_slack():
            self.impulse = 0.0
            return
        _, ra, a, _, rb, b = self._ends()
        n, _ = self._directions()
        _kick(a, n * self.impulse, ra, -1)
        _kick(b, n * self.impulse, rb, +1)

    def prepare(self, turn : bool = False):
        """Work out what the velocity passes need. turn=True: push along the mid-step line."""
        self._prep = None
        _, ra, a, _, rb, b = self._ends()
        if _masses(a)[0] + _masses(b)[0] == 0 or self.is_slack():
            return                                  # a slack rope does nothing
        n, n_push = self._directions()
        if turn:
            ra_push, rb_push = self._mid_offsets()
        else:
            n_push, ra_push, rb_push = n, ra, rb
        per_unit = (_velocity_change(b, rb_push, rb, n_push)
                    + _velocity_change(a, ra_push, ra, n_push)).dot(n)
        if abs(per_unit) < 1e-12:
            return
        self._prep = (turn, a, b, ra.x, ra.y, rb.x, rb.y, ra_push.x, ra_push.y,
                      rb_push.x, rb_push.y, n.x, n.y, n_push.x, n_push.y, 1 / per_unit)

    def solve_velocity(self):
        """One pass: the impulse that stops the ends moving apart (or together, for a rod)."""
        if self._prep is None:
            return
        turn, a, b, rax, ray, rbx, rby, pax, pay, pbx, pby, nx, ny, ux, uy, inv = self._prep
        vax, vay = _point_velocity_xy(a, rax, ray)
        vbx, vby = _point_velocity_xy(b, rbx, rby)
        j = -((vbx - vax) * nx + (vby - vay) * ny) * inv
        if turn:
            if self.rope and j > 0:
                return                              # a rope never pushes
        elif self.rope:                             # a rope only pulls: total impulse <= 0
            total = min(self.impulse + j, 0.0)
            j, self.impulse = total - self.impulse, total
        else:
            self.impulse += j
        _kick_xy(a, -ux * j, -uy * j, pax, pay)
        _kick_xy(b, ux * j, uy * j, pbx, pby)

    def solve_position(self):
        pa, ra, a, pb, rb, b = self._ends()
        ima, ia = _masses(a)
        imb, ib = _masses(b)
        d = pb - pa
        dist = d.length()
        if ima + imb == 0 or dist < 1e-9:
            return
        error = dist - self.length
        if self.rope and error <= 0:
            return                                  # slack rope: does nothing at all
        n = d / dist
        k = ima + imb + ia * ra.cross(n) ** 2 + ib * rb.cross(n) ** 2
        push = _clamp(n * (-error * POSITION_FRACTION / k), ima + imb)
        _move(a, push, ra, -1)
        _move(b, push, rb, +1)


def chain_points(start : Vector2, end : Vector2, length : float, n : int) -> list[Vector2]:
    """n + 1 points from start to end, equally spaced along a hanging curve of the given length
    (a straight line if length is the distance between them)."""
    straight = (end - start).length()
    if length <= straight * 1.0001:
        return [start + (end - start) * (i / n) for i in range(n + 1)]
    along = (end - start) / straight
    down = Vector2(-along.y, along.x)
    if down.y < 0:
        down = -down                                # sag downwards (y points down)

    def curve(sag, samples=400):
        return [start + (end - start) * (i / samples) + down * (sag * 4 * (i / samples) * (1 - i / samples))
                for i in range(samples + 1)]

    def arc_length(points):
        return sum((q - p).length() for p, q in zip(points, points[1:]))
    low, high = 0.0, length                         # find how deep the sag must be (bisection)
    for _ in range(60):
        mid = (low + high) / 2
        if arc_length(curve(mid)) < length:
            low = mid
        else:
            high = mid
    points = curve(low)
    # walk along the curve, dropping a point every length / n
    step, out, walked = length / n, [points[0]], 0.0
    for p, q in zip(points, points[1:]):
        seg = (q - p).length()
        while seg > 0 and walked + seg >= step * len(out) - 1e-12 and len(out) < n:
            t = (step * len(out) - walked) / seg
            out.append(p + (q - p) * t)
        walked += seg
    out.append(points[-1])
    return out
