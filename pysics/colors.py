"""Matplotlib-style colors: 'r', 'red', '#ff8800', (255, 136, 0) or (1.0, 0.5, 0.0)."""

import difflib

# Single letters, same as matplotlib
SHORT_COLORS = {
    "b": (0, 0, 255),
    "g": (0, 128, 0),
    "r": (255, 0, 0),
    "c": (0, 191, 191),
    "m": (191, 0, 191),
    "y": (191, 191, 0),
    "k": (0, 0, 0),
    "w": (255, 255, 255),
}

NAMED_COLORS = {
    "red": (255, 0, 0),
    "green": (0, 128, 0),
    "blue": (0, 0, 255),
    "cyan": (0, 255, 255),
    "magenta": (255, 0, 255),
    "yellow": (255, 255, 0),
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "gray": (128, 128, 128),
    "grey": (128, 128, 128),
    "lightgray": (211, 211, 211),
    "lightgrey": (211, 211, 211),
    "darkgray": (169, 169, 169),
    "darkgrey": (169, 169, 169),
    "orange": (255, 165, 0),
    "purple": (128, 0, 128),
    "pink": (255, 192, 203),
    "brown": (165, 42, 42),
    "gold": (255, 215, 0),
    "lime": (0, 255, 0),
    "navy": (0, 0, 128),
    "teal": (0, 128, 128),
    "olive": (128, 128, 0),
    "maroon": (128, 0, 0),
    "violet": (238, 130, 238),
    "indigo": (75, 0, 130),
    "turquoise": (64, 224, 208),
    "salmon": (250, 128, 114),
    "coral": (255, 127, 80),
    "skyblue": (135, 206, 235),
    "tan": (210, 180, 140),
    # matplotlib's default "tab10" cycle - nicer than the pure colors on a dark background
    "tab:blue": (31, 119, 180),
    "tab:orange": (255, 127, 14),
    "tab:green": (44, 160, 44),
    "tab:red": (214, 39, 40),
    "tab:purple": (148, 103, 189),
    "tab:brown": (140, 86, 75),
    "tab:pink": (227, 119, 194),
    "tab:gray": (127, 127, 127),
    "tab:olive": (188, 189, 34),
    "tab:cyan": (23, 190, 207),
}


def to_rgb(color) -> tuple[int, int, int]:
    """Turn any supported color into an (R, G, B) tuple of 0-255 ints.

    'r' / 'red' / 'tab:blue'      - names (see SHORT_COLORS and NAMED_COLORS)
    '#f80' / '#ff8800'            - hex
    (255, 136, 0)                 - ints are 0-255
    (1.0, 0.5, 0.0)               - floats are 0-1, like matplotlib
    """
    if isinstance(color, str):
        name = color.strip().lower()
        if name in SHORT_COLORS:
            return SHORT_COLORS[name]
        if name in NAMED_COLORS:
            return NAMED_COLORS[name]
        if name.startswith("#"):
            return _hex_to_rgb(color)
        close = difflib.get_close_matches(name, list(NAMED_COLORS), n=3)
        hint = f" Did you mean {', '.join(repr(c) for c in close)}?" if close else ""
        raise ValueError(f"Unknown color {color!r}.{hint}")

    try:
        values = tuple(color)
    except TypeError:
        raise ValueError(f"Can't use {color!r} as a color - use a name like 'red', "
                         f"a hex string like '#ff8800', or an (R, G, B) tuple.") from None
    if len(values) != 3:
        raise ValueError(f"A color tuple needs 3 values (R, G, B), got {color!r}")

    if any(isinstance(v, float) for v in values):     # floats -> 0-1 scale, like matplotlib
        if not all(0.0 <= v <= 1.0 for v in values):
            raise ValueError(f"Float colors must be between 0 and 1, got {color!r}. "
                             f"Use ints for 0-255.")
        return tuple(round(v * 255) for v in values)

    if not all(0 <= v <= 255 for v in values):
        raise ValueError(f"Int colors must be between 0 and 255, got {color!r}")
    return tuple(int(v) for v in values)


def _hex_to_rgb(text : str) -> tuple[int, int, int]:
    digits = text.strip()[1:]
    if len(digits) == 3:                                # '#f80' -> '#ff8800'
        digits = "".join(d * 2 for d in digits)
    if len(digits) != 6:
        raise ValueError(f"Hex colors look like '#ff8800' or '#f80', got {text!r}")
    try:
        return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        raise ValueError(f"Invalid hex color {text!r}") from None
