"""
Level 1 - the cozy wooden bedroom (top-down 3/4 view, same pixel style as the mouse).

Writes to assets/rooms/bedroom/ (loaded by the game):
  bedroom_bg.png        480x320 background: walls, floor, rug, window, door... (never covers the mouse)
  prop_<name>.png       furniture sprites, drawn in depth order with the mouse
  bedroom.json          where every prop goes + its solid footprint on the floor (for collisions)
and to previews/rooms/:
  bedroom_start.png, bedroom_morning.png   the level at the start and after you got up (+ _x2)

Run:  python art/rooms/gen_bedroom.py

Coordinates are room pixels (480x320, same as the game's logical screen).
A prop's "solid" is the rectangle it covers ON THE FLOOR; "base" is its front edge (used for draw order).
"""
import json
import math
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))              # art/ -> pixkit
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mouse"))    # mouse_rig

from PIL import Image, ImageDraw

from pixkit import Canvas, PALETTE, ASSETS, PREVIEWS
from mouse_rig import draw_front, pose

ROOM = ASSETS / "rooms" / "bedroom"
PREV = PREVIEWS / "rooms"
W, H = 480, 320
SIDE, TOP, BOTTOM = 16, 64, 304          # walkable floor = x SIDE..W-SIDE, y TOP..BOTTOM

# ------------------------------------------------------------------------------- colours
INK = PALETTE["K"]
WD = dict(hi=(206, 132, 88), lt=(180, 106, 68), md=(148, 82, 52), dk=(110, 58, 38), xd=(80, 42, 30))
FLOOR_TONES = [(190, 138, 88), (183, 131, 83), (197, 145, 94)]
FLOOR_SEAM, FLOOR_GRAIN, FLOOR_NAIL = (120, 80, 50), (168, 118, 74), (104, 68, 42)
WAINS, WAINS_SEAM, WAINS_HI = (150, 98, 60), (108, 68, 42), (170, 116, 72)
PAPER, PAPER_STRIPE, PAPER_FLOWER, PAPER_DOT = (132, 150, 116), (124, 142, 108), (176, 186, 150), (214, 172, 92)
BEAM, BEAM_HI = (66, 42, 30), (92, 62, 42)
SWALL, SWALL_HI, SWALL_SEAM = (86, 56, 38), (114, 76, 50), (66, 42, 30)

CREAM, CREAM_SH, CREAM_HI = (242, 234, 216), (208, 196, 176), (255, 252, 242)
QUILT = [(184, 78, 66), (220, 172, 80), (78, 134, 132), (232, 214, 180)]
BRASS, BRASS_SH, BRASS_HI = (214, 176, 84), (166, 124, 50), (246, 224, 144)
WAX, WAX_SH = (244, 236, 214), (210, 196, 170)
FLAME_Y, FLAME_O, FLAME_R = (255, 246, 176), (255, 196, 80), (232, 116, 48)
RED, RED_SH, RED_HI = (206, 62, 56), (148, 40, 42), (240, 122, 104)
BLUE, BLUE_SH, BLUE_HI = (82, 110, 176), (58, 78, 138), (124, 152, 212)
GREEN, GREEN_SH = (78, 126, 86), (56, 94, 64)
GLASS, GLASS_SH, GLASS_HI = (170, 206, 216), (128, 168, 184), (230, 244, 248)
TERRA, TERRA_SH, TERRA_HI, SOIL = (196, 104, 70), (150, 72, 50), (222, 136, 98), (70, 46, 34)
LEAF, LEAF_SH, LEAF_HI, LEAF_D = (106, 162, 84), (66, 112, 62), (152, 198, 110), (82, 134, 72)
CH_TOP, CH_SIDE, CH_SH, CH_HOLE, CH_RIND = (252, 216, 112), (240, 186, 64), (204, 146, 44), (214, 158, 54), (226, 166, 56)
SILVER, SILVER_SH, SILVER_HI = (198, 202, 212), (146, 150, 164), (238, 240, 246)
COOKIE, COOKIE_SH, CHOC = (206, 152, 92), (168, 116, 66), (92, 58, 40)
PINK, PINK_SH, FLUFF = (236, 150, 172), (194, 108, 134), (252, 242, 246)
SKY = [(150, 182, 216), (190, 186, 214), (232, 188, 192), (250, 204, 150)]
SUN = (255, 232, 150)


def darker(c, k=0.8):
    return tuple(int(v * k) for v in c)


# ------------------------------------------------------------------------------- drawing helpers
class PC(Canvas):
    """Canvas that also accepts plain RGB tuples as colours (the room needs far more than the mouse palette)."""

    def image(self):
        img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        px = img.load()
        for y in range(self.H):
            for x in range(self.W):
                c = self.grid[y][x]
                if c != ".":
                    px[x, y] = (c if isinstance(c, tuple) else PALETTE[c]) + (255,)
        return img


def R(x0, y0, x1, y1):
    """pixels of the rectangle [x0, x1) x [y0, y1)"""
    return {(x, y) for x in range(x0, x1) for y in range(y0, y1)}


def face(c, x0, y0, x1, y1, fill, hi=None, sh=None, ink=True):
    """inked rectangle [x0, x1) x [y0, y1); hi = light 1px top/left inside, sh = dark 1px bottom/right inside"""
    if ink:
        c.paint(R(x0, y0, x1, y1), "K")
        x0, y0, x1, y1 = x0 + 1, y0 + 1, x1 - 1, y1 - 1
    c.paint(R(x0, y0, x1, y1), fill)
    if hi:
        c.paint(R(x0, y0, x1, y0 + 1) | R(x0, y0, x0 + 1, y1), hi)
    if sh:
        c.paint(R(x0, y1 - 1, x1, y1) | R(x1 - 1, y0, x1, y1), sh)


def sprite(c, ox, oy, rows, cmap):
    """tiny hand-drawn bitmap; rows of chars, cmap char -> colour ('.' = skip)"""
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                c.paint({(ox + dx, oy + dy)}, cmap[ch])


def leaf(c, base, tip, w, col, sh):
    (bx, by), (tx, ty) = base, tip
    mx, my = (bx + tx) / 2, (by + ty) / 2
    L = math.hypot(tx - bx, ty - by)
    nx, ny = -(ty - by) / L * w, (tx - bx) / L * w
    m = c.poly([base, (mx + nx, my + ny), tip, (mx - nx, my - ny)], smooth=2)
    c.blob(m, col, sh, depth=1)
    rib = {(int(bx + (tx - bx) * t), int(by + (ty - by) * t)) for t in [i / 20 for i in range(4, 16)]}
    c.paint(rib & m, sh)


# =============================================================================== PROPS
# every prop: canvas drawn in local coords, placed at world (x, y) = top-left of the sprite

def quilt_px(x, y):
    """colour of the patchwork quilt at bed-local pixel (x, y): 12x9 patches with dashed stitching"""
    i, j = (x - 3) // 12, (y - 67) // 9
    col = QUILT[(i + 2 * j) % 4]
    if ((x - 3) % 12 == 0 or (y - 67) % 9 == 0) and (x + y) % 3:
        col = darker(col, .78)
    return col


def lump(c, cx, top, w, h, breath=0, head=True, soft=False):
    """a sleeping body under the quilt, seen from above: a small head mound by the pillow and a longer
    body mound below it. Quilt pattern only slightly lifted; lit top-left, shaded bottom-right,
    casts a soft shadow on the flat quilt. breath (px) puffs the body up."""
    parts = [(cx, top + h * .2, w * .36, h * .2),                         # head
             (cx, top + h * .62, w * .5 + breath * .5, h * .38 + breath * .5)]   # body
    if not head:
        parts = parts[1:]
    m = set()
    for e in parts:
        m |= c.ellipse(*e)
    oy = top + h / 2

    def normal(x, y):                       # outward direction on the nearest part
        best = None
        for ex, ey, rx, ry in parts:
            nx, ny = (x + .5 - ex) / rx, (y + .5 - ey) / ry
            d = nx * nx + ny * ny
            if best is None or d < best[0]:
                best = (d, nx, ny)
        return best

    for x, y in c.outline_of(m):
        if y >= oy:
            c.paint({(x, y)}, darker(quilt_px(x, y), .62))                # shadow on the flat quilt
        else:
            c.paint({(x, y)}, darker(quilt_px(x, y), .7) if soft else "K")   # soft = no ink, just a crease
    for x, y in m:
        d, nx, ny = normal(x, y)
        col = quilt_px(x, int(y + (1 - min(d, 1)) * 3))
        light = nx * .6 + ny * .8                                         # facing away from the top-left light
        if light > .5 and d > .4:
            col = darker(col, .76)
        elif light < -.5 and d > .5:
            col = darker(col, 1.12)
        c.paint({(x, y)}, tuple(min(255, v) for v in col))
    return m


