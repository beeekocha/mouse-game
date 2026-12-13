"""Tiny shared pixel-art toolkit used by the mouse view generators and the animation rig."""
import math
from contextlib import contextmanager
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"        # generated files the game loads
PREVIEWS = ROOT / "previews"    # generated pictures for looking at only (enlarged stills, gifs, sheets...)

PALETTE = {
    ".": None,
    "K": (26, 22, 24),      # ink outline
    "G": (190, 190, 192),   # body grey
    "g": (150, 150, 156),   # shade grey
    "L": (214, 214, 216),   # highlight grey
    "P": (255, 160, 200),   # pink (nose / inner ear)
    "p": (255, 208, 228),   # pink highlight
    "q": (220, 120, 165),   # pink shade
    "W": (255, 255, 255),   # teeth
    "w": (215, 215, 222),   # teeth shade
    "B": (232, 228, 228),   # belly
    "S": (140, 200, 70),    # snot green
    "s": (85, 135, 45),     # snot shade
    "t": (205, 240, 150),   # snot highlight
    "U": (150, 205, 246),   # sweat drop
    "u": (88, 142, 214),    # sweat drop shade
    "r": (246, 128, 160),   # blush
    "m": (212, 172, 188),   # soft pink shadow (butt cheeks)
    # --- monster husband extras
    "e": (250, 238, 230),   # eyeball white (a bit warm)
    "R": (232, 32, 44),     # red iris
    "d": (136, 12, 32),     # dark red (iris rim)
    "v": (236, 112, 124),   # bloodshot veins / sore red eye rims
    "y": (180, 172, 188),   # eyebag (just a hint of purple on the grey)
    "Y": (150, 140, 162),   # eyebag fold
    "b": (208, 202, 204),   # belly shade
    "n": (240, 226, 172),   # yellowed tooth
    "N": (198, 178, 118),   # yellowed tooth shade
    "Z": (255, 228, 90),    # dazed stars
    "z": (214, 160, 40),    # dazed star shade
}


def inside_ellipse(x, y, cx, cy, rx, ry):
    return ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1


def inside_poly(x, y, pts):
    px, py = x + .5, y + .5
    c = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[i - 1]
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
            c = not c
    return c


def chaikin(pts, it=3):
    for _ in range(it):
        new = []
        for i in range(len(pts)):
            (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
            new += [(.75*x1 + .25*x2, .75*y1 + .25*y2), (.25*x1 + .75*x2, .25*y1 + .75*y2)]
        pts = new
    return pts


def bezier(p0, p1, p2, p3, n=200):
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1-t)**3, 3*(1-t)**2*t, 3*(1-t)*t**2, t**3
        yield (a*p0[0]+b*p1[0]+c*p2[0]+d*p3[0], a*p0[1]+b*p1[1]+c*p2[1]+d*p3[1])


class Xf:
    """Pose transform for animation (continuous coords).
    sx, sy : squash / stretch around the pivot (px, py)  - py is the ground line
    lean   : how many px the top of the sprite (56 px above the pivot) slides sideways
    dx, dy : move
    Shapes are re-drawn through this transform, so outlines stay crisp 1px pixel art."""

    def __init__(self, px=31.5, py=62, sx=1, sy=1, lean=0, dx=0, dy=0):
        self.px, self.py, self.sx, self.sy = px, py, sx, sy
        self.k, self.dx, self.dy = lean / 56, dx, dy

    def fwd(self, u, v):
        return (self.px + self.sx * (u - self.px) + self.k * (self.py - v) + self.dx,
                self.py + self.sy * (v - self.py) + self.dy)

    def inv(self, u, v):
        sv = self.py + (v - self.dy - self.py) / self.sy
        su = self.px + (u - self.dx - self.k * (self.py - sv) - self.px) / self.sx
        return su, sv


