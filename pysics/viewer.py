"""ps.show(world): open a window and run the simulation live, like matplotlib's plt.show()."""

import copy
import math

from .world import World
from .colors import to_rgb
from .joints import Hinge

DEFAULT_SIZE = (800, 600)       # window size (px) for a world without width / height
BACKGROUND = (20, 20, 30)
# The world is in metres; the screen is in pixels. 50 px per metre: a 16 m x 12 m world
# fills an 800 x 600 window, and a 0.2 m ball is 10 px.
DEFAULT_SCALE = 50


def show(world : World, width : int = None, height : int = None, fps : int = 60,
         dt : float = 1 / 120, title : str = "Pysics", background = BACKGROUND,
         scale : float = DEFAULT_SCALE):
    """Open a window, simulate `world` in real time and draw it.

    Blocks until the window is closed (just like plt.show()).
    scale      - pixels per metre (default 50). ps.show(world, scale=100) draws everything twice as big.
    width, height - window size in pixels. Defaults to the world's size * scale, or 800x600.
    background takes any color: 'k', 'white', '#202030', (20, 20, 30) ...

    Controls:  R = reset to the starting state,  Space = pause/resume,  Esc = quit
    """
    try:
        import pygame  # imported here, so the physics works even without pygame installed
    except ImportError:
        raise ImportError("ps.show() needs pygame. Install it with:  pip install pygame-ce") from None

    width, height = _window_size(world, width, height, scale)
    max_frame_time = 0.25  # clamp to avoid the "spiral of death"
    background = to_rgb(background)

    initial = copy.deepcopy(world)  # snapshot so R can reset; the caller's world is simulated live

    pygame.init()
    try:
        pygame.display.set_icon(_make_icon(pygame))  # before set_mode so every OS picks it up
        screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption(title)
        clock = pygame.time.Clock()

        sim = world
        accumulator = 0.0
        paused = False
        running = True

        while running:
            # 1. Events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        sim = copy.deepcopy(initial)
                        accumulator = 0.0
                    elif event.key == pygame.K_SPACE:
                        paused = not paused

            # 2. Time - real seconds since last frame (tick also caps the loop at `fps`)
            frame_time = min(clock.tick(fps) / 1000, max_frame_time)

            # 3. Physics - always a fixed dt, as many steps as real time requires
            if not paused:
                accumulator += frame_time
                while accumulator >= dt:
                    sim.step(dt)
                    accumulator -= dt

            # 4. Draw
            _render(pygame, screen, sim, background, scale)
            if paused:
                font = pygame.font.Font(None, 28)
                screen.blit(font.render("PAUSED  (space to resume)", True, (220, 220, 220)), (10, 10))
            pygame.display.flip()
    finally:
        pygame.quit()  # always close the window, even if the simulation raises an error


def savefig(world : World, filename : str, t : float = 0.0, *, duration : float = 3.0,
            fps : int = 30, width : int = None, height : int = None, dt : float = 1 / 120,
            background = BACKGROUND, scale : float = DEFAULT_SCALE):
    """Save a picture of the world - like plt.savefig(). No window opens.

        ps.savefig(world, 'start.png')              # the world as it is now
        ps.savefig(world, 'later.png', t=2.0)       # after simulating 2 seconds
        ps.savefig(world, 'movie.gif', duration=4)  # animated GIF of 4 seconds (needs Pillow)

    The world itself is not changed - a copy is simulated.
    Image format comes from the file extension: .png, .jpg, .bmp, or .gif (animated).
    scale (pixels per metre), width and height work like in ps.show().
    """
    try:
        import pygame
    except ImportError:
        raise ImportError("ps.savefig() needs pygame. Install it with:  pip install pygame-ce") from None

    width, height = _window_size(world, width, height, scale)
    background = to_rgb(background)
    sim = copy.deepcopy(world)
    surface = pygame.Surface((width, height))   # an off-screen image - no window needed

    def simulate(seconds):
        for _ in range(round(seconds / dt)):
            sim.step(dt)

    simulate(t)
    if not filename.lower().endswith(".gif"):
        _render(pygame, surface, sim, background, scale)
        pygame.image.save(surface, filename)
        return

    try:
        from PIL import Image
    except ImportError:
        raise ImportError("Saving a .gif needs Pillow. Install it with:  pip install pillow") from None
    frames = []
    for _ in range(max(1, round(duration * fps))):
        _render(pygame, surface, sim, background, scale)
        frames.append(Image.frombytes("RGB", (width, height), pygame.image.tobytes(surface, "RGB")))
        simulate(1 / fps)
    # Shared palette keeps the file small; duration is per frame in milliseconds
    frames = [f.quantize(colors=128) for f in frames]
    frames[0].save(filename, save_all=True, append_images=frames[1:],
                   duration=round(1000 / fps), loop=0, optimize=True)


def _window_size(world, width, height, scale):
    """Window size in pixels: given, or the world's size (metres) * scale, or the default."""
    if width is None:
        width = world.width * scale if world.width else DEFAULT_SIZE[0]
    if height is None:
        height = world.height * scale if world.height else DEFAULT_SIZE[1]
    return round(width), round(height)


