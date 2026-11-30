# Pysics

**A small 2D physics engine for Python with a matplotlib-style API.**
Describe a world in a few lines, then `ps.show(world)`, and it runs.

```python
import pysics as ps

world = ps.World(width=800, height=400, floor='wood')
world.add_body(ps.Body((100, 80), 'r', velocity=(250, 0), material='rubber', radius=20))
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
  7. [Spin, rolling and friction](#7-spin-rolling-and-friction)
  8. [Collisions](#8-collisions)
  9. [Showing and saving](#9-showing-and-saving)
  10. [Running without a window](#10-running-without-a-window)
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
- **matplotlib-style shorthand:** format strings (`'r'`, `'b-'`, `'tab:orange.'`) and named colors.
- **12 material presets:** `'ice'`, `'wood'`, `'rubber'`, `'steel'`, `'sand'`, ... Real surfaces mix: a steel ball barely bounces on sand.
- **Realistic contacts:** bouncing, Coulomb friction, spinning, rolling, and rolling resistance.
- **Ball-vs-ball collisions** that conserve momentum, with spin from glancing hits and stable piles.
- **Floors, walls, ramps and polylines** to build marble runs, bowls, funnels and stairs.
- **Pure Python physics:** no NumPy, no C extensions. `pygame-ce` is only needed to draw.
- **Checked against textbook physics:** free fall, sliding, rolling, collisions and ramps all match the formulas ([see the numbers](#accuracy-checked-against-textbook-physics)).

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
- `-e` (editable) means your edits to the source take effect immediately.

Check it works:
```bash
python examples/bouncing_balls.py
```

---

## Quick start

```python
import pysics as ps

# 1. A world: 800x400 pixels with a wooden floor along the bottom
world = ps.World(width=800, height=400, floor='wood')

# 2. A red rubber ball, thrown to the right
world.add_body(ps.Body((100, 80), 'r', velocity=(250, 0), material='rubber', radius=20))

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

```python
import pysics as ps

world = ps.World()                                        # open space, normal gravity
world = ps.World(width=800, height=600)                   # a box with 4 walls
world = ps.World(width=800, height=600, floor='ice')      # ice floor along the bottom
world = ps.World(width=800, height=600, gravity=(0, 200)) # weaker gravity (moon-like)
world = ps.World(gravity=(0, 0))                          # no gravity: outer space
```

| Option | Default | Meaning |
|---|---|---|
| `gravity` | `(0, 490.5)` | px/s². That's 9.81 m/s² at 50 px per meter. **y points down.** |
| `width`, `height` | `None` | Size of the box. Each one given adds walls; leave out for open space. |
| `floor` | `None` | A material name (`'wood'`) or a `ps.Floor(...)`. |
| `restitution` | `0.7` | Bounciness of the walls, and of bodies without a material. |
| `friction` | `0.3` | Ball-vs-ball friction for bodies without a material. |
| `iterations` | `6` | Contact-solver passes per step. More = steadier piles, but slower. |

### 2. Bodies
Every body is a solid disk.

```python
ball = world.add_body(ps.Body((400, 100)))                  # white ball at x=400, y=100
ball = world.add_body(ps.Body((400, 100), radius=30))       # bigger
ball = world.add_body(ps.Body((400, 100), velocity=(200, -300)))   # thrown right and up
ball = world.add_body(ps.Body((400, 100), mass=5))          # explicit mass
peg  = world.add_body(ps.Body((400, 300), static=True))     # never moves: an obstacle
puck = world.add_body(ps.Body((400, 100), fixed_rotation=True))    # never spins: slides
spin = world.add_body(ps.Body((400, 100), angular_velocity=10))    # spinning, rad/s
```

`add_body` returns the body, so you can read it later: `ball.position`, `ball.velocity`, `ball.angle`.

