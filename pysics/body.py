import math

from .vector_math import Vector2, as_vector
from .colors import to_rgb
from .materials import Material, get_material
from .shapes import signed_area, polygon_unit_inertia, rotate

DEFAULT_COLOR = (255, 255, 255)
# Density of bodies without a material (g/cm^3, about water / plastic). Keeps every body's mass
# on the same scale - mixing mass 1 with material masses in the thousands makes piles collapse.
DEFAULT_DENSITY = 1.0
# The world is 2D, so a body is treated as a flat plate this thick (m) when working out its mass:
# mass (kg) = density (g/cm^3 = 1000 kg/m^3) * area (m^2) * THICKNESS.
# A 0.2 m radius rubber ball: 1100 * 0.126 * 0.01 = 1.4 kg.
THICKNESS = 0.01

# Style characters allowed at the end of a format string
STYLE_CHARS = {
    "o": "filled circle (the default)",
    "-": "outline only",
    ".": "no spin spoke",
}


class Body:
    """A solid disk. All values in SI units: metres, m/s, kg, radians.

        ps.Body((3, 1.6))                               # white ball of radius 0.2 m at x=3 m, y=1.6 m
        ps.Body((3, 1.6), 'r')                          # red          (like plt.plot(x, y, 'r'))
        ps.Body((3, 1.6), 'b-')                         # blue outline
        ps.Body((3, 1.6), 'tab:orange.', radius=0.4)    # orange, no spin spoke
        ps.Body((3, 1.6), material='rubber', velocity=(2, 0))   # rubber, moving right at 2 m/s

    fmt         - optional '[color][style]' shorthand. Color: 'r', 'red', '#ff8800', 'tab:blue'.
                  Style: 'o' filled (default), '-' outline only, '.' no spin spoke. Combine: 'r-.'
    material    - a name from ps.materials() ('rubber', 'steel', 'wood', ...) or a ps.Material.
                  Sets friction, restitution, rolling_resistance, mass (density * area) and color.
                  Without one, the floor's own values are used unchanged.
    radius      - in metres (default 0.2)
    mass        - in kg; overrides the mass from the density. mass=0 or static=True: never moves.
    friction / restitution / rolling_resistance - override the material's values.
    color       - overrides the color from fmt / material.
    position (m) / velocity (m/s) accept a Vector2 or a plain (x, y) tuple. y points down.
    angle is in radians. y points down, so a positive angle / angular_velocity
    turns CLOCKWISE on screen - a ball rolling to the right has angular_velocity > 0.
    fixed_rotation=True stops the body from ever spinning (it slides like a puck).

    For boxes and custom shapes use ps.Box(...) and ps.Polygon(...): they make a Body whose
    `vertices` (corners relative to the center of mass) describe the outline.
    """

    def __init__(self, position : Vector2 | tuple = None, fmt : str = None, *,
                 velocity : Vector2 | tuple = None, radius : float = 0.2,
                 material : str | Material = None, mass : float = None, static : bool = False,
                 friction : float = None, restitution : float = None,
                 rolling_resistance : float = None, color = None,
                 angle : float = 0.0, angular_velocity : float = 0.0, fixed_rotation : bool = False,
                 vertices = None):

        self.position = as_vector(position)
        self.velocity = as_vector(velocity)
        # Shape: a circle, or a convex polygon given by its corners relative to the center of mass
        self.vertices = None if vertices is None else [as_vector(v) for v in vertices]
        if self.vertices is not None:
            area = signed_area(self.vertices)
            if area <= 0:
                raise ValueError("vertices must go around the shape in the positive direction - "
                                 "use ps.Polygon(points), which sorts this out for you")
            # radius = the farthest corner: a circle that surely contains the shape (used to
            # skip pairs that are far apart, before the exact polygon test)
            radius = max(v.length() for v in self.vertices)
            n = len(self.vertices)
            self._local_normals = []                     # outward unit normal of each edge
            for i in range(n):
                e = self.vertices[(i + 1) % n] - self.vertices[i]
                self._local_normals.append(Vector2(e.y, -e.x).normalized())
            self._shape_cache = (None, None, None)
        else:
            area = math.pi * radius ** 2
        self.radius = radius
        self.material = get_material(material)
        m = self.material

        # Surface properties - None means "no opinion": the floor's value is used as-is
        self.friction = _pick(friction, m and m.friction)
        self.restitution = _pick(restitution, m and m.restitution)
        self.rolling_resistance = _pick(rolling_resistance, m and m.rolling_resistance)

        # Mass: static  >  explicit mass  >  density * area (material's density, or DEFAULT_DENSITY)
        if static:
            mass = 0
        elif mass is None:
            mass = (m.density if m else DEFAULT_DENSITY) * 1000 * area * THICKNESS
        self.mass = mass
        self.inv_mass = 1/self.mass if self.mass != 0 else 0
        self.force = Vector2() #for accumulating forces on the body

        # Drawing: color=  >  fmt color  >  material color  >  white
        fmt_color, self.filled, self.show_spoke = parse_fmt(fmt)
        self.color = to_rgb(_pick(color, fmt_color, m and m.color, DEFAULT_COLOR))

        # Rotation - the angular versions of position, velocity, mass and force
        self.angle = angle                          # radians
        self.angular_velocity = angular_velocity    # radians per second
        if self.vertices is None:
            self.inertia = 0.5 * mass * radius ** 2     # moment of inertia of a solid disk: I = 1/2 m r^2
        else:                                           # polygon: integral of r^2 dm over its area
            self.inertia = mass / area * polygon_unit_inertia(self.vertices)
        self.inv_inertia = 1 / self.inertia if (self.inertia != 0 and not fixed_rotation) else 0
        self.torque = 0.0                           # for accumulating torques on the body


    @property
    def is_polygon(self) -> bool:
        return self.vertices is not None

    def world_vertices(self) -> list[Vector2]:
        """The polygon's corners where they are right now (rotated by angle, moved to position)."""
        return self.world_shape()[0]

    def world_shape(self):
        """(corners, edge normals) in world coordinates. Cached: a body in a resting pile is
        tested against its neighbours many times per step without moving."""
        key = (self.position.x, self.position.y, self.angle)
        if self._shape_cache[0] != key:
            c, s = math.cos(self.angle), math.sin(self.angle)
            p = self.position
            corners = [rotate(v, c, s) + p for v in self.vertices]
            normals = [rotate(n, c, s) for n in self._local_normals]
            self._shape_cache = (key, corners, normals)
        return self._shape_cache[1], self._shape_cache[2]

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

    # The same step in two halves, for worlds with joints: joints adjust the velocities in
    # between, before anything moves (see World.step).
    def integrate_velocity(self, dt : float):
        if self.inv_mass != 0:
            self.velocity = self.velocity + self.force * self.inv_mass * dt
            self.angular_velocity += self.torque * self.inv_inertia * dt
        self.force = Vector2()
        self.torque = 0.0

    def integrate_position(self, dt : float):
        if self.inv_mass != 0:
            self.position = self.position + self.velocity * dt
            self.angle += self.angular_velocity * dt


