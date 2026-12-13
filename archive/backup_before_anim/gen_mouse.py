"""
Pixel-art generator for the mouse hero (64x64, facing left).
  - face : memes/stonk-up.png   (long snout, big pink nose, buck teeth, near eye + far eye on the outline, whiskers)
  - body : memes/work-mouse.png (tilted bean silhouette, round ear with pink dot, rump hairs, little feet, ringed tail)

Run:  python art/gen_mouse.py
Out:  art/out/mouse.png (1x), mouse_x10.png, mouse_preview_bg.png, mouse.txt
"""
from pathlib import Path
from PIL import Image

W, H = 64, 64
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

grid = [["." for _ in range(W)] for _ in range(H)]

# ------------------------------------------------------------------ helpers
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

def mask(fn):
    return {(x, y) for y in range(H) for x in range(W) if fn(x, y)}

def outline_of(m):
    nb = [(1,0),(-1,0),(0,1),(0,-1)]
    return {(x+dx, y+dy) for (x, y) in m for dx, dy in nb
            if (x+dx, y+dy) not in m and 0 <= x+dx < W and 0 <= y+dy < H}

def paint(pixels, c):
    for x, y in pixels:
        if 0 <= x < W and 0 <= y < H:
            grid[y][x] = c

def shade(m, outline, depth=2, dirs=((1,0),(0,1))):
    return {(x, y) for (x, y) in m
            if any((x+dx*k, y+dy*k) in outline for dx, dy in dirs for k in range(1, depth+1))}

def stamp(ox, oy, rows):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                paint({(ox + dx, oy + dy)}, ch)

# ------------------------------------------------------------------ TAIL (behind the body)
tail = set()
pts = list(bezier((47, 58.5), (62, 61.5), (62.5, 42), (60, 24)))
for i, (x, y) in enumerate(pts):
    r = 1.4 if i < len(pts) * .55 else 1.0          # thinner toward the tip
    for yy in range(int(y - 2), int(y + 3)):
        for xx in range(int(x - 2), int(x + 3)):
            if (xx + .5 - x) ** 2 + (yy + .5 - y) ** 2 <= r * r:
                tail.add((xx, yy))
paint(outline_of(tail), "K"); paint(tail, "G")
for i in range(40, len(pts) - 15, 14):              # ring lines like the drawing
    x, y = pts[i]
    paint({(int(x) - 1, int(y)), (int(x), int(y))}, "g")

# ------------------------------------------------------------------ FEET (behind body edge)
feet = mask(lambda x, y: inside_ellipse(x, y, 27.5, 60.5, 3.6, 1.8)) | \
       mask(lambda x, y: inside_ellipse(x, y, 42.5, 60.8, 3.8, 1.8))
paint(outline_of(feet), "K"); paint(feet, "G")

# ------------------------------------------------------------------ FAR EAR (behind the head, no pink dot)
far_ear = mask(lambda x, y: inside_ellipse(x, y, 34.5, 5.5, 3.4, 3.3))
paint(outline_of(far_ear), "K"); paint(far_ear, "G")
paint({p for p in far_ear if p[0] >= 35 or p[1] >= 6}, "g")   # a bit darker: it's further away

# ------------------------------------------------------------------ BODY silhouette (work-mouse tilted bean)
SIL = chaikin([
    (8, 17),               # snout top, just behind the nose
    (16, 13.5), (23, 10),  # long sloping snout line (stonk-up)
    (30, 7.2), (36, 6.8),  # dome of the head
    (41, 8.5), (45, 13),   # behind the ear, back starts sloping
    (49, 20), (52.5, 29),  # diagonal back (work-mouse lean)
    (55, 38), (56.5, 47),  # big round rump bulging at the back
    (55, 55), (49, 60),
    (40, 61.3), (31, 61.2),# broad bottom it sits on
    (24, 59), (19.5, 54),  # round tummy: bottom of the curve
    (16.5, 47), (17.5, 41),# belly sticks out past the chest line
    (21.5, 36.5),          # upper chest tucked in (in line with the body)
    (20.5, 31), (16, 27.5),# chest -> throat
    (11, 24),              # snout underside
])
body = mask(lambda x, y: inside_poly(x, y, SIL))
body_ol = outline_of(body)
paint(body_ol, "K"); paint(body, "G")
paint(shade(body, body_ol), "g")

