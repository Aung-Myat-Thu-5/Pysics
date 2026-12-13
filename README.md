# Pysics

**A small 2D physics engine for Python with a matplotlib-style API.**
Describe a world in a few lines, in real units (metres, seconds, kilograms), then `ps.show(world)`, and it runs.

```python
import pysics as ps

world = ps.World(width=16, height=8, floor='wood')        # a 16 m x 8 m world
world.add_body(ps.Body((2, 1.6), 'r', velocity=(5, 0), material='rubber', radius=0.4))
ps.show(world)
```

![Marble run](docs/images/marble_run.gif)

*Marbles of five materials racing down a wooden ramp and an ice ramp into a concrete bowl: [examples/marble_run.py](examples/marble_run.py)*

---

## Contents
- [Features](#features)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Guide](#guide)
  1. [The world](#1-the-world)
  2. [Bodies](#2-bodies)
  3. [Format strings and colors](#3-format-strings-and-colors)
  4. [Materials](#4-materials)
  5. [Floors](#5-floors)
  6. [Ramps and walls](#6-ramps-and-walls)
  7. [Boxes and custom shapes](#7-boxes-and-custom-shapes)
  8. [Springs](#8-springs)
  9. [Joints: hinges, rods, ropes and chains](#9-joints-hinges-rods-ropes-and-chains)
  10. [Spin, rolling and friction](#10-spin-rolling-and-friction)
  11. [Collisions](#11-collisions)
  12. [Showing and saving](#12-showing-and-saving)
  13. [Recording data and plotting](#13-recording-data-and-plotting)
  14. [The scene editor](#14-the-scene-editor)
- [Examples](#examples)
- [Cheat sheet](#cheat-sheet)
- [How it works](#how-it-works)
- [Accuracy: checked against textbook physics](#accuracy-checked-against-textbook-physics)
- [Project structure](#project-structure)
- [Limitations and future work](#limitations-and-future-work)
- [References](#references)
- [License](#license)

---

## Features
- **One line to watch it:** `ps.show(world)` opens a window and runs the simulation, like `plt.show()`.
- **One line to save it:** `ps.savefig(world, 'out.gif')` writes a PNG or an animated GIF, like `plt.savefig()`.
- **One line to measure it:** `hist = ps.run(world, 5)` records positions, speeds and energies, ready for `plt.plot(hist.t, hist[ball].y)`.
- **SI units:** positions in metres, speeds in m/s, masses in kg, gravity 9.81 m/s². Numbers go straight into textbook formulas; the viewer turns metres into pixels for you.
- **matplotlib-style shorthand:** format strings (`'r'`, `'b-'`, `'tab:orange.'`) and named colors.
- **12 material presets:** `'ice'`, `'wood'`, `'rubber'`, `'steel'`, `'sand'`, ... Real surfaces mix: a steel ball barely bounces on sand.
- **Realistic contacts:** bouncing, Coulomb friction, spinning, rolling, and rolling resistance.
- **Ball-vs-ball collisions** that conserve momentum, with spin from glancing hits and stable piles.
- **Boxes and custom shapes:** `ps.Box(...)` and `ps.Polygon(...)` slide, tip over, stack and tumble, mixed freely with balls.
- **Springs** with damping, between bodies or to fixed points: pendulums, wobbly jelly, rope bridges.
- **Joints:** hinges, rigid rods, ropes that go slack, and chains. They hold however heavy the load, so you can build doors, double pendulums, wrecking balls and chain bridges.
- **Floors, walls, ramps and polylines** to build marble runs, bowls, funnels and stairs.
- **A scene editor:** `python -m pysics` opens a window where you place shapes with the mouse and get the code, so you never have to guess coordinates.
- **Pure Python physics:** no NumPy, no C extensions. `pygame-ce` is only needed to draw.
- **Checked against textbook physics:** free fall, sliding, rolling, collisions, ramps, springs and pendulums all match the formulas, with 109 automated tests ([see the numbers](#accuracy-checked-against-textbook-physics)).

---

## Installation
Requires **Python 3.10+**.

```bash
git clone https://github.com/Aung-Myat-Thu-5/Pysics.git
cd Pysics
pip install -e ".[viz]"
```

- `[viz]` installs **pygame-ce** (the window, `ps.show`, `ps.savefig`) and **Pillow** (GIFs).
- The physics alone has no dependencies: `pip install -e .`
- `pip install -e ".[dev]"` also installs **matplotlib** (for plotting `ps.run` data) and **pytest** (for the tests).
- `-e` (editable) means your edits to the source take effect immediately.

Check it works:
```bash
python examples/bouncing_balls.py
```

---

## Quick start

```python
import pysics as ps

# 1. A world: 16 m wide, 8 m tall, with a wooden floor along the bottom
world = ps.World(width=16, height=8, floor='wood')

# 2. A red rubber ball (radius 0.4 m) at x = 2 m, y = 1.6 m, thrown right at 5 m/s
world.add_body(ps.Body((2, 1.6), 'r', velocity=(5, 0), material='rubber', radius=0.4))

# 3. Watch it
ps.show(world)
```

![Quick start](docs/images/quickstart.gif)

The ball falls, bounces lower each time, starts **spinning** as it lands (watch the spoke), rolls, and slowly stops.

**In the window:** `R` resets, `Space` pauses, `Esc` quits.

---

## Guide

### 1. The world
A `World` holds everything and moves it forward in time.

**Units:** everything you give Pysics is in **SI units**: metres, seconds, kilograms (so m/s for speeds, rad/s for spin, N for forces). The engine computes in SI too. Only the window converts to pixels, at 50 px per metre by default, so a 16 m × 12 m world fills an 800 × 600 window. **y points down**, like the screen, so gravity is (0, +9.81).

```python
import pysics as ps

world = ps.World()                                        # open space, normal gravity
world = ps.World(width=16, height=12)                     # a 16 m x 12 m box with 4 walls
world = ps.World(width=16, height=12, floor='ice')        # ice floor along the bottom
world = ps.World(width=16, height=12, gravity=(0, 1.62))  # the Moon's gravity
world = ps.World(gravity=(0, 0))                          # no gravity: outer space
```

| Option | Default | Meaning |
|---|---|---|
| `gravity` | `(0, 9.81)` | m/s². **y points down**, so positive y is downward. |
| `width`, `height` | `None` | Size of the box in metres. Each one given adds walls; leave out for open space. |
| `floor` | `None` | A material name (`'wood'`) or a `ps.Floor(...)`. |
| `restitution` | `0.7` | Bounciness of the walls, and of bodies without a material. |
| `friction` | `0.3` | Ball-vs-ball friction for bodies without a material. |
| `iterations` | `6` | Contact-solver passes per step. More = steadier piles, but slower. |

### 2. Bodies
Every body is a solid disk.

```python
ball = world.add_body(ps.Body((8, 2)))                      # white ball at x = 8 m, y = 2 m
ball = world.add_body(ps.Body((8, 2), radius=0.6))          # bigger: radius 0.6 m
ball = world.add_body(ps.Body((8, 2), velocity=(4, -6)))    # thrown right and up, in m/s
ball = world.add_body(ps.Body((8, 2), mass=5))              # explicit mass: 5 kg
peg  = world.add_body(ps.Body((8, 6), static=True))         # never moves: an obstacle
puck = world.add_body(ps.Body((8, 2), fixed_rotation=True)) # never spins: slides
spin = world.add_body(ps.Body((8, 2), angular_velocity=10)) # spinning, rad/s
```

`add_body` returns the body, so you can read it later: `ball.position`, `ball.velocity`, `ball.angle`.

| Option | Default | Meaning |
|---|---|---|
| `position` | `(0, 0)` | Center, in m. A tuple or `ps.Vector2`. |
| `fmt` | `None` | 2nd argument: format string, see [section 3](#3-format-strings-and-colors). |
| `velocity` | `(0, 0)` | m/s |
| `radius` | `0.2` | m |
| `material` | `None` | `'rubber'`, `'steel'`, ... see [section 4](#4-materials). |
| `mass` | density × area × 1 cm | kg. Bodies count as 1 cm thick plates: a 0.2 m rubber ball is 1.4 kg. Without a material the density is 1 g/cm³ (water). |
| `static` | `False` | `True` = never moves (the same as `mass=0`). |
| `friction`, `restitution`, `rolling_resistance` | from the material | Override one property. |
| `color` | white | Any [color](#colors). Overrides the color from `fmt` or the material. |
| `angle`, `angular_velocity` | `0` | Radians and rad/s. Positive = **clockwise** (because y points down). |
| `fixed_rotation` | `False` | `True` = never spins. |

> Everything after `fmt` must be passed by name: `ps.Body((0, 0), velocity=(1, 0))`.

### 3. Format strings and colors
Like `plt.plot(x, y, 'r--')`, the second argument of `Body` is a short **format string**: `[color][style]`.

```python
ps.Body((1.2, 1.6), 'r')         # red, filled
ps.Body((3.2, 1.6), 'r-')        # red outline only
ps.Body((5, 1.6), 'r.')          # red, no spin spoke
ps.Body((7, 1.6), 'r-.')         # red outline, no spoke
ps.Body((9, 1.6), 'tab:blue')    # matplotlib's default blue
ps.Body((11, 1.6), 'gold-')      # gold outline
ps.Body((12.8, 1.6), '#2ecc71')  # any hex color
ps.Body((14.8, 1.6), 'w.')       # white, no spoke
```

![Format strings](docs/images/fmt_strings.png)

| Style | Meaning |
|---|---|
| *(none)* or `o` | filled circle with a spin spoke |
| `-` | outline only |
| `.` | no spin spoke |

#### Colors
Colors work the same everywhere (`fmt`, `color=`, floors, segments, the background):

| Form | Examples |
|---|---|
| matplotlib letters | `'b' 'g' 'r' 'c' 'm' 'y' 'k' 'w'` |
| names | `'red' 'orange' 'gold' 'skyblue' 'navy' 'teal' 'coral' 'lightgray'` ... |
| matplotlib "tab" colors | `'tab:blue' 'tab:orange' 'tab:green' 'tab:red' 'tab:purple'` ... |
| hex | `'#ff8800'`, `'#f80'` |
| 0-255 ints | `(255, 136, 0)` |
| 0-1 floats | `(1.0, 0.5, 0.0)`, like matplotlib |

Typos get a helpful message: `ValueError: Unknown color 'rd'. Did you mean 'red'?`

### 4. Materials
A material sets **friction, bounciness, rolling resistance, density (mass) and color** in one word.

```python
ps.Body((2, 1), material='steel')                # heavy, rolls far, bounces a little
ps.Body((2, 1), material='superball')            # very bouncy
ps.Body((2, 1), material='rubber', restitution=0.3)   # rubber, but less bouncy
ps.Floor(10, 'ice')                              # slippery floor at y = 10 m
```

Below, the same rubber ball is dropped on **concrete, wood, carpet and sand**:

![Materials](docs/images/materials_floors.gif)

| Material | Friction μ | Restitution | Rolling resistance | Density (g/cm³) |
|---|---|---|---|---|
| `ice` | 0.03 | 0.3 | 0.002 | 0.92 |
| `wood` | 0.4 | 0.5 | 0.01 | 0.6 |
| `concrete` | 0.6 | 0.6 | 0.01 | 2.4 |
| `steel` | 0.5 | 0.6 | 0.001 | 7.8 |
| `glass` | 0.4 | 0.7 | 0.002 | 2.5 |
| `plastic` | 0.35 | 0.6 | 0.008 | 1.0 |
| `rubber` | 0.9 | 0.85 | 0.015 | 1.1 |
| `superball` | 0.8 | 0.95 | 0.01 | 1.1 |
| `carpet` | 0.7 | 0.1 | 0.05 | 0.3 |
| `grass` | 0.45 | 0.25 | 0.08 | 0.4 |
| `sand` | 0.6 | 0.05 | 0.2 | 1.6 |
| `mud` | 0.3 | 0.0 | 0.3 | 1.8 |

`ps.materials()` lists the names. The values are realistic approximations, not lab measurements. Mass = density × area × 1 cm thickness (the world is flat, so bodies are thin plates).

**When two materials touch, they mix**, like real surfaces:
- **friction** and **restitution**: geometric mean √(a·b). Rubber on ice is grippier than ice on ice; a steel ball barely bounces on sand.
- **rolling resistance**: the larger value wins. A soft floor *or* a soft ball is enough to slow rolling.
- A body **without** a material uses the floor's values unchanged.

Make your own:
```python
bouncy_wood = ps.Material('bouncy wood', friction=0.4, restitution=0.9,
                          rolling_resistance=0.01, density=0.6, color=(200, 150, 90))
ps.Body((2, 1), material=bouncy_wood)
```

### 5. Floors
A floor is a flat, infinite horizontal surface. Nothing can fall through it, however fast it moves.

```python
ps.World(width=16, height=12, floor='wood')              # along the bottom (y = height)
ps.World(width=16, height=12, floor=ps.Floor(9, 'ice'))  # at y = 9 m
ps.Floor(9, 'ice', friction=0.2)                         # ice, but grippier
ps.Floor(9, friction=0.4, restitution=0.6)               # no preset: just numbers
ps.Floor(9, 'grass', color='darkgray')                   # change the look
```

### 6. Ramps and walls
Segments are static lines with rounded ends, for ramps, walls, bowls and funnels.

```python
world = ps.World(width=16, height=8)
world.add_segment((0.8, 1.6), (15.2, 5.2), 'wood', thickness=0.12)   # wooden ramp
world.add_segment((0.8, 4), (15.2, 7.6), 'ice', thickness=0.12)      # ice ramp
world.add_body(ps.Body((1.2, 1), 'tab:orange', material='rubber', radius=0.36))    # rolls
world.add_body(ps.Body((1.2, 3.4), 'c', material='steel', radius=0.36, fixed_rotation=True))  # slides
ps.show(world)
```

![Ramps](docs/images/ramps.gif)

*Top: a rubber ball **rolls** down wood (it spins). Bottom: a steel puck **slides** down ice (no spin).*

Connected segments through a list of points:
```python
world.add_polyline([(0, 9.6), (3.6, 11.6), (12.4, 11.6), (16, 9.6)], 'concrete')   # a bowl
world.add_polyline([(2, 2), (4, 2), (4, 3), (6, 3), (6, 4)])                        # stairs
```

Segments take the same options as floors (`material`, `friction`, `restitution`, `rolling_resistance`, `color`), plus `thickness` (default 0.08 m).

### 7. Boxes and custom shapes
`ps.Box` and `ps.Polygon` make bodies with corners. They take every option a `Body` takes (`velocity`, `material`, `static`, `angle`, ...).

```python
import math
import pysics as ps

world = ps.World(width=16, height=12, floor=ps.Floor(11.2, 'wood'))

world.add_body(ps.Box((8, 6), 1.6, 0.8))                          # center, width, height (m)
world.add_body(ps.Box((8, 4), 1.6, 0.8, 'tab:blue', material='wood', angle=math.radians(20)))
world.add_body(ps.Box((12, 10), 0.8, 2.4, 'lightgray', static=True))    # a fixed pillar

world.add_body(ps.Polygon([(2, 2), (3.2, 2), (2.6, 1)], 'gold'))        # triangle: list the corners
world.add_body(ps.Polygon([(4, 1), (5.2, 1.2), (5.4, 2), (4.6, 2.4), (3.8, 1.8)],
                          'tab:green', material='rubber'))              # any convex shape
ps.show(world)
```

![Boxes and shapes](docs/images/boxes.gif)

*[examples/boxes.py](examples/boxes.py): a steel ball hits a tower of planks, crates slide down ice, and polygons tumble into a steel cup.*

- **`ps.Box(center, width, height)`**: `center` is the middle of the box. `angle` tilts it (radians, clockwise on screen).
- **`ps.Polygon(points)`**: corners in metres, in order around the edge (either direction). The body's `position` becomes the shape's **center of mass**.
- Mass is density × area, and the moment of inertia is computed from the shape, so a long plank is harder to spin than a cube.
- Boxes don't roll: a box pushed along the floor **slides** and stops after v²/(2μg). A tall box on a grippy slope **tips over** once tan θ > width/height.
- Moving shapes must be **convex** (no dents). For a fixed shape of any outline, such as a cup, use a closed polyline:

```python
world.add_polyline([(11.2, 7.6), (12, 9.4), (14, 9.4), (14.8, 7.6)], 'steel')   # an open cup
world.add_polyline([(0, 0), (2, 0), (1, 0.8), (2, 1.6), (0, 1.6)], closed=True)   # closed outline
```

Tired of guessing coordinates? Draw the scene with the [scene editor](#14-the-scene-editor).

### 8. Springs
A spring connects two bodies, or a body and a fixed point. It pulls with **Hooke's law**, F = k·x (x = how far it is stretched or squashed), plus optional **damping** that makes the bouncing die out.

```python
import pysics as ps

world = ps.World(width=16, height=12, floor='wood')

ball = world.add_body(ps.Body((3, 4), 'r', radius=0.3))
world.add_spring(ball, (3, 0.5), stiffness=40)                 # hang it from a fixed point

a = world.add_body(ps.Body((7, 3), 'gold'))
b = world.add_body(ps.Body((9, 3), 'c'))
world.add_spring(a, b, stiffness=100, damping=1)               # between two bodies

box = world.add_body(ps.Box((13, 4), 1.2, 0.6, 'tab:blue'))
world.add_spring(box, (13, 0.5), stiffness=300, damping=5, anchor_a=(0.6, -0.3))   # hung by a corner
ps.show(world)
```

![Springs](docs/images/springs.gif)

*[examples/springs.py](examples/springs.py): three weights on springs of different stiffness, a jelly made of balls and springs, and a rope bridge of planks that catches falling crates.*

| Option | Default | Meaning |
|---|---|---|
| `stiffness` | `50` | k in N/m: the pull per metre of stretch. |
| `damping` | `0` | c in N·s/m: resists the ends moving apart or together, so bouncing settles. |
| `length` | the distance now | Rest length in m: the spring pulls when longer, pushes when shorter. |
| `anchor_a`, `anchor_b` | the center | Where it's attached, as an offset from the body's center in the body's own frame (it turns with the body). Off-center springs make bodies turn. |
| `color`, `coils`, `width` | | Drawing only. |

- They behave like the textbook: a mass on a spring bounces with period 2π√(m/k), a hanging ball stretches its spring by mg/k, and damping shrinks each swing by e^(−cT/2m) ([see the numbers](#accuracy-checked-against-textbook-physics)).
- `ps.run` records the energy stored in springs (`hist.elastic_energy`), and `hist.energy` includes it, so you can watch energy being conserved in an undamped spring.
- Springs only pull on the bodies at their ends; other bodies pass through them.
- Very stiff springs on light bodies can become unstable and shoot off. Keep stiffness ÷ mass below about 10,000 (with the default time step of 1/120 s).

### 9. Joints: hinges, rods, ropes and chains
A spring stretches. A **joint** doesn't: it holds two bodies together exactly, however heavy the load.

```python
import pysics as ps

world = ps.World(width=16, height=12, floor='wood')

ball = world.add_body(ps.Body((2, 3), 'r', radius=0.3))
world.add_rod(ball, (4, 1))                         # pendulum: a ball on a rigid 2.8 m rod

bob = world.add_body(ps.Body((6, 4), 'gold', radius=0.3))
world.add_rope(bob, (7, 1), length=4)               # a rope: it's slack now, the ball falls first

door = world.add_body(ps.Box((9.5, 2), 1, 2, 'tab:blue'))
world.add_hinge(door, (9, 1))                       # pinned to the world by a corner: it swings

arm1 = world.add_body(ps.Box((11.75, 1), 1.5, 0.12, 'c'))
arm2 = world.add_body(ps.Box((12.5, 1.75), 0.12, 1.5, 'm'))
world.add_hinge(arm1, (11, 1))                      # a double pendulum: one bar pinned to the world,
world.add_hinge(arm1, arm2, (12.5, 1))              # the other pinned to the end of the first

links = world.add_chain((2, 7), (14, 7), links=16, length=13, fmt='tab:brown')   # 16 hinged links, sagging
ps.show(world)
```

![Joints](docs/images/joints.gif)

*[examples/joints.py](examples/joints.py): a wrecking ball on a rope knocks over a tower, a double pendulum swings chaotically, and two crates land on a chain bridge.*

| Function | What it does |
|---|---|
| `world.add_hinge(body, (x, y))` | Pins the body to the world at (x, y). It can still turn about that point. |
| `world.add_hinge(a, b, (x, y))` | Pins two bodies together at (x, y), like a door hinge or an elbow. |
| `world.add_rod(a, b)` | Keeps a fixed distance between two bodies, or a body and a point `(x, y)`: a rigid, weightless rod. Pushes and pulls. |
| `world.add_rope(a, b, length=...)` | The ends can't get further apart than `length`, but it goes slack (and drawn sagging) when they come closer. Only pulls. |
| `world.add_chain(start, end, links=10)` | A chain of thin boxes hinged end to end between two points (or bodies). Returns the list of links. |

| Option | Default | Meaning |
|---|---|---|
| `length` | the distance now | Rod and rope length in m. For a chain: its total length (longer than the gap = it sags). |
| `anchor_a`, `anchor_b` | the center | Rods and ropes: where they're attached, as an offset in the body's own frame. |
| `collide` | `False` | Whether the two joined bodies still bump into each other. |
| `attach_start`, `attach_end` | `True` | Chains: `False` leaves that end free (a chain hanging from one point). |
| `width`, `fmt`, `material`, ... | | Chains: the links' thickness and look, as for `ps.Box`. |
| `color`, `thickness` | | Drawing only. |

- They behave like the textbook: a ball on a rod swings with period 2π√(L/g), a bar hinged at one end like a physical pendulum, 2π√(I/(mgd)), and a 60° swing keeps its energy to within 1 % ([see the numbers](#accuracy-checked-against-textbook-physics)).
- A joint is solved like a collision, as an impulse that stops the ends moving apart, not as a force. So it can't blow up like a very stiff spring: a chain of 20 light links holds a 50 kg weight.
- Joined bodies ignore each other in collisions (unless `collide=True`); they still collide with everything else.
- The rope and rod themselves are weightless and don't collide. For a rope that bodies can hit, use a chain.

### 10. Spin, rolling and friction
Bodies spin, and friction acts on the **point that touches the surface**, not on the center. That gives real rolling:

- A ball thrown sliding onto a floor slows down **and** starts spinning, until the bottom of the ball stops slipping. From then on it **rolls** at ⅔ of its landing speed (exactly what a solid disk does).
- **Rolling resistance** then slowly stops it (higher on carpet and sand, lower on steel and ice).
- `fixed_rotation=True` turns this off: the body slides like a hockey puck and stops after v²/(2μg).
- On a slope, a ball rolls down at ⅔·g·sinθ, and a puck slides at g(sinθ − μ cosθ). A puck stays put if μ > tanθ.

```python
world = ps.World(width=16, height=6, floor='concrete')
world.add_body(ps.Body((1, 5.6), 'r', velocity=(8, 0), material='rubber'))           # rolls far
world.add_body(ps.Body((1, 4.8), 'c', velocity=(8, 0), fixed_rotation=True))  # slides, stops quickly
ps.show(world)
```

### 11. Collisions
Bodies collide with each other automatically: they bounce, push, and spin each other on glancing hits.

```python
world = ps.World(width=16, height=4, gravity=(0, 0), restitution=1.0)
world.add_body(ps.Body((2, 2), 'r', velocity=(6, 0), radius=0.5))
world.add_body(ps.Body((8, 2), 'b', radius=0.5))         # same mass: they swap velocities
ps.show(world)
```

- Momentum is conserved. Heavy bodies push light ones (a steel ball knocks a wooden one away).
- `static=True` bodies are immovable obstacles, like pins in a pinball machine.
- Piles and stacks settle and stay still.

### 12. Showing and saving

```python
ps.show(world)                                  # window sized to the world: 50 px per metre
ps.show(world, scale=100)                       # zoom in: 100 px per metre
ps.show(world, background='white', title='My experiment', fps=60)

ps.savefig(world, 'start.png')                  # picture of the world as it is now
ps.savefig(world, 'after_2s.png', t=2.0)        # simulate 2 s, then take the picture
ps.savefig(world, 'movie.gif', duration=5)      # 5-second animated GIF
```

| Window key | Action |
|---|---|
| `R` | reset to the start |
| `Space` | pause / resume |
| `Esc` | quit |

`scale` (pixels per metre) only changes the picture, never the physics. A world without a width and height opens an 800 × 600 window.

`show` blocks until the window is closed, like `plt.show()`. `savefig` never opens a window and **doesn't change your world**; it simulates a copy. Every image in this README was made with `savefig` ([docs/make_images.py](docs/make_images.py)).

### 13. Recording data and plotting
`ps.run(world, seconds)` simulates without a window and records everything, so you can plot it with matplotlib, like a lab experiment:

```python
import matplotlib.pyplot as plt
import pysics as ps

world = ps.World(width=16, height=12, restitution=0.7)
ball = world.add_body(ps.Body((8, 2)))

hist = ps.run(world, 5)                # 5 seconds, recorded every step

plt.plot(hist.t, hist[ball].y)         # y position over time
plt.xlabel('time (s)'); plt.ylabel('y (m)')
plt.gca().invert_yaxis()               # y points down in Pysics - flip it so "up" is up
plt.show()
```

`hist[ball]` (or `hist[0]`, by the order bodies were added) has one list per quantity, the same length as `hist.t`:

| Attribute | Meaning |
|---|---|
| `x`, `y` | position (m) |
| `vx`, `vy`, `speed` | velocity (m/s) |
| `angle`, `angular_velocity` | rotation (rad, rad/s) |
| `kinetic_energy` | ½mv² + ½Iω² (moving + spinning), in joules |
| `potential_energy` | gravity's stored energy, measured from y = 0, in joules |
| `energy` | kinetic + potential. `hist.energy` is the total over all bodies, plus the energy stored in springs (`hist.elastic_energy`). |

```python
hist = ps.run(world, 5, every=4)                           # keep every 4th step only
hist = ps.run(world, 60, until=lambda w: ball.velocity.x <= 0)   # stop as soon as it stops
```

`ps.run` really moves the world forward: `ps.show(world)` afterwards carries on from where it ended.

![Pysics vs theory](docs/images/experiments.png)

*[examples/experiments.py](examples/experiments.py): six classic experiments recorded with `ps.run`, each compared with its textbook formula.*

#### Stepping by hand
For full control, call `world.step(dt)` yourself. It moves time forward by `dt` seconds:

```python
world = ps.World(floor=ps.Floor(10, 'wood'))
ball = world.add_body(ps.Body((0, 2)))

for _ in range(120):                   # 1 second at dt = 1/120
    world.step(1 / 120)

print(ball.position, ball.velocity.length())
```

Useful values on a body: `position`, `velocity`, `angle`, `angular_velocity`, `mass`, `radius`.
`ps.Vector2` supports `+ - * /`, `.length()`, `.dot()`, `.cross()`, `.normalized()`, `.perp()`.

### 14. The scene editor
Figuring out coordinates by hand is tedious. The editor lets you place shapes with the mouse and writes the code for you:

```bash
python -m pysics                            # a 16 m x 12 m world
python -m pysics --width 20 --height 10     # world size in metres
pysics-editor                               # the same, once installed with pip install -e .
```

![Scene editor](docs/images/editor.png)

1. Pick a **tool** and draw:

   | Tool | How |
   |---|---|
   | Ball | press at the center, drag out the radius |
   | Box | drag from corner to corner |
   | Polygon | click each corner; double-click, Enter or right-click to finish |
   | Ramp / wall | drag from start to end |
   | Floor | click where the floor goes |
   | Select / move | click a shape, drag it; **Delete** removes it, **Q / E** rotate it 15° |

2. Choose a **color**, a **material** and **Static** before drawing, or select a shape and change them.
3. **Get code** shows the script, copies it to the clipboard and prints it in the terminal. **Run** opens the scene in `ps.show` right away. **Save as .py** writes it to a file.

The status bar always shows the mouse position in metres, and "Snap to 0.2 m grid" keeps the numbers round. The editor generates code like this:

```python
import pysics as ps

world = ps.World(width=16, height=12, floor=ps.Floor(10.8, 'wood'))
world.add_segment((0.8, 3), (8.4, 6), 'ice')
world.add_body(ps.Body((1.6, 2), 'red', material='rubber', radius=0.4))
world.add_body(ps.Box((12.2, 10.1), 2, 1.4, 'tab:blue', material='wood'))
world.add_body(ps.Polygon([(9, 2), (10.4, 2), (9.6, 0.8)], 'gold'))

ps.show(world)
```

A dented polygon can't move, so the editor writes it as a fixed outline (`add_polyline(..., closed=True)`). The editor uses tkinter, which comes with Python.

---

## Examples
| | |
|---|---|
| **[bouncing_balls.py](examples/bouncing_balls.py)**: four materials and four format strings on a wooden floor | ![Bouncing balls](docs/images/bouncing_balls.gif) |
| **[ball_pit.py](examples/ball_pit.py)**: 80 random balls of mixed materials, falling onto static pegs and settling into a pile | ![Ball pit](docs/images/ball_pit.gif) |
| **[marble_run.py](examples/marble_run.py)**: marbles roll down wood, slide down ice, and rock in a bowl | ![Marble run](docs/images/marble_run.gif) |
| **[boxes.py](examples/boxes.py)**: boxes, planks, a triangle and a pentagon, with ramps, a cup and a wrecking ball | ![Boxes](docs/images/boxes.gif) |
| **[springs.py](examples/springs.py)**: weights bouncing on springs, a jelly of balls and springs, and a rope bridge catching crates | ![Springs](docs/images/springs.gif) |
| **[joints.py](examples/joints.py)**: a wrecking ball on a rope, a chaotic double pendulum, and a chain bridge catching crates | ![Joints](docs/images/joints.gif) |
| **[experiments.py](examples/experiments.py)**: free fall, sliding vs rolling, bouncing, ramps, a mass on a spring and pendulums, plotted against the textbook formulas (needs matplotlib) | ![Experiments](docs/images/experiments.png) |

```bash
python examples/bouncing_balls.py
python examples/ball_pit.py
python examples/marble_run.py
python examples/boxes.py
python examples/springs.py
python examples/joints.py
python examples/experiments.py
```

---

## Cheat sheet

```python
import pysics as ps
import matplotlib.pyplot as plt                    # only for plotting ps.run data

# ---- World ------------------------------------------------------------------------------
world = ps.World(width=16, height=12)              # 16 m x 12 m box with walls
world = ps.World(width=16, height=12, floor='wood')
world = ps.World(gravity=(0, 0))                   # no gravity

# ---- Bodies ---------------------------------------------------------------------------
world.add_body(ps.Body((x, y)))                    # white ball, x and y in metres
world.add_body(ps.Body((x, y), 'r'))               # red      'r-' outline   'r.' no spoke
world.add_body(ps.Body((x, y), material='rubber')) # material preset
world.add_body(ps.Body((x, y), velocity=(vx, vy), radius=0.4, mass=5))   # m/s, m, kg
world.add_body(ps.Body((x, y), static=True))       # immovable obstacle
world.add_body(ps.Body((x, y), fixed_rotation=True))   # slides, never spins
world.add_body(ps.Box((x, y), w, h, 'b', angle=0.3))  # box: center, width, height
world.add_body(ps.Polygon([(x1, y1), (x2, y2), (x3, y3)], 'gold'))   # convex shape

# ---- Surfaces ----------------------------------------------------------------------------
ps.Floor(y, 'ice')                                 # floor at height y
world.add_segment((x1, y1), (x2, y2), 'wood', thickness=0.12)   # ramp / wall
world.add_polyline([(x1, y1), (x2, y2), (x3, y3)], 'concrete')
world.add_polyline(points, closed=True)            # fixed outline of any shape

# ---- Springs -----------------------------------------------------------------------------
world.add_spring(ball, (x, y), stiffness=40)       # to a fixed point, k in N/m
world.add_spring(a, b, stiffness=100, damping=1)   # between two bodies, c in N*s/m

# ---- Joints ------------------------------------------------------------------------------
world.add_hinge(door, (x, y))                      # pin a body to the world
world.add_hinge(a, b, (x, y))                      # pin two bodies together
world.add_rod(ball, (x, y))                        # rigid rod: fixed distance
world.add_rope(ball, (x, y), length=3)             # rope: at most 3 m, goes slack
links = world.add_chain((x1, y1), (x2, y2), links=10, length=8)   # hinged links

# ---- Run ---------------------------------------------------------------------------------
ps.show(world)                                     # window: R reset, Space pause, Esc quit
ps.show(world, scale=100)                          # 100 px per metre (default 50)
ps.savefig(world, 'pic.png', t=1.0)                # image after 1 s
ps.savefig(world, 'movie.gif', duration=4)         # animated GIF
world.step(1 / 120)                                # advance 1/120 s yourself

# ---- Measure & plot ----------------------------------------------------------------------
hist = ps.run(world, 5)                            # simulate 5 s, record every step
plt.plot(hist.t, hist[ball].y)                     # also .x .vx .vy .speed .angle .energy ...
hist = ps.run(world, 60, until=lambda w: ball.velocity.x <= 0)   # stop early
```

```bash
python -m pysics                                   # scene editor: draw it, get the code
```

| Format string | | Colors | |
|---|---|---|---|
| `'r'` | red, filled | `'r' 'g' 'b' 'c' 'm' 'y' 'k' 'w'` | letters |
| `'r-'` | outline | `'red' 'gold' 'skyblue'` ... | names |
| `'r.'` | no spoke | `'tab:blue'` ... | matplotlib tab10 |
| `'r-.'` | outline, no spoke | `'#ff8800'` `(255,136,0)` `(1.0,0.5,0.0)` | hex / ints / floats |

| Materials | | | |
|---|---|---|---|
| slippery: `ice` | hard: `concrete` `steel` `glass` | bouncy: `rubber` `superball` | soft: `carpet` `grass` `sand` `mud` |
| everyday: `wood` `plastic` | | | |

| Conventions | |
|---|---|
| Units | **SI**: metres, seconds, kilograms, radians. Gravity default 9.81 m/s². The window draws 50 px per metre. |
| Axes | x to the right, **y down** (like screen coordinates). |
| Angles | positive = **clockwise** on screen. |
| Mass | kg: density × area × 1 cm (density 1 g/cm³ without a material). `mass=0` or `static=True` = immovable. |
| Time step | `ps.show` steps at a fixed 1/120 s, whatever the frame rate. |

---

## How it works
Each call to `world.step(dt)`:

1. **Forces:** gravity, and springs: F = k·(length − rest length) + c·(stretching speed), along the spring, equal and opposite on its two ends. A spring attached off-center also turns the body (torque r × F).
   **Integrate** (semi-implicit Euler): add the forces to every velocity, then move every body using the *new* velocity. This order is more stable than plain Euler, and it keeps the energy of an undamped spring constant over time instead of letting it grow.
   `v += (F/m)·dt`, `x += v·dt`, `ω += (τ/I)·dt`, `θ += ω·dt`
   **With joints**, the order changes a little (as in Box2D): first the velocities are updated and the joints fix them, and only then do the bodies move. See [joints](#joints-in-the-solver) below.
2. **Find contacts:** every pair of overlapping circles (compared via squared distances, so no square roots).
3. **Solve contacts**, 6 passes so that pushes travel through piles:
   - **Push apart** overlapping bodies, in proportion to 1/m (static bodies don't move).
   - **Bounce:** a collision impulse along the contact normal, `j = −(1+e)·v_approach / (1/m₁ + 1/m₂)`. Very slow impacts don't bounce, which lets bodies come to rest instead of buzzing.
   - **Friction** (Coulomb): a sideways impulse at the **contact point** that stops the surfaces slipping, capped at μ·j. Because it acts off-center it also changes spin, and that one rule is what makes balls roll.
   - **Rolling resistance:** a small torque, Crr·N·r, against the spin. It comes from the ball and floor squashing slightly. A ball stops completely once this torque can remove all its angular momentum about the contact point (L = Iω + m·r·v).
   - Floors and segments use the same solver: a segment contact is a flat surface at the nearest point on the segment.
4. **Boxes and polygons** use the **Separating Axis Theorem**: two convex shapes overlap only if no edge direction separates them. The edge that overlaps least gives the contact normal, and clipping the other shape's nearest edge against it gives up to **two contact points** (a box lying flat touches at both corners).
   - The two points are solved **together** (a 2×2 "block" solve). Solving them one after another would tilt the box before the second point is handled, so a box landing flat would start to spin.
   - A corner hovering within 1 cm of a surface still counts as a contact (a *speculative* contact). It may only move in as far as its gap. Without this, a resting box rocks from corner to corner.
   - Friction over all solver passes is limited by μ × the **total** normal push of the step, the Coulomb law. Without that limit, a box on a slope creeps downhill.

#### Joints in the solver
A joint is a **constraint**: a rule the bodies must obey, like "these two points stay together" (a hinge) or "these two points stay 2 m apart" (a rod). Each step:

1. **Velocities:** in 20 quick passes, every joint applies an impulse, equal and opposite on its two bodies, that removes the part of the velocity that would break the rule. A hinge solves a 2×2 system (x and y at once); a rod or rope works along the line between its ends. A rope may only pull, so its total impulse is kept ≤ 0. Each joint starts from the impulse it needed last step (**warm starting**), so a hanging chain already carries its weight instead of sagging and being pulled back up.
2. **Move** every body with its corrected velocity.
3. **Positions:** rounding leaves tiny gaps. In each contact pass, every joint moves its bodies half of the way back together (at most 5 cm per pass, so a heavy weight can't fling light links around).

One detail matters for energy: the velocity still fits *last* step's shape. Removing what doesn't fit would cut a little off the speed every step, and a big pendulum would lose most of its swing in 20 s. Instead the first passes push along the direction **halfway between** last step's shape and now, which turns the velocity without shrinking it, like the real pull of a rod. With that, a 60° swing keeps its energy to within 1 %.

The window runs physics at a **fixed time step** (1/120 s) using an accumulator, separate from the drawing frame rate. That keeps results the same on fast and slow computers.

All physics happens in SI units. Drawing is the only place where metres become pixels (`ps.show(scale=50)`), so zooming the picture can never change the result.

---

## Accuracy: checked against textbook physics
The test suite ([tests/test_physics.py](tests/test_physics.py)) sets up classic experiments and asserts that the result matches the formula. [tests/physics_checks.py](tests/physics_checks.py) prints the same experiments as a readable report:

| Experiment | Pysics | Theory |
|---|---|---|
| Light and heavy body dropped for 1 s | both 4.946 m | same for both masses (Galileo); ½gt² = 4.905 m (the gap is the Euler time step) |
| Puck sliding at 6 m/s, μ = 0.4 | stops after 4.612 m | v²/(2μg) = 4.587 m |
| Ball starts sliding at 6 m/s, then rolls | rolls at 4.000 m/s | ⅔ × 6 = 4 m/s (solid disk) |
| Rolling ball, rolling resistance 0.05 | stops after 12.24 s | v / (⅔·Crr·g) = 12.23 s |
| Ball rolls down a 30° ramp, 1 s | 3.270 m/s | ⅔·g·sin 30° = 3.270 m/s |
| Puck slides down a 30° ice ramp, 1 s | 4.650 m/s | g(sin 30° − μ cos 30°) = 4.650 m/s |
| Puck on a 10° slope, μ = 0.5 | moves 0.000 mm in 2 s | stays (μ > tan 10°) |
| 1 kg hits 3 kg head-on at 2 m/s, e = 1 | −1.000 and +1.000 m/s | −1 and +1 m/s, momentum conserved |
| Equal masses head-on, e = 1 | velocities swap | velocities swap (Newton's cradle) |
| Stack of 5 balls on a floor | moves 0.0000 mm in 1 s | stays still |
| Box sliding at 6 m/s, μ = 0.4 | stops after 4.612 m | v²/(2μg) = 4.587 m (a box can't roll) |
| Box slides down a 30° ramp, μ = 0.2, 1 s | 3.206 m/s | g(sin 30° − μ cos 30°) = 3.206 m/s |
| Box on a 10° slope, μ = 0.5 | moves 0.0000 mm in 2 s | stays (μ > tan 10°) |
| Tall box (0.4 m × 1.2 m) on a grippy slope | stands at 12°, tips at 25° | tips when tan θ > w/h, i.e. above 18.4° |
| Stack of 5 boxes | moves 0.0000 mm in 1 s | stays still |
| Ball hits a box off-center, e = 1 | momentum, angular momentum and energy unchanged | all conserved |
| Bouncing ball, e = 0.7 | each peak is 0.49 × the last | e² = 0.49 |
| Mass on a spring, k = 40 N/m | period 1.1136 s | 2π√(m/k) = 1.1137 s |
| Ball hanging on a spring, k = 40 N/m | stretches 0.3082 m | mg/k = 0.3082 m |
| Damped spring, c = 0.5 N·s/m | each swing 0.801 × the last | e^(−cT/2m) = 0.801 |
| Pendulum: 2 m, 5°, on a stiff spring | period 2.8397 s | 2π√(L/g)·(1 + θ²/16) = 2.8397 s |
| Pendulum: 2 m, 5°, on a rod (joint) | period 2.83832 s, rod length 2.000000 m | 2π√(L/g)·(1 + θ²/16) = 2.83836 s |
| Bar (2 m) hinged at one end, 5° | period 2.31764 s | 2π√(I/(mgd))·(1 + θ²/16) = 2.31769 s |
| 60° swing on a rod, 30 s | energy within 0.87 % of the swing energy | conserved |
| Two hinged boxes spinning in space | momentum, angular momentum and energy unchanged | all conserved |
| Chain of 20 links holding 5 kg | worst gap at a pin 0.11 mm | 0 (rigid) |
| Energy in free flight, 2 s (1.26 kg ball) | loses 1.0078 J (0.85 %) | ½mg²dt² per step = 1.0078 J: the known Euler error |

Run it yourself:
```bash
pip install pytest
python -m pytest              # 109 tests: physics, shapes, springs, joints, editor, API, window and images
python tests/physics_checks.py   # the printed report
```

---

## Project structure
```
Pysics/
├── pysics/                 the package (import pysics as ps)
│   ├── __init__.py         public API
│   ├── vector_math.py      Vector2: 2D vector math
│   ├── body.py             Body: circles with mass, spin, materials, format strings
│   ├── world.py            World: integration, collision detection, contact solver
│   ├── floor.py            Floor: infinite horizontal surface
│   ├── segment.py          Segment: static ramps and walls
│   ├── spring.py           Spring: Hooke's law with damping
│   ├── joints.py           Hinge, DistanceJoint (rods and ropes), chain shapes
│   ├── materials.py        material presets and mixing rules
│   ├── colors.py           matplotlib-style color parsing
│   ├── shapes.py           ps.Box, ps.Polygon: area, center of mass, inertia
│   ├── collision.py        where shapes touch: SAT + clipping for polygons
│   ├── history.py          ps.run(): record a simulation for plotting
│   ├── editor.py           the scene editor (python -m pysics), tkinter
│   └── viewer.py           ps.show() and ps.savefig() (pygame-ce)
├── examples/               runnable demos
├── tests/                  pytest suite (physics, shapes, springs, joints, editor, API) + printed report
├── docs/make_images.py     regenerates every image in this README
└── pyproject.toml          package metadata (pip install -e .)
```

---

## Limitations and future work
**Current limitations**
- Moving shapes are circles and **convex** polygons. Dented shapes can only be fixed outlines (`add_polyline`). Floors are horizontal; use segments for slopes.
- Walls (the world's edges) are frictionless. Use a floor for a surface with friction.
- Collision detection checks every pair (O(n²)), in pure Python. Smooth up to about 100 balls, or about 30 boxes (polygons cost more: up to two contact points each, plus the corner tests).
- Very fast balls can pass through thin segments (about 30 m/s for a 0.2 m ball and a 0.08 m segment). Floors can't be passed through.
- y points down (like the screen), so gravity is (0, +9.81) and "up" is negative y.
- Springs are forces, stepped like everything else, so very stiff springs can become unstable (keep stiffness ÷ mass below about 10,000). Springs don't collide with anything.
- Joints are solved in passes, so a long chain carrying a very heavy load stretches a little (a 50 kg weight on 20 light links: about 6 mm at the worst pin). Hinges have no limits or motors yet.
- Separating overlapping bodies causes a slight drift in angular momentum during collisions (it shrinks with smaller time steps).

**Possible next steps:** mouse interaction (drag and throw), joint limits and motors (a hinge that only turns 90°, a powered wheel), dented moving shapes (split into convex pieces), a spatial grid for speed, an option for y pointing up.

---

## References
**Libraries used**
- [pygame-ce](https://github.com/pygame-community/pygame-ce) (LGPL): window, drawing and image saving in `ps.show` / `ps.savefig`.
- [Pillow](https://python-pillow.org/) (MIT-CMU license): animated GIF output in `ps.savefig`.

**Ideas and algorithms**
- [matplotlib](https://matplotlib.org/): the API style (`show`, `savefig`, format strings, color names). The `tab:` colors use the values of matplotlib's tab10 palette. matplotlib itself is used only in the plotting example, not by the engine.
- [pytest](https://pytest.org/) (MIT): the test suite.
- Erin Catto, *Iterative Dynamics with Temporal Coherence* (GDC 2005) and *Fast and Simple Physics using Sequential Impulses* (GDC 2006): the impulse-based contact solver with repeated passes and position correction, as used in Box2D.
- Erin Catto, *Box2D* and *Contact Manifolds* (GDC 2007): the polygon collision approach used in `collision.py` (separating axes, reference/incident edge, clipping to two contact points) and the 2×2 block solver for two-point contacts. Pysics's code is written from scratch, following the published algorithms.
- Speculative contacts (Paul Firth, *Speculative Contacts*, 2011; Erin Catto, *Continuous Collision*, GDC 2013): the idea behind the 1 cm contact margin in `collision.py`.
- [tkinter](https://docs.python.org/3/library/tkinter.html) (part of Python): the scene editor window.
- Glenn Fiedler, [*Fix Your Timestep!*](https://gafferongames.com/post/fix_your_timestep/) (2004): the fixed-time-step accumulator in `ps.show`.
- Erin Catto, *Modeling and Solving Constraints* (GDC 2009) and Box2D's revolute and distance joints: joints as velocity constraints solved with sequential impulses and warm starting, then a separate position correction. The mid-step direction for the first passes is Pysics's own tweak.
- Hooke's law and the damped harmonic oscillator: standard mechanics, used for `spring.py` and its tests.
- The Coulomb friction model, the coefficient of restitution, and the [rolling resistance](https://en.wikipedia.org/wiki/Rolling_resistance) coefficient: standard mechanics. Material values are approximations of typical published values.

---

## License
[MIT](LICENSE) © 2026 Aung-Myat-Thu-5