def body_under_quilt(c, outline_pts, cx=74, ink_above=None):
    """a long, low body shape under the quilt (shoulders at the top, narrowing to the feet).
    Its top is hidden under the folded sheet, so it joins up with the head on the pillow.
    No ink outline - just a crease on the lit side and a shadow on the other
    (ink_above: rows above this y get an ink edge - where the quilt rises over the pillow)."""
    m = c.poly(outline_pts, smooth=2)
    ol = c.outline_of(m)
    for x, y in m:
        c.paint({(x, y)}, quilt_px(x, y + 1))                             # pattern nudged = slightly raised
    bottom = max(y for _, y in m)
    for x, y in ol:                                                       # shadow right/bottom, crease left
        if ink_above is not None and y < ink_above:
            c.paint({(x, y)}, "K")
        else:
            c.paint({(x, y)}, darker(quilt_px(x, y), .62 if (x > cx or y > bottom - 6) else .8))
    for x, y in c.shade(m, ol, 2):
        c.paint({(x, y)}, darker(quilt_px(x, y + 1), .8))                 # shaded right / bottom side
    for x, y in c.shade(m, ol, 1, dirs=((-1, 0), (0, -1))):
        c.paint({(x, y)}, tuple(min(255, v) for v in darker(quilt_px(x, y + 1), 1.12)))   # lit left side
    return m


def draw_bed():
    """the big double bed, headboard against the top wall. Husband mouse sleeps here (later)."""
    c = PC(104, 134)
    # headboard panel with an arched top
    panel = c.poly([(10, 24), (30, 14), (52, 10), (74, 14), (94, 24), (94, 62), (10, 62)], smooth=2)
    c.blob(panel, WD["md"], WD["dk"])
    inner = c.poly([(19, 29), (35, 21), (52, 18), (69, 21), (85, 29), (85, 62), (19, 62)], smooth=2)
    c.paint(c.outline_of(inner), WD["dk"])
    c.paint(inner, WD["lt"])
    c.paint({(x, y) for x, y in inner if x == min(px for px, py in inner if py == y)}, WD["hi"])
    sprite(c, 48, 25, [".KK.KK.",
                       "KhrKrrK",
                       "KrrrrrK",
                       ".KrrsK.",
                       "..KsK..",
                       "...K..."], {"K": "K", "r": RED, "h": RED_HI, "s": RED_SH})
    # headboard posts + ball finials
    for x0 in (1, 93):
        face(c, x0, 9, x0 + 10, 64, WD["md"], hi=WD["lt"], sh=WD["dk"])
        c.blob(c.ellipse(x0 + 5, 6, 4.5, 4.5), WD["lt"], WD["dk"], depth=1)
        c.paint({(x0 + 3, 4), (x0 + 3, 5), (x0 + 4, 4)}, WD["hi"])
    # pillows (two: the wife's side is already empty)
    for x0 in (9, 53):
        p = c.poly([(x0 + 3, 41), (x0 + 39, 41), (x0 + 42, 50), (x0 + 39, 59), (x0 + 3, 59), (x0, 50)], smooth=2)
        c.blob(p, CREAM, CREAM_SH)
        c.paint({(x0 + 6 + i, 43) for i in range(8)} | {(x0 + 5, 44)}, CREAM_HI)
        c.paint({(x0 + 19 + i, 50 + (1 if 3 <= i <= 6 else 0)) for i in range(10)}, CREAM_SH)
    # folded top sheet
    face(c, 3, 58, 101, 68, CREAM, hi=CREAM_HI, sh=CREAM_SH)
    # patchwork quilt
    face(c, 2, 66, 102, 122, QUILT[0])
    for y in range(67, 121):
        for x in range(3, 101):
            c.paint({(x, y)}, quilt_px(x, y))
    c.paint({(x, y) for x in (99, 100) for y in range(67, 121)}, darker(QUILT[2], .7))     # drape shade
    c.paint({(3, y) for y in range(67, 121)}, CREAM_HI)
    # footboard
    face(c, 9, 108, 95, 131, WD["md"], sh=WD["dk"])
    face(c, 9, 104, 95, 110, WD["lt"], hi=WD["hi"])
    for x0, x1 in ((16, 49), (55, 88)):                                  # carved inset panels
        c.paint(R(x0, 113, x1, 126), WD["dk"])
        c.paint(R(x0, 125, x1, 126) | R(x1 - 1, 113, x1, 126), WD["lt"])
    for x0 in (1, 93):
        face(c, x0, 101, x0 + 10, 134, WD["md"], hi=WD["lt"], sh=WD["dk"])
        c.blob(c.ellipse(x0 + 5, 100, 4.5, 3.5), WD["lt"], WD["dk"], depth=1)
        c.paint({(x0 + 3, 98), (x0 + 4, 98)}, WD["hi"])
    return c


# ---- bed overlays: drawn right after the bed, same top-left as the bed sprite
HUSBAND_SHAPES = {
    # the body under the quilt for each stage of waking up (bed-local outline points)
    "sleep":  [(20, 55), (36, 55), (41, 60), (48, 66), (51, 78), (48, 92), (43, 101),
               (13, 101), (8, 92), (5, 78), (8, 66), (15, 60)],
    "rolled": [(12, 56), (30, 55), (40, 60), (47, 70), (49, 84), (43, 96), (30, 101),
               (12, 100), (6, 90), (5, 76), (7, 63)],
    "hiding": [(14, 43), (30, 41), (42, 47), (48, 60), (51, 78), (48, 92), (43, 101),
               (13, 101), (8, 92), (5, 78), (6, 58)],
}
HUSBAND_SHAPES["cuddle"] = [(x + 12, y) for x, y in HUSBAND_SHAPES["sleep"]]   # snuggled right up against her
RED_EYE, RED_EYE_HOT = (230, 28, 40), (255, 210, 120)


def _tail_over_footboard(c, wag, x0=20):
    tail, pts = c.tube((x0, 96), (x0 - 2, 108), (x0 - 1, 116), (x0 - 5 - wag, 124), r_start=1.6, r_end=1.1)
    c.blob(tail, "G", "g", depth=1)
    for x, y in pts[50::40]:
        c.paint({(int(x) - 1, int(y))}, "g")                              # tail rings


def draw_husband(frame, stage="sleep"):
    """husband = a big lump on the LEFT side of the bed (his side). frame 0-3 = breathing.
    stage: sleep  - ear tips peek out, tail hangs over the footboard
           rolled - rolled over (grumpy), one ear squashed
           hiding - quilt pulled right over his head
           peek   - hiding, but one glowing red eye looks out of the gap (frame 0/1 = glow pulse)
           cuddle - snuggled up against her, squeezing her in his sleep (his tail is drawn round her
                    in draw_wife_squeezed)"""
    c = PC(104, 134)
    breath = [0, 1, 2, 1][frame % 4]
    wag = [0, 1, 2, 1][frame % 4]
    shape_key = "hiding" if stage == "peek" else stage
    if stage in ("sleep", "cuddle"):
        for ex, ey in (((38, 54), (50, 51)) if stage == "cuddle" else ((20, 53), (35, 53))):
            c.blob(c.ellipse(ex, ey, 4.5, 4.5), "G", "g", depth=1)
            c.paint(c.ellipse(ex, ey + .5, 2, 2), "P")
    elif stage == "rolled":
        c.blob(c.ellipse(15, 52, 4.5, 4.5), "G", "g", depth=1)            # one ear up, one squashed flat
        c.paint(c.ellipse(15, 52.5, 2, 2), "P")
        c.blob(c.ellipse(27, 55, 5, 2.6), "G", "g", depth=1)
    if stage != "cuddle":
        _tail_over_footboard(c, wag, 14 if stage == "rolled" else 20)
    k = 1 + breath * .03                                                  # breathing: body swells a little
    shape = [(28 + (x - 28) * k, y - (breath * .5 if y < 70 else 0)) for x, y in HUSBAND_SHAPES[shape_key]]
    body_under_quilt(c, shape, cx=28, ink_above=67 if shape_key != "hiding" else 62)
    if shape_key == "hiding":
        lump(c, 26, 42, 26, 20)                                            # his head, under the quilt
    feet = (14, 25) if stage == "rolled" else (30, 50) if stage == "cuddle" else (18, 38)
    for fx in feet:
        lump(c, fx, 91, 10, 12, head=False)
    if stage == "peek":
        gap = c.ellipse(26, 47, 6, 2.6)
        c.paint(c.outline_of(gap), "K")
        c.paint(gap, (30, 12, 16))
        eye = {(24, 47), (25, 47), (26, 47), (27, 48), (25, 48), (26, 48)}
        c.paint(eye, RED_EYE)
        c.paint({(25, 47)} if frame % 2 == 0 else {(25, 47), (26, 47)}, RED_EYE_HOT)
    return c


