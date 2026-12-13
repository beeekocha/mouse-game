"""Tiny shared pixel-art toolkit used by the mouse view generators."""
from pathlib import Path
from PIL import Image

OUT = Path(__file__).parent / "out"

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


class Canvas:
    def __init__(self, w=64, h=64):
        self.W, self.H = w, h
        self.grid = [["." for _ in range(w)] for _ in range(h)]

    def mask(self, fn):
        return {(x, y) for y in range(self.H) for x in range(self.W) if fn(x, y)}

    def ellipse(self, cx, cy, rx, ry):
        return self.mask(lambda x, y: inside_ellipse(x, y, cx, cy, rx, ry))

    def poly(self, pts, smooth=3):
        pts = chaikin(pts, smooth) if smooth else pts
        return self.mask(lambda x, y: inside_poly(x, y, pts))

    def tube(self, p0, p1, p2, p3, r_start=1.4, r_end=1.0, split=.55):
        """thick bezier stroke (tails); returns (pixels, centre points)"""
        pts = list(bezier(p0, p1, p2, p3))
        out = set()
        for i, (x, y) in enumerate(pts):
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

    def stamp(self, ox, oy, rows):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != ".":
                    self.paint({(ox + dx, oy + dy)}, ch)

    def mirror(self, pixels, cx=31.5):
        """mirror pixel set around vertical axis x = cx"""
        return {(int(round(2 * cx - x)), y) for x, y in pixels}

    def save(self, name, scale=8):
        OUT.mkdir(exist_ok=True)
        img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        for y in range(self.H):
            for x in range(self.W):
                c = PALETTE[self.grid[y][x]]
                if c:
                    img.putpixel((x, y), c + (255,))
        img.save(OUT / f"{name}.png")
        big = img.resize((self.W * scale, self.H * scale), Image.NEAREST)
        big.save(OUT / f"{name}_x{scale}.png")
        (OUT / f"{name}.txt").write_text("\n".join("".join(r) for r in self.grid))
        return img
