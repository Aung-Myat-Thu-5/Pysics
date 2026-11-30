"""Pysics - a small 2D physics engine.

    import pysics as ps

    world = ps.World(width=800, height=600, floor=ps.Floor(y=500, friction=0.4))
    world.add_body(ps.Body(position=(400, 100), radius=20))
    ps.show(world)
"""

from .vector_math import Vector2
from .body import Body
from .floor import Floor
from .world import World
from .viewer import show

__all__ = ["Vector2", "Body", "Floor", "World", "show"]
__version__ = "0.1.0"