# cute round belly: lighter patch on the tummy + tiny belly button
belly = mask(lambda x, y: inside_ellipse(x, y, 24.5, 48, 7.5, 9.5)) & body
belly -= {p for p in body if any(q in body_ol for q in [(p[0]+dx, p[1]+dy) for dx in (-1,0,1,-2) for dy in (-1,0,1,2)])}
paint(belly, "B")
paint(outline_of(belly) & body - body_ol, "L")
paint({(23, 49)}, "g")      # belly button

# soft highlight along the top of the head / back
paint({(28, 9), (29, 8), (30, 8), (31, 8), (32, 8), (33, 8), (27, 10)}, "L")
paint({(46, 22), (47, 23), (48, 25)}, "L")

# ------------------------------------------------------------------ BUTT HAIRS (scratchy strokes on the rump, work-mouse)
# little tufts sticking out of the outline on the back-bottom of the rump
paint({(57, 44), (58, 45),  (57, 47), (58, 48),  (57, 50), (58, 51),
       (56, 53), (57, 54),  (54, 57), (55, 58)}, "K")
# hatching strokes inside the rump
paint({(51, 47), (52, 48),  (49, 50), (50, 51),  (52, 51), (53, 52),
       (47, 54), (48, 55),  (50, 54), (51, 55)}, "g")

# ------------------------------------------------------------------ EAR (round ear with pink dot, work-mouse)
ear = mask(lambda x, y: inside_ellipse(x, y, 40.5, 8.5, 3.8, 3.6))
ear_ol = outline_of(ear)
paint(ear_ol - (body - body_ol), "K")
paint(ear, "G")
paint({(41, 11), (42, 11), (43, 10), (43, 9)}, "K")    # inner rim line where ear meets head
paint({(39, 8), (40, 8), (39, 9), (40, 9)}, "P")        # pink dot inside
paint({(39, 8)}, "p")

# ------------------------------------------------------------------ TEETH (two big buck teeth under the snout)
stamp(12, 23, [
    "KKKKKKK",
    "KWWKWWK",
    "KWWKWWK",
    "KWWKWWK",
    "KwWKwWK",
    "KKKKKKK",
])

# ------------------------------------------------------------------ NOSE (big round pink nose)
nose = mask(lambda x, y: inside_ellipse(x, y, 7, 20.5, 4.8, 4.8))
nose_ol = outline_of(nose)
paint(nose_ol, "K"); paint(nose, "P")
paint({p for p in shade(nose, nose_ol, depth=1)}, "q")
paint({(4, 18), (5, 18), (4, 19), (5, 17)}, "p")

# ------------------------------------------------------------------ EYES
# far eye: sits ON the top outline of the snout (stonk-up) - a little black bump
paint({(19, 8), (20, 8), (18, 9), (19, 9), (20, 9), (21, 9)}, "K")
# near eye: small black oval on the face
paint({(26, 15), (27, 15), (28, 15), (26, 16), (27, 16), (28, 16)}, "K")

# ------------------------------------------------------------------ WHISKERS
# upper whiskers poking up off the snout in front of the far eye
paint({(11, 14), (10, 13), (9, 12),
       (13, 13), (12, 12), (12, 11), (11, 10),
       (15, 12), (15, 11), (14, 10), (14, 9)}, "K")
# cheek whiskers fanning back from behind the teeth
paint({(22, 20), (23, 20), (24, 21), (25, 21), (26, 21),
       (22, 22), (23, 22), (24, 23), (25, 23), (26, 24),
       (21, 24), (22, 25), (23, 26), (24, 27)}, "K")

# ------------------------------------------------------------------ export
OUT.mkdir(exist_ok=True)
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
for y in range(H):
    for x in range(W):
        c = PALETTE[grid[y][x]]
        if c:
            img.putpixel((x, y), c + (255,))
img.save(OUT / "mouse.png")
img.resize((W * 8, H * 8), Image.NEAREST).save(OUT / "mouse_x10.png")
prev = Image.new("RGBA", (W * 8, H * 8), (60, 44, 40, 255))
prev.alpha_composite(img.resize((W * 8, H * 8), Image.NEAREST))
prev.save(OUT / "mouse_preview_bg.png")
(OUT / "mouse.txt").write_text("\n".join("".join(r) for r in grid))
print("ok")
