"""Pysics scene editor: place shapes with the mouse, get the Python code with one click.

    python -m pysics                          # 800 x 600 canvas
    python -m pysics --width 1000 --height 500

Draw balls, boxes, polygons, ramps and a floor; pick colors and materials; press
"Get code" and paste the result into your script (it is also copied to the clipboard and
printed in the terminal). "Run" opens the scene in ps.show() right away.

Only tkinter is needed (it comes with Python).
"""

import argparse
import math
import os
import subprocess
import sys
import tempfile

from .colors import to_rgb
from .materials import materials
from .shapes import polygon_from_points

GRID = 10              # snap step (px)
COLORS = ["auto", "white", "red", "tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple",
          "gold", "cyan", "magenta", "lightgray", "tan", "skyblue", "coral"]
NO_MATERIAL = "(none)"
BACKGROUND = "#14141e"
TOOLS = [("select", "Select / move"), ("ball", "Ball"), ("box", "Box"), ("polygon", "Polygon"),
         ("ramp", "Ramp / wall"), ("floor", "Floor")]
HINTS = {
    "select": "Click a shape to select it, drag to move. Delete removes it, Q / E rotate it 15 degrees.",
    "ball": "Press at the center and drag out the radius.",
    "box": "Drag from one corner to the opposite corner.",
    "polygon": "Click the corners one by one. Double-click, Enter or right-click to finish, Esc to cancel.",
    "ramp": "Drag from the start of the ramp to its end.",
    "floor": "Click where the floor should be.",
}


# ------------------------------------------------------------------ the scene (no GUI) ---------

class Shape:
    """One thing in the scene. kind: 'ball', 'box', 'polygon', 'ramp' or 'floor'.

    ball    - points = [center], size = radius
    box     - points = [center], size = (width, height), angle in degrees
    polygon - points = corners
    ramp    - points = [start, end]
    floor   - points = [(0, y)]
    """

    def __init__(self, kind, points, size=None, color="auto", material=NO_MATERIAL,
                 static=False, angle=0.0):
        self.kind = kind
        self.points = [(float(x), float(y)) for x, y in points]
        self.size = size
        self.color = color
        self.material = material
        self.static = static
        self.angle = angle

    def move(self, dx, dy):
        self.points = [(x + dx, y + dy) for x, y in self.points]

    def rotate(self, degrees):
        """Turn by `degrees` (clockwise on screen) about the shape's middle."""
        if self.kind == "box":
            self.angle = (self.angle + degrees) % 360
        elif self.kind in ("polygon", "ramp"):
            cx = sum(x for x, _ in self.points) / len(self.points)
            cy = sum(y for _, y in self.points) / len(self.points)
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            self.points = [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c)
                           for x, y in self.points]

    def is_convex(self):
        try:
            polygon_from_points(self.points)
            return True
        except ValueError:
            return False

    def outline(self):
        """Corner points for drawing (boxes and polygons)."""
        if self.kind == "box":
            (cx, cy), (w, h) = self.points[0], self.size
            c, s = math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle))
            return [(cx + x * c - y * s, cy + x * s + y * c)
                    for x, y in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]]
        return list(self.points)

    def describe(self):
        """One line for the status bar."""
        p = [_point(q) for q in self.points]
        if self.kind == "ball":
            return f"Ball  center {p[0]}  radius {_num(self.size)}"
        if self.kind == "box":
            w, h = self.size
            return f"Box  center {p[0]}  {_num(w)} x {_num(h)}  angle {_num(self.angle)} deg"
        if self.kind == "polygon":
            return f"Polygon  {', '.join(p)}"
        if self.kind == "ramp":
            return f"Ramp  from {p[0]} to {p[1]}"
        return f"Floor  y = {_num(self.points[0][1])}"


def _num(value):
    """12.0 -> '12', 12.345 -> '12.3' - short numbers for code and labels."""
    value = round(value, 1)
    return str(int(value)) if value == int(value) else str(value)


def _point(p):
    return f"({_num(p[0])}, {_num(p[1])})"


