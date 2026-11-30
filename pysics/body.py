import math

from .vector_math import Vector2, as_vector
from .colors import to_rgb
from .materials import Material, get_material

DEFAULT_COLOR = (255, 255, 255)
# Density of bodies without a material (about water / plastic). Keeps every body's mass on the
# same scale - mixing mass 1 with material masses in the thousands makes piles collapse.
DEFAULT_DENSITY = 1.0

# Style characters allowed at the end of a format string
STYLE_CHARS = {
    "o": "filled circle (the default)",
    "-": "outline only",
    ".": "no spin spoke",
}


class Body:
    """A solid disk.

        ps.Body((150, 80))                              # white ball, mass = pi * r^2 (density 1)
        ps.Body((150, 80), 'r')                         # red          (like plt.plot(x, y, 'r'))
        ps.Body((150, 80), 'b-')                        # blue outline
        ps.Body((150, 80), 'tab:orange.', radius=20)    # orange, no spin spoke
        ps.Body((150, 80), material='rubber')           # rubber: grippy, bouncy, mass from density

    fmt         - optional '[color][style]' shorthand. Color: 'r', 'red', '#ff8800', 'tab:blue'.
                  Style: 'o' filled (default), '-' outline only, '.' no spin spoke. Combine: 'r-.'
    material    - a name from ps.materials() ('rubber', 'steel', 'wood', ...) or a ps.Material.
                  Sets friction, restitution, rolling_resistance, mass (density * area) and color.
                  Without one, the floor's own values are used unchanged.
    mass        - overrides the material's mass. mass=0 or static=True: never moves.
    friction / restitution / rolling_resistance - override the material's values.
    color       - overrides the color from fmt / material.
    position / velocity accept a Vector2 or a plain (x, y) tuple.
    angle is in radians. y points down, so a positive angle / angular_velocity
    turns CLOCKWISE on screen - a ball rolling to the right has angular_velocity > 0.
    fixed_rotation=True stops the body from ever spinning (it slides like a puck).
    """

    def __init__(self, position : Vector2 | tuple = None, fmt : str = None, *,
                 velocity : Vector2 | tuple = None, radius : float = 10,
                 material : str | Material = None, mass : float = None, static : bool = False,
                 friction : float = None, restitution : float = None,
                 rolling_resistance : float = None, color = None,
                 angle : float = 0.0, angular_velocity : float = 0.0, fixed_rotation : bool = False):

        self.position = as_vector(position)
        self.velocity = as_vector(velocity)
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
            mass = (m.density if m else DEFAULT_DENSITY) * math.pi * radius ** 2
        self.mass = mass
        self.inv_mass = 1/self.mass if self.mass != 0 else 0
        self.force = Vector2() #for accumulating forces on the body

        # Drawing: color=  >  fmt color  >  material color  >  white
        fmt_color, self.filled, self.show_spoke = parse_fmt(fmt)
        self.color = to_rgb(_pick(color, fmt_color, m and m.color, DEFAULT_COLOR))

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