class Canvas:
    def __init__(self, w=64, h=64):
        self.W, self.H = w, h
        self.grid = [["." for _ in range(w)] for _ in range(h)]
        self.xf = None          # current pose transform (None = draw as authored)

    # ------------------------------------------------------------ pose helpers
    @contextmanager
    def raw(self):
        """temporarily draw without the pose transform"""
        old, self.xf = self.xf, None
        try:
            yield
        finally:
            self.xf = old

    def at(self, x, y):
        """where an authored pixel lands under the current pose"""
        if self.xf is None:
            return x, y
        u, v = self.xf.fwd(x + .5, y + .5)
        return math.floor(u), math.floor(v)

    def src(self, p):
        """which authored pixel a drawn pixel came from"""
        if self.xf is None:
            return p
        u, v = self.xf.inv(p[0] + .5, p[1] + .5)
        return math.floor(u), math.floor(v)

    def place(self, pixels, c, extra=(0, 0), anchor=None):
        """paint an authored detail (eyes, highlights...) rigidly moved along with the pose"""
        pts = {(int(x), int(y)) for x, y in pixels}
        if not pts:
            return
        if anchor is None:
            anchor = (sum(x for x, _ in pts) / len(pts) + .5, sum(y for _, y in pts) / len(pts) + .5)
        ox, oy = extra
        if self.xf is not None:
            u, v = self.xf.fwd(*anchor)
            ox += math.floor(u - anchor[0] + .5)
            oy += math.floor(v - anchor[1] + .5)
        self.paint({(x + ox, y + oy) for x, y in pts}, c)

    # ------------------------------------------------------------ shapes
    def mask(self, fn, bbox=None):
        xf, out = self.xf, set()
        for y in range(self.H):
            for x in range(self.W):
                if xf is None:
                    sx, sy = x, y
                else:
                    u, v = xf.inv(x + .5, y + .5)
                    sx, sy = u - .5, v - .5
                if bbox and not (bbox[0] <= sx <= bbox[2] and bbox[1] <= sy <= bbox[3]):
                    continue
                if fn(sx, sy):
                    out.add((x, y))
        return out

    def ellipse(self, cx, cy, rx, ry):
        return self.mask(lambda x, y: inside_ellipse(x, y, cx, cy, rx, ry),
                         (cx - rx - 1, cy - ry - 1, cx + rx, cy + ry))

    def poly(self, pts, smooth=3):
        pts = chaikin(pts, smooth) if smooth else pts
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return self.mask(lambda x, y: inside_poly(x, y, pts),
                         (min(xs) - 1, min(ys) - 1, max(xs), max(ys)))

    def tube(self, p0, p1, p2, p3, r_start=1.4, r_end=1.0, split=.55):
        """thick bezier stroke (tails), control points in canvas coords; returns (pixels, centre points)"""
        pts = list(bezier(p0, p1, p2, p3))
        out = set()
        for i, (x, y) in enumerate(pts):
            if split is None:                       # tapering stroke (hair tufts)
                r = r_start + (r_end - r_start) * i / len(pts)
            else:
                r = r_start if i < len(pts) * split else r_end
            for yy in range(int(y - 2), int(y + 3)):
                for xx in range(int(x - 2), int(x + 3)):
                    if (xx + .5 - x) ** 2 + (yy + .5 - y) ** 2 <= r * r:
                        out.add((xx, yy))
        return out, pts

    def outline_of(self, m):
        nb = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        return {(x+dx, y+dy) for (x, y) in m for dx, dy in nb
                if (x+dx, y+dy) not in m and 0 <= x+dx < self.W and 0 <= y+dy < self.H}

    @staticmethod
    def shade(m, outline, depth=2, dirs=((1, 0), (0, 1))):
        """pixels near the bottom/right outline (light comes from the top-left)"""
        return {(x, y) for (x, y) in m
                if any((x+dx*k, y+dy*k) in outline for dx, dy in dirs for k in range(1, depth+1))}

    def paint(self, pixels, c):
        for x, y in pixels:
            x, y = int(x), int(y)
            if 0 <= x < self.W and 0 <= y < self.H:
                self.grid[y][x] = c

    def blob(self, m, fill="G", shade_c="g", depth=2):
        """outlined, shaded shape; returns its outline"""
        ol = self.outline_of(m)
        self.paint(ol, "K"); self.paint(m, fill)
        if shade_c:
            self.paint(self.shade(m, ol, depth), shade_c)
        return ol

    def stamp(self, ox, oy, rows, extra=(0, 0)):
        pts = {}
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != ".":
                    pts[(ox + dx, oy + dy)] = ch
        anchor = (ox + len(rows[0]) / 2, oy + len(rows) / 2)
        for ch in dict.fromkeys(pts.values()):
            self.place({p for p, v in pts.items() if v == ch}, ch, extra, anchor)

    def mirror(self, pixels, cx=31.5):
        """mirror pixel set around vertical axis x = cx"""
        return {(int(round(2 * cx - x)), y) for x, y in pixels}

    # ------------------------------------------------------------ output
    def image(self):
        img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        for y in range(self.H):
            for x in range(self.W):
                c = PALETTE[self.grid[y][x]]
                if c:
                    img.putpixel((x, y), c + (255,))
        return img

    def save(self, name, folder, scale=8):
        """png + enlarged png + .txt pixel map (one letter per pixel) into folder"""
        folder.mkdir(parents=True, exist_ok=True)
        img = self.image()
        img.save(folder / f"{name}.png")
        big = img.resize((self.W * scale, self.H * scale), Image.NEAREST)
        big.save(folder / f"{name}_x{scale}.png")
        (folder / f"{name}.txt").write_text("\n".join("".join(r) for r in self.grid))
        return img