def _style_args(shape, with_static=True):
    """The common ", 'red', material='wood', static=True" part of a line of code."""
    args = []
    if shape.color != "auto":
        args.append(repr(shape.color))
    if shape.material != NO_MATERIAL:
        args.append(f"material={shape.material!r}")
    if with_static and shape.static:
        args.append("static=True")
    return args


def generate_code(shapes, width, height):
    """The Python script that builds this scene."""
    lines = []
    needs_math = any(s.kind == "box" and s.angle for s in shapes)
    floor = next((s for s in reversed(shapes) if s.kind == "floor"), None)

    world_args = [f"width={width}", f"height={height}"]
    if floor is not None:
        floor_args = [_num(floor.points[0][1])]
        if floor.material != NO_MATERIAL:
            floor_args.append(repr(floor.material))
        world_args.append(f"floor=ps.Floor({', '.join(floor_args)})")
    lines.append(f"world = ps.World({', '.join(world_args)})")

    for s in shapes:
        if s.kind == "ball":
            # the color comes straight after the position: it's Body's fmt argument
            args = [_point(s.points[0])] + _style_args(s) + [f"radius={_num(s.size)}"]
            lines.append(f"world.add_body(ps.Body({', '.join(args)}))")
        elif s.kind == "box":
            w, h = s.size
            args = [_point(s.points[0]), _num(w), _num(h)] + _style_args(s)
            if s.angle:
                args.append(f"angle=math.radians({_num(s.angle)})")
            lines.append(f"world.add_body(ps.Box({', '.join(args)}))")
        elif s.kind == "polygon":
            pts = "[" + ", ".join(_point(p) for p in s.points) + "]"
            if s.is_convex():
                lines.append(f"world.add_body(ps.Polygon({', '.join([pts] + _style_args(s))}))")
            else:   # dented shapes can't move - keep it as a fixed outline
                args = [pts]
                if s.material != NO_MATERIAL:
                    args.append(repr(s.material))
                if s.color != "auto":
                    args.append(f"color={s.color!r}")
                lines.append(f"world.add_polyline({', '.join(args)}, closed=True)"
                             f"   # dented shape: fixed outline")
        elif s.kind == "ramp":
            args = [_point(s.points[0]), _point(s.points[1])]
            if s.material != NO_MATERIAL:
                args.append(repr(s.material))
            if s.color != "auto":
                args.append(f"color={s.color!r}")
            lines.append(f"world.add_segment({', '.join(args)})")

    header = ["import math", "import pysics as ps"] if needs_math else ["import pysics as ps"]
    return "\n".join(header + [""] + lines + ["", "ps.show(world)", ""])


# ------------------------------------------------------------------ the window -----------------