def _render(pygame, screen, world : World, background, scale : float = DEFAULT_SCALE):
    """Draw the world onto any pygame Surface - the window, or an image for savefig().
    The world is in metres; everything is multiplied by `scale` (pixels per metre) here."""
    width, height = screen.get_size()
    screen.fill(background)

    if world.floor is not None:
        floor_y = int(world.floor.y * scale)
        pygame.draw.rect(screen, world.floor.color, (0, floor_y, width, height - floor_y))

    for segment in world.segments:
        # A thick line plus a circle at each end - the same rounded shape the physics uses
        start = (segment.start.x * scale, segment.start.y * scale)
        end = (segment.end.x * scale, segment.end.y * scale)
        thickness = segment.thickness * scale
        half = thickness / 2
        pygame.draw.line(screen, segment.color, start, end, max(1, round(thickness)))
        if half >= 1.5:
            pygame.draw.circle(screen, segment.color, start, half)
            pygame.draw.circle(screen, segment.color, end, half)

    for spring in world.springs:
        # drawn before the bodies, so the ends tuck in under the body they're attached to
        pa, pb = spring.end_points()
        pa, pb = (pa.x * scale, pa.y * scale), (pb.x * scale, pb.y * scale)
        points = _zigzag(pa, pb, spring.coils, spring.width * scale / 2)
        pygame.draw.lines(screen, spring.color, False, points, 2)
        for end, point in ((spring.a, pa), (spring.b, pb)):
            if not hasattr(end, "position"):            # a fixed point: draw the hook
                pygame.draw.circle(screen, spring.color, point, 4)

    hinges = []
    for joint in world.joints:                          # rods and ropes go behind the bodies
        if isinstance(joint, Hinge):
            hinges.append(joint)
            continue
        pa, pb = ((p.x * scale, p.y * scale) for p in joint.end_points())
        width = max(1, round(joint.thickness * scale))
        if joint.rope and joint.is_slack():
            pygame.draw.lines(screen, joint.color, False,
                              _sag(pa, pb, joint.length * scale), width)
        else:
            pygame.draw.line(screen, joint.color, pa, pb, width)
        for end, point in ((joint.a, pa), (joint.b, pb)):
            if not hasattr(end, "position"):            # a fixed point: draw the hook
                pygame.draw.circle(screen, joint.color, point, max(3, width))

    for body in world.bodies:
        if body.vertices is not None:                   # box / polygon
            corners = [(v.x * scale, v.y * scale) for v in body.world_vertices()]
            if body.filled:
                pygame.draw.polygon(screen, body.color, corners)
                # darker edge, so touching boxes of the same color stay separate
                pygame.draw.polygon(screen, _darken(body.color, 0.6), corners, 2)
            else:
                pygame.draw.polygon(screen, body.color, corners, 2)
            continue
        x, y, r = body.position.x * scale, body.position.y * scale, body.radius * scale
        line_width = max(1, int(r / 6))
        if body.filled:
            pygame.draw.circle(screen, body.color, (int(x), int(y)), int(r))
            spoke_color = _darken(body.color)
        else:                                           # outline only ('-' in the fmt string)
            pygame.draw.circle(screen, body.color, (int(x), int(y)), int(r), line_width)
            spoke_color = body.color
        if body.show_spoke:                             # hidden with '.' in the fmt string
            # Spoke from the center to the edge at body.angle, so you can see it spin
            # (a positive angle turns clockwise on screen because y points down)
            edge = (x + r * math.cos(body.angle), y + r * math.sin(body.angle))
            pygame.draw.line(screen, spoke_color, (x, y), edge, line_width)

    for hinge in hinges:                                # pins go on top
        pa, _ = hinge.end_points()
        center = (pa.x * scale, pa.y * scale)
        pygame.draw.circle(screen, hinge.color, center, 4)
        pygame.draw.circle(screen, _darken(hinge.color), center, 4, 1)


def _sag(start, end, length, samples=16):
    """Points of a slack rope (pixels): a parabola bowing sideways from the line between the
    ends, to the side that points down, about as long as the rope (the arc length of a
    shallow parabola is d + 8 s^2 / (3 d))."""
    (x0, y0), (x1, y1) = start, end
    d = math.hypot(x1 - x0, y1 - y0)
    if d < 1:
        return [start, end]
    sag = math.sqrt(max(0.0, 3 * d * (length - d) / 8))
    nx, ny = -(y1 - y0) / d, (x1 - x0) / d             # sideways
    if ny < 0 or (ny == 0 and nx < 0):
        nx, ny = -nx, -ny                              # bow downwards (y points down)
    return [(x0 + (x1 - x0) * t + nx * 4 * sag * t * (1 - t),
             y0 + (y1 - y0) * t + ny * 4 * sag * t * (1 - t))
            for t in (i / samples for i in range(samples + 1))]


def _zigzag(start, end, coils, half_width):
    """Points of a spring drawn as a zigzag from start to end (pixels): a short straight
    piece at each end, `coils` zigzags in between. Stretching spreads the zigzags out."""
    (x0, y0), (x1, y1) = start, end
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 1:
        return [start, end]
    ux, uy = dx / length, dy / length                  # along the spring
    nx, ny = -uy, ux                                   # sideways
    lead = 0.12 * length
    points = [start, (x0 + ux * lead, y0 + uy * lead)]
    turns = 2 * coils
    for i in range(turns):
        t = lead + (length - 2 * lead) * (i + 0.5) / turns
        side = half_width if i % 2 == 0 else -half_width
        points.append((x0 + ux * t + nx * side, y0 + uy * t + ny * side))
    points += [(x1 - ux * lead, y1 - uy * lead), end]
    return points


def _darken(color, factor=0.45):
    return tuple(int(c * factor) for c in color)


def _make_icon(pygame):
    """Draw a 32x32 window icon in code: a ball above a floor line."""
    icon = pygame.Surface((32, 32), pygame.SRCALPHA)  # SRCALPHA = transparent background
    pygame.draw.circle(icon, (90, 150, 235), (16, 13), 10)
    pygame.draw.rect(icon, (200, 200, 200), (3, 27, 26, 3))
    return icon
