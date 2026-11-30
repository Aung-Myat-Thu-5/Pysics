# Pysics
A small 2D physics engine for Python, with one-line visualization.

```python
import pysics as ps

world = ps.World(width=800, height=600,
                 floor=ps.Floor(y=500, friction=0.4, restitution=0.6))

world.add_body(ps.Body(position=(400, 100), velocity=(200, 0), radius=20, color=(90, 150, 235)))

ps.show(world)   # opens a window and runs the simulation - like plt.show()
```

## Install
```
pip install -e ".[viz]"
```
`[viz]` also installs `pygame-ce`, which `ps.show()` uses. The physics itself has no dependencies.

## API
| | |
|---|---|
| `ps.World(gravity, width, height, restitution, floor)` | Holds the bodies. `width`/`height` add walls; leave them out for an open world. |
| `ps.Body(position, velocity, mass, radius, color, angular_velocity, fixed_rotation)` | A solid disk that can spin (positive = clockwise). `fixed_rotation=True` makes it slide like a puck. `position`/`velocity` take `(x, y)` tuples or `ps.Vector2`. `mass=0` makes it static. |
| `ps.Floor(y, friction, restitution, rolling_resistance)` | A horizontal floor at height `y` with Coulomb friction, and rolling resistance that slowly stops rolling balls. |
| `world.step(dt)` | Advance the simulation by `dt` seconds (no window needed). |
| `ps.show(world)` | Simulate and draw live. **R** reset, **Space** pause, **Esc** quit. |

Units are pixels, and y points down (like most screen coordinates).

## Examples & checks
```
python examples/bouncing_balls.py
python tests/physics_checks.py
```
