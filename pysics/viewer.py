"""ps.show(world): open a window and run the simulation live, like matplotlib's plt.show()."""

import copy
import math

from .world import World
from .colors import to_rgb

DEFAULT_SIZE = (800, 600)
BACKGROUND = (20, 20, 30)


def show(world : World, width : int = None, height : int = None, fps : int = 60,
         dt : float = 1 / 120, title : str = "Pysics", background = BACKGROUND):
    """Open a window, simulate `world` in real time and draw it.

    Blocks until the window is closed (just like plt.show()).
    The window size defaults to the world's width/height, or 800x600.
    background takes any color: 'k', 'white', '#202030', (20, 20, 30) ...

    Controls:  R = reset to the starting state,  Space = pause/resume,  Esc = quit
    """
    try:
        import pygame  # imported here, so the physics works even without pygame installed
    except ImportError:
        raise ImportError("ps.show() needs pygame. Install it with:  pip install pygame-ce") from None

    width = int(width or world.width or DEFAULT_SIZE[0])
    height = int(height or world.height or DEFAULT_SIZE[1])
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
            _render(pygame, screen, sim, background)
            if paused:
                font = pygame.font.Font(None, 28)
                screen.blit(font.render("PAUSED  (space to resume)", True, (220, 220, 220)), (10, 10))
            pygame.display.flip()
    finally:
        pygame.quit()  # always close the window, even if the simulation raises an error


def savefig(world : World, filename : str, t : float = 0.0, *, duration : float = 3.0,
            fps : int = 30, width : int = None, height : int = None, dt : float = 1 / 120,
            background = BACKGROUND):
    """Save a picture of the world - like plt.savefig(). No window opens.

        ps.savefig(world, 'start.png')              # the world as it is now
        ps.savefig(world, 'later.png', t=2.0)       # after simulating 2 seconds
        ps.savefig(world, 'movie.gif', duration=4)  # animated GIF of 4 seconds (needs Pillow)

    The world itself is not changed - a copy is simulated.
    Image format comes from the file extension: .png, .jpg, .bmp, or .gif (animated).
    """
    try:
        import pygame
    except ImportError:
        raise ImportError("ps.savefig() needs pygame. Install it with:  pip install pygame-ce") from None

    width = int(width or world.width or DEFAULT_SIZE[0])
    height = int(height or world.height or DEFAULT_SIZE[1])
    background = to_rgb(background)
    sim = copy.deepcopy(world)
    surface = pygame.Surface((width, height))   # an off-screen image - no window needed

    def simulate(seconds):
        for _ in range(round(seconds / dt)):
            sim.step(dt)

    simulate(t)
    if not filename.lower().endswith(".gif"):
        _render(pygame, surface, sim, background)
        pygame.image.save(surface, filename)
        return

    try:
        from PIL import Image
    except ImportError:
        raise ImportError("Saving a .gif needs Pillow. Install it with:  pip install pillow") from None
    frames = []
    for _ in range(max(1, round(duration * fps))):
        _render(pygame, surface, sim, background)
        frames.append(Image.frombytes("RGB", (width, height), pygame.image.tobytes(surface, "RGB")))
        simulate(1 / fps)
    # Shared palette keeps the file small; duration is per frame in milliseconds
    frames = [f.quantize(colors=128) for f in frames]
    frames[0].save(filename, save_all=True, append_images=frames[1:],
                   duration=round(1000 / fps), loop=0, optimize=True)


def _render(pygame, screen, world : World, background):
    """Draw the world onto any pygame Surface - the window, or an image for savefig()."""
    width, height = screen.get_size()
    screen.fill(background)

    if world.floor is not None:
        floor_y = int(world.floor.y)
        pygame.draw.rect(screen, world.floor.color, (0, floor_y, width, height - floor_y))

    for segment in world.segments:
        # A thick line plus a circle at each end - the same rounded shape the physics uses
        start, end = (segment.start.x, segment.start.y), (segment.end.x, segment.end.y)
        half = segment.thickness / 2
        pygame.draw.line(screen, segment.color, start, end, max(1, round(segment.thickness)))
        if half >= 1.5:
            pygame.draw.circle(screen, segment.color, start, half)
            pygame.draw.circle(screen, segment.color, end, half)

    for body in world.bodies:
        if body.vertices is not None:                   # box / polygon
            corners = [(v.x, v.y) for v in body.world_vertices()]
            if body.filled:
                pygame.draw.polygon(screen, body.color, corners)
                # darker edge, so touching boxes of the same color stay separate
                pygame.draw.polygon(screen, _darken(body.color, 0.6), corners, 2)
            else:
                pygame.draw.polygon(screen, body.color, corners, 2)
            continue
        x, y, r = body.position.x, body.position.y, body.radius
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



def _darken(color, factor=0.45):
    return tuple(int(c * factor) for c in color)


def _make_icon(pygame):
    """Draw a 32x32 window icon in code: a ball above a floor line."""
    icon = pygame.Surface((32, 32), pygame.SRCALPHA)  # SRCALPHA = transparent background
    pygame.draw.circle(icon, (90, 150, 235), (16, 13), 10)
    pygame.draw.rect(icon, (200, 200, 200), (3, 27, 26, 3))
    return icon