def parse_fmt(fmt : str | None) -> tuple[str | None, bool, bool]:
    """Split a format string like 'r-.' into (color, filled, show_spoke).

    Style characters are read from the END, so any color name works in front:
    'r', 'red-', '#ff8800.', 'tab:blue-.'
    """
    filled, show_spoke = True, True
    if fmt is None:
        return None, filled, show_spoke
    if not isinstance(fmt, str):
        raise TypeError(f"fmt must be a string like 'r' or 'b-', got {fmt!r}. "
                        f"(velocity, mass, ... must be given by name: Body(pos, velocity=(1, 0)))")

    text = fmt.strip()
    # Stop as soon as what's left is a real color, so 'indigo' keeps its final 'o'
    while text and text[-1] in STYLE_CHARS and not _is_color(text):
        style, text = text[-1], text[:-1]
        if style == "-":
            filled = False
        elif style == ".":
            show_spoke = False
    color = text or None
    if color is not None:
        to_rgb(color)   # fail early with a helpful message, e.g. "Unknown color 'rd'. Did you mean 'red'?"
    return color, filled, show_spoke


def _is_color(text : str) -> bool:
    try:
        to_rgb(text)
        return True
    except ValueError:
        return False


def _pick(*options):
    """First option that isn't None (0 counts as a real value)."""
    for option in options:
        if option is not None:
            return option
