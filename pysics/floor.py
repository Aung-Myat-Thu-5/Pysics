class Floor:
    """A flat, infinite, horizontal floor at height y (y points down, like pygame).

    friction           - Coulomb friction coefficient (mu). 0 = ice, ~0.3 = wood, ~0.8 = rubber.
    restitution        - bounciness of the floor. 1.0 = perfect bounce, 0.0 = no bounce.
    rolling_resistance - slows ROLLING bodies (Crr). 0 = rolls forever, ~0.001 = steel rail,
                         ~0.01 = hard floor, ~0.05 = carpet, ~0.2 = sand.
    """

    def __init__(self, y : float, friction : float = 0.5, restitution : float = 0.5,
                 rolling_resistance : float = 0.01,
                 color : tuple[int, int, int] = (90, 90, 110)):
        self.y = y
        self.friction = friction
        self.restitution = restitution
        self.rolling_resistance = rolling_resistance
        self.color = color  # only used for drawing
