"""Four classic physics-lab experiments: Pysics simulation vs the textbook formula.

    python examples/experiments.py        (needs matplotlib:  pip install matplotlib)

Solid lines are recorded with ps.run(); dashed grey lines are the formulas from the textbook.
Everything is plotted in metres (Pysics uses 50 px = 1 m).
"""

import math

import matplotlib.pyplot as plt

import pysics as ps

PX = 50                      # pixels per metre
g = 9.81                     # m/s^2  (ps.World's default gravity is 9.81 * 50 px/s^2)
BLUE, ORANGE = "#257de0", "#f47230"
THEORY = dict(color="#555555", linestyle="--", linewidth=1.2)


def metres(values):
    return [v / PX for v in values]


def label_end(ax, x, y, text, color):
    """Name a line right where it ends, instead of a separate legend box. (`color` is unused:
    the label's position says which line it belongs to, text stays dark and readable.)"""
    ax.annotate(text, (x, y), xytext=(4, 0), textcoords="offset points",
                color="#333333", va="center", fontsize=9)


def free_fall(ax):
    world = ps.World()
    ball = world.add_body(ps.Body((0, 0)))
    hist = ps.run(world, 2)

    ax.plot(hist.t, metres(hist[ball].y), color=BLUE, linewidth=2, label="Pysics")
    ax.plot(hist.t, [0.5 * g * t ** 2 for t in hist.t], **THEORY, label="theory  $\\frac{1}{2}gt^2$")
    ax.set(title="1. Free fall", xlabel="time (s)", ylabel="distance fallen (m)")
    ax.legend(frameon=False)


def slide_vs_roll(ax):
    """Same push, same floor. The puck can't spin, so friction just stops it;
    the ball spins up and then rolls on at 2/3 of its starting speed."""
    mu, v0 = 0.4, 6.0
    # Two lanes so they don't bump: the floor for the puck, a flat segment above it for the ball
    world = ps.World(floor=ps.Floor(500, friction=mu, rolling_resistance=0))
    world.add_segment((-100, 402), (5000, 402), friction=mu, rolling_resistance=0, thickness=4)
    puck = world.add_body(ps.Body((0, 490), velocity=(v0 * PX, 0), fixed_rotation=True))
    ball = world.add_body(ps.Body((0, 390), velocity=(v0 * PX, 0)))      # top of segment: y = 400
    hist = ps.run(world, 2.5)
    t = hist.t

    ax.plot(t, metres(hist[puck].vx), color=BLUE, linewidth=2)
    ax.plot(t, metres(hist[ball].vx), color=ORANGE, linewidth=2)
    ax.plot(t, [max(v0 - mu * g * s, 0) for s in t], **THEORY)              # v = v0 - mu g t
    t_roll = v0 / (3 * mu * g)
    ax.plot(t, [v0 - mu * g * s if s < t_roll else 2 / 3 * v0 for s in t], **THEORY)
    label_end(ax, t[-1], hist[puck].vx[-1] / PX, "puck (slides)", BLUE)
    label_end(ax, t[-1], hist[ball].vx[-1] / PX, "ball (rolls)", ORANGE)
    ax.annotate("$\\frac{2}{3}v_0$", (0.1, 2 / 3 * v0 + 0.15), color="#555555", fontsize=9)
    ax.set(title=f"2. Sliding vs rolling (μ = {mu})", xlabel="time (s)", ylabel="speed (m/s)",
           xlim=(0, t[-1] * 1.35))


def bouncing(ax):
    e = 0.7
    world = ps.World(width=800, height=600, restitution=e)
    ball = world.add_body(ps.Body((400, 100), radius=10))
    hist = ps.run(world, 5.5)
    floor = 600 - 10
    heights = [(floor - y) / PX for y in hist[ball].y]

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
    world.add_segment((0, 0), down * 4000, friction=0.5, rolling_resistance=0, thickness=4)
    world.add_segment((0, 1000), down * 4000 + ps.Vector2(0, 1000), 'ice', thickness=4)
    ball = world.add_body(ps.Body(down * 100 + up * 12))
    puck = world.add_body(ps.Body(down * 100 + up * 12 + ps.Vector2(0, 1000), fixed_rotation=True))
    hist = ps.run(world, 1.5)
    t = hist.t

    def speed(h):
        return [(vx * down.x + vy * down.y) / PX for vx, vy in zip(h.vx, h.vy)]

    mu_ice = ps.MATERIALS['ice'].friction
    ax.plot(t, speed(hist[puck]), color=BLUE, linewidth=2)
    ax.plot(t, speed(hist[ball]), color=ORANGE, linewidth=2)
    ax.plot(t, [g * (math.sin(th) - mu_ice * math.cos(th)) * s for s in t], **THEORY)
    ax.plot(t, [2 / 3 * g * math.sin(th) * s for s in t], **THEORY)
    label_end(ax, t[-1], speed(hist[puck])[-1], "puck on ice", BLUE)
    label_end(ax, t[-1], speed(hist[ball])[-1], "ball rolling", ORANGE)
    ax.set(title=f"4. Down a {angle}° ramp", xlabel="time (s)", ylabel="speed along ramp (m/s)",
           xlim=(0, t[-1] * 1.35))


def make_figure():
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), layout="constrained")
    for experiment, ax in zip([free_fall, slide_vs_roll, bouncing, ramps], axes.flat):
        experiment(ax)
        ax.grid(color="#e5e5e5", linewidth=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlim(left=0)
    fig.suptitle("Pysics vs theory   (solid = simulation, dashed = textbook formula)")
    return fig


if __name__ == "__main__":
    make_figure()
    plt.show()
