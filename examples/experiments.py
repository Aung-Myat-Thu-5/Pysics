"""Six classic physics-lab experiments: Pysics simulation vs the textbook formula.

    python examples/experiments.py        (needs matplotlib:  pip install matplotlib)

Solid lines are recorded with ps.run(); dashed grey lines are the formulas from the textbook.
Pysics works in SI units, so the numbers go straight into the formulas - no conversion.
"""

import math

import matplotlib.pyplot as plt

import pysics as ps

g = 9.81                     # m/s^2 - ps.World's default gravity
BLUE, ORANGE = "#257de0", "#f47230"
THEORY = dict(color="#555555", linestyle="--", linewidth=1.2)


def label_end(ax, x, y, text, color):
    """Name a line right where it ends, instead of a separate legend box. (`color` is unused:
    the label's position says which line it belongs to, text stays dark and readable.)"""
    ax.annotate(text, (x, y), xytext=(4, 0), textcoords="offset points",
                color="#333333", va="center", fontsize=9)


def free_fall(ax):
    world = ps.World()
    ball = world.add_body(ps.Body((0, 0)))
    hist = ps.run(world, 2)

    ax.plot(hist.t, hist[ball].y, color=BLUE, linewidth=2, label="Pysics")
    ax.plot(hist.t, [0.5 * g * t ** 2 for t in hist.t], **THEORY, label="theory  $\\frac{1}{2}gt^2$")
    ax.set(title="1. Free fall", xlabel="time (s)", ylabel="distance fallen (m)")
    ax.legend(frameon=False)


def slide_vs_roll(ax):
    """Same push, same floor. The puck can't spin, so friction just stops it;
    the ball spins up and then rolls on at 2/3 of its starting speed."""
    mu, v0 = 0.4, 6.0
    # Two lanes so they don't bump: the floor for the puck, a flat segment above it for the ball
    world = ps.World(floor=ps.Floor(10, friction=mu, rolling_resistance=0))
    world.add_segment((-2, 8.04), (100, 8.04), friction=mu, rolling_resistance=0, thickness=0.08)
    puck = world.add_body(ps.Body((0, 9.8), velocity=(v0, 0), fixed_rotation=True))
    ball = world.add_body(ps.Body((0, 7.8), velocity=(v0, 0)))      # top of segment: y = 8
    hist = ps.run(world, 2.5)
    t = hist.t

    ax.plot(t, hist[puck].vx, color=BLUE, linewidth=2)
    ax.plot(t, hist[ball].vx, color=ORANGE, linewidth=2)
    ax.plot(t, [max(v0 - mu * g * s, 0) for s in t], **THEORY)              # v = v0 - mu g t
    t_roll = v0 / (3 * mu * g)
    ax.plot(t, [v0 - mu * g * s if s < t_roll else 2 / 3 * v0 for s in t], **THEORY)
    label_end(ax, t[-1], hist[puck].vx[-1], "puck (slides)", BLUE)
    label_end(ax, t[-1], hist[ball].vx[-1], "ball (rolls)", ORANGE)
    ax.annotate("$\\frac{2}{3}v_0$", (0.1, 2 / 3 * v0 + 0.15), color="#555555", fontsize=9)
    ax.set(title=f"2. Sliding vs rolling (μ = {mu})", xlabel="time (s)", ylabel="speed (m/s)",
           xlim=(0, t[-1] * 1.35))


def bouncing(ax):
    e = 0.7
    world = ps.World(width=16, height=12, restitution=e)
    ball = world.add_body(ps.Body((8, 2), radius=0.2))
    hist = ps.run(world, 5.5)
    floor = 12 - 0.2                            # the ball's center when it touches the bottom
    heights = [floor - y for y in hist[ball].y]

    ax.plot(hist.t, heights, color=BLUE, linewidth=2, label="Pysics")
    h0 = heights[0]
    for k in range(1, 4):                       # peak k should be  h0 * e^(2k)
        ax.axhline(h0 * e ** (2 * k), **THEORY, label="theory  $h_0e^{2k}$" if k == 1 else None)
    ax.set(title=f"3. Bouncing ball (e = {e})", xlabel="time (s)", ylabel="height (m)")
    ax.legend(frameon=False, loc="upper right")


