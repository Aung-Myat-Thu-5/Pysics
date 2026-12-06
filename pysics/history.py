"""ps.run(): simulate without a window and record what happened, ready for plotting.

    hist = ps.run(world, seconds=3)
    plt.plot(hist.t, hist[ball].y)          # height over time
    plt.plot(hist.t, hist[ball].speed)      # speed over time
"""

import math

from .body import Body


class BodyHistory:
    """Everything recorded about one body - one value per recorded time in History.t.

    x, y                       position (m)
    vx, vy, speed              velocity (m/s)
    angle, angular_velocity    rotation (rad, rad/s; positive = clockwise on screen)
    kinetic_energy             1/2 m v^2 + 1/2 I w^2   (moving + spinning), in joules
    potential_energy           m * g * (height above y = 0), in joules   - negative, since y points down
    energy                     kinetic + potential (constant when nothing loses energy)
    """

    def __init__(self, body : Body):
        self.body = body
        self.x, self.y, self.vx, self.vy, self.speed = [], [], [], [], []
        self.angle, self.angular_velocity = [], []
        self.kinetic_energy, self.potential_energy, self.energy = [], [], []

    def _record(self, gravity):
        b = self.body
        self.x.append(b.position.x)
        self.y.append(b.position.y)
        self.vx.append(b.velocity.x)
        self.vy.append(b.velocity.y)
        self.speed.append(b.velocity.length())
        self.angle.append(b.angle)
        self.angular_velocity.append(b.angular_velocity)
        kinetic = 0.5 * b.mass * b.velocity.length_sq() + 0.5 * b.inertia * b.angular_velocity ** 2
        # Lifting a body against gravity stores energy. Gravity points along +g, so moving
        # against it (-g direction) raises the potential energy:  U = -m * (g . position)
        potential = -b.mass * gravity.dot(b.position)
        self.kinetic_energy.append(kinetic)
        self.potential_energy.append(potential)
        self.energy.append(kinetic + potential)

    def __len__(self):
        return len(self.x)

    def __repr__(self):
        return f"<BodyHistory of {len(self)} samples>"


class History:
    """What ps.run() returns.

        hist.t              list of times (s), starting at 0
        hist[ball]          BodyHistory of that body  (or hist[0] - by order of add_body)
        hist.bodies         list of BodyHistory, one per body
        hist.energy         total energy at each time: every body's kinetic + potential
                            energy, plus the elastic energy stored in springs
        hist.elastic_energy energy stored in all springs (1/2 k x^2) at each time
    """

    def __init__(self, world):
        self.world = world
        self.t = []
        self.elastic_energy = []
        self.bodies = [BodyHistory(body) for body in world.bodies]
        self._by_body = {id(h.body): h for h in self.bodies}

    def _record(self, t):
        self.t.append(t)
        for h in self.bodies:
            h._record(self.world.gravity)
        self.elastic_energy.append(sum(s.energy for s in self.world.springs))

    def __getitem__(self, key) -> BodyHistory:
        if isinstance(key, int):
            return self.bodies[key]
        try:
            return self._by_body[id(key)]
        except KeyError:
            raise KeyError("that body was not in the world when ps.run() started") from None

    def __len__(self):
        return len(self.t)

    def __iter__(self):
        return iter(self.bodies)

    @property
    def energy(self):
        return [sum(h.energy[i] for h in self.bodies) + self.elastic_energy[i]
                for i in range(len(self.t))]

    def __repr__(self):
        return f"<History: {len(self.bodies)} bodies, {len(self.t)} samples over {self.duration:.2f} s>"

    @property
    def duration(self):
        return self.t[-1] if self.t else 0.0


def run(world, seconds : float, *, dt : float = 1 / 120, every : int = 1, until=None) -> History:
    """Simulate `world` for `seconds` (no window) and return a History for plotting.

        hist = ps.run(world, 5)
        hist = ps.run(world, 5, every=4)                          # record every 4th step only
        hist = ps.run(world, 30, until=lambda w: ball.velocity.x <= 0)   # stop early

    The world really moves forward - afterwards ps.show(world) carries on from where it ended.
    The state at t = 0 (before any step) is always recorded, and so is the final state.
    until(world) is checked after every step; when it returns True the run stops.
    """
    if seconds < 0:
        raise ValueError("seconds must be >= 0")
    if every < 1:
        raise ValueError("every must be 1 or more")
    hist = History(world)
    hist._record(0.0)
    steps = round(seconds / dt)          # round, not int: int(0.3 / 0.1) is 2!
    for n in range(1, steps + 1):
        world.step(dt)
        stop = until is not None and until(world)
        if n % every == 0 or n == steps or stop:
            hist._record(n * dt)
        if stop:
            break
    return hist
