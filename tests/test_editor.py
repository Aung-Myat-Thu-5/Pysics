"""The scene editor (python -m pysics): the code it writes must build the scene it shows."""

import pytest

import pysics as ps
from pysics.editor import Shape, generate_code, main


def build(code):
    """Run generated code, but catch the world instead of opening a window."""
    captured = {}
    real_show = ps.show
    ps.show = lambda world, **kwargs: captured.setdefault("world", world)
    try:
        exec(code, {})
    finally:
        ps.show = real_show
    return captured["world"]


def test_every_shape_becomes_working_code():
    shapes = [
        Shape("floor", [(0, 10.8)], material="wood"),
        Shape("ramp", [(0.8, 3), (8.4, 6)], material="ice"),
        Shape("ball", [(1.6, 2)], size=0.4, color="red", material="rubber"),
        Shape("box", [(12.2, 10.1)], size=(2, 1.4), color="tab:blue", material="wood"),
        Shape("box", [(12.2, 8.7)], size=(1.2, 1.4), angle=15),
        Shape("box", [(6.4, 9.7)], size=(0.8, 2.2), static=True),
        Shape("polygon", [(9, 2), (10.4, 2), (9.7, 0.8)], color="gold"),
        Shape("polygon", [(3, 7.6), (5, 7.6), (5, 9.4), (4, 8.4), (3, 9.4)]),  # dented
    ]
    code = generate_code(shapes, 16, 12)
    world = build(code)
    assert (world.width, world.height, world.floor.y) == (16, 12, 10.8)
    assert world.floor.friction == ps.MATERIALS["wood"].friction
    assert len(world.bodies) == 5
    assert len(world.segments) == 1 + 5          # the ramp + the dented outline's 5 edges
    ball, box, tilted, wall, triangle = world.bodies
    assert ball.position == ps.Vector2(1.6, 2) and ball.radius == 0.4 and ball.color == (255, 0, 0)
    assert box.is_polygon and box.material is ps.MATERIALS["wood"]
    assert tilted.angle == pytest.approx(0.2618, abs=1e-4)      # 15 degrees
    assert wall.inv_mass == 0
    assert triangle.is_polygon
    for _ in range(120):                         # and it simulates
        world.step(1 / 120)


def test_code_is_short_and_readable():
    code = generate_code([Shape("ball", [(2.0, 1.0000001)], size=0.24)], 12.8, 9.6)
    assert "ps.World(width=12.8, height=9.6)" in code
    assert "ps.Body((2, 1), radius=0.24)" in code        # 2, not 2.0 or 1.0000001
    assert "import math" not in code                     # only when a box is turned
    assert code.rstrip().endswith("ps.show(world)")


def test_shape_editing_helpers():
    box = Shape("box", [(2, 2)], size=(0.8, 0.4))
    box.move(0.5, -0.25)
    box.rotate(90)
    assert box.points == [(2.5, 1.75)] and box.angle == 90
    xs = [x for x, _ in box.outline()]
    assert max(xs) - min(xs) == pytest.approx(0.4)       # turned: now 0.4 wide
    assert "0.8 x 0.4 m" in box.describe()


def test_editor_window_draws_and_generates(monkeypatch):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display")
    root.withdraw()
    from pysics.editor import Editor
    try:
        editor = Editor(root, 8, 6)              # 8 m x 6 m = 400 x 300 px; the mouse works in px
        editor.tool.set("box")
        editor.press(100, 100)
        editor.drag(140, 130)
        editor.release(160, 160)
        editor.tool.set("polygon")
        for p in [(200, 50), (260, 50), (230, 10)]:
            editor.press(*p)
            editor.release(*p)
        editor.finish_polygon()
        editor.tool.set("select")
        editor.press(130, 130)                  # click the box ...
        editor.drag(150, 130)                   # ... and drag it 20 px right
        editor.release(150, 130)
        assert [s.kind for s in editor.shapes] == ["box", "polygon"]
        assert editor.shapes[0].points == [(3, 2.6)]      # 150, 130 px = 3 m, 2.6 m
        assert editor.shapes[0].size == (1.2, 1.2)        # dragged 60 x 60 px
        world = build(editor.code_text())
        assert len(world.bodies) == 2
    finally:
        root.destroy()


def test_command_line_help(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "--width" in capsys.readouterr().out