class Editor:
    def __init__(self, root, width=800, height=600):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.root = tk, root
        self.width, self.height = width, height
        self.shapes = []
        self.selected = None
        self.drag_start = None       # where the mouse went down (canvas coordinates)
        self.poly_points = []        # corners of the polygon being drawn

        root.title("Pysics editor")
        self.tool = tk.StringVar(value="ball")
        self.color = tk.StringVar(value="auto")
        self.material = tk.StringVar(value=NO_MATERIAL)
        self.static = tk.BooleanVar(value=False)
        self.snap = tk.BooleanVar(value=True)
        self.status = tk.StringVar()

        main = ttk.Frame(root, padding=6)
        main.grid(sticky="nsew")
        self.canvas = tk.Canvas(main, width=width, height=height, background=BACKGROUND,
                                highlightthickness=0, cursor="crosshair")
        self.canvas.grid(row=0, column=0, sticky="nw")

        panel = ttk.Frame(main, padding=(10, 0))
        panel.grid(row=0, column=1, sticky="ns")
        ttk.Label(panel, text="Tool", font=("", 10, "bold")).pack(anchor="w")
        for value, label in TOOLS:
            ttk.Radiobutton(panel, text=label, value=value, variable=self.tool,
                            command=self._tool_changed).pack(anchor="w")

        ttk.Label(panel, text="Color", font=("", 10, "bold")).pack(anchor="w", pady=(10, 0))
        color_box = ttk.Combobox(panel, textvariable=self.color, values=COLORS, width=16)
        color_box.pack(anchor="w")
        ttk.Label(panel, text="Material", font=("", 10, "bold")).pack(anchor="w", pady=(6, 0))
        material_box = ttk.Combobox(panel, textvariable=self.material, state="readonly",
                                    values=[NO_MATERIAL] + materials(), width=16)
        material_box.pack(anchor="w")
        ttk.Checkbutton(panel, text="Static (never moves)", variable=self.static,
                        command=self._style_changed).pack(anchor="w", pady=(6, 0))
        ttk.Checkbutton(panel, text=f"Snap to {GRID} px grid", variable=self.snap).pack(anchor="w")
        for box in (color_box, material_box):
            box.bind("<<ComboboxSelected>>", lambda e: self._style_changed())
        color_box.bind("<Return>", lambda e: self._style_changed())

        buttons = [("Get code", self.show_code), ("Run", self.run), ("Save as .py", self.save),
                   ("Undo", self.undo), ("Delete selected", self.delete_selected), ("Clear", self.clear)]
        for text, command in buttons:
            ttk.Button(panel, text=text, command=command).pack(fill="x", pady=(8 if text == "Get code" else 2, 0))

        self.code = tk.Text(main, height=9, font=("Consolas", 10), background="#f7f7f7")
        self.code.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Label(main, textvariable=self.status, anchor="w").grid(row=2, column=0, columnspan=2, sticky="ew")

        c = self.canvas
        c.bind("<ButtonPress-1>", lambda e: self.press(e.x, e.y))
        c.bind("<B1-Motion>", lambda e: self.drag(e.x, e.y))
        c.bind("<ButtonRelease-1>", lambda e: self.release(e.x, e.y))
        c.bind("<Double-Button-1>", lambda e: self.finish_polygon())
        c.bind("<Button-3>", lambda e: self.finish_polygon())
        c.bind("<Motion>", lambda e: self.hover(e.x, e.y))
        root.bind("<Return>", lambda e: self.finish_polygon())
        root.bind("<Escape>", lambda e: self.cancel())
        root.bind("<Delete>", lambda e: self.delete_selected())
        root.bind("<KeyPress-q>", lambda e: self.rotate_selected(-15))
        root.bind("<KeyPress-e>", lambda e: self.rotate_selected(15))
        self._tool_changed()

    # ---- helpers ----
    def _snap(self, x, y):
        if self.snap.get():
            return round(x / GRID) * GRID, round(y / GRID) * GRID
        return x, y

    def _new_style(self):
        return dict(color=self.color.get().strip() or "auto", material=self.material.get(),
                    static=self.static.get())

    def _say(self, text):
        self.status.set(text)

    def _tool_changed(self):
        self.cancel()
        self._say(HINTS[self.tool.get()])

    def _style_changed(self):
        """Changing color / material / static applies to the selected shape too."""
        color = self.color.get().strip() or "auto"
        if color != "auto":
            try:
                to_rgb(color)
            except ValueError as error:
                self._say(str(error))
                return
        if self.selected is not None:
            self.selected.color, self.selected.material = color, self.material.get()
            self.selected.static = self.static.get()
            self.redraw()

    # ---- mouse ----
    def hover(self, x, y):
        x, y = self._snap(x, y)
        prefix = f"x = {_num(x)}, y = {_num(y)}"
        if self.tool.get() == "polygon" and self.poly_points:
            self.redraw(preview=self.poly_points + [(x, y)])
        self._say(f"{prefix}    |    {self.selected.describe() if self.selected else HINTS[self.tool.get()]}")

    def press(self, x, y):
        x, y = self._snap(x, y)
        tool = self.tool.get()
        self.drag_start = (x, y)
        if tool == "select":
            self.selected = self._shape_at(x, y)
            if self.selected:
                s = self.selected
                self.color.set(s.color)
                self.material.set(s.material)
                self.static.set(s.static)
            self.redraw()
        elif tool == "polygon":
            if not self.poly_points or (x, y) != self.poly_points[-1]:
                self.poly_points.append((x, y))
            self.redraw(preview=self.poly_points)
        elif tool == "floor":
            self.shapes = [s for s in self.shapes if s.kind != "floor"]   # only one floor
            self._add(Shape("floor", [(0, y)], **self._new_style()))

    def drag(self, x, y):
        if self.drag_start is None:
            return
        x, y = self._snap(x, y)
        tool = self.tool.get()
        if tool == "select" and self.selected:
            dx, dy = x - self.drag_start[0], y - self.drag_start[1]
            self.selected.move(dx, dy)
            self.drag_start = (x, y)
            self.redraw()
            self._say(self.selected.describe())
        elif tool in ("ball", "box", "ramp"):
            shape = self._shape_from_drag(self.drag_start, (x, y))
            self.redraw(ghost=shape)
            if shape:
                self._say(shape.describe())

    def release(self, x, y):
        if self.drag_start is None:
            return
        x, y = self._snap(x, y)
        if self.tool.get() in ("ball", "box", "ramp"):
            shape = self._shape_from_drag(self.drag_start, (x, y))
            if shape:
                self._add(shape)
            else:
                self.redraw()
        self.drag_start = None

    def _shape_from_drag(self, start, end):
        (x0, y0), (x1, y1) = start, end
        tool, style = self.tool.get(), self._new_style()
        if tool == "ball":
            r = math.hypot(x1 - x0, y1 - y0)
            return Shape("ball", [start], size=round(r), **style) if r >= 3 else None
        if tool == "box":
            w, h = abs(x1 - x0), abs(y1 - y0)
            if w < 3 or h < 3:
                return None
            return Shape("box", [((x0 + x1) / 2, (y0 + y1) / 2)], size=(w, h), **style)
        if tool == "ramp":
            if math.hypot(x1 - x0, y1 - y0) < 3:
                return None
            return Shape("ramp", [start, end], **style)

    def finish_polygon(self):
        if self.tool.get() != "polygon":
            return
        if len(self.poly_points) < 3:
            self._say("A polygon needs at least 3 corners - keep clicking.")
            return
        shape = Shape("polygon", self.poly_points, **self._new_style())
        self.poly_points = []
        try:
            polygon_from_points(shape.points)
        except ValueError as error:
            if "convex" not in str(error):
                self._say(str(error))
                self.redraw()
                return
            self._add(shape)
            self._say("Dented shape: it will be a fixed outline (world.add_polyline). "
                      "Moving shapes must be convex.")
            return
        self._add(shape)

    def cancel(self):
        self.poly_points = []
        self.drag_start = None
        self.redraw()

    # ---- editing ----
    def _add(self, shape):
        self.shapes.append(shape)
        self.selected = None
        self.redraw()
        self._say(shape.describe())

    def undo(self):
        if self.shapes:
            removed = self.shapes.pop()
            if removed is self.selected:
                self.selected = None
            self.redraw()

    def delete_selected(self):
        if self.selected in self.shapes:
            self.shapes.remove(self.selected)
            self.selected = None
            self.redraw()

    def rotate_selected(self, degrees):
        if self.selected is not None and self.selected.kind in ("box", "polygon", "ramp"):
            self.selected.rotate(degrees)
            self.redraw()
            self._say(self.selected.describe())

    def clear(self):
        self.shapes, self.selected, self.poly_points = [], None, []
        self.redraw()

    def _shape_at(self, x, y):
        """Topmost shape under the mouse."""
        for item in reversed(self.canvas.find_overlapping(x - 3, y - 3, x + 3, y + 3)):
            for tag in self.canvas.gettags(item):
                if tag.startswith("shape"):
                    return self.shapes[int(tag[5:])]
        return None

    # ---- output ----
    def code_text(self):
        return generate_code(self.shapes, self.width, self.height)

    def show_code(self):
        text = self.code_text()
        self.code.delete("1.0", "end")
        self.code.insert("1.0", text)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        print(text)
        self._say("Code copied to the clipboard (and printed in the terminal).")
        return text

    def run(self):
        """Open the scene in ps.show(), in a separate process so this window stays usable."""
        text = self.show_code()
        handle, path = tempfile.mkstemp(suffix=".py", prefix="pysics_scene_")
        with os.fdopen(handle, "w") as f:
            f.write(text)
        subprocess.Popen([sys.executable, path])
        self._say("Running in a new window...  (R reset, Space pause, Esc quit)")

    def save(self):
        from tkinter import filedialog
        path = filedialog.asksaveasfilename(defaultextension=".py", filetypes=[("Python", "*.py")],
                                            initialfile="scene.py")
        if path:
            with open(path, "w") as f:
                f.write(self.code_text())
            self._say(f"Saved {path}")

    # ---- drawing ----
    def redraw(self, preview=None, ghost=None):
        c = self.canvas
        c.delete("all")
        for x in range(0, self.width, 50):                  # grid, with a label every 100 px
            c.create_line(x, 0, x, self.height, fill="#22222e")
            if x and x % 100 == 0:
                c.create_text(x + 2, 2, text=str(x), anchor="nw", fill="#555566", font=("", 7))
        for y in range(0, self.height, 50):
            c.create_line(0, y, self.width, y, fill="#22222e")
            if y and y % 100 == 0:
                c.create_text(2, y + 2, text=str(y), anchor="nw", fill="#555566", font=("", 7))

        for i, s in enumerate(self.shapes):
            self._draw(s, f"shape{i}", s is self.selected)
        if ghost is not None:
            self._draw(ghost, "ghost", False, dashed=True)
        if preview:
            if len(preview) > 1:
                c.create_line(*[v for p in preview for v in p], fill="white", dash=(4, 3))
            for x, y in preview:
                c.create_oval(x - 3, y - 3, x + 3, y + 3, fill="white", outline="")

    def _draw(self, s, tag, selected, dashed=False):
        c = self.canvas
        color = self._display_color(s)
        outline = "#ffff66" if selected else _hex(_darken(to_rgb(color)))
        width = 3 if selected else 1
        dash = (4, 3) if dashed else None
        if s.kind == "ball":
            (x, y), r = s.points[0], s.size
            c.create_oval(x - r, y - r, x + r, y + r, fill=color, outline=outline, width=width,
                          dash=dash, tags=tag)
        elif s.kind in ("box", "polygon"):
            pts = [v for p in s.outline() for v in p]
            concave = s.kind == "polygon" and not s.is_convex()
            c.create_polygon(*pts, fill="" if concave else color, outline=color if concave else outline,
                             width=4 if concave else width, dash=dash, tags=tag)
        elif s.kind == "ramp":
            (x0, y0), (x1, y1) = s.points
            c.create_line(x0, y0, x1, y1, fill="#ffff66" if selected else color, width=5,
                          capstyle="round", dash=dash, tags=tag)
        elif s.kind == "floor":
            y = s.points[0][1]
            c.create_rectangle(0, y, self.width, self.height, fill=color, outline=outline,
                               width=width, tags=tag)
        if s.static and s.kind in ("ball", "box", "polygon"):
            x, y = (s.points[0] if s.kind != "polygon" else
                    (sum(p[0] for p in s.points) / len(s.points), sum(p[1] for p in s.points) / len(s.points)))
            c.create_text(x, y, text="static", fill="black", font=("", 7), tags=tag)

    def _display_color(self, s):
        if s.color != "auto":
            return _hex(to_rgb(s.color))
        if s.material != NO_MATERIAL:
            from .materials import MATERIALS
            return _hex(to_rgb(MATERIALS[s.material].color))
        return {"floor": "#5a5a6e", "ramp": "#aaaabe"}.get(s.kind, "#ffffff")


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


def _darken(rgb, factor=0.55):
    return tuple(int(v * factor) for v in rgb)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pysics",
                                     description="Place shapes with the mouse and get Pysics code.")
    parser.add_argument("--width", type=int, default=800, help="canvas / world width in px (800)")
    parser.add_argument("--height", type=int, default=600, help="canvas / world height in px (600)")
    args = parser.parse_args(argv)
    try:
        import tkinter as tk
    except ImportError:
        sys.exit("The editor needs tkinter, which normally comes with Python. "
                 "On Linux: sudo apt install python3-tk")
    root = tk.Tk()
    Editor(root, args.width, args.height)
    root.mainloop()


if __name__ == "__main__":
    main()
