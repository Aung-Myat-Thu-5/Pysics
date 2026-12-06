from .vector_math import Vector2, as_vector
from .colors import to_rgb
from .materials import Material, get_material
from .floor import DEFAULT_FRICTION, DEFAULT_RESTITUTION, DEFAULT_ROLLING_RESISTANCE, _pick

DEFAULT_COLOR = (170, 170, 190)


class Segment:
    """A static straight wall / ramp from `start` to `end`, with rounded ends.

        world.add_segment((2, 6), (10, 9), 'ice')                      # sloped ice ramp
        world.add_segment((10, 9), (14, 9), 'wood', thickness=0.16)

    material   - a name from ps.materials() or a ps.Material (same as Floor)
    start, end - points in metres
    thickness  - in metres (default 0.08). Thicker segments are harder for fast balls to pass through.
    friction / restitution / rolling_resistance / color - override the material's values.
    """

    def __init__(self, start, end, material : str | Material = None, *, thickness : float = 0.08,
                 friction : float = None, restitution : float = None,
                 rolling_resistance : float = None, color = None):
        self.start = as_vector(start)
        self.end = as_vector(end)
        if (self.end - self.start).length_sq() == 0:
            raise ValueError(f"A segment needs two different points, got {start} and {end}")
        self.thickness = thickness
        self.material = get_material(material)
        m = self.material

        # explicit value  >  material's value  >  default (same rules as Floor)
        self.friction = _pick(friction, m and m.friction, DEFAULT_FRICTION)
        self.restitution = _pick(restitution, m and m.restitution, DEFAULT_RESTITUTION)
        self.rolling_resistance = _pick(rolling_resistance, m and m.rolling_resistance,
                                        DEFAULT_ROLLING_RESISTANCE)
        self.color = to_rgb(_pick(color, m and m.color, DEFAULT_COLOR))

    def closest_point(self, p : Vector2) -> Vector2:
        """The point on the segment nearest to p.

        Project p onto the line through start->end, then clamp to the segment, so points
        beyond either end snap to that end (which is what makes the ends round).
        """
        ab = self.end - self.start
        t = (p - self.start).dot(ab) / ab.length_sq()   # 0 at start, 1 at end
        t = max(0.0, min(1.0, t))
        return self.start + ab * t