def ramps(ax):
    angle = 30
    th = math.radians(angle)
    down = ps.Vector2(math.cos(th), math.sin(th))
    up = ps.Vector2(math.sin(th), -math.cos(th))
    world = ps.World()
    # two parallel ramps far apart: wood for the rolling ball, ice for the sliding puck
    world.add_segment((0, 0), down * 80, friction=0.5, rolling_resistance=0, thickness=0.08)
    world.add_segment((0, 20), down * 80 + ps.Vector2(0, 20), 'ice', thickness=0.08)
    ball = world.add_body(ps.Body(down * 2 + up * 0.24))
    puck = world.add_body(ps.Body(down * 2 + up * 0.24 + ps.Vector2(0, 20), fixed_rotation=True))
    hist = ps.run(world, 1.5)
    t = hist.t

    def speed(h):
        return [vx * down.x + vy * down.y for vx, vy in zip(h.vx, h.vy)]

    mu_ice = ps.MATERIALS['ice'].friction
    ax.plot(t, speed(hist[puck]), color=BLUE, linewidth=2)
    ax.plot(t, speed(hist[ball]), color=ORANGE, linewidth=2)
    ax.plot(t, [g * (math.sin(th) - mu_ice * math.cos(th)) * s for s in t], **THEORY)
    ax.plot(t, [2 / 3 * g * math.sin(th) * s for s in t], **THEORY)
    label_end(ax, t[-1], speed(hist[puck])[-1], "puck on ice", BLUE)
    label_end(ax, t[-1], speed(hist[ball])[-1], "ball rolling", ORANGE)
    ax.set(title=f"4. Down a {angle}° ramp", xlabel="time (s)", ylabel="speed along ramp (m/s)",
           xlim=(0, t[-1] * 1.35))


def spring(ax):
    """A mass on a spring (no gravity, so only the spring acts), with and without damping."""
    k, x0 = 40, 1.0
    world = ps.World(gravity=(0, 0))
    free = world.add_body(ps.Body((4 + x0, 0)))
    damped = world.add_body(ps.Body((4 + x0, 5)))           # far apart: they never touch
    world.add_spring(free, (0, 0), stiffness=k, length=4)
    c = 1
    world.add_spring(damped, (0, 5), stiffness=k, damping=c, length=4)
    hist = ps.run(world, 4)
    t, m = hist.t, free.mass
    w0 = math.sqrt(k / m)
    wd = math.sqrt(k / m - (c / (2 * m)) ** 2)

    ax.plot(t, [x - 4 for x in hist[free].x], color=BLUE, linewidth=2)
    ax.plot(t, [x - 4 for x in hist[damped].x], color=ORANGE, linewidth=2)
    ax.plot(t, [x0 * math.cos(w0 * s) for s in t], **THEORY)               # x0 cos(w t)
    ax.plot(t, [x0 * math.exp(-c * s / (2 * m)) * math.cos(wd * s) for s in t], **THEORY)
    label_end(ax, t[-1], hist[free].x[-1] - 4, "no damping", BLUE)
    label_end(ax, t[-1], hist[damped].x[-1] - 4, f"damping {c} N·s/m", ORANGE)
    ax.set(title=f"5. Mass on a spring (k = {k} N/m)", xlabel="time (s)",
           ylabel="stretch (m)", xlim=(0, t[-1] * 1.45))


def pendulum(ax):
    """Pendulums of different lengths (a ball on a very stiff spring): period vs length."""
    lengths = [0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4]
    angle = math.radians(5)
    periods = []
    for length in lengths:
        world = ps.World()
        ball = world.add_body(ps.Body((length * math.sin(angle), length * math.cos(angle))))
        world.add_spring(ball, (0, 0), stiffness=5000 * ball.mass, damping=20 * ball.mass)
        crossings, previous, t = [], ball.position.x, 0.0
        while len(crossings) < 4:                     # time 3 full swings (upward crossings)
            world.step(1 / 120)
            t += 1 / 120
            x = ball.position.x
            if previous < 0 <= x:
                crossings.append(t - (1 / 120) * x / (x - previous))
            previous = x
        periods.append((crossings[-1] - crossings[0]) / (len(crossings) - 1))

    curve = [0.05 * i for i in range(1, 81)]          # up to 4 m, like the data
    ax.plot(curve, [2 * math.pi * math.sqrt(L / g) for L in curve], **THEORY)
    ax.plot(lengths, periods, "o", color=BLUE, markersize=8, markeredgecolor="white",
            markeredgewidth=1.2)
    ax.annotate(r"$T = 2\pi\sqrt{L/g}$", (2.6, 2 * math.pi * math.sqrt(2.6 / g) - 0.45),
                color="#555555", fontsize=9)
    label_end(ax, lengths[-1], periods[-1], "Pysics", BLUE)
    ax.set(title="6. Pendulum: period vs length", xlabel="length (m)", ylabel="period (s)",
           xlim=(0, 4.8), ylim=(0, None))


def make_figure():
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.5), layout="constrained")
    for experiment, ax in zip([free_fall, slide_vs_roll, bouncing, ramps, spring, pendulum],
                              axes.flat):
        experiment(ax)
        ax.grid(color="#e5e5e5", linewidth=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlim(left=0)
    fig.suptitle("Pysics vs theory   (solid = simulation, dashed = textbook formula)")
    return fig


if __name__ == "__main__":
    make_figure()
    plt.show()
