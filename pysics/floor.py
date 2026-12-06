from .colors import to_rgb
from .materials import Material, get_material

# Used when a Floor has no material
DEFAULT_FRICTION = 0.5
DEFAULT_RESTITUTION = 0.5
DEFAULT_ROLLING_RESISTANCE = 0.01
DEFAULT_COLOR = (90, 90, 110)


class Floor:
    """A flat, infinite, horizontal floor at height y, in metres (y points down, like the screen).

        ps.Floor(10, 'ice')                     # preset material
        ps.Floor(10, 'wood', friction=0.2)      # preset, but override one value
        ps.Floor(10, friction=0.4)              # no preset

    material           - a name from ps.materials() ('ice', 'wood', 'sand', ...) or a ps.Material
    friction           - Coulomb friction coefficient (mu). 0 = ice, ~0.3 = wood, ~0.8 = rubber.
    restitution        - bounciness of the floor. 1.0 = perfect bounce, 0.0 = no bounce.
    rolling_resistance - slows ROLLING bodies (Crr). 0 = rolls forever, ~0.001 = steel rail,
                         ~0.01 = hard floor, ~0.05 = carpet, ~0.2 = sand.
    color              - 'r', 'red', '#ff8800', (255, 136, 0) ... defaults to the material's color
    """

    def __init__(self, y : float, material : str | Material = None, *,
                 friction : float = None, restitution : float = None,
                 rolling_resistance : float = None, color = None):
        self.y = y
        self.material = get_material(material)
        m = self.material

        # explicit value  >  material's value  >  default
        self.friction = _pick(friction, m and m.friction, DEFAULT_FRICTION)
        self.restitution = _pick(restitution, m and m.restitution, DEFAULT_RESTITUTION)
        self.rolling_resistance = _pick(rolling_resistance, m and m.rolling_resistance,
                                        DEFAULT_ROLLING_RESISTANCE)
        self.color = to_rgb(_pick(color, m and m.color, DEFAULT_COLOR))  # only used for drawing


def _pick(*options):
    """First option that isn't None (0 counts as a real value)."""
    for option in options:
        if option is not None:
            return option
