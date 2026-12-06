"""Boxes and custom (convex polygon) shapes.

    ps.Box((8, 6), 1.6, 0.8, 'tab:blue', material='wood')          # center, width, height (m)
    ps.Polygon([(2, 2), (3.2, 2), (2.6, 1)], 'gold')                # corner points, in metres

Both return a normal ps.Body - everything Body accepts (velocity, material, static, angle ...)
works the same. Body.position is the shape's center of mass.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from .vector_math import Vector2, as_vector

if TYPE_CHECKING:                     # only for editor hints (body.py imports this module)
    from .body import Body
    from .materials import Material


def Box(center : Vector2 | tuple, width : float, height : float, fmt : str = None, *,
        velocity : Vector2 | tuple = None, material : str | Material = None,
        mass : float = None, static : bool = False, friction : float = None,
        restitution : float = None, rolling_resistance : float = None, color = None,
        angle : float = 0.0, angular_velocity : float = 0.0,
        fixed_rotation : bool = False) -> Body:
    """A rectangle. `center` is its middle (also its center of mass); angle= tilts it,
    in radians, clockwise on screen.

        ps.Box((8, 6), 1.6, 0.8)                            # 1.6 m wide, 0.8 m tall
        ps.Box((8, 6), 1.6, 0.8, 'r-', material='steel', angle=math.radians(30))
    """
    from .body import Body
    if width <= 0 or height <= 0:
        raise ValueError(f"Box width and height must be positive, got {width} x {height}")
    w, h = width / 2, height / 2
    vertices = [Vector2(-w, -h), Vector2(w, -h), Vector2(w, h), Vector2(-w, h)]
    return Body(center, fmt, vertices=vertices, velocity=velocity, material=material, mass=mass,
                static=static, friction=friction, restitution=restitution,
                rolling_resistance=rolling_resistance, color=color, angle=angle,
                angular_velocity=angular_velocity, fixed_rotation=fixed_rotation)


def Polygon(points : list, fmt : str = None, *,
            velocity : Vector2 | tuple = None, material : str | Material = None,
            mass : float = None, static : bool = False, friction : float = None,
            restitution : float = None, rolling_resistance : float = None, color = None,
            angle : float = 0.0, angular_velocity : float = 0.0,
            fixed_rotation : bool = False) -> Body:
    """A custom convex shape through `points` (in metres, in order around the edge, either
    direction). The body's position becomes the shape's center of mass.

        ps.Polygon([(2, 2), (3.2, 2), (2.6, 1)], 'gold')                        # triangle
        ps.Polygon([(0, 0), (1.6, 0), (2, 0.8), (0.8, 1.4), (-0.4, 0.8)], material='rubber')

    Moving shapes must be convex (no dents). For a dented, fixed shape - a cup, a bowl -
    use world.add_polyline(points, closed=True) instead.
    """
    from .body import Body
    centroid, local = polygon_from_points(points)
    return Body(centroid, fmt, vertices=local, velocity=velocity, material=material, mass=mass,
                static=static, friction=friction, restitution=restitution,
                rolling_resistance=rolling_resistance, color=color, angle=angle,
                angular_velocity=angular_velocity, fixed_rotation=fixed_rotation)


# ------------------------------------------------------------------ geometry helpers ---------

def signed_area(vertices) -> float:
    """Shoelace formula. Positive for one winding direction, negative for the other."""
    n = len(vertices)
    return 0.5 * sum(vertices[i].cross(vertices[(i + 1) % n]) for i in range(n))


def polygon_from_points(points):
    """Clean up user points -> (center of mass, vertices relative to it, in a fixed winding).

    Raises a helpful ValueError for too few points, zero area, or a dented (concave) shape.
    """
    pts = [as_vector(p) for p in points]
    pts = _remove_duplicates(pts)
    if len(pts) < 3:
        raise ValueError(f"A polygon needs at least 3 different points, got {len(pts)}")
    if signed_area(pts) < 0:
        pts.reverse()                    # always store one winding, so edge normals point outward
    pts = _remove_collinear(pts)
    area = signed_area(pts) if len(pts) >= 3 else 0.0
    if len(pts) < 3 or area < 1e-9:
        on_one_line = all(abs((p - pts[0]).cross(pts[1] - pts[0])) < 1e-9 for p in pts)
        if len(pts) < 3 or on_one_line:
            raise ValueError("Those points are all on one line - the polygon has no area")
    if area < 1e-9 or not is_convex(pts):          # zero area but not a line: edges cross
        raise ValueError("Moving polygons must be convex (no dents or crossing edges). "
                         "Split it into convex pieces, or for a fixed shape use "
                         "world.add_polyline(points, closed=True).")
    centroid = polygon_centroid(pts)
    return centroid, [p - centroid for p in pts]


def polygon_centroid(vertices) -> Vector2:
    """Center of mass of a uniform polygon: sum of triangle centroids weighted by area."""
    n = len(vertices)
    area = signed_area(vertices)
    cx = cy = 0.0
    for i in range(n):
        a, b = vertices[i], vertices[(i + 1) % n]
        cross = a.cross(b)
        cx += (a.x + b.x) * cross
        cy += (a.y + b.y) * cross
    return Vector2(cx / (6 * area), cy / (6 * area))


def polygon_unit_inertia(vertices) -> float:
    """Integral of r^2 over the polygon's area (vertices relative to the center of mass).
    Multiply by density to get the moment of inertia. For a w x h box: (w^3 h + w h^3) / 12."""
    n = len(vertices)
    total = 0.0
    for i in range(n):
        a, b = vertices[i], vertices[(i + 1) % n]
        total += a.cross(b) * (a.dot(a) + a.dot(b) + b.dot(b))
    return total / 12


def is_convex(vertices) -> bool:
    n = len(vertices)
    for i in range(n):
        a, b, c = vertices[i], vertices[(i + 1) % n], vertices[(i + 2) % n]
        if (b - a).cross(c - b) < -1e-9:
            return False
    # all turns go the same way - but a star (edges crossing) also passes that; its turns add
    # up to more than one full circle
    turning = 0.0
    for i in range(n):
        a, b, c = vertices[i], vertices[(i + 1) % n], vertices[(i + 2) % n]
        e1, e2 = b - a, c - b
        turning += math.atan2(e1.cross(e2), e1.dot(e2))
    return abs(turning - 2 * math.pi) < 1e-6


def rotate(v : Vector2, cos_a : float, sin_a : float) -> Vector2:
    """Rotate by an angle (given as its cos and sin). y points down, so positive = clockwise."""
    return Vector2(v.x * cos_a - v.y * sin_a, v.x * sin_a + v.y * cos_a)


def _remove_duplicates(pts):
    out = []
    for p in pts:
        if not out or (p - out[-1]).length_sq() > 1e-12:
            out.append(p)
    while len(out) > 1 and (out[0] - out[-1]).length_sq() <= 1e-12:
        out.pop()                         # a closed list repeats the first point at the end
    return out


def _remove_collinear(pts):
    """Drop points in the middle of a straight edge - they add nothing and confuse collisions."""
    changed = True
    while changed and len(pts) > 3:
        changed = False
        n = len(pts)
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            if abs((b - a).cross(c - b)) <= 1e-9 * max(1.0, (c - a).length_sq()):
                pts = pts[:i] + pts[i + 1:]
                changed = True
                break
    return pts
