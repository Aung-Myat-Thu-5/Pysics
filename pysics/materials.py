"""Material presets: ps.Floor(500, 'ice'),  ps.Body((100, 50), material='rubber')."""

import difflib
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Material:
    """What something is made of.

    friction           - Coulomb friction coefficient (mu)
    restitution        - bounciness, 0 (none) to 1 (perfect)
    rolling_resistance - Crr, how quickly rolling slows down
    density            - g/cm^3. A body's mass = density * area (think of a 1px-thick disk)
    color              - default (R, G, B) for drawing
    """
    name : str
    friction : float
    restitution : float
    rolling_resistance : float
    density : float
    color : tuple[int, int, int]


# Rough real-world values - good enough to feel right, not lab measurements.
MATERIALS = {m.name: m for m in [
    #        name         friction  restitution  rolling   density  color
    Material("ice",        0.03,     0.30,       0.002,    0.92,   (200, 230, 255)),
    Material("wood",       0.40,     0.50,       0.010,    0.60,   (160, 110,  60)),
    Material("concrete",   0.60,     0.60,       0.010,    2.40,   (150, 150, 150)),
    Material("steel",      0.50,     0.60,       0.001,    7.80,   (180, 190, 200)),
    Material("glass",      0.40,     0.70,       0.002,    2.50,   (170, 220, 220)),
    Material("plastic",    0.35,     0.60,       0.008,    1.00,   (100, 180, 240)),
    Material("rubber",     0.90,     0.85,       0.015,    1.10,   (220,  70,  70)),
    Material("superball",  0.80,     0.95,       0.010,    1.10,   (255, 200,   0)),
    Material("carpet",     0.70,     0.10,       0.050,    0.30,   (140,  60,  80)),
    Material("grass",      0.45,     0.25,       0.080,    0.40,   ( 80, 160,  70)),
    Material("sand",       0.60,     0.05,       0.200,    1.60,   (220, 200, 140)),
    Material("mud",        0.30,     0.00,       0.300,    1.80,   (110,  80,  50)),
]}


def get_material(material) -> Material | None:
    """Look up a material by name (case-insensitive), or pass a Material straight through."""
    if material is None or isinstance(material, Material):
        return material
    if isinstance(material, str):
        key = material.strip().lower()
        if key in MATERIALS:
            return MATERIALS[key]
        close = difflib.get_close_matches(key, list(MATERIALS), n=3)
        hint = f" Did you mean {', '.join(repr(c) for c in close)}?" if close else ""
        raise ValueError(f"Unknown material {material!r}.{hint} "
                         f"Available: {', '.join(MATERIALS)}")
    raise TypeError(f"material must be a name like 'ice' or a ps.Material, got {material!r}")


def materials() -> list[str]:
    """Names of all built-in materials."""
    return list(MATERIALS)


# How two touching materials combine (same rules as most game physics engines):
def mix_friction(a : float | None, b : float) -> float:
    """Geometric mean - rubber on ice is grippier than ice on ice, but far less than rubber on rubber."""
    return b if a is None else math.sqrt(a * b)


def mix_restitution(a : float | None, b : float) -> float:
    """Geometric mean - a steel ball barely bounces on sand, a rubber ball bounces well on concrete."""
    return b if a is None else math.sqrt(a * b)


def mix_rolling_resistance(a : float | None, b : float) -> float:
    """The larger one wins - a soft surface OR a soft ball is enough to slow rolling."""
    return b if a is None else max(a, b)
