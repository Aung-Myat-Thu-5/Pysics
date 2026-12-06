"""The user-facing API: format strings, colors, materials, ps.run, images, error messages."""

import os

import pytest

import pysics as ps
from pysics import Body, World


# ---------------------------------------------------------------- format strings & colors ---------

@pytest.mark.parametrize("fmt, color, filled, spoke", [
    ("r", (255, 0, 0), True, True),
    ("r-", (255, 0, 0), False, True),
    ("r.", (255, 0, 0), True, False),
    ("r-.", (255, 0, 0), False, False),
    ("indigo", None, True, True),          # ends in 'o' but is a color: keep the 'o'
    ("#ff8800", (255, 136, 0), True, True),
    ("tab:blue-", None, False, True),
])
def test_format_strings(fmt, color, filled, spoke):
    body = Body((0, 0), fmt)
    if color is not None:
        assert body.color == color
    assert body.filled is filled
    assert body.show_spoke is spoke


def test_color_priority_color_then_fmt_then_material():
    assert Body(material='rubber').color == ps.to_rgb(ps.MATERIALS['rubber'].color)
    assert Body(None, 'b', material='rubber').color == (0, 0, 255)
    assert Body(None, 'b', material='rubber', color='g').color == ps.to_rgb('g')


@pytest.mark.parametrize("color, rgb", [
    ("r", (255, 0, 0)), ("#0f0", (0, 255, 0)), ((10, 20, 30), (10, 20, 30)),
    ((1.0, 0.5, 0.0), (255, 128, 0)), ("white", (255, 255, 255)),
])
def test_to_rgb(color, rgb):
    assert ps.to_rgb(color) == rgb


def test_unknown_color_suggests_a_fix():
    with pytest.raises(ValueError, match="red"):
        Body((0, 0), 'rde')


def test_fmt_must_be_a_string():
    with pytest.raises(TypeError, match="by name"):
        Body((0, 0), (5, 0))          # a velocity passed in the fmt position by mistake


# ---------------------------------------------------------------- materials ------------------------

def test_material_sets_physics_and_mass():
    steel, wood = Body(material='steel', radius=0.2), Body(material='wood', radius=0.2)
    assert steel.friction == ps.MATERIALS['steel'].friction
    assert steel.mass > wood.mass                         # same size, denser
    assert Body(material='Steel').material is ps.MATERIALS['steel']   # case-insensitive


def test_explicit_values_override_the_material():
    body = Body(material='ice', friction=0.9, mass=5)
    assert body.friction == 0.9 and body.mass == 5


def test_unknown_material_suggests_a_fix():
    with pytest.raises(ValueError, match="rubber"):
        Body(material='rubbr')


def test_materials_list():
    assert {'ice', 'wood', 'steel', 'rubber'} <= set(ps.materials())


def test_floor_shorthand_needs_a_height():
    assert World(width=16, height=12, floor='ice').floor.y == 12
    with pytest.raises(ValueError, match="height"):
        World(floor='ice')


def test_polyline_makes_connected_segments():
    world = World()
    segments = world.add_polyline([(0, 0), (2, 1), (4, 1)], 'wood')
    assert len(segments) == 2 and world.segments == segments
    assert segments[0].end == segments[1].start


def test_zero_length_segment_is_rejected():
    with pytest.raises(ValueError):
        World().add_segment((5, 5), (5, 5))


# ---------------------------------------------------------------- ps.run ---------------------------

def test_run_records_every_step_including_t0():
    world = World()
    ball = world.add_body(Body((0, 0)))
    hist = ps.run(world, 1)
    assert len(hist.t) == 121 and hist.t[0] == 0 and hist.t[-1] == pytest.approx(1)
    assert hist[ball] is hist[0]
    assert hist[ball].y[0] == 0 and hist[ball].y[-1] == ball.position.y   # the world really moved
    for name in ("x", "y", "vx", "vy", "speed", "angle", "angular_velocity",
                 "kinetic_energy", "potential_energy", "energy"):
        assert len(getattr(hist[ball], name)) == 121


def test_run_every_records_fewer_samples():
    world = World()
    world.add_body(Body((0, 0)))
    hist = ps.run(world, 1, every=10)        # 120 steps -> t=0 plus every 10th step
    assert len(hist.t) == 1 + 12
    assert hist.t[1] == pytest.approx(10 / 120)


def test_run_until_stops_early():
    world = World()
    ball = world.add_body(Body((0, 0)))
    hist = ps.run(world, 10, until=lambda w: ball.position.y > 2)     # fallen 2 m
    assert hist.t[-1] < 1
    assert hist[ball].y[-1] > 2 and hist[ball].y[-2] <= 2


def test_mass_comes_from_density_in_kg():
    ball = Body(radius=0.2, material='rubber')               # rubber: 1.1 g/cm^3 = 1100 kg/m^3
    assert ball.mass == pytest.approx(1100 * 3.14159265 * 0.2 ** 2 * 0.01)   # a 1 cm thick disk


def test_run_rejects_bad_arguments_and_unknown_bodies():
    world = World()
    with pytest.raises(ValueError):
        ps.run(world, -1)
    hist = ps.run(world, 0.1)
    with pytest.raises(KeyError):
        hist[Body((0, 0))]


# ---------------------------------------------------------------- images & window (headless) -----

pygame = pytest.importorskip("pygame")


@pytest.fixture
def headless(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")


def small_world():
    world = World(width=4, height=3, floor='wood')          # 4 m x 3 m -> 200 x 150 px
    world.add_segment((0.4, 1.2), (3, 2), 'ice')
    ball = world.add_body(Body((0.8, 0.6), 'r', material='rubber'))
    return world, ball


def test_savefig_png_and_gif_leave_the_world_unchanged(tmp_path, headless):
    world, ball = small_world()
    ps.savefig(world, str(tmp_path / "a.png"), t=0.5)
    ps.savefig(world, str(tmp_path / "a.gif"), duration=0.5, fps=10)
    assert os.path.getsize(tmp_path / "a.png") > 0
    from PIL import Image
    with Image.open(tmp_path / "a.gif") as gif:
        assert gif.n_frames == 5 and gif.size == (200, 150)
    assert ball.position == ps.Vector2(0.8, 0.6)
    ps.savefig(world, str(tmp_path / "big.png"), scale=100)    # 100 px per metre
    with Image.open(tmp_path / "big.png") as big:
        assert big.size == (400, 300)


def test_show_opens_and_closes_cleanly(monkeypatch, headless):
    """Run ps.show() for a few frames with a fake screen, then 'click' the close button."""
    world, ball = small_world()
    real_step, steps = World.step, []

    def step_then_quit(self, dt):
        real_step(self, dt)
        steps.append(dt)
        if len(steps) == 30:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
    monkeypatch.setattr(World, "step", step_then_quit)
    ps.show(world)
    assert len(steps) >= 30
