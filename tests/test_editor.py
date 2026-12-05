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
        Shape("floor", [(0, 540)], material="wood"),
        Shape("ramp", [(40, 150), (420, 300)], material="ice"),
        Shape("ball", [(80, 100)], size=20, color="red", material="rubber"),
        Shape("box", [(610, 505)], size=(100, 70), color="tab:blue", material="wood"),
        Shape("box", [(610, 435)], size=(60, 70), angle=15),
        Shape("box", [(320, 485)], size=(40, 110), static=True),
        Shape("polygon", [(450, 100), (520, 100), (485, 40)], color="gold"),
        Shape("polygon", [(150, 380), (250, 380), (250, 470), (200, 420), (150, 470)]),  # dented
    ]
    code = generate_code(shapes, 800, 600)
    world = build(code)
    assert (world.width, world.height, world.floor.y) == (800, 600, 540)
    assert world.floor.friction == ps.MATERIALS["wood"].friction
    assert len(world.bodies) == 5
    assert len(world.segments) == 1 + 5          # the ramp + the dented outline's 5 edges
    ball, box, tilted, wall, triangle = world.bodies
    assert ball.position == ps.Vector2(80, 100) and ball.radius == 20 and ball.color == (255, 0, 0)
    assert box.is_polygon and box.material is ps.MATERIALS["wood"]
    assert tilted.angle == pytest.approx(0.2618, abs=1e-4)      # 15 degrees
    assert wall.inv_mass == 0
    assert triangle.is_polygon
    for _ in range(120):                         # and it simulates
        world.step(1 / 120)


def test_code_is_short_and_readable():
    code = generate_code([Shape("ball", [(100.0, 50.0)], size=12)], 640, 480)
    assert "ps.Body((100, 50), radius=12)" in code       # 100, not 100.0
    assert "import math" not in code                     # only when a box is turned
    assert code.rstrip().endswith("ps.show(world)")


def test_shape_editing_helpers():
    box = Shape("box", [(100, 100)], size=(40, 20))
    box.move(10, -5)
    box.rotate(90)
    assert box.points == [(110, 95)] and box.angle == 90
    xs = [x for x, _ in box.outline()]
    assert max(xs) - min(xs) == pytest.approx(20)        # turned: now 20 wide
    assert "40 x 20" in box.describe()


def test_editor_window_draws_and_generates(monkeypatch):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display")
    root.withdraw()
    from pysics.editor import Editor
    try:
        editor = Editor(root, 400, 300)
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
        assert editor.shapes[0].points == [(150, 130)]
        world = build(editor.code_text())
        assert len(world.bodies) == 2
    finally:
        root.destroy()


def test_command_line_help(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "--width" in capsys.readouterr().out
