# Pysics
A small 2D physics engine for Python, with one-line visualization.

```python
import pysics as ps

world = ps.World(width=800, height=600, floor=ps.Floor(500, 'wood'))

world.add_body(ps.Body((400, 100), 'r', velocity=(200, 0), material='rubber', radius=20))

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
| `ps.World(gravity, width, height, restitution, floor, friction, iterations)` | Holds the bodies, which collide with each other, the floor and the walls. `width`/`height` add walls; leave them out for an open world. `floor='ice'` puts an ice floor along the bottom. `restitution`/`friction` are used for bodies without a material; more `iterations` = steadier piles, slower. |
| `ps.Body(position, fmt, *, velocity, radius, material, mass, static, ...)` | A solid disk that can spin (positive = clockwise). `static=True` never moves; `fixed_rotation=True` slides like a puck. |
| `ps.Floor(y, material, *, friction, restitution, rolling_resistance, color)` | A horizontal floor at height `y`. |
| `world.add_segment(start, end, material, *, thickness, ...)` | A static wall or ramp with rounded ends. Same material options as `Floor`. |
| `world.add_polyline(points, material, ...)` | Connected segments through a list of points: stairs, funnels, bowls. |
| `world.step(dt)` | Advance the simulation by `dt` seconds (no window needed). |
| `ps.show(world, background='k')` | Simulate and draw live. **R** reset, **Space** pause, **Esc** quit. |

Units are pixels, and y points down (like most screen coordinates).
`position`/`velocity`/`gravity` take `(x, y)` tuples or `ps.Vector2`.

## Materials
```python
ps.materials()  # ['ice', 'wood', 'concrete', 'steel', 'glass', 'plastic', 'rubber',
                #  'superball', 'carpet', 'grass', 'sand', 'mud']

ps.Floor(500, 'ice')                         # preset
ps.Floor(500, 'ice', friction=0.2)           # preset with one value overridden
ps.Body((100, 50), material='steel')         # friction, bounce, rolling resistance, color,
                                             # and mass = density * area
```
When a body with a material touches a floor, the two are mixed like real surfaces:
friction and restitution use the geometric mean √(a·b) (a steel ball barely bounces on sand),
and rolling resistance uses the larger of the two (a soft floor *or* a soft ball slows rolling).
A body without a material uses the floor's values unchanged.

Make your own with `ps.Material(name, friction, restitution, rolling_resistance, density, color)`.

## Colors and format strings
Colors work like matplotlib everywhere: `'r'`, `'red'`, `'tab:blue'`, `'#ff8800'`, `'#f80'`,
`(255, 136, 0)` or `(1.0, 0.5, 0.0)`.

The second argument of `Body` is a matplotlib-style format string, `[color][style]`:

| fmt | Draws |
|---|---|
| `'r'` | red filled circle |
| `'r-'` | red outline only |
| `'r.'` | red, no spin spoke |
| `'r-.'` | red outline, no spoke |

## Examples & checks
```
python examples/bouncing_balls.py
python examples/ball_pit.py
python examples/marble_run.py
python tests/physics_checks.py
```