def draw_husband_bulge(frame):
    """he's TRANSFORMING: the lump swells, muscles push the quilt up in knots (frame 0-2 = bigger)"""
    c = PC(104, 134)
    k = [1.08, 1.18, 1.3][frame]
    base = [(33 + (x - 28) * k, 74 + (y - 74) * k) for x, y in HUSBAND_SHAPES["hiding"]]
    m = c.poly(base, smooth=2)
    for ex, ey, r in ((8, 56, 9), (48, 56, 9), (28, 40, 11), (14, 86, 7), (44, 88, 7), (28, 70, 6)):
        m |= c.ellipse(33 + (ex - 28) * k, 74 + (ey - 74) * k, r * k * .8 + frame, r * k * .8 + frame)
    m = {(x, y) for x, y in m if 0 <= x < 104 and 0 <= y < 134}
    ol = c.outline_of(m)
    for x, y in m:
        c.paint({(x, y)}, quilt_px(x, y + 2))
    c.paint(c.shade(m, ol, 3), None or darker(QUILT[0], .7))
    for x, y in c.shade(m, ol, 3):
        c.paint({(x, y)}, darker(quilt_px(x, y + 2), .7))
    for x, y in c.shade(m, ol, 1, dirs=((-1, 0), (0, -1))):
        c.paint({(x, y)}, tuple(min(255, v) for v in darker(quilt_px(x, y + 2), 1.2)))
    c.paint(ol, "K")
    # strained seams: stitches popping
    rnd = random.Random(frame)
    for _ in range(4 + 3 * frame):
        x, y = rnd.choice(sorted(m))
        c.paint({(x, y), (x + 1, y + 1)}, "K")
    if frame == 2:                                                        # the eye glowing through a tear
        c.paint(c.ellipse(31, 46, 5, 2.4), (30, 12, 16))
        c.paint({(29, 46), (30, 46), (32, 46), (33, 46)}, RED_EYE)
    return c


def draw_husband_torn():
    """after he bursts out: a ragged hole in his half of the quilt, stuffing poking out, dented pillow"""
    c = PC(104, 134)
    c.paint(c.ellipse(30, 51, 13, 5), CREAM_SH)
    c.paint(c.ellipse(30, 52, 8, 2.5), darker(CREAM_SH, .9))
    rnd = random.Random(11)
    pts = []
    for i in range(22):
        a = i / 22 * 2 * math.pi
        r = rnd.uniform(.75, 1.15)
        pts.append((28 + 20 * r * math.cos(a), 84 + 15 * r * math.sin(a)))
    hole = c.poly(pts, smooth=0)
    hole = {(x, y) for x, y in hole if y >= 67}
    c.paint(hole, CREAM)
    c.paint({(x, y) for x, y in hole if (x + 2 * y) % 13 == 0}, CREAM_SH)
    c.paint(c.outline_of(hole) - {(x, y) for x, y in c.outline_of(hole) if y < 67}, darker(QUILT[0], .55))
    for _ in range(9):                                                    # tufts of stuffing
        x, y = rnd.choice(sorted(c.outline_of(hole)))
        if y >= 67:
            c.blob(c.ellipse(x, y, 2.2, 1.8), FLUFF, CREAM_SH, depth=1)
    for _ in range(5):                                                    # shredded patches flopping over
        x, y = rnd.choice(sorted(c.outline_of(hole)))
        if y >= 69:
            flap = c.poly([(x, y), (x + rnd.randint(-6, 6), y + rnd.randint(3, 7)), (x + rnd.randint(-3, 3), y + 2)], smooth=0)
            c.blob(flap, rnd.choice(QUILT), None, depth=1)
    return c


def tuck_in(c, bed):
    """re-draw the folded sheet + quilt top of the right half over whatever is in bed there"""
    for y in range(58, 72):
        for x in range(50, 102):
            col = bed.grid[y][x]
            if col != ".":
                c.paint({(x, y)}, col)


def draw_wife(eyes, bed):
    """you, tucked in on the right pillow (eyes 'closed' = asleep, 'open' = awake)"""
    c = PC(104, 134)
    body_under_quilt(c, [(57, 60), (91, 60), (93, 72), (90, 84), (86, 92), (62, 92), (58, 84), (55, 72)])
    for fx in (66, 82):                                                   # your two feet poking the quilt up
        lump(c, fx, 84, 9, 12, head=False)
    head = PC(64, 64)
    draw_front(head, pose(eyes=eyes))
    for y in range(5, 37):
        for x in range(12, 53):
            if head.grid[y][x] != ".":
                c.paint({(x + 42, y + 22)}, head.grid[y][x])
    tuck_in(c, bed)
    return c


SQUEEZED_FRAMES = 5


