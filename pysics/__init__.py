"""Pysics - a small 2D physics engine.

    import pysics as ps

    world = ps.World(width=800, height=600, floor=ps.Floor(500, 'wood'))
    world.add_body(ps.Body((400, 100), 'r', material='rubber', radius=20))
    ps.show(world)

    ps.materials()   # -> ['ice', 'wood', 'concrete', 'steel', ...]
"""

from .vector_math import Vector2
from .colors import to_rgb
from .materials import Material, MATERIALS, materials
from .body import Body
from .shapes import Box, Polygon
from .floor import Floor
from .segment import Segment
from .spring import Spring
from .joints import Hinge, DistanceJoint
from .world import World
from .viewer import show, savefig
from .history import run, History, BodyHistory

__all__ = ["Vector2", "Body", "Box", "Polygon", "Floor", "Segment", "Spring", "Hinge", "DistanceJoint", "World", "show", "savefig", "run", "History", "BodyHistory",
           "Material", "MATERIALS", "materials", "to_rgb"]
__version__ = "0.1.0"
