import json
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import ttk

WORK = Path(__file__).resolve().parent
GRID = 24
MM = 5


class Sketch:
    def __init__(self, root):
        self.points = []
        self.root = root
        root.title("CAD Sketch")
        root.geometry("715x555")
        root.configure(bg="#22392d")
        tk.Label(root, text="CAD Sketch", bg="#22392d", fg="#f2e5ca",
                 font=("Helvetica Neue", 23, "bold"), padx=20, pady=10).pack(anchor="w")
        row = ttk.Frame(root, padding=9)
        row.pack(fill="x")
        ttk.Label(row, text="Extrude (mm)").pack(side="left")
        self.height = ttk.Entry(row, width=7)
        self.height.insert(0, "5")
        self.height.pack(side="left", padx=6)
        ttk.Button(row, text="Undo", command=self.undo).pack(side="left")
        ttk.Button(row, text="Clear", command=self.clear).pack(side="left")
        ttk.Button(row, text="Export to OpenSCAD", command=self.export).pack(side="right")
        self.canvas = tk.Canvas(root, bg="#f2e5ca", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _: self.draw())
        self.canvas.bind("<Button-1>", self.point)
        self.status = tk.StringVar(value="Click the vertices of one outline. Each grid square is 5 mm.")
        ttk.Label(root, textvariable=self.status, padding=10, wraplength=675).pack(fill="x")

    def origin(self):
        return (self.canvas.winfo_width() // (2*GRID) * GRID,
                self.canvas.winfo_height() // (2*GRID) * GRID)

    def point(self, event):
        ox, oy = self.origin()
        point = (round((event.x - ox) / GRID)*MM, round((oy - event.y) / GRID)*MM)
        if point not in self.points and len(self.points) < 120:
            self.points.append(point)
            self.draw()

    def undo(self):
        if self.points:
            self.points.pop()
            self.draw()

    def clear(self):
        self.points.clear()
        self.draw()

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        ox, oy = self.origin()
        for x in range(0, w, GRID):
            c.create_line(x, 0, x, h, fill="#87917d" if x == ox else "#d8cbb0")
        for y in range(0, h, GRID):
            c.create_line(0, y, w, y, fill="#87917d" if y == oy else "#d8cbb0")
        pixels = [(ox + x*GRID/MM, oy - y*GRID/MM) for x, y in self.points]
        if len(pixels) >= 3:
            c.create_polygon(pixels, fill="#b5c7a8", outline="#284533", width=2)
        elif len(pixels) == 2:
            c.create_line(pixels, fill="#284533", width=2)
        for x, y in pixels:
            c.create_oval(x-4, y-4, x+4, y+4, fill="#284533", outline="")
        if self.points:
            self.status.set(f"{len(self.points)} vertices · last point {self.points[-1]} mm")

    def export(self):
        try:
            spec = {"title": "Extruded sketch", "points": self.points, "height": float(self.height.get())}
            output = subprocess.run([sys.executable, "-I", str(WORK / "design-tools.py"), "sketch"],
                                    input=json.dumps(spec), text=True, capture_output=True, timeout=65)
            if output.returncode:
                raise ValueError(output.stderr.strip())
            folder = Path(output.stdout.strip())
            self.status.set(f"Saved {folder.name}/sketch.scad and sketch.stl")
            subprocess.run(["/usr/bin/open", "-a", str(WORK / "OpenSCAD.app"), str(folder/"sketch.scad")],
                           capture_output=True)
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            self.status.set(str(error))


root = tk.Tk()
Sketch(root)
if "--smoke-test" in sys.argv:
    root.after(350, root.destroy)
root.mainloop()