def draw_wife_squeezed(frame, bed):
    """you, squeezed in his sleep: he's snuggled up against you with his tail wrapped round your middle.
    frame 0 = awake, squished (> < eyes, sweat drop), 1 / 2 = wriggling left / right,
          3 = he squeezes TIGHTER (squashed flat, blushing, teeth out), 4 = still asleep (eyes closed)"""
    c = PC(104, 134)
    shift = {1: -2, 2: 2}.get(frame, 0)
    tight = frame == 3
    pinch = 4 if tight else 2
    body = [(57, 60), (91, 60), (93, 70), (91 - pinch, 77), (90, 84), (86, 92), (62, 92), (58, 84),
            (59 + pinch, 77), (55, 70)]
    body_under_quilt(c, [(x + shift * (1 - (y - 60) / 40), y) for x, y in body])
    for fx in (66, 82):
        lump(c, fx + shift // 2, 84, 9, 12, head=False)
    eyes = "closed" if frame == 4 else "squeeze"
    head = PC(64, 64)
    draw_front(head, pose(eyes=eyes, sweat=frame in (0, 1, 2, 3), blush=tight,
                          sx=.9 if tight else 1, sy=1.04 if tight else 1, teeth=1 if tight else 0,
                          lean={1: -3, 2: 3}.get(frame, 0)))
    for y in range(5, 37):
        for x in range(8, 57):
            if head.grid[y][x] != ".":
                c.paint({(x + 42 + shift, y + 22)}, head.grid[y][x])
    tuck_in(c, bed)
    # HIS tail, out from under his side of the quilt, wrapped right round your middle
    dy = 1 if tight else 0
    wrap, pts = c.tube((55, 88), (66, 74 + dy), (84, 72 + dy), (95, 78 + dy), r_start=1.7, r_end=1.5)
    tip, pts2 = c.tube((95, 78 + dy), (99, 83), (96, 89), (89, 87 + dy), r_start=1.5, r_end=1.0)
    c.blob(wrap | tip, "G", "g", depth=1)
    for x, y in (pts + pts2)[30::34]:
        c.paint({(int(x), int(y) + 1)}, "g")                              # tail rings
    if tight:                                                             # squeeze lines
        c.paint({(52, 74), (51, 73), (100, 74), (101, 73), (52, 80), (51, 81), (100, 80), (101, 81)}, "K")
    return c


def draw_wife_gone(bed):
    """after you get up: dented pillow, quilt corner thrown back"""
    c = PC(104, 134)
    c.paint(c.ellipse(74, 51, 11, 4), CREAM_SH)
    c.paint(c.ellipse(74, 52, 6, 2), darker(CREAM_SH, .9))
    a, b = (66, 67), (101, 96)                                            # fold line
    corner = (101, 67)
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((corner[0] - a[0]) * dx + (corner[1] - a[1]) * dy) / (dx * dx + dy * dy)
    fx, fy = a[0] + t * dx, a[1] + t * dy
    flipped = (2 * fx - corner[0], 2 * fy - corner[1])                     # the corner, folded over
    sheet = c.poly([(101, 67), (65, 67), (101, 97)], smooth=0)
    c.paint(sheet, CREAM)
    c.paint({(x, y) for x, y in sheet if (x + 2 * y) % 17 == 0}, CREAM_SH)  # wrinkles
    flap = c.poly([a, flipped, b], smooth=0)
    c.blob(flap, darker(QUILT[0], 1.12), QUILT[0], depth=1)
    c.paint({(x, y) for x, y in flap if abs((x - a[0]) * dy - (y - a[1]) * dx) < 60}, darker(QUILT[0], 1.25))
    return c


def nightstand_base():
    c = PC(36, 64)
    face(c, 1, 40, 35, 62, WD["md"], sh=WD["dk"])                     # front
    face(c, 0, 20, 36, 41, WD["lt"], hi=WD["hi"], sh=WD["md"])        # top
    face(c, 5, 44, 31, 57, WD["lt"], hi=WD["hi"], sh=WD["md"])        # drawer
    c.paint(R(17, 49, 19, 51), BRASS)
    c.paint({(17, 49)}, BRASS_HI)
    face(c, 2, 61, 7, 64, WD["dk"])
    face(c, 29, 61, 34, 64, WD["dk"])
    return c


def draw_nightstand_candle():
    c = nightstand_base()
    # a little book
    face(c, 20, 25, 33, 33, BLUE, hi=BLUE_HI, sh=BLUE_SH)
    face(c, 20, 32, 33, 36, CREAM)
    c.paint(R(21, 33, 32, 34), CREAM_SH)
    # candle in a brass dish
    c.blob(c.ellipse(11, 31, 7, 2.5), BRASS, BRASS_SH, depth=1)
    face(c, 8, 17, 14, 31, WAX, sh=WAX_SH)
    c.paint({(9, 18), (9, 19), (9, 20)}, (255, 252, 240))
    c.paint({(10, 17), (11, 17)}, WAX_SH)                                 # dent around the wick
    c.paint({(11, 15), (11, 16), (12, 14)}, "K")                          # unlit wick (it's still night)
    return c


def draw_nightstand_clock():
    """the right nightstand; the alarm clock on it is a separate animated sprite (draw_clock)"""
    return nightstand_base()


GLASS_POS = (299, 46)      # world top-left of the glass of water (on the right nightstand)


def draw_glass():
    """little glass of water (a separate sprite: you can pick it up)"""
    c = PC(5, 10)
    face(c, 0, 0, 5, 10, GLASS, sh=GLASS_SH)
    c.paint(R(1, 1, 4, 3), GLASS_HI)
    c.paint(R(1, 3, 4, 4), (120, 176, 220))                               # the water line
    return c


def draw_thread():
    """a loop of blue thread pulled off the spool (carried)"""
    c = PC(14, 12)
    loop = c.ellipse(6, 6, 5, 4.5) - c.ellipse(6, 6, 2.6, 2.2)
    c.blob(loop, BLUE, BLUE_SH, depth=1)
    c.paint({(8, 4), (9, 5)}, BLUE_HI)
    c.paint({(11, 8), (12, 9), (13, 10), (12, 11)}, BLUE)
    return c


def draw_cheese_chunk():
    """a nibbled-off chunk of the cheese stool (carried)"""
    c = PC(14, 11)
    w = c.poly([(1, 9), (13, 9), (13, 3), (3, 5)], smooth=0)
    c.blob(w, CH_SIDE, CH_SH, depth=1)
    c.paint({(x, y) for x, y in w if y <= 5}, CH_TOP)
    c.paint(c.ellipse(6, 7, 1.2, 1) | c.ellipse(10, 6, 1, 1), CH_HOLE)
    c.paint({(13, 6), (12, 6), (13, 7)}, "K")                              # bite mark
    return c


def draw_key_item():
    """the door key (hidden in the button jar on the dresser)"""
    c = PC(15, 8)
    ring = c.ellipse(3.5, 4, 3.2, 3.2) - c.ellipse(3.5, 4, 1.3, 1.3)
    shaft = R(6, 3, 14, 5) | R(11, 5, 12, 7) | R(13, 5, 14, 7)
    c.blob(ring | shaft, BRASS, BRASS_SH, depth=1)
    c.paint({(2, 2), (3, 1)}, BRASS_HI)
    return c


CLOCK_POS = (291, 20)      # world top-left of the clock sprite (sits on the right nightstand)
CLOCK_LEFT_POS = (151, 20)  # ...and where it goes when you put it next to HIS ear (left nightstand)


def draw_clock(frame):
    """frame 0 = quiet, 1 / 2 = ringing (shakes, bells jump, vibration marks)"""
    c = PC(44, 40)
    shake = {0: 0, 1: -1, 2: 1}[frame]
    cx = 22 + shake
    lift = {0: (0, 0), 1: (-2, 0), 2: (0, -2)}[frame]
    for (bx, by), up in zip(((cx - 8, 13), (cx + 8, 13)), lift):
        c.blob(c.ellipse(bx, by + up, 4, 3.5), BRASS, BRASS_SH, depth=1)
        c.paint({(bx - 2, by + up - 2)}, BRASS_HI)
    tilt = {0: 0, 1: -2, 2: 2}[frame]
    c.paint({(cx, 12), (cx, 13), (cx + tilt // 2, 11), (cx + tilt - 1, 10), (cx + tilt, 10), (cx + tilt + 1, 10)}, "K")
    for fx in (cx - 6, cx + 5):
        face(c, fx, 31, fx + 3, 36, "K", ink=False)
    c.blob(c.ellipse(cx, 24, 9, 9), RED, RED_SH)
    c.paint({(cx - 6, 19), (cx - 5, 18), (cx - 6, 20), (cx - 4, 17)}, RED_HI)
    dial = c.ellipse(cx, 24, 6, 6)
    c.paint(c.outline_of(dial), RED_SH)
    c.paint(dial, CREAM)
    c.paint({(x, 18) for x in range(cx - 2, cx + 3)} | {(cx - 5, 24), (cx + 5, 24), (cx, 29)}, CREAM_SH)
    c.paint({(cx, 20), (cx, 21), (cx, 22), (cx, 23), (cx, 24), (cx + 1, 24), (cx + 2, 24), (cx + 3, 24)}, "K")
    c.paint({(cx, 24)}, RED)
    if frame:                                                             # ))) vibration marks
        side = 1 if frame == 1 else 0
        marks = [{(3, 10), (2, 11), (2, 12), (3, 13)}, {(1, 7), (0, 8), (0, 9)},
                 {(40, 10), (41, 11), (41, 12), (40, 13)}, {(42, 7), (43, 8), (43, 9)},
                 {(5, 24), (4, 25), (4, 26), (5, 27)}, {(38, 24), (39, 25), (39, 26), (38, 27)}]
        for i, m in enumerate(marks):
            if i % 2 == side or i >= 4:
                c.paint(m, "K")
    return c


def draw_dresser():
    c = PC(60, 84)
    face(c, 1, 44, 59, 81, WD["md"], sh=WD["dk"])                     # front
    face(c, 0, 20, 60, 45, WD["lt"], hi=WD["hi"], sh=WD["md"])        # top
    for y0 in (47, 58, 69):
        face(c, 4, y0, 56, y0 + 12, WD["lt"], hi=WD["hi"], sh=WD["md"])
        for kx in (15, 43):
            c.paint(R(kx, y0 + 5, kx + 2, y0 + 7), BRASS)
            c.paint({(kx, y0 + 5)}, BRASS_HI)
    face(c, 3, 80, 8, 84, WD["dk"])
    face(c, 52, 80, 57, 84, WD["dk"])
    # standing mirror
    face(c, 24, 27, 36, 32, WD["md"], hi=WD["lt"])
    c.blob(c.ellipse(30, 13, 9, 11), WD["lt"], WD["md"], depth=1)
    glass = c.ellipse(30, 13, 6.5, 8.5)
    c.paint(glass, GLASS)
    c.paint({(x, y) for x, y in glass if x + y > 52}, GLASS_SH)
    c.paint({(26, 12), (27, 10), (27, 11), (28, 9), (29, 8), (27, 14), (28, 13)}, GLASS_HI)
    for px in (18, 39):
        face(c, px, 9, px + 3, 30, WD["md"], hi=WD["lt"])
        c.paint({(px + 1, 13)}, BRASS)
    # jar of buttons
    face(c, 46, 25, 56, 38, GLASS, sh=GLASS_SH)
    rnd = random.Random(3)
    for _ in range(9):
        bx, by = rnd.randint(47, 53), rnd.randint(28, 35)
        c.paint(R(bx, by, bx + 2, by + 2), rnd.choice([RED, BLUE, CH_SIDE, LEAF, PINK]))
    c.paint({(47, 27), (47, 28), (47, 29)}, GLASS_HI)
    face(c, 45, 22, 57, 27, RED, hi=RED_HI, sh=RED_SH)
    # a folded scarf
    face(c, 4, 33, 20, 40, QUILT[2], hi=darker(QUILT[2], 1.2), sh=darker(QUILT[2], .75))
    c.paint({(x, 36) for x in range(5, 19)}, darker(QUILT[2], .75))
    return c


def draw_spool():
    """spool of thread used as a little table, thimble on top"""
    c = PC(44, 54)
    c.blob(c.ellipse(22, 46, 20, 6), WD["md"], WD["dk"])
    thread = R(6, 18, 38, 47)
    c.blob(thread, BLUE, BLUE_SH)
    for y in range(21, 46, 3):
        c.paint(R(6, y, 38, y + 1), BLUE_SH)
    c.paint(R(7, 19, 9, 46), BLUE_HI)
    c.paint(R(35, 19, 38, 46), BLUE_SH)
    loose, _ = c.tube((37, 31), (43, 34), (40, 44), (42, 50), r_start=.75, r_end=.75)
    c.paint(loose, BLUE_SH)
    c.blob(c.ellipse(22, 20, 20, 7), WD["md"], WD["dk"], depth=1)     # flange rim
    top = c.ellipse(22, 18, 20, 7)
    c.paint(top, WD["lt"])
    c.paint({(x, y) for x, y in top if y <= 13 and x < 18}, WD["hi"])
    c.paint(c.ellipse(16, 18, 3, 1.5), WD["xd"])
    # thimble
    th = c.poly([(26.5, 17), (27.5, 8), (30, 5.5), (34, 5.5), (36.5, 8), (37.5, 17)], smooth=1)
    c.blob(th, SILVER, SILVER_SH, depth=1)
    c.paint({(x, y) for x, y in th if y >= 15}, SILVER_SH)
    for x, y in [(30, 9), (32, 9), (34, 9), (29, 11), (31, 11), (33, 11), (35, 11), (30, 13), (32, 13), (34, 13)]:
        c.paint({(x, y)}, SILVER_SH)
    c.paint({(28, 9), (28, 10), (29, 7)}, SILVER_HI)
    return c


def draw_cheese():
    """a cheese wheel used as a stool"""
    c = PC(44, 38)
    top = c.ellipse(22, 14, 20, 7)
    whole = top | R(2, 14, 42, 29) | c.ellipse(22, 29, 20, 7)
    c.blob(whole, CH_SIDE, CH_SH)
    c.paint(R(3, 15, 6, 30), (248, 204, 100))
    c.paint(top, CH_TOP)
    c.paint({p for p in c.outline_of(top) if p in whole and p[1] > 14}, CH_RIND)
    for cx, cy, rx, ry in [(13, 12, 3, 1.5), (28, 16, 2.5, 1.2), (24, 10, 1.5, 1), (33, 11, 1.5, 1)]:
        c.paint(c.ellipse(cx, cy, rx, ry), CH_HOLE)
    for cx, cy, r in [(10, 23, 2.5), (29, 27, 3), (37, 20, 1.8), (19, 31, 1.6)]:
        hole = c.ellipse(cx, cy, r, r)
        c.paint(hole, CH_SH)
        c.paint({(x, y) for x, y in hole if y >= cy + r * .3}, CH_HOLE)
    return c


def draw_books():
    """stack of books with a cookie on top"""
    c = PC(44, 36)

    def book(x0, x1, ytop, depth, thick, cover, edge):
        face(c, x0, ytop, x1, ytop + depth + 1, cover, hi=darker(cover, 1.18), sh=darker(cover, .8))
        face(c, x0, ytop + depth, x1, ytop + depth + thick + 1, edge)

    book(2, 42, 18, 8, 8, GREEN, GREEN)                               # spine faces us
    c.paint(R(3, 27, 41, 34), GREEN)
    c.paint(R(8, 27, 10, 34) | R(34, 27, 36, 34), BRASS)
    c.paint(R(15, 29, 29, 31), BRASS_SH)
    book(6, 38, 11, 8, 6, RED, CREAM)                                 # pages face us
    c.paint(R(7, 20, 37, 21) | R(7, 24, 37, 25), RED)
    c.paint(R(7, 22, 37, 23), CREAM_SH)
    book(4, 34, 5, 7, 6, BLUE, BLUE)
    c.paint(R(5, 13, 33, 18), BLUE_SH)
    c.paint(R(9, 15, 29, 16), BRASS)
    # cookie
    c.blob(c.ellipse(20, 8, 6.5, 3), COOKIE, COOKIE_SH, depth=1)
    c.paint({(17, 7), (21, 6), (23, 9), (18, 9)}, CHOC)
    return c


def draw_plant():
    c = PC(36, 62)
    for base, tip, w, col, sh in [
        ((18, 42), (3, 18), 4.5, LEAF_D, LEAF_SH),
        ((18, 42), (33, 16), 4.5, LEAF_D, LEAF_SH),
        ((18, 42), (9, 4), 4.5, LEAF, LEAF_SH),
        ((18, 42), (27, 3), 4.5, LEAF, LEAF_SH),
        ((18, 42), (18, 1), 4, LEAF_HI, LEAF),
        ((18, 42), (6, 27), 4, LEAF, LEAF_SH),
        ((18, 42), (31, 28), 4, LEAF, LEAF_SH),
    ]:
        leaf(c, base, tip, w, col, sh)
    pot = c.poly([(7, 44), (29, 44), (26.5, 60), (9.5, 60)], smooth=0)
    c.blob(pot, TERRA, TERRA_SH)
    c.paint({(x, y) for x, y in pot if x <= 10}, TERRA_HI)
    face(c, 4, 40, 32, 47, TERRA, hi=TERRA_HI, sh=TERRA_SH)
    c.paint(R(6, 41, 30, 43), SOIL)
    return c


# world placement. solid = [x0, y0, x1, y1] floor footprint, base = front edge (draw order)
PROPS = [
    # name               draw                    sprite top-left   solid footprint            round shadow?
    ("bed",              draw_bed,               (188, 8),   (190, 64, 290, 140), False),
    ("nightstand_candle", draw_nightstand_candle, (149, 20),  (150, 64, 184, 84),  False),
    ("nightstand_clock", draw_nightstand_clock,  (295, 20),  (296, 64, 330, 84),  False),
    ("dresser",          draw_dresser,           (21, 4),    (22, 64, 80, 88),    False),
    ("plant",            draw_plant,             (18, 114),  (24, 164, 50, 176),  True),
    ("spool",            draw_spool,             (370, 152), (373, 190, 411, 204), True),
    ("cheese",           draw_cheese,            (74, 212),  (77, 236, 115, 249), True),
    ("books",            draw_books,             (408, 258), (410, 280, 450, 293), False),
]


# =============================================================================== BACKGROUND
def paste_canvas(img, c, x, y):
    tile = c.image()
    img.paste(tile, (x, y), tile)


def tint(img, mask, color, alpha):
    over = Image.blend(img, Image.new("RGB", img.size, color), alpha)
    img.paste(over, (0, 0), mask)


def draw_floor(img):
    d = ImageDraw.Draw(img)
    rnd = random.Random(7)
    plank_h = 10
    for row in range(TOP, BOTTOM, plank_h):
        x = SIDE - rnd.randint(0, 70)
        while x < W - SIDE:
            L = rnd.randint(56, 120)
            tone = rnd.choice(FLOOR_TONES)
            d.rectangle([x, row, x + L - 1, row + plank_h - 1], tone)
            d.line([x, row, x + L - 1, row], tuple(min(255, v + 10) for v in tone))
            d.line([x, row + plank_h - 1, x + L - 1, row + plank_h - 1], FLOOR_SEAM)
            d.line([x, row, x, row + plank_h - 1], FLOOR_SEAM)
            for _ in range(rnd.randint(2, 4)):                           # wood grain
                gy, gx = row + rnd.randint(2, plank_h - 3), x + rnd.randint(3, L - 12)
                d.line([gx, gy, gx + rnd.randint(4, 14), gy], FLOOR_GRAIN)
            if rnd.random() < .18:                                       # knot
                kx, ky = x + rnd.randint(8, L - 8), row + rnd.randint(3, plank_h - 4)
                d.rectangle([kx, ky, kx + 2, ky + 1], FLOOR_NAIL)
                d.point([(kx - 2, ky), (kx + 4, ky + 1)], FLOOR_GRAIN)
            d.point([(x + 2, row + 2), (x + 2, row + plank_h - 3)], FLOOR_NAIL)  # nails
            x += L


def draw_top_wall(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, 5], BEAM)
    d.line([0, 5, W - 1, 5], BEAM_HI)
    d.rectangle([0, 6, W - 1, 43], PAPER)
    for x in range(0, W, 16):                                            # wallpaper stripes + flowers
        d.rectangle([x, 6, x + 1, 43], PAPER_STRIPE)
    for i, y in enumerate(range(12, 42, 10)):
        for x in range(8 + (i % 2) * 8, W, 16):
            d.point([(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], PAPER_FLOWER)
            d.point([(x, y)], PAPER_DOT)
    d.line([0, 6, W - 1, 6], darker(PAPER, .75))                          # shadow under the beam
    d.rectangle([0, 44, W - 1, 46], WD["lt"])                             # chair rail
    d.line([0, 44, W - 1, 44], WD["hi"])
    d.line([0, 47, W - 1, 47], INK)
    d.rectangle([0, 48, W - 1, 60], WAINS)                                # wainscot planks
    for x in range(0, W, 12):
        d.line([x, 48, x, 60], WAINS_SEAM)
        d.line([x + 1, 48, x + 1, 60], WAINS_HI)
    d.rectangle([0, 61, W - 1, 63], WD["dk"])                             # baseboard
    d.line([0, 61, W - 1, 61], WD["md"])
    d.line([0, 63, W - 1, 63], INK)


WINDOW_POS = (82, 4)


def draw_window(opening=1.0):
    """opening 0 = curtains drawn (a thin slit of dawn light in the middle), 1 = open and tied back"""
    c = PC(68, 44)
    face(c, 8, 4, 60, 40, WD["lt"], hi=WD["hi"], sh=WD["md"])          # frame
    for y in range(7, 37):
        k = (y - 7) / 30 * (len(SKY) - 1)
        i = min(int(k), len(SKY) - 2)
        t = k - i
        col = tuple(int(a + (b - a) * t) for a, b in zip(SKY[i], SKY[i + 1]))
        c.paint(R(11, y, 57, y + 1), col)
    sun = c.ellipse(44, 37, 8, 8)
    c.paint({(x, y) for x, y in sun if 7 <= y < 37}, SUN)
    c.paint({(x, y) for x, y in c.ellipse(44, 37, 5, 5) if y < 37}, (255, 246, 206))
    for cx, cy in ((18, 13), (24, 12), (21, 11)):                         # tiny cloud
        c.paint(c.ellipse(cx, cy, 3, 1.5), (240, 228, 236))
    c.paint(R(33, 7, 35, 37) | R(11, 21, 57, 23), WD["lt"])               # mullions
    c.paint(R(33, 7, 34, 37) | R(11, 21, 57, 22), WD["hi"])
    for x0, x1 in ((11, 33), (35, 57)):
        c.paint({(x0 + 2, 9), (x0 + 3, 9), (x0 + 2, 10)}, (255, 255, 255))
    face(c, 4, 38, 64, 43, WD["lt"], hi=WD["hi"], sh=WD["dk"])          # sill
    # curtain rod + curtains
    face(c, 0, 1, 68, 4, WD["dk"])
    for cx in (0, 66):
        c.blob(c.ellipse(cx + 1, 2.5, 1.8, 1.8), BRASS, BRASS_SH, depth=1)
    w = round(10 + (1 - opening) * 21)                                  # curtain panel width
    pinch = round(3 * opening)                                          # tied back in the middle
    for side in (-1, 1):
        x0 = 3 if side < 0 else 65 - w
        x1 = x0 + w
        if side < 0:
            pts = [(x0, 3), (x1, 3), (x1 - pinch, 22), (x1, 37), (x0, 37), (x0, 22)]
        else:
            pts = [(x0, 3), (x1, 3), (x1, 22), (x1, 37), (x0, 37), (x0 + pinch, 22)]
        cur = c.poly(pts, smooth=1 if pinch else 0)
        c.blob(cur, QUILT[0], darker(QUILT[0], .75), depth=1)
        for fx in range(x0 + 3, x1 - 1, 3):                             # folds
            c.paint({(fx, y) for y in range(5, 36)} & cur, darker(QUILT[0], .8))
        if opening >= 1:
            c.paint({(x, y) for x, y in cur if 21 <= y <= 23}, BRASS)   # tie-backs
    if opening <= 0:
        c.paint({(34, y) for y in range(6, 37)}, SUN)                   # dawn peeking through the gap
        c.paint({(34, y) for y in range(14, 30)}, (255, 246, 206))
    return c


def draw_door():
    c = PC(46, 62)                    # world (402, 2)
    face(c, 0, 0, 46, 62, WD["dk"], hi=WD["md"])                        # frame
    face(c, 4, 4, 42, 62, WD["md"], hi=WD["lt"], sh=WD["dk"])           # door
    for x in (13, 23, 32):
        c.paint(R(x, 5, x + 1, 61), WD["dk"])
    for y0 in (10, 36):                                                 # battens
        face(c, 5, y0, 41, y0 + 5, WD["lt"], hi=WD["hi"], sh=WD["md"])
        c.paint({(9, y0 + 2), (37, y0 + 2)}, INK)
    c.blob(c.ellipse(36, 30, 2.5, 2.5), BRASS, BRASS_SH, depth=1)
    c.paint({(35, 29)}, BRASS_HI)
    # little "Zzz" sign hanging on the door
    c.paint({(17, 18), (23, 15), (29, 18)} | {(18 + i, 17 - i // 2) for i in range(5)}
            | {(28 - i, 17 - i // 2) for i in range(5)}, INK)
    face(c, 13, 18, 34, 28, CREAM, sh=CREAM_SH)
    sprite(c, 16, 20, ["KKK.......",
                       "..K.KK....",
                       ".K...K.KK.",
                       "KKK.K....K",
                       "....KK..K.",
                       "........KK"], {"K": "K"})
    return c


def draw_door_open():
    """the door swung open into the dark hallway (covers the closed door from the background)"""
    c = PC(46, 62)
    face(c, 0, 0, 46, 62, WD["dk"], hi=WD["md"])                        # frame
    c.paint(R(4, 4, 42, 62), (34, 24, 22))                              # dark hallway
    c.paint(R(4, 44, 42, 62), (58, 40, 30))                             # hallway floor
    for y in (48, 54):
        c.paint(R(4, y, 42, y + 1), (46, 32, 26))
    face(c, 4, 4, 11, 62, WD["md"], hi=WD["lt"], sh=WD["dk"])            # the door leaf, seen edge-on
    c.blob(c.ellipse(9, 30, 1.5, 2), BRASS, BRASS_SH, depth=1)
    return c


def draw_picture():
    c = PC(36, 28)                    # world (346, 12): a painting of cheese
    face(c, 0, 0, 36, 28, BRASS, hi=BRASS_HI, sh=BRASS_SH)
    face(c, 3, 3, 33, 25, (120, 158, 196))
    c.paint(R(4, 18, 32, 24), (110, 150, 98))
    wedge = c.poly([(8, 20), (28, 20), (28, 13), (10, 16)], smooth=0)
    c.blob(wedge, CH_SIDE, CH_SH, depth=1)
    c.paint({(x, y) for x, y in wedge if y <= 16}, CH_TOP)
    c.paint(c.ellipse(15, 18, 1.5, 1) | c.ellipse(23, 17, 1.2, 1.2), CH_HOLE)
    c.paint({(10, 6), (11, 6), (12, 6), (11, 5), (11, 7)}, (255, 236, 170))  # sun
    return c


def draw_rug():
    c = PC(200, 80)                   # world (140, 158) braided oval rug
    rings = [QUILT[0], QUILT[1], QUILT[3], QUILT[2], QUILT[0], QUILT[3], QUILT[1]]
    cx, cy, rx, ry = 100, 40, 97, 37
    c.paint(c.outline_of(c.ellipse(cx, cy, rx, ry)), "K")
    for i, col in enumerate(rings):
        k = i * 7
        m = c.ellipse(cx, cy, rx - k, ry - k * ry / rx)
        for x, y in m:
            braid = (x + 2 * y) % 5 == 0 or (x - 2 * y) % 5 == 0
            c.paint({(x, y)}, darker(col, .82) if braid else col)
    return c


def draw_slipper(mirror=False):
    c = PC(13, 20)
    sole = c.poly([(6, 1), (10, 3), (11, 9), (10.5, 16), (8, 18.5), (4, 18.5), (1.5, 16), (1, 9), (2, 3)], smooth=2)
    c.blob(sole, CREAM, CREAM_SH, depth=1)                                # sole + inside
    c.paint({(x, y) for x, y in sole if 10 <= y <= 17 and 3 <= x <= 8}, darker(CREAM_SH, .85))
    cap = {(x, y) for x, y in sole if y <= 9}                             # fluffy toe cap
    c.paint(cap, PINK)
    c.paint({(x, y) for x, y in cap if y == 9 or x >= 9}, PINK_SH)
    c.paint({(x, y) for x, y in cap if x <= 3 and y <= 7}, (248, 186, 202))
    c.paint(c.ellipse(6, 5, 2, 2), FLUFF)                                 # pom-pom
    c.paint({(5, 4)}, (255, 255, 255))
    if mirror:
        c.grid = [row[::-1] for row in c.grid]
    return c


def draw_doormat():
    c = PC(46, 12)
    face(c, 0, 0, 46, 12, (150, 112, 64), sh=(116, 84, 48))
    for x in range(2, 44):
        for y in range(2, 10):
            if (x + y) % 3 == 0:
                c.paint({(x, y)}, (176, 136, 82))
    c.paint(R(3, 3, 43, 4) | R(3, 8, 43, 9), GREEN)
    return c


def draw_side_walls(img):
    d = ImageDraw.Draw(img)
    for x0, x1, inner in ((0, SIDE - 1, SIDE - 1), (W - SIDE, W - 1, W - SIDE)):
        d.rectangle([x0, 0, x1, H - 1], SWALL)
        for y in range(10, H, 26):
            d.line([x0, y, x1, y], SWALL_SEAM)
        hx = inner - 1 if x0 == 0 else inner + 1                             # lit edge next to the floor
        d.line([hx, 0, hx, H - 1], SWALL_HI)
        d.line([inner, 0, inner, H - 1], INK)
    d.rectangle([0, BOTTOM, W - 1, H - 1], SWALL)
    d.line([0, BOTTOM + 1, W - 1, BOTTOM + 1], SWALL_HI)
    d.line([0, BOTTOM, W - 1, BOTTOM], INK)
    for x in range(30, W, 40):
        d.line([x, BOTTOM + 2, x, H - 1], SWALL_SEAM)
    # corner posts
    for x0 in (0, W - SIDE):
        d.rectangle([x0, BOTTOM, x0 + SIDE - 1, H - 1], darker(SWALL, .85))


# =============================================================================== LIGHT + FX
def light_shape(poly, color, alpha):
    """full-room RGBA layer with one flat-coloured polygon (light on the floor)"""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(img).polygon(poly, color + (alpha,))
    return img


def sunbeam():
    """morning sun through the open window, falling across the floor (drawn over the floor, under props)"""
    return light_shape([(98, TOP), (140, TOP), (196, 150), (150, 150)], (255, 226, 160), 52)


def slit_beam():
    """thin ray through the gap in the closed curtains (added on top of the darkness)"""
    return light_shape([(113, TOP), (120, TOP), (184, 150), (162, 150)], (120, 92, 50), 255)


def draw_z(big):
    rows = ["#####", "...#.", "..#..", ".#...", "#####"] if big else ["####", "..#.", ".#..", "####"]
    c = PC(len(rows[0]) + 2, len(rows) + 2)
    m = {(x + 1, y + 1) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == "#"}
    c.paint(c.outline_of(m) | {(x + dx, y + dy) for x, y in m for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1))} - m, "K")
    c.paint(m, FLUFF)
    return c


def draw_key(letter_rows):
    """little keyboard key icon (shown over things you can use)"""
    c = PC(11, 12)
    face(c, 0, 0, 11, 12, CREAM_SH)
    face(c, 0, 0, 11, 10, CREAM, hi=(255, 255, 255))
    sprite(c, 3, 2, letter_rows, {"K": "K"})
    return c


KEY_E = ["KKKK", "K...", "KKK.", "K...", "KKKK"]


def build_background():
    img = Image.new("RGB", (W, H), SWALL)
    draw_floor(img)

    paste_canvas(img, draw_rug(), 140, 158)
    paste_canvas(img, draw_doormat(), 402, 66)
    paste_canvas(img, draw_slipper(), 304, 120)                          # your slippers, your side
    paste_canvas(img, draw_slipper(mirror=True), 317, 117)

    # shadows of the furniture on the floor
    sh = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(sh)
    for name, _, _, (x0, y0, x1, y1), round_ in PROPS:
        if round_:
            sd.ellipse([x0 - 1, y1 - 9, x1 + 3, y1 + 4], 255)
        else:
            sd.rectangle([x0 + 2, y0, x1 + 3, y1 + 3], 255)
    tint(img, sh, (40, 22, 14), .38)

    # wall shadow on the floor (soft, 2 steps)
    for depth, a in ((6, .18), (3, .2)):
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rectangle([0, TOP, W, TOP + depth], 255)
        ImageDraw.Draw(m).rectangle([SIDE, TOP, SIDE + depth // 2, BOTTOM], 255)
        tint(img, m, (40, 22, 14), a)

    draw_top_wall(img)
    # (the window is its own sprite - the curtains open during the level)
    paste_canvas(img, draw_door(), 402, 2)
    paste_canvas(img, draw_picture(), 346, 12)

    draw_side_walls(img)
    return img.convert("RGBA")


# =============================================================================== main
CLOCK_FRAMES = ["clock_quiet.png", "clock_ring_a.png", "clock_ring_b.png"]
HUSBAND_FRAMES = [f"bed_husband_{i}.png" for i in range(4)]


def save(img, name):
    img.save(ROOM / name)
    return img


def main():
    ROOM.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    bg = save(build_background(), "bedroom_bg.png")

    sprites, props = {}, []
    bed_canvas = None
    for name, fn, (x, y), solid, _ in PROPS:
        c = fn()
        if name == "bed":
            bed_canvas = c
        sprites[name] = (save(c.image(), f"prop_{name}.png"), x, y)
        props.append({"name": name, "image": f"prop_{name}.png", "pos": [x, y],
                      "solid": list(solid), "base": solid[3]})

    bed_pos = list(PROPS[0][2])
    imgs = {}
    for i, f in enumerate(HUSBAND_FRAMES):
        imgs[f] = save(draw_husband(i).image(), f)
    for stage in ("rolled", "hiding"):
        for i in range(4):
            f = f"bed_husband_{stage}_{i}.png"
            imgs[f] = save(draw_husband(i, stage).image(), f)
    for i in range(4):
        f = f"bed_husband_cuddle_{i}.png"
        imgs[f] = save(draw_husband(i, "cuddle").image(), f)
    for i in range(SQUEEZED_FRAMES):
        f = f"bed_wife_squeezed_{i}.png"
        imgs[f] = save(draw_wife_squeezed(i, bed_canvas).image(), f)
    for i in range(2):
        imgs[f"bed_husband_peek_{i}.png"] = save(draw_husband(i, "peek").image(), f"bed_husband_peek_{i}.png")
    for i in range(3):
        imgs[f"bed_husband_bulge_{i}.png"] = save(draw_husband_bulge(i).image(), f"bed_husband_bulge_{i}.png")
    imgs["bed_husband_torn.png"] = save(draw_husband_torn().image(), "bed_husband_torn.png")
    save(draw_glass().image(), "glass.png")
    for name, fn in (("item_thread", draw_thread), ("item_cheese", draw_cheese_chunk), ("item_key", draw_key_item)):
        save(fn().image(), f"{name}.png")
    save(draw_door().image(), "door_closed.png")
    save(draw_door_open().image(), "door_open.png")
    for f, c in [("bed_wife_asleep.png", draw_wife("closed", bed_canvas)),
                 ("bed_wife_awake.png", draw_wife("open", bed_canvas)),
                 ("bed_wife_gone.png", draw_wife_gone(bed_canvas))]:
        imgs[f] = save(c.image(), f)
    for i, f in enumerate(CLOCK_FRAMES):
        imgs[f] = save(draw_clock(i).image(), f)
    windows = ["window_closed.png", "window_half.png", "window_open.png"]
    for f, t in zip(windows, (0, .5, 1)):
        imgs[f] = save(draw_window(t).image(), f)
    save(sunbeam(), "sunbeam.png")
    save(slit_beam(), "slit_beam.png")
    save(draw_z(False).image(), "fx_z_small.png")
    save(draw_z(True).image(), "fx_z_big.png")
    save(draw_key(KEY_E).image(), "fx_key_e.png")

    data = {
        "size": [W, H],
        "background": "bedroom_bg.png",
        "floor": [SIDE, TOP, W - SIDE, BOTTOM],
        "note": "solid = floor footprint [x0, y0, x1, y1]; props and actors are drawn in order of their front edge "
                "(base); overlays are drawn right after the prop they are attached to; decor is wall stuff behind everything",
        "props": props,
        "overlays": {
            "husband": {"attach": "bed", "pos": bed_pos, "frames": HUSBAND_FRAMES, "ms": 520},
            "husband_cuddle": {"attach": "bed", "pos": bed_pos, "ms": 520,
                               "frames": [f"bed_husband_cuddle_{i}.png" for i in range(4)]},
            "husband_rolled": {"attach": "bed", "pos": bed_pos, "ms": 420,
                               "frames": [f"bed_husband_rolled_{i}.png" for i in range(4)]},
            "husband_hiding": {"attach": "bed", "pos": bed_pos, "ms": 360,
                               "frames": [f"bed_husband_hiding_{i}.png" for i in range(4)]},
            "husband_peek": {"attach": "bed", "pos": bed_pos, "ms": 300,
                             "frames": [f"bed_husband_peek_{i}.png" for i in range(2)]},
            "husband_bulge": {"attach": "bed", "pos": bed_pos, "ms": 400,
                              "frames": [f"bed_husband_bulge_{i}.png" for i in range(3)]},
            "husband_torn": {"attach": "bed", "pos": bed_pos, "frames": ["bed_husband_torn.png"]},
            "wife_asleep": {"attach": "bed", "pos": bed_pos, "frames": ["bed_wife_asleep.png"]},
            "wife_awake": {"attach": "bed", "pos": bed_pos, "frames": ["bed_wife_awake.png"]},
            "wife_gone": {"attach": "bed", "pos": bed_pos, "frames": ["bed_wife_gone.png"]},
            "wife_squeezed": {"attach": "bed", "pos": bed_pos,
                              "frames": [f"bed_wife_squeezed_{i}.png" for i in range(SQUEEZED_FRAMES)]},
            "clock": {"attach": "nightstand_clock", "pos": list(CLOCK_POS), "frames": CLOCK_FRAMES},
            "clock_left": {"attach": "nightstand_candle", "pos": list(CLOCK_LEFT_POS), "frames": CLOCK_FRAMES},
            "glass": {"attach": "nightstand_clock", "pos": list(GLASS_POS), "frames": ["glass.png"]},
        },
        "surfaces": {"rug": [240, 198, 97, 37]},
        "decor": {"window": {"pos": list(WINDOW_POS), "frames": windows},
                  "door": {"pos": [402, 2], "frames": ["door_closed.png", "door_open.png"]}},
        "light": {"sunbeam": "sunbeam.png", "slit_beam": "slit_beam.png"},
        "fx": {"z_small": "fx_z_small.png", "z_big": "fx_z_big.png", "key_e": "fx_key_e.png",
               "glass": "glass.png", "clock": "clock_quiet.png", "thread": "item_thread.png",
               "cheese": "item_cheese.png", "key": "item_key.png"},
        "spots": {
            "note": "points in the room the level script uses",
            "wife_in_bed": [262, 100],
            "get_up_landing": [312, 118],
            "husband_head": [218, 60],
            "husband": {"use_from": [140, 84, 200, 160], "icon": [212, 30], "note": "his side of the bed"},
            "husband_nightstand": {"use_from": [146, 84, 192, 108], "icon": [161, 2]},
            "on_husband": [214, 112],
            "bounce_landing": [214, 154],
            "spool": {"use_from": [356, 178, 428, 222], "icon": [386, 136]},
            "cheese": {"use_from": [62, 222, 130, 262], "icon": [90, 196]},
            "dresser": {"use_from": [20, 88, 84, 112], "icon": [70, 8]},
            "door": {"use_from": [396, 64, 452, 92], "icon": [420, 22]},
            "monster_land": [216, 176],
            "alarm": {"use_from": [292, 84, 336, 106], "icon": [312, 8]},
            "curtains": {"use_from": [86, 64, 148, 96], "icon": [111, 16], "window_center": [116, 24]},
            "spawn": [240, 270],
        },
    }
    (ROOM / "bedroom.json").write_text(json.dumps(data, indent=2))

    # previews: the level start (night, both in bed, alarm ringing) and morning (you're up, curtains open)
    mc = PC(64, 64)
    draw_front(mc)
    mouse = mc.image()

    def compose(window, wife, clock, beam, mouse_at=None, him=HUSBAND_FRAMES[0]):
        prev = bg.copy()
        prev.alpha_composite(imgs[window], WINDOW_POS)
        if beam:
            prev.alpha_composite(Image.open(ROOM / "sunbeam.png"))
        things = [(p["base"], 0, p["name"]) for p in props]
        if mouse_at:
            things.append((mouse_at[1], 1, "mouse"))
        for _, _, n in sorted(things):
            if n == "mouse":
                prev.alpha_composite(mouse, (mouse_at[0] - 32, mouse_at[1] - 62))
                continue
            img, x, y = sprites[n]
            prev.alpha_composite(img, (x, y))
            if n == "bed":
                prev.alpha_composite(imgs[him], tuple(bed_pos))
                prev.alpha_composite(imgs[wife], tuple(bed_pos))
            if n == "nightstand_clock":
                prev.alpha_composite(imgs[clock], CLOCK_POS)
        return prev

    for tag, args in [("start", ("window_closed.png", "bed_wife_squeezed_0.png", "clock_ring_a.png", False, None,
                                 "bed_husband_cuddle_0.png")),
                      ("morning", ("window_open.png", "bed_wife_gone.png", "clock_quiet.png", True, (312, 130)))]:
        prev = compose(*args)
        prev.save(PREV / f"bedroom_{tag}.png")
        prev.resize((W * 2, H * 2), Image.NEAREST).save(PREV / f"bedroom_{tag}_x2.png")
    for old in ("bedroom_preview.png", "bedroom_preview_x2.png"):
        (PREV / old).unlink(missing_ok=True)
    print("wrote", ROOM)


if __name__ == "__main__":
    main()
