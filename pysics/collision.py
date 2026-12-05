"""Where do two shapes touch? Pure geometry, no physics.

Each function returns None (not touching) or (normal, contacts):
    normal   - unit vector from the FIRST shape towards the second
    contacts - list of (point, penetration): where they touch (world coordinates, px) and
               how deep they overlap there. Up to 2 points, e.g. both corners of a box lying flat.
               A second corner that is not quite touching yet (a gap under CONTACT_MARGIN) is
               included with a NEGATIVE penetration - see CONTACT_MARGIN.

Polygons are lists of Vector2 corners in world coordinates, wound so that signed_area() > 0
(ps.Polygon / ps.Box take care of that).

The polygon test is the Separating Axis Theorem: two convex shapes overlap only if NO edge
direction separates them. The edge that overlaps least gives the normal; clipping the other
shape's closest edge against it gives the contact points (as in Box2D, by Erin Catto).
"""

from .vector_math import Vector2

# A box resting on a surface is lifted by its deepest corner, which can leave the other corner
# a hair above the surface. Dropping that corner means every step sees only ONE corner, pushes
# it, tilts the box onto the other corner, and the box rocks and creeps. So corners closer than
# this (px) still count as contacts - "speculative" ones the solver only stops from moving in
# faster than it takes to close the gap.
CONTACT_MARGIN = 0.5


def edge_normals(vertices):
    """Outward unit normal of each edge i -> i+1."""
    n = len(vertices)
    normals = []
    for i in range(n):
        e = vertices[(i + 1) % n] - vertices[i]
        normals.append(Vector2(e.y, -e.x).normalized())
    return normals


def _max_separation(va, na, vb):
    """Edge of polygon A that B overlaps least: (edge index, separation). Positive = a gap."""
    best_i, best = 0, -float("inf")
    points = [(w.x, w.y) for w in vb]          # plain floats: this loop is the hot spot
    for i, (v, n) in enumerate(zip(va, na)):
        nx, ny = n.x, n.y
        # deepest point of B behind this edge:  min over w of  n . (w - v)
        s = min(nx * x + ny * y for x, y in points) - (nx * v.x + ny * v.y)
        if s > best:
            best_i, best = i, s
            if s > 0:
                break                           # found a gap: not touching, stop early
    return best_i, best


def _clip(p0, p1, normal, offset):
    """Keep the part of segment p0-p1 where normal . p <= offset (Sutherland-Hodgman)."""
    d0, d1 = normal.dot(p0) - offset, normal.dot(p1) - offset
    out = []
    if d0 <= 0:
        out.append(p0)
    if d1 <= 0:
        out.append(p1)
    if d0 * d1 < 0:
        out.append(p0 + (p1 - p0) * (d0 / (d0 - d1)))
    return out


def polygon_polygon(va, vb, na=None, nb=None):
    """na, nb: the edge normals, if already known (Body.world_shape() caches them)."""
    na = na or edge_normals(va)
    nb = nb or edge_normals(vb)
    ia, sa = _max_separation(va, na, vb)
    if sa > 0:
        return None
    ib, sb = _max_separation(vb, nb, va)
    if sb > 0:
        return None

    # Reference face: the edge with the least overlap. Prefer A unless B is clearly better,
    # so the choice doesn't flicker between steps when they're nearly equal.
    if sb > sa + 1e-3:
        ref, ref_n, inc, inc_n, i, flip = vb, nb, va, na, ib, True
    else:
        ref, ref_n, inc, inc_n, i, flip = va, na, vb, nb, ia, False
    n = ref_n[i]
    v1, v2 = ref[i], ref[(i + 1) % len(ref)]

    # Incident edge: the edge of the other shape that faces the reference face most directly
    j = min(range(len(inc)), key=lambda k: n.dot(inc_n[k]))
    p0, p1 = inc[j], inc[(j + 1) % len(inc)]

    # Cut it down to the width of the reference face (side planes at v1 and v2)
    tangent = (v2 - v1).normalized()
    points = _clip(p0, p1, -tangent, -tangent.dot(v1))
    if len(points) < 2:
        return None
    points = _clip(points[0], points[1], tangent, tangent.dot(v2))
    if len(points) < 2:
        return None

    contacts = []
    for p in points:
        separation = n.dot(p - v1)
        if separation <= CONTACT_MARGIN:        # inside the reference shape, or nearly
            contacts.append((p, -separation))
    if not contacts or max(depth for _, depth in contacts) < 0:
        return None                             # nothing actually touching yet
    return (-n if flip else n), contacts


def polygon_circle(vertices, center, radius, normals=None):
    """Normal points from the polygon towards the circle. One contact point."""
    normals = normals or edge_normals(vertices)
    n_vertices = len(vertices)
    best_i, best = 0, -float("inf")
    for i, (v, n) in enumerate(zip(vertices, normals)):
        s = n.dot(center - v)
        if s > best:
            best_i, best = i, s
    if best > radius:
        return None
    if best <= 0:                               # center is inside the polygon
        n = normals[best_i]
        return n, [(center - n * best, radius - best)]

    # Center outside: the nearest point on the outline (an edge or a corner)
    nearest, nearest_d2 = None, float("inf")
    for i in range(n_vertices):
        a, b = vertices[i], vertices[(i + 1) % n_vertices]
        ab = b - a
        t = max(0.0, min(1.0, (center - a).dot(ab) / ab.length_sq()))
        p = a + ab * t
        d2 = (center - p).length_sq()
        if d2 < nearest_d2:
            nearest, nearest_d2 = p, d2
    if nearest_d2 >= radius * radius:
        return None
    dist = nearest_d2 ** 0.5
    n = (center - nearest) / dist if dist > 1e-9 else normals[best_i]
    return n, [(nearest, radius - dist)]


def polygon_halfplane(vertices, normal, offset, max_points=2):
    """Corners of a polygon that are behind a flat surface.

    The surface is every p with normal . p = offset; `normal` points out of the surface,
    towards the polygon. Returns the deepest corners (up to max_points) or [].
    """
    contacts = [(v, offset - normal.dot(v)) for v in vertices
                if normal.dot(v) <= offset + CONTACT_MARGIN]
    contacts.sort(key=lambda c: -c[1])
    if not contacts or contacts[0][1] < 0:
        return []                               # nearly touching, but not yet
    return contacts[:max_points]


def segment_polygon(start, end, thickness):
    """The 4 corners of a segment's thick rectangle, wound like ps.Polygon (for SAT)."""
    d = end - start
    n = Vector2(-d.y, d.x).normalized() * (thickness / 2)
    corners = [start + n, end + n, end - n, start - n]
    area = sum(corners[i].cross(corners[(i + 1) % 4]) for i in range(4))
    if area < 0:
        corners.reverse()
    return corners
