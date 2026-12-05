"""Regenerate every image used in README.md:   python docs/make_images.py

Each picture is made with ps.savefig(), straight from the same code shown in the README.
(docs/images/editor.png is a screenshot of the editor window, taken by hand.)
"""

import os
import random
import runpy

import pysics as ps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "images")
os.makedirs(OUT, exist_ok=True)


def out(name):
    path = os.path.join(OUT, name)
    print("writing", os.path.relpath(path, ROOT))
    return path


def world_from_example(name):
    """Run an example script, but grab its world instead of opening a window."""
    captured = {}
    real_show = ps.show
    ps.show = lambda world, **kwargs: captured.setdefault("world", world)
    try:
        runpy.run_path(os.path.join(ROOT, "examples", name), run_name="__main__")
    finally:
        ps.show = real_show
    return captured["world"]


# --- The examples -------------------------------------------------------------------------
random.seed(7)  # ball_pit.py is random - fix the seed so the pictures don't change every run
ps.savefig(world_from_example("marble_run.py"), out("marble_run.gif"), duration=11, fps=20)
ps.savefig(world_from_example("ball_pit.py"), out("ball_pit.gif"), duration=5, fps=25)
ps.savefig(world_from_example("bouncing_balls.py"), out("bouncing_balls.gif"), duration=4, fps=25)
ps.savefig(world_from_example("boxes.py"), out("boxes.gif"), duration=6, fps=20)

# --- Simulation vs theory plots (matplotlib, no window) ---------------------------------------
import matplotlib
matplotlib.use("Agg")
experiments = runpy.run_path(os.path.join(ROOT, "examples", "experiments.py"), run_name="experiments")
experiments["make_figure"]().savefig(out("experiments.png"), dpi=100)

# --- Quick start --------------------------------------------------------------------------
world = ps.World(width=800, height=400, floor='wood')
world.add_body(ps.Body((100, 80), 'r', velocity=(250, 0), material='rubber', radius=20))
ps.savefig(world, out("quickstart.gif"), duration=4, fps=25)

# --- Format strings -----------------------------------------------------------------------
world = ps.World(width=800, height=160, gravity=(0, 0))
for i, fmt in enumerate(['r', 'r-', 'r.', 'r-.', 'tab:blue', 'gold-', '#2ecc71', 'w.']):
    world.add_body(ps.Body((60 + 97 * i, 80), fmt, radius=30, angle=-0.6))
ps.savefig(world, out("fmt_strings.png"))

# --- Materials: the same ball dropped on four floors ----------------------------------------
# Four side-by-side worlds can't share one floor, so use short segments as floors instead.
world = ps.World(width=800, height=400, gravity=(0, 490.5))
floors = ['concrete', 'wood', 'carpet', 'sand']
for i, floor in enumerate(floors):
    x0 = 20 + i * 195
    world.add_segment((x0, 380), (x0 + 175, 380), floor, thickness=16)
    world.add_body(ps.Body((x0 + 87, 60), 'r', material='rubber', radius=16))
ps.savefig(world, out("materials_floors.gif"), duration=4, fps=25)

# --- Ramps ---------------------------------------------------------------------------------
world = ps.World(width=800, height=400)
world.add_segment((40, 80), (760, 260), 'wood', thickness=6)
world.add_segment((40, 200), (760, 380), 'ice', thickness=6)
world.add_body(ps.Body((60, 50), 'tab:orange', material='rubber', radius=18))   # rolls
world.add_body(ps.Body((60, 170), 'c', material='steel', radius=18, fixed_rotation=True))  # slides
ps.savefig(world, out("ramps.gif"), duration=3, fps=25)

print("done")