| Option | Default | Meaning |
|---|---|---|
| `position` | `(0, 0)` | Center, in px. A tuple or `ps.Vector2`. |
| `fmt` | `None` | 2nd argument: format string, see [section 3](#3-format-strings-and-colors). |
| `velocity` | `(0, 0)` | px/s |
| `radius` | `10` | px |
| `material` | `None` | `'rubber'`, `'steel'`, ... see [section 4](#4-materials). |
| `mass` | density × area | Without a material, the density is 1. |
| `static` | `False` | `True` = never moves (the same as `mass=0`). |
| `friction`, `restitution`, `rolling_resistance` | from the material | Override one property. |
| `color` | white | Any [color](#colors). Overrides the color from `fmt` or the material. |
| `angle`, `angular_velocity` | `0` | Radians and rad/s. Positive = **clockwise** (because y points down). |
| `fixed_rotation` | `False` | `True` = never spins. |

> Everything after `fmt` must be passed by name: `ps.Body((0, 0), velocity=(1, 0))`.

### 3. Format strings and colors
Like `plt.plot(x, y, 'r--')`, the second argument of `Body` is a short **format string**: `[color][style]`.

```python
ps.Body((60, 80),  'r')          # red, filled
ps.Body((160, 80), 'r-')         # red outline only
ps.Body((250, 80), 'r.')         # red, no spin spoke
ps.Body((350, 80), 'r-.')        # red outline, no spoke
ps.Body((450, 80), 'tab:blue')   # matplotlib's default blue
ps.Body((550, 80), 'gold-')      # gold outline
ps.Body((640, 80), '#2ecc71')    # any hex color
ps.Body((740, 80), 'w.')         # white, no spoke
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
ps.Body((100, 50), material='steel')             # heavy, rolls far, bounces a little
ps.Body((100, 50), material='superball')         # very bouncy
ps.Body((100, 50), material='rubber', restitution=0.3)   # rubber, but less bouncy
ps.Floor(500, 'ice')                             # slippery floor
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

`ps.materials()` lists the names. The values are realistic approximations, not lab measurements.

**When two materials touch, they mix**, like real surfaces:
- **friction** and **restitution**: geometric mean √(a·b). Rubber on ice is grippier than ice on ice; a steel ball barely bounces on sand.
- **rolling resistance**: the larger value wins. A soft floor *or* a soft ball is enough to slow rolling.
- A body **without** a material uses the floor's values unchanged.

Make your own:
```python
bouncy_wood = ps.Material('bouncy wood', friction=0.4, restitution=0.9,
                          rolling_resistance=0.01, density=0.6, color=(200, 150, 90))
ps.Body((100, 50), material=bouncy_wood)
```

### 5. Floors
A floor is a flat, infinite horizontal surface. Nothing can fall through it, however fast it moves.

```python
ps.World(width=800, height=600, floor='wood')            # along the bottom (y = height)
ps.World(width=800, height=600, floor=ps.Floor(450, 'ice'))   # at y = 450
ps.Floor(450, 'ice', friction=0.2)                       # ice, but grippier
ps.Floor(450, friction=0.4, restitution=0.6)             # no preset: just numbers
ps.Floor(450, 'grass', color='darkgray')                 # change the look
```

### 6. Ramps and walls
Segments are static lines with rounded ends, for ramps, walls, bowls and funnels.

```python
world = ps.World(width=800, height=400)
world.add_segment((40, 80), (760, 260), 'wood', thickness=6)     # wooden ramp
world.add_segment((40, 200), (760, 380), 'ice', thickness=6)     # ice ramp
world.add_body(ps.Body((60, 50), 'tab:orange', material='rubber', radius=18))    # rolls
world.add_body(ps.Body((60, 170), 'c', material='steel', radius=18, fixed_rotation=True))  # slides
ps.show(world)
```

![Ramps](docs/images/ramps.gif)

*Top: a rubber ball **rolls** down wood (it spins). Bottom: a steel puck **slides** down ice (no spin).*

Connected segments through a list of points:
```python
world.add_polyline([(0, 480), (180, 580), (620, 580), (800, 480)], 'concrete')   # a bowl
world.add_polyline([(100, 100), (200, 100), (200, 150), (300, 150), (300, 200)]) # stairs
```

Segments take the same options as floors (`material`, `friction`, `restitution`, `rolling_resistance`, `color`), plus `thickness` (default 4 px).

### 7. Spin, rolling and friction
Bodies spin, and friction acts on the **point that touches the surface**, not on the center. That gives real rolling:

- A ball thrown sliding onto a floor slows down **and** starts spinning, until the bottom of the ball stops slipping. From then on it **rolls** at ⅔ of its landing speed (exactly what a solid disk does).
- **Rolling resistance** then slowly stops it (higher on carpet and sand, lower on steel and ice).
- `fixed_rotation=True` turns this off: the body slides like a hockey puck and stops after v²/(2μg).
- On a slope, a ball rolls down at ⅔·g·sinθ, and a puck slides at g(sinθ − μ cosθ). A puck stays put if μ > tanθ.

```python
world = ps.World(width=800, height=300, floor='concrete')
world.add_body(ps.Body((50, 280), 'r', velocity=(400, 0), material='rubber'))           # rolls far
world.add_body(ps.Body((50, 240), 'c', velocity=(400, 0), fixed_rotation=True))  # slides, stops quickly
ps.show(world)
```

### 8. Collisions
Bodies collide with each other automatically: they bounce, push, and spin each other on glancing hits.

```python
world = ps.World(width=800, height=200, gravity=(0, 0), restitution=1.0)
world.add_body(ps.Body((100, 100), 'r', velocity=(300, 0), radius=25))
world.add_body(ps.Body((400, 100), 'b', radius=25))      # same mass: they swap velocities
ps.show(world)
```

- Momentum is conserved. Heavy bodies push light ones (a steel ball knocks a wooden one away).
- `static=True` bodies are immovable obstacles, like pins in a pinball machine.
- Piles and stacks settle and stay still.

### 9. Showing and saving

```python
ps.show(world)                                  # window sized to the world (or 800x600)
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

`show` blocks until the window is closed, like `plt.show()`. `savefig` never opens a window and **doesn't change your world**; it simulates a copy. Every image in this README was made with `savefig` ([docs/make_images.py](docs/make_images.py)).

### 10. Running without a window
`world.step(dt)` moves time forward by `dt` seconds. Use it to measure things:

```python
import pysics as ps

world = ps.World(floor=ps.Floor(500, 'wood'))
ball = world.add_body(ps.Body((0, 100)))

dt = 1 / 120
for _ in range(120):          # 1 second
    world.step(dt)

print(ball.position)          # Vector2(0.000,...)  where it is
print(ball.velocity.length()) # how fast
```

Useful values on a body: `position`, `velocity`, `angle`, `angular_velocity`, `mass`, `radius`.
`ps.Vector2` supports `+ - * /`, `.length()`, `.dot()`, `.cross()`, `.normalized()`, `.perp()`.

---

## Examples
| | |
|---|---|
| **[bouncing_balls.py](examples/bouncing_balls.py)**: four materials and four format strings on a wooden floor | ![Bouncing balls](docs/images/bouncing_balls.gif) |
| **[ball_pit.py](examples/ball_pit.py)**: 80 random balls of mixed materials, falling onto static pegs and settling into a pile | ![Ball pit](docs/images/ball_pit.gif) |
| **[marble_run.py](examples/marble_run.py)**: marbles roll down wood, slide down ice, and rock in a bowl | ![Marble run](docs/images/marble_run.gif) |

```bash
python examples/bouncing_balls.py
python examples/ball_pit.py
python examples/marble_run.py
```

---

## Cheat sheet

```python
import pysics as ps

# ---- World ------------------------------------------------------------------------------
world = ps.World(width=800, height=600)            # box with walls
world = ps.World(width=800, height=600, floor='wood')
world = ps.World(gravity=(0, 0))                   # no gravity

# ---- Bodies ---------------------------------------------------------------------------
world.add_body(ps.Body((x, y)))                    # white ball
world.add_body(ps.Body((x, y), 'r'))               # red      'r-' outline   'r.' no spoke
world.add_body(ps.Body((x, y), material='rubber')) # material preset
world.add_body(ps.Body((x, y), velocity=(vx, vy), radius=20, mass=5))
world.add_body(ps.Body((x, y), static=True))       # immovable obstacle
world.add_body(ps.Body((x, y), fixed_rotation=True))   # slides, never spins

# ---- Surfaces ----------------------------------------------------------------------------
ps.Floor(y, 'ice')                                 # floor at height y
world.add_segment((x1, y1), (x2, y2), 'wood', thickness=6)   # ramp / wall
world.add_polyline([(x1, y1), (x2, y2), (x3, y3)], 'concrete')

# ---- Run ---------------------------------------------------------------------------------
ps.show(world)                                     # window: R reset, Space pause, Esc quit
ps.savefig(world, 'pic.png', t=1.0)                # image after 1 s
ps.savefig(world, 'movie.gif', duration=4)         # animated GIF
world.step(1 / 120)                                # advance 1/120 s yourself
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
| Units | pixels, seconds, radians. Gravity default 490.5 px/s² (= 9.81 m/s² at 50 px/m). |
| Axes | x to the right, **y down** (like screen coordinates). |
| Angles | positive = **clockwise** on screen. |
| Mass | density × π r² (density 1 without a material). `mass=0` or `static=True` = immovable. |
| Time step | `ps.show` steps at a fixed 1/120 s, whatever the frame rate. |

---

## How it works
Each call to `world.step(dt)`:

1. **Integrate** (semi-implicit Euler): add gravity to every velocity, then move every body using the *new* velocity. This order is more stable than plain Euler.
   `v += (F/m)·dt`, `x += v·dt`, `ω += (τ/I)·dt`, `θ += ω·dt`
2. **Find contacts:** every pair of overlapping circles (compared via squared distances, so no square roots).
3. **Solve contacts**, 6 passes so that pushes travel through piles:
   - **Push apart** overlapping bodies, in proportion to 1/m (static bodies don't move).
   - **Bounce:** a collision impulse along the contact normal, `j = −(1+e)·v_approach / (1/m₁ + 1/m₂)`. Very slow impacts don't bounce, which lets bodies come to rest instead of buzzing.
   - **Friction** (Coulomb): a sideways impulse at the **contact point** that stops the surfaces slipping, capped at μ·j. Because it acts off-center it also changes spin, and that one rule is what makes balls roll.
   - **Rolling resistance:** a small torque, Crr·N·r, against the spin. It comes from the ball and floor squashing slightly. A ball stops completely once this torque can remove all its angular momentum about the contact point (L = Iω + m·r·v).
   - Floors and segments use the same solver: a segment contact is a flat surface at the nearest point on the segment.

The window runs physics at a **fixed time step** (1/120 s) using an accumulator, separate from the drawing frame rate. That keeps results the same on fast and slow computers.

---

## Accuracy: checked against textbook physics
[tests/physics_checks.py](tests/physics_checks.py) sets up classic experiments and compares the result with the formula:

| Experiment | Pysics | Theory |
|---|---|---|
| Light and heavy body dropped for 1 s | both 247.29 px | same for both masses (Galileo); ½gt² = 245.25 (the gap is the Euler time step) |
| Puck sliding at 300 px/s, μ = 0.4 | stops after 230.6 px | v²/(2μg) = 229.4 px |
| Ball starts sliding, then rolls | rolls at 200.0 px/s | ⅔ × 300 = 200 (solid disk) |
| Rolling ball, rolling resistance 0.05 | stops after 12.24 s | v / (⅔·Crr·g) = 12.23 s |
| Ball rolls down a 30° ramp, 1 s | 163.5 px/s | ⅔·g·sin 30° = 163.5 |
| Puck slides down a 30° ice ramp, 1 s | 232.5 px/s | g(sin 30° − μ cos 30°) = 232.5 |
| Puck on a 10° slope, μ = 0.5 | moves 0.000 px | stays (μ > tan 10°) |
| Mass 1 hits mass 3 head-on, e = 1 | −50.00 and +50.00 | −50 and +50, momentum conserved |
| Equal masses head-on, e = 1 | velocities swap | velocities swap (Newton's cradle) |
| Stack of 5 balls on a floor | moves 0.0000 px in 1 s | stays still |

Run it yourself:
```bash
python tests/physics_checks.py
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
│   ├── materials.py        material presets and mixing rules
│   ├── colors.py           matplotlib-style color parsing
│   └── viewer.py           ps.show() and ps.savefig() (pygame-ce)
├── examples/               runnable demos
├── tests/physics_checks.py experiments compared with textbook formulas
├── docs/make_images.py     regenerates every image in this README
└── pyproject.toml          package metadata (pip install -e .)
```

---

## Limitations and future work
**Current limitations**
- Circles only (no boxes or polygons yet). Floors are horizontal; use segments for slopes.
- Collision detection checks every pair (O(n²)). Smooth up to about 100 bodies.
- Very fast balls can pass through thin segments (about 1500 px/s for a 10 px ball and a 4 px segment). Floors can't be passed through.
- Units are pixels with y pointing down, not SI units with y up.
- Separating overlapping bodies causes a slight drift in angular momentum during collisions (it shrinks with smaller time steps).

**Possible next steps:** record and plot simulation data with matplotlib, mouse interaction (drag and throw), springs and joints, polygons, a spatial grid for speed, SI units.

---

## References
**Libraries used**
- [pygame-ce](https://github.com/pygame-community/pygame-ce) (LGPL): window, drawing and image saving in `ps.show` / `ps.savefig`.
- [Pillow](https://python-pillow.org/) (MIT-CMU license): animated GIF output in `ps.savefig`.

**Ideas and algorithms**
- [matplotlib](https://matplotlib.org/): the API style (`show`, `savefig`, format strings, color names). The `tab:` colors use the values of matplotlib's tab10 palette.
- Erin Catto, *Iterative Dynamics with Temporal Coherence* (GDC 2005) and *Fast and Simple Physics using Sequential Impulses* (GDC 2006): the impulse-based contact solver with repeated passes and position correction, as used in Box2D.
- Glenn Fiedler, [*Fix Your Timestep!*](https://gafferongames.com/post/fix_your_timestep/) (2004): the fixed-time-step accumulator in `ps.show`.
- The Coulomb friction model, the coefficient of restitution, and the [rolling resistance](https://en.wikipedia.org/wiki/Rolling_resistance) coefficient: standard mechanics. Material values are approximations of typical published values.

---

## License
[MIT](LICENSE) © 2026 Aung-Myat-Thu-5
