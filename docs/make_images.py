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
ps.savefig(world_from_example("springs.py"), out("springs.gif"), duration=7, fps=20)
ps.savefig(world_from_example("joints.py"), out("joints.gif"), duration=7, fps=20)

# --- Simulation vs theory plots (matplotlib, no window) ---------------------------------------
import matplotlib
matplotlib.use("Agg")
experiments = runpy.run_path(os.path.join(ROOT, "examples", "experiments.py"), run_name="experiments")
experiments["make_figure"]().savefig(out("experiments.png"), dpi=100)

# --- Quick start --------------------------------------------------------------------------
world = ps.World(width=16, height=8, floor='wood')
world.add_body(ps.Body((2, 1.6), 'r', velocity=(5, 0), material='rubber', radius=0.4))
ps.savefig(world, out("quickstart.gif"), duration=4, fps=25)

# --- Format strings -----------------------------------------------------------------------
world = ps.World(width=16, height=3.2, gravity=(0, 0))
for i, fmt in enumerate(['r', 'r-', 'r.', 'r-.', 'tab:blue', 'gold-', '#2ecc71', 'w.']):
    world.add_body(ps.Body((1.2 + 1.94 * i, 1.6), fmt, radius=0.6, angle=-0.6))
ps.savefig(world, out("fmt_strings.png"))

# --- Materials: the same ball dropped on four floors ----------------------------------------
# Four side-by-side worlds can't share one floor, so use short segments as floors instead.
world = ps.World(width=16, height=8)
floors = ['concrete', 'wood', 'carpet', 'sand']
for i, floor in enumerate(floors):
    x0 = 0.4 + i * 3.9
    world.add_segment((x0, 7.6), (x0 + 3.5, 7.6), floor, thickness=0.32)
    world.add_body(ps.Body((x0 + 1.74, 1.2), 'r', material='rubber', radius=0.32))
ps.savefig(world, out("materials_floors.gif"), duration=4, fps=25)

# --- Ramps ---------------------------------------------------------------------------------
world = ps.World(width=16, height=8)
world.add_segment((0.8, 1.6), (15.2, 5.2), 'wood', thickness=0.12)
world.add_segment((0.8, 4), (15.2, 7.6), 'ice', thickness=0.12)
world.add_body(ps.Body((1.2, 1), 'tab:orange', material='rubber', radius=0.36))   # rolls
world.add_body(ps.Body((1.2, 3.4), 'c', material='steel', radius=0.36, fixed_rotation=True))  # slides
ps.savefig(world, out("ramps.gif"), duration=3, fps=25)

print("done")
