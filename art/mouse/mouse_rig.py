"""
Posable mouse rig: the single source of truth for the mouse art.

draw_front / draw_back / draw_side(canvas, pose, origin)
  - with NEUTRAL pose and origin 0 they draw exactly the still sprites (mouse_front.png, ...)
  - animation frames use other poses and origin 8 (sprite centred in an 80x80 frame,
    so stretching / leaning / sneezing never gets cut off)

Pose keys (see NEUTRAL):
  sx, sy      squash / stretch of the body around the ground point (1 = normal)
  lean        px the top of the head slides sideways (- = left)
  bob         px the body moves down (+) / up (-); feet stay on the ground
  foot_l/r    (dx, dy) per foot - front/back: left/right foot in the picture,
              side: foot_l = front foot (under belly), foot_r = back foot
  tail        (dx, dy) swing of the tail tip
  tail_lift   px the middle of the tail arcs up (tail whip: lashes over the head)
  nose        grow (+) / shrink (-) the nose radius in px
  whisk       px the whiskers flick up
  eyes        open | closed | squeeze | wide | x | sly | bliss (^ ^ happy-relieved)
              | sparkle (big shiny anime eyes, front view) | wink (^ + one sparkly eye, front view)
  blush       pink cheeks (back view: pink butt cheeks)
  sweat       a sweat drop by the head (straining)
  teeth       px the teeth drop;  teeth_len  extra px of tooth length
  cheek_l/r   (back view) px each butt cheek moves (- = up)
  legs        side view only: 0 normal feet, 1 bent legs in the air, 2 stiff legs in the air
  spray       draw sneeze droplets

Build keys (who is drawn - the defaults are her, the wife; the husband sets his, see art/husband/):
  lash        1 = two tiny eyelashes at the outer corner of each eye (her), 0 = none (him);
              only on open / closed / wide / sly eyes
  tall        extra height as a fraction (.1 = 10% taller), wide  extra width as a fraction
  belly       px the tummy bulges out further
  hair        0 = her bit of butt fluff, 1 = hairy (more + longer butt hair, chest tuft, hip fuzz)

MONSTER build keys (the husband after you woke him up one time too many, see art/monster/ -
all 0 = the normal mice, so their sprites are unchanged):
  monster     1 = the monster version of his face + body: bloodshot RED eyes under heavy grumpy lids,
              his normal buck teeth (bigger), bed-head, a bite out of one ear, scraggly fur, claws,
              longer scraggly whiskers, feet planted wide, and a big HANGING belly
              (he is drawn bigger with a scaled canvas, see art/monster/gen_monster.py)
  bags        how many saggy pouches are stacked under each eye (huge eyebags: he did NOT sleep enough)
  sag         px the belly hangs lower
Monster pose key:
  flop        (dx, dy) the hanging belly lags behind the body - its bottom swings the most
              (+dy = flops down and spreads, -dy = bounces up)
"""
import math
from pixkit import Xf

NEUTRAL = dict(sx=1, sy=1, lean=0, bob=0, foot_l=(0, 0), foot_r=(0, 0), tail=(0, 0),
               tail_lift=0, nose=0, whisk=0, eyes="open", teeth=0, teeth_len=0,
               cheek_l=0, cheek_r=0, legs=0, spray=False, blush=False, sweat=False,
               lash=1, tall=0, wide=0, belly=0, hair=0,
               monster=0, bags=0, sag=0, flop=(0, 0))


LASH_EYES = ("open", "closed", "wide", "sly")     # > <, x x and ^ ^ read better without it


def _lash(eye, side):
    """two short (1px) eyelashes over the eye's outer top corner, with a gap between them
    (side -1 = left eye, 1 = right eye)"""
    x = min(p[0] for p in eye) if side < 0 else max(p[0] for p in eye)
    y = min(p[1] for p in eye if p[0] == x)
    return {(x + side, y - 1), (x - side, y - 1)}


def _pink_shadow(c, m):
    """soft pink shading on the plain grey part of a shape (leaves outline / shade / highlight alone)"""
    c.paint({(x, y) for x, y in m if 0 <= x < c.W and 0 <= y < c.H and c.grid[y][x] == "G"}, "m")


def pose(**kw):
    p = dict(NEUTRAL)
    p.update(kw)
    return p


def _body_xf(P, px, py, o):
    return Xf(px, py, P["sx"] * (1 + P["wide"]), P["sy"] * (1 + P["tall"]), P["lean"], o, o + P["bob"])


def _foot_xf(off, o):
    return Xf(dx=o + off[0], dy=o + off[1])


def _tail(ctrl, X, sway, weights, root=None, lift=0):
    """tail control points: follow the body at the root, swing by `sway` toward the tip,
    the middle arcs up by `lift` px"""
    rx, ry = root or ctrl[0]
    fx, fy = X.fwd(rx, ry)
    dx, dy = fx - rx, fy - ry
    return [(x + dx + w * sway[0], y + dy + w * sway[1] - lift * math.sin(math.pi * w))
            for (x, y), w in zip(ctrl, weights)]


def _scaled(pixels, cx, cy, s):
    """move highlight pixels outward when the nose grows"""
    if s == 1:
        return set(pixels)
    return {(math.floor(cx + (x + .5 - cx) * s), math.floor(cy + (y + .5 - cy) * s)) for x, y in pixels}


def _teeth_rows(white_rows, extra):
    return ["KKKKKKK"] + ["KWWKWWK"] * (white_rows + extra) + ["KwWKwWK", "KKKKKKK"]


def _spray(c, cx, cy, dirs):
    """little green sneeze droplets around (cx, cy) in authored coords"""
    for dx, dy, big in dirs:
        x, y = int(cx + dx), int(cy + dy)
        if big:
            c.place({(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}, "S", anchor=(cx, cy))
            c.place({(x, y)}, "t", anchor=(cx, cy))
        else:
            c.place({(x, y)}, "S", anchor=(cx, cy))


# =====================================================================================  MONSTER EXTRAS
# Everything here is drawn with shapes (ellipses / polys / tubes), not fixed pixel sets, so it
# scales with the bigger monster canvas.  c.S = how many canvas px one authored px is (1 normally).

def _line(a, b):
    """1px line between two canvas points"""
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return {(math.floor(x0 + (x1 - x0) * i / n + .5), math.floor(y0 + (y1 - y0) * i / n + .5))
            for i in range(int(math.ceil(n)) + 1)}


def _canvas_pt(c, x, y):
    """where an authored point lands on the canvas (continuous)"""
    return c.xf.fwd(x, y) if c.xf is not None else (x, y)


def _flop(pts, flop, y0, y1, mid):
    """the hanging belly lags behind: points low on it swing the most (and spread when it flops down)"""
    fx, fy = flop
    out = []
    for x, y in pts:
        w = max(0., min(1., (y - y0) / (y1 - y0))) ** 1.3
        out.append((x + fx * w + (x - mid) * .03 * fy * w, y + fy * w))
    return out


def _monster_eye(c, cx, cy, rx, ry, state, side, look=(0, 0)):
    """bloodshot eyeball with a red iris under a heavy, grumpy lid.
    side: +1 = the eye's inner corner (toward the nose) is to the right, -1 = to the left
    state: open (half-lidded glare), wide (bulging, no lid), sly (lid lower), closed / squeeze"""
    ball = c.ellipse(cx, cy, rx, ry)
    if not ball:
        return
    ol = c.outline_of(ball)
    src = {p: c.src(p) for p in ball}
    ccx, ccy = _canvas_pt(c, cx, cy)
    rc = (max(x for x, _ in ball) - min(x for x, _ in ball) + 1) / 2          # radius in canvas px

    if state in ("closed", "squeeze"):
        # lid shut: grey lid, a sagging lash line along the bottom, (squeeze: crinkles at the corner)
        c.paint(ball, "G")
        low = {p for p in ol if src.get(p, c.src(p))[1] + .5 > cy + ry * .1}
        c.paint({p for p in low if p not in ball}, "K")
        if state == "squeeze":
            ox = round(ccx - side * (rc + 1))
            c.paint({(ox - side * k, round(ccy) + d) for k in range(3) for d in (-k, k)}, "K")
        return

    c.paint(ol, "K"); c.paint(ball, "e")
    # red veins creeping in from the outer corner
    outer = math.pi if side > 0 else 0.                     # direction of the outer corner
    for ang, length in ((-.55, .5), (.05, .42), (.6, .5)):
        ux, uy = math.cos(outer + ang), math.sin(outer + ang)
        p0 = (ccx + ux * (rc - .2), ccy + uy * (rc - .2))
        p1 = (ccx + ux * rc * (1 - length), ccy + uy * rc * (1 - length) + .8)
        c.paint(_line(p0, p1) & ball, "v")
    # sore red rim along the bottom
    c.paint({p for p in ball if (p[0], p[1] + 1) in ol and src[p][1] > cy}, "v")
    if state == "dazed":                                     # spiral eyes, no glare left in him
        spiral = set()
        for i in range(80):
            t, r = i / 79 * 3.4 * math.pi, (rc - 1.3) * i / 79
            spiral.add((math.floor(ccx + r * math.cos(side * t) + .5), math.floor(ccy + r * math.sin(side * t) + .5)))
        c.paint(spiral & ball, "K")
        return
    # iris + pupil + glint
    iris = c.ellipse(cx + look[0], cy + .25 + look[1], rx * .46, ry * .5) & ball
    c.paint(iris, "R")
    c.paint((c.outline_of(iris) & ball), "d")
    ix, iy = _canvas_pt(c, cx + look[0], cy + .25 + look[1])
    c.paint({(math.floor(ix), math.floor(iy))}, "K")
    c.paint({(math.floor(ix) - 1, math.floor(iy) - 1)} & iris, "e")
    # heavy lid
    # grumpy brow: a thick line slanting down toward the nose
    if state != "wide":
        b0 = _canvas_pt(c, cx - side * rx * 1.05, cy - ry * 1.45)
        b1 = _canvas_pt(c, cx + side * rx * 1.0, cy - ry * .95)
        brow = _line(b0, b1)
        c.paint(brow | {(x, y + 1) for x, y in brow}, "K")
    if state == "wide":
        return
    if state == "sly":
        ly = lambda sx: cy + ry * .15 + .3 * side * (sx - cx)
    else:                                                    # open: half-shut angry glare
        ly = lambda sx: cy - ry * .05 + .7 * side * (sx - cx)
    lid = {p for p in ball if src[p][1] + .5 < ly(src[p][0] + .5)}
    c.paint(lid, "G")
    edge = {(x, y + 1) for x, y in lid if (x, y + 1) in ball and (x, y + 1) not in lid}
    c.paint(edge, "K")
    c.paint({(x, y - 2) for x, y in edge if (x, y - 2) in lid and (x, y - 1) in lid}, "g")   # droopy lid fold


def _eyebags(c, cx, cy, rx, ry, n, side):
    """n saggy pouches stacked under an eye, each one lower + wider + droopier, folds in dark purple"""
    for k in range(n, 0, -1):                                # lowest first, upper ones overlap it
        bx = cx - side * .4 * k                              # they sag a bit outward
        by = cy + ry * .25 + k * ry * .66
        bag = c.ellipse(bx, by, rx * (1 + .14 * k), ry * (.62 + .13 * k))
        c.paint(bag, "y")
        c.paint({p for p in c.outline_of(bag) if c.src(p)[1] + .5 > by + ry * .2}, "Y")


def _monster_teeth(c, x0, y0, h):
    """his two normal white buck teeth (same as the stamp), drawn as shapes so they scale"""
    left = c.poly([(x0, y0), (x0 + 3.5, y0), (x0 + 3.5, y0 + h), (x0, y0 + h)], smooth=0)
    right = c.poly([(x0 + 3.5, y0), (x0 + 7, y0), (x0 + 7, y0 + h), (x0 + 3.5, y0 + h)], smooth=0)
    for t in (left, right):
        c.paint(t, "W")
    for t in (left, right):
        c.paint(c.outline_of(t), "K")
    for t in (left, right):                                 # soft shade along the bottom
        c.paint({p for p in t if (p[0], p[1] + 1) in c.outline_of(t) and c.grid[p[1]][p[0]] != "K"}, "w")


def _belly(c, P, pts, body, body_ol, mid, y0, shine, fold):
    """the big hanging belly: ink where it hangs out of the body, soft folds where it lies on it"""
    y1 = max(y for _, y in pts)
    pts = _flop(pts, P["flop"], y0, y1, mid)
    fold = _flop(fold, P["flop"], y0, y1, mid)
    belly = c.poly(pts)
    bol = c.outline_of(belly)
    inner = body - body_ol
    S = getattr(c, "S", 1)
    wide_y = y0 + 15                                          # below here it overhangs
    c.paint(belly, "B")
    c.paint(c.shade(belly, bol, round(2.5 * S)), "b")
    for p in bol:
        if p not in inner:
            c.paint({p}, "K")
        else:
            c.paint({p}, "L" if c.src(p)[1] < y0 + 6 else "g")
    # shadow on the body under the overhang
    c.paint({(x + dx, y + dy) for x, y in bol if c.src((x, y))[1] > wide_y
             for dx, dy in ((0, 1), (0, 2), (1, 1)) if (x + dx, y + dy) in inner and (x + dx, y + dy) not in belly}, "g")
    # fat fold across it: the upper roll sits on the hanging flap
    crease = set()
    for a, z in zip(fold, fold[1:]):
        crease |= _line(_canvas_pt(c, *a), _canvas_pt(c, *z))
    crease &= belly - c.shade(belly, bol, 1, ((1, 0), (-1, 0), (0, 1), (0, -1)))
    c.paint({(x, y - 1) for x, y in crease if (x, y - 1) in belly} - crease, "b")
    c.paint(crease, "g")
    # a little shine up top
    sx, sy = shine
    c.paint(c.ellipse(sx + P["flop"][0] * .3, sy + P["flop"][1] * .3, 2.2, 1.2) & belly, "e")
    return belly


def _bed_head(c, X, strands, body):
    """messy just-got-out-of-bed tufts sprouting from the top of the head"""
    hair = set()
    for ctrl, r0, r1 in strands:
        t, _ = c.tube(*_tail(ctrl, X, (0, 0), (0, 0, 0, 0)), r_start=r0, r_end=r1, split=None)
        hair |= t
    inner = body - c.outline_of(body)
    c.paint(c.outline_of(hair) - inner, "K")
    c.paint(hair - inner, "G")


def _fur(c, ol, rows, mid, length):
    """scraggly fur clumps sticking out of the outline (rows = authored y, both sides)"""
    for y in rows:
        yy = c.at(mid, y)[1]
        xs = [x for (x, y2) in ol if y2 == yy]
        if not xs:
            continue
        for x0, side in ((min(xs), -1), (max(xs), 1)):
            c.paint({(x0 + side * k, yy - (k + 1) // 2) for k in range(1, length + 1)}, "K")
            c.paint({(x0 + side * k, yy + 1 + k // 3) for k in range(1, length)}, "K")


def _claws(c, foot):
    """three little yellow claws on the front of a foot"""
    xs = sorted({x for x, _ in foot})
    if len(xs) < 5:
        return
    for f in (.2, .5, .8):
        x = xs[round(f * (len(xs) - 1))]
        yb = max(y for x2, y in foot if x2 == x)
        c.paint({(x, yb + 1)}, "n"); c.paint({(x, yb + 2)}, "K")


FRONT_HAIR = [([(27.5, 10.5), (26.5, 7), (24.6, 5.4), (22.8, 5.6)], 1.7, .25),     # messy bed-head tufts
              ([(30.5, 10), (30.5, 6), (29.6, 3.8), (30.8, 2.2)], 1.9, .25),
              ([(33, 10), (34.2, 6.4), (35.4, 4.8), (37.2, 4.4)], 1.7, .25),
              ([(35.5, 10.5), (37.6, 8), (39.6, 7.8), (40.6, 8.8)], 1.4, .25)]
SIDE_HAIR = [([(30.5, 9), (29.6, 5.6), (27.6, 3.8), (25.8, 4)], 1.7, .25),
             ([(33.5, 8.5), (33.8, 4.8), (33.4, 2.6), (34.8, 1.2)], 1.9, .25),
             ([(36.5, 9), (38.4, 5.8), (40.4, 4.8), (42.4, 5.2)], 1.6, .25)]


# =====================================================================================  FRONT
FRONT_BODY = [
    (20, 19), (43, 19),                 # starts at the widest part of the head
    (46, 30), (50, 41), (51.5, 51),     # sides flow straight down into a chubby tummy
    (48, 59.5), (39, 61.7), (24, 61.7),
    (15, 59.5), (11.5, 51), (13, 41), (17, 30),
]
_front_src_ol = {}


def _front_body(b):
    """FRONT_BODY with the tummy pushed out by b px per side (widest around the belly)"""
    push = {(46, 30): .3, (50, 41): .8, (51.5, 51): 1, (48, 59.5): .7}
    pts = []
    for x, y in FRONT_BODY:
        k = push.get((x, y)) or push.get((round(2 * 31.5 - x, 1), y)) or 0
        pts.append((x + (k * b if x > 31.5 else -k * b), y))
    return pts


ANIME_EYE = [".KKKKKK.",                # big glossy anime eye, 8x9: K ink (thick upper lid + pupil),
             "KKKKKKKK",                # W two catch-lights (big top-left, small bottom-right),
             "KWWKKKKK",                # u / U blue iris getting lighter toward the bottom
             "KWWKKKuK",
             "KKKKKuuK",
             "KuKKuuUK",
             "KuuuuUUK",
             ".KuUUWK.",
             "..KKKK.."]
ANIME_WINK = ["..KKKK..",               # ^ squeezed shut in a happy wink (thick, so it reads)
              ".KK..KK.",
              "KK....KK",
              "K......K"]
ANIME_LASH = {(19, 14), (18, 13), (19, 16), (18, 16)}      # two flicks off the outer corner (left eye)


def _sparkle_eye(c, left, anchor, rows=ANIME_EYE):
    """big shiny anime eye (or the ^ of a wink) over the normal eye spot"""
    x0, y0 = (20, 13) if left else (36, 13)
    if rows is ANIME_WINK:
        y0 += 3
    for col in "KWuU":
        pts = {(x0 + x, y0 + y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == col}
        if pts:
            c.place(pts, col, anchor=anchor)


def _front_eyes(state):
    if state == "closed":
        return {(23, 19), (24, 19), (25, 19), (26, 19)}, {(37, 19), (38, 19), (39, 19), (40, 19)}
    if state == "squeeze":                      # > <
        return {(23, 17), (24, 18), (25, 18), (23, 19)}, {(40, 17), (39, 18), (38, 18), (40, 19)}
    if state == "wide":
        return ({(x, y) for x in (24, 25) for y in (17, 18, 19)},
                {(x, y) for x in (38, 39) for y in (17, 18, 19)})
    if state == "x":
        return ({(23, 17), (25, 17), (24, 18), (23, 19), (25, 19)},
                {(38, 17), (40, 17), (39, 18), (38, 19), (40, 19)})
    if state == "sly":                          # half-closed: flat lid over a low pupil
        return ({(23, 18), (24, 18), (25, 18), (26, 18), (24, 19), (25, 19)},
                {(37, 18), (38, 18), (39, 18), (40, 18), (38, 19), (39, 19)})
    if state == "bliss":                        # ^ ^
        return ({(22, 19), (23, 18), (24, 17), (25, 17), (26, 18), (27, 19)},
                {(36, 19), (37, 18), (38, 17), (39, 17), (40, 18), (41, 19)})
    return {(24, 18), (25, 18), (24, 19), (25, 19)}, {(38, 18), (39, 18), (38, 19), (39, 19)}


def draw_front(c, P=NEUTRAL, o=0):
    MID = 31.5
    X = _body_xf(P, 31.5, 62, o)

    # ---------------------------------------------------------- TAIL peeking out behind the body (right side)
    tail, pts = c.tube(*_tail([(46, 58), (59, 61.5), (61, 46), (57, 34)], X, P["tail"], (0, .3, .7, 1),
                              lift=P["tail_lift"]))
    c.paint(c.outline_of(tail), "K"); c.paint(tail, "G")
    for i in range(40, len(pts) - 20, 14):
        x, y = pts[i]; c.paint({(int(x) - 1, int(y)), (int(x), int(y))}, "g")

    # ---------------------------------------------------------- FEET (stay on the ground, move on their own)
    mon = P["monster"]

    def feet():
        sp = 4 if mon else 0                               # monster: feet planted wide, belly hangs between
        c.xf = _foot_xf(P["foot_l"], o); fl = c.ellipse(25 - sp, 61.3 + sp * .3, 4.2, 2)
        c.xf = _foot_xf(P["foot_r"], o); fr = c.ellipse(39 + sp, 61.3 + sp * .3, 4.2, 2)
        c.blob(fl | fr, depth=1)
        c.xf = _foot_xf(P["foot_l"], o); c.place({(23 - sp, 62), (26 - sp, 62)}, "g")     # toe lines
        c.xf = _foot_xf(P["foot_r"], o); c.place({(37 + sp, 62), (40 + sp, 62)}, "g")
        if mon:
            _claws(c, fl); _claws(c, fr)
        c.xf = X

    if not mon:
        feet()

    c.xf = X
    # ---------------------------------------------------------- EARS (pink dots) - behind the head
    ears = c.ellipse(21.5, 9.5, 3.7, 3.6) | c.ellipse(42.5, 9.5, 3.7, 3.6)
    if mon:
        ears -= c.ellipse(18.4, 6.2, 1.4, 1.4)              # a bite out of his ear
    c.blob(ears, depth=1)
    if mon:
        inner_ear = c.ellipse(21.7, 10, 1.9, 1.8) | c.ellipse(42.3, 10, 1.9, 1.8)
        c.paint(inner_ear, "P"); c.paint(c.shade(inner_ear, c.outline_of(inner_ear), 1), "q")
    else:
        dot = {(20, 9), (21, 9), (22, 9), (21, 10)}
        c.place(dot, "P", anchor=(21.5, 9.5)); c.place(c.mirror(dot, MID), "P", anchor=(42.5, 9.5))
        c.place({(20, 9)}, "p", anchor=(21.5, 9.5)); c.place({(41, 9)}, "p", anchor=(42.5, 9.5))

    # ---------------------------------------------------------- HEAD + BODY as ONE shape (no neck)
    b = P["belly"]
    body = c.ellipse(31.5, 18.5, 12.8, 10.2) | c.poly(_front_body(b))
    body_ol = c.blob(body)
    c.place({(24, 11), (25, 10), (26, 10), (27, 10), (23, 12)}, "L")   # highlight on the skull

    if mon:
        _bed_head(c, X, FRONT_HAIR, body)
        _fur(c, body_ol, (35, 40), MID, round(2 * getattr(c, "S", 1)))
        feet()                                              # in front of his body, behind the belly
        # the big hanging belly (replaces the cute belly patch)
        s = P["sag"]
        pts = [(31.5, 36.5), (38, 37), (43 + b * .3, 40.5), (47 + b * .5, 47), (48 + b * .6, 53 + s * .3),
               (45.5 + b * .3, 58.5 + s * .6), (40, 62.4 + s * .8), (31.5, 63.8 + s * .8)]
        pts += [(2 * MID - x, y) for x, y in reversed(pts[1:-1])]
        _belly(c, P, pts, body, body_ol, MID, 37, (24, 45),
               [(19.5, 52.5 + s * .3), (25, 55.5 + s * .4), (31.5, 56.5 + s * .4), (38, 55.5 + s * .4), (43.5, 52.5 + s * .3)])
        fx, fy = P["flop"]
        nav = (31.5 + fx * .6, 59 + s * .6 + fy * .6)                  # stretched belly button + a bit of hair
        nx, ny = (math.floor(v) for v in _canvas_pt(c, *nav))
        c.paint({(nx, ny - 1), (nx, ny), (nx, ny + 1), (nx + 1, ny)}, "g")
        c.paint({(nx - 3, ny - 5), (nx - 2, ny - 6), (nx + 2, ny - 6), (nx + 3, ny - 5),
                 (nx, ny - 4), (nx + 1, ny - 8), (nx - 1, ny - 10), (nx + 1, ny - 12)}, "g")
    else:
        # cute belly patch + belly button
        belly = c.ellipse(31.5, 47.5 + b * .2, 11 + b * .8, 11 + b * .5) & body
        belly -= {p for p in body if any((p[0]+dx, p[1]+dy) in body_ol for dx in (-2, -1, 0, 1, 2) for dy in (0, 1, 2))}
        c.paint(belly, "B")
        c.paint((c.outline_of(belly) & body) - body_ol, "L")
        c.place({(31, 50), (32, 50)}, "g")

    if P["hair"]:
        # little tuft of chest hair at the top of the belly patch
        c.place({(28, 38), (29, 37), (31, 39), (32, 38), (34, 37), (35, 38), (30, 41), (33, 41)}, "g", anchor=(31.5, 39))
        # fuzz poking out of the hips (his hairy butt shows from the front too)
        for y, dy in ((55, 1),):
            yy = c.at(31, y)[1]
            xs = [x for (x, y2) in body_ol if y2 == yy]
            if xs:
                for x0, side in ((min(xs), -1), (max(xs), 1)):
                    c.paint({(x0 + side * k, yy + (dy * k) // 2) for k in range(1, 3)}, "K")

    # ---------------------------------------------------------- EYES
    if mon:
        eyes = ((24.4, 1), (38.6, -1))
        for cx, side in eyes:
            _eyebags(c, cx, 18.4, 3.3, 2.9, P["bags"], side)
        for cx, side in eyes:                                       # cross-eyed glare at the nose
            _monster_eye(c, cx, 18.2, 3.3, 2.9, P["eyes"], side, (.6 * side, .35))
        fx, fy = (math.floor(v) for v in _canvas_pt(c, 31.5, 14.5))  # grumpy frown creases
        c.paint({(fx - 1, fy), (fx - 1, fy + 1), (fx + 1, fy - 1), (fx + 1, fy), (fx + 1, fy + 1)}, "g")
    else:
        if P["eyes"] in ("sparkle", "wink"):                          # anime mode
            _sparkle_eye(c, True, (25, 19), ANIME_EYE if P["eyes"] == "sparkle" else ANIME_WINK)
            _sparkle_eye(c, False, (39, 19))
            if P["eyes"] == "sparkle":
                c.place(ANIME_LASH, "K", anchor=(25, 19))             # flicky anime lashes
            c.place(c.mirror(ANIME_LASH, MID), "K", anchor=(39, 19))
            el = er = set()
        else:
            el, er = _front_eyes(P["eyes"])
            c.place(el, "K", anchor=(25, 19)); c.place(er, "K", anchor=(39, 19))
        if P["lash"] and P["eyes"] in LASH_EYES:
            c.place(_lash(el, -1), "K", anchor=(25, 19)); c.place(_lash(er, 1), "K", anchor=(39, 19))
    if P["blush"]:
        for bx in (21, 39):
            c.place({(bx - 1, 22), (bx, 22), (bx + 1, 22), (bx + 2, 22), (bx + 3, 22), (bx + 4, 22),
                     (bx, 23), (bx + 1, 23), (bx + 2, 23), (bx + 3, 23)}, "r", anchor=(bx + 2, 22))
            if P["eyes"] in ("sparkle", "wink"):          # anime blush: little / / / strokes over it
                c.place({(bx, 23), (bx + 1, 22), (bx + 2, 23), (bx + 3, 22), (bx + 4, 23)}, "q", anchor=(bx + 2, 22))
    if P["sweat"]:
        c.place({(46, 9), (45, 10), (46, 10), (45, 11), (46, 11), (47, 11), (46, 12)}, "U", anchor=(46, 10))
        c.place({(47, 10), (47, 12), (46, 13), (45, 12)}, "u", anchor=(46, 10))
        c.place({(46, 8), (44, 10), (44, 11), (48, 11), (48, 12), (47, 13), (45, 13), (44, 12), (47, 9)}, "K", anchor=(46, 10))

    # ---------------------------------------------------------- NOSE (big pink ball in the middle)
    n = P["nose"]
    if mon:                                     # big yellow teeth tucked under the nose
        _monster_teeth(c, 28, 31 + P["teeth"] + max(0, n), 4.2 + P["teeth_len"])
    nose = c.ellipse(31.5, 27.5, 4.6 + n, 4.4 + n)
    c.paint(c.outline_of(nose), "K"); c.paint(nose, "P")
    c.paint(c.shade(nose, c.outline_of(nose), 1), "q")
    if mon:
        c.paint(c.ellipse(29.6, 25.6, 1.3, 1.1), "p")
    else:
        c.place(_scaled({(29, 25), (30, 25), (29, 26)}, 31.5, 27.5, 1 + n / 4.5), "p", anchor=(31.5, 27.5))

    # ---------------------------------------------------------- TEETH (two buck teeth under the nose)
    if not mon:
        c.stamp(28, 32 + P["teeth"] + max(0, round(n)), _teeth_rows(2, P["teeth_len"]))

    if mon:
        # scraggly whiskers: longer, out of both cheeks, the bottom ones droop
        S = getattr(c, "S", 1)
        for y, slope in ((25.5, -.5), (28.5, 0), (31.5, .55)):
            row = [p for p in body_ol if abs(c.src(p)[1] + .5 - y) < .5 / S + .01]
            for side in (-1, 1):
                pick = [p for p in row if (p[0] < c.at(MID, y)[0]) == (side < 0)]
                if not pick:
                    continue
                ex, ey = (min if side < 0 else max)(pick)
                tip = (ex + side * round(6 * S), ey + slope * 6 * S - P["whisk"] * S + (2 if slope > 0 else 0))
                mid_pt = (ex + side * round(2 * S), ey + slope * 2 * S)
                c.paint(_line((ex - side * round(3 * S), ey - slope * 3 * S), mid_pt) | _line(mid_pt, tip), "K")
        for x0, x1 in ((28.3, 29.8), (34.7, 33.2)):                  # snout lines \ /
            c.paint(_line(_canvas_pt(c, x0, 21.2), _canvas_pt(c, x1, 22.8)), "K")
        if P["spray"]:
            _spray(c, 31.5, 28, [(-12, -4, True), (10, -5, True), (-14, 2, True), (12, 1, False)])
        c.xf = None
        return

    # ---------------------------------------------------------- WHISKERS (both sides, poking out of the head)
    key = (c.W, c.H, b)
    if key not in _front_src_ol:                 # outline of the un-posed body
        with c.raw():
            _front_src_ol[key] = c.outline_of(c.ellipse(31.5, 18.5, 12.8, 10.2) | c.poly(_front_body(b)))
    src_ol = _front_src_ol[key]

    def edge_x(y):
        return min(x for (x, yy) in src_ol if yy == y)

    left = set()
    for y, slope in ((26, -.5), (29, 0), (32, .5)):     # 3 whiskers per side
        e = edge_x(y)
        for k in range(-3, 3):                         # 3px on the cheek, 2px sticking out
            left.add((e + 1 - k - 1, y + round(slope * k) - (P["whisk"] if k >= 1 else 0)))
    c.place(left, "K", anchor=(20, 29)); c.place(c.mirror(left, MID), "K", anchor=(43, 29))

    # ---------------------------------------------------------- SNOUT LINES  \   /  just above the nose
    snout_l = {(28, 21), (29, 22)}
    c.place(snout_l, "K", anchor=(31.5, 22)); c.place(c.mirror(snout_l, MID), "K", anchor=(31.5, 22))

    if P["spray"]:
        _spray(c, 31.5, 28, [(-12, -4, True), (10, -5, True), (-14, 2, True), (12, 1, False),
                             (-9, 6, False), (10, 6, True), (-17, -3, False), (16, -2, True),
                             (-6, 9, True), (5, 10, False), (-18, 4, False), (18, 5, False)])
    c.xf = None


# =====================================================================================  BACK
BACK_BODY = [
    (20, 19), (43, 19),                 # head flows straight into the body (no neck)
    (46, 30), (50, 41), (51, 50),       # same chubby flare as the front view
    (12, 50), (13, 41), (17, 30),
]


def draw_back(c, P=NEUTRAL, o=0):
    MID = 31.5
    X = _body_xf(P, 31.5, 62, o)
    cl, cr = P["cheek_l"], P["cheek_r"]
    cmid = round((cl + cr) / 2)

    # ---------------------------------------------------------- FEET (heels peeking out under the butt)
    c.xf = _foot_xf(P["foot_l"], o); fl = c.ellipse(17.5, 62.2, 3.6, 1.6)
    c.xf = _foot_xf(P["foot_r"], o); fr = c.ellipse(45.5, 62.2, 3.6, 1.6)
    c.blob(fl | fr, depth=1)

    c.xf = X
    mon = P["monster"]
    # ---------------------------------------------------------- EARS (back side: plain grey, no pink)
    ears = c.ellipse(21.5, 9.5, 3.7, 3.6) | c.ellipse(42.5, 9.5, 3.7, 3.6)
    if mon:
        ears -= c.ellipse(44.6, 6.2, 1.4, 1.4)              # the bitten ear (his right = our right from behind)
    c.blob(ears, depth=1)

    # ---------------------------------------------------------- HEAD + BODY + BUTT CHEEKS (one shape)
    b = P["belly"]
    back_body = [(x + (.7 * b if x > 31.5 else -.7 * b) if y in (41, 50) else x, y) for x, y in BACK_BODY]
    body = c.ellipse(31.5, 18.5, 12.8, 10.2) | c.poly(back_body)
    CL, CR, CY, RX, RY = 22.5, 40.5, 52.6, 11.8, 9.4
    cheek_l = c.ellipse(CL, CY + cl, RX, RY)
    cheek_r = c.ellipse(CR, CY + cr, RX, RY)
    butt = body | cheek_l | cheek_r
    butt_ol = c.blob(butt)
    if mon:
        _bed_head(c, X, [([(63 - x, y) for x, y in ctrl], r0, r1) for ctrl, r0, r1 in FRONT_HAIR], butt)
        _fur(c, butt_ol, (33, 38), MID, round(2 * getattr(c, "S", 1)))

    # tiny soft pink shadow low on each cheek, toward the crease
    _pink_shadow(c, c.ellipse(CL + 3, CY + cl + 4.5, 5, 2.6) & cheek_l)
    _pink_shadow(c, c.ellipse(CR - 3, CY + cr + 4.5, 5, 2.6) & cheek_r)

    # round "( )( )" top edge of each cheek + squishy highlight
    for cx, cy, cheek in ((CL, CY + cl, cheek_l), (CR, CY + cr, cheek_r)):
        arc = {p for p in c.outline_of(cheek) if p in butt and c.src(p)[1] < cy - 2}
        c.paint(arc, "g")
        c.place({(cx - 5, cy - 5), (cx - 4, cy - 6), (cx - 3, cy - 6), (cx - 6, cy - 4), (cx - 6, cy - 3)}, "L")
        if P["blush"]:
            c.place({(cx + dx, cy + dy) for dx in range(-2, 3) for dy in range(-1, 2) if abs(dx) + abs(dy) < 3}, "r",
                    anchor=(cx, cy))

    # short crease on the lower part of the butt
    if mon:                                     # drawn as a line so it scales with him
        top, bot = c.at(31.5, 54 + cmid), c.at(31.5, 62 + cmid)
        c.paint({(x, y) for y in range(top[1], bot[1] + 1) for x in (top[0] - 1, top[0])}, "K")
        c.paint({(x, y) for y in range(top[1] - 3, top[1]) for x in (top[0] - 1, top[0])}, "g")
    else:
        c.place({(31, y) for y in range(54, 63)} | {(32, y) for y in range(54, 63)}, "K", (0, cmid), anchor=(32, 58))
        c.place({(31, 52), (32, 52), (31, 53), (32, 53)}, "g", (0, cmid), anchor=(32, 58))

    # ---------------------------------------------------------- HAIRY BUTT
    def edge_x(y, side):
        xs = [x for (x, yy) in butt_ol if yy == y and (x < c.at(MID, y)[0] if side < 0 else x > c.at(MID, y)[0])]
        return (min(xs) if side < 0 else max(xs)) if xs else None

    hairy = P["hair"]
    strands = ((47, -1), (51, 0), (55, 1), (58, 1))
    if hairy:
        strands += ((49, -1), (53, 0))
    for y, dy in strands:                                         # strands sticking out sideways
        yy = c.at(31, y)[1]
        n = 4 + hairy * (y % 2)                                   # some of his are a px longer
        for side in (-1, 1):
            x0 = edge_x(yy, side)
            if x0 is None:
                continue
            c.paint({(x0 + side * k, yy + (dy * k) // 2) for k in range(1, n)}, "K")
    unders = ((25, -1), (21, -1), (38, 1), (42, 1))
    if hairy:
        unders += ((28, -1), (35, 1))
    for x, side in unders:                                        # little strands under the cheeks
        xx = c.at(x, 55)[0]
        ys = [yy for (x2, yy) in butt_ol if x2 == xx]
        if ys:
            y0 = max(ys)
            c.paint({(xx + side * k, y0 + k) for k in range(1, 3)}, "K")
    tuft = {(30, 63), (33, 63)}
    if hairy:
        tuft |= {(29, 64), (34, 64)}
    c.place(tuft, "K", (0, cmid + round(5 * (getattr(c, "S", 1) - 1))), anchor=(32, 58))   # tuft at the bottom of the crease
    hatch_l = {(19, 55), (20, 56), (23, 58), (24, 59), (16, 58), (17, 59)}
    if hairy:                                                     # fuzz all over the cheeks
        hatch_l |= {(21, 52), (22, 53), (26, 55), (27, 56), (18, 61), (19, 62)}
    c.place(hatch_l, "g", (0, cl), anchor=(CL, CY)); c.place(c.mirror(hatch_l, MID), "g", (0, cr), anchor=(CR, CY))

    # ---------------------------------------------------------- TAIL (from above the crease, up across the back and out)
    root = (31.5, 46)
    tail, pts = c.tube(*_tail([root, (38, 41), (47, 41), (52, 33)], X, P["tail"], (0, .1, .3, .5), lift=P["tail_lift"]),
                       r_start=1.2, r_end=1.0, split=.5)
    tip, _ = c.tube(*_tail([(52, 33), (55, 28), (55, 24), (52, 22)], X, P["tail"], (.5, .7, .9, 1), root,
                          lift=P["tail_lift"]),
                    r_start=1.0, r_end=0.8)
    tail |= tip
    c.paint(c.outline_of(tail), "K"); c.paint(tail, "G")
    for i in range(35, len(pts) - 10, 30):                         # ring marks
        x, y = pts[i]; c.paint({(int(x), int(y))}, "g")
    c.place({(31, 46), (32, 46)}, "g")                              # tail root

    c.place({(24, 11), (25, 10), (26, 10), (27, 10), (23, 12)}, "L")   # skull highlight

    # whisker tips sticking out from the sides of the face
    for y, dy in ((26, -1), (29, 0), (32, 1)):
        yy = c.at(31, y)[1]
        xs = [x for (x, y2) in butt_ol if y2 == yy]
        for x0, side in ((min(xs), -1), (max(xs), 1)):
            c.paint({(x0 + side * k, yy + (dy * k) // 2 - P["whisk"]) for k in range(1, 3)}, "K")
    c.xf = None


# =====================================================================================  SIDE (faces left)
SIDE_SIL = [
    (8, 17),               # snout top, just behind the nose
    (16, 13.5), (23, 10),  # long sloping snout line (stonk-up)
    (30, 7.2), (36, 6.8),  # dome of the head
    (41, 8.5), (45, 13),   # behind the ear, back starts sloping
    (49, 20), (52.5, 29),  # diagonal back (work-mouse lean)
    (55, 38), (56.5, 47),  # big round rump bulging at the back
    (55, 55), (49, 60),
    (40, 61.3), (31, 61.2),  # broad bottom it sits on
    (24, 59), (19.5, 54),  # round tummy: bottom of the curve
    (16.5, 47), (17.5, 41),  # belly sticks out past the chest line
    (21.5, 36.5),          # upper chest tucked in (in line with the body)
    (20.5, 31), (16, 27.5),  # chest -> throat
    (11, 24),              # snout underside
]


def _side_eye(state):
    if state == "closed":
        return {(25, 16), (26, 16), (27, 16), (28, 16)}
    if state == "squeeze":                      # <
        return {(28, 14), (26, 15), (27, 15), (28, 16)}
    if state == "wide":
        return {(x, y) for x in (26, 27, 28) for y in (14, 15, 16)}
    if state == "x":
        return {(26, 14), (28, 14), (27, 15), (26, 16), (28, 16)}
    if state == "sly":
        return {(25, 15), (26, 15), (27, 15), (28, 15), (29, 15), (26, 16), (27, 16)}
    if state == "bliss":                        # ^
        return {(25, 16), (26, 15), (27, 14), (28, 14), (29, 15), (30, 16)}
    return {(26, 15), (27, 15), (28, 15), (26, 16), (27, 16), (28, 16)}


def _side_sil(b):
    """SIDE_SIL with the tummy pushed forward by b px"""
    push = {(24, 59): .4, (19.5, 54): .9, (16.5, 47): 1, (17.5, 41): .7, (21.5, 36.5): .15}
    return [(x - push.get((x, y), 0) * b, y) for x, y in SIDE_SIL]


def draw_side(c, P=NEUTRAL, o=0):
    X = _body_xf(P, 36, 61, o)
    b = P["belly"]

    # ---------------------------------------------------------- TAIL (behind the body)
    h = 3 * P["hair"]                                   # his tail swings wider so his butt fur shows
    tail, pts = c.tube(*_tail([(47, 58.5), (62 + h, 61.5), (62.5 + h, 42), (60 + h, 24)], X, P["tail"],
                              (0, .3, .7, 1), lift=P["tail_lift"]))
    c.paint(c.outline_of(tail), "K"); c.paint(tail, "G")
    for i in range(40, len(pts) - 15, 14):              # ring lines
        x, y = pts[i]; c.paint({(int(x) - 1, int(y)), (int(x), int(y))}, "g")

    # ---------------------------------------------------------- FEET (behind the body edge)
    if not P["legs"]:
        c.xf = _foot_xf(P["foot_r"], o); fr = c.ellipse(42.5, 60.8, 3.8, 1.8)
        if P["monster"]:                                # his near foot goes in front of the belly (later)
            fl = set()
        else:
            c.xf = _foot_xf(P["foot_l"], o); fl = c.ellipse(27.5, 60.5, 3.6, 1.8)
        c.paint(c.outline_of(fl | fr), "K"); c.paint(fl | fr, "G")

    c.xf = X
    # ---------------------------------------------------------- FAR EAR (behind the head, no pink dot)
    far_ear = c.ellipse(34.5, 5.5, 3.4, 3.3)
    c.paint(c.outline_of(far_ear), "K"); c.paint(far_ear, "G")
    c.paint({p for p in far_ear if c.src(p)[0] >= 35 or c.src(p)[1] >= 6}, "g")   # darker: further away

    # ---------------------------------------------------------- BODY silhouette (work-mouse tilted bean)
    body = c.poly(_side_sil(b))
    body_ol = c.outline_of(body)
    c.paint(body_ol, "K"); c.paint(body, "G")
    c.paint(c.shade(body, body_ol), "g")

    mon = P["monster"]
    if mon:
        S = getattr(c, "S", 1)
        _bed_head(c, X, SIDE_HAIR, body)
        # scraggly fur down his hunched back
        for y in (17, 24, 31):
            yy = c.at(48, y)[1]
            xs = [x for (x, y2) in body_ol if y2 == yy]
            if xs:
                x0 = max(xs)
                c.paint({(x0 + k, yy - (k + 1) // 2) for k in range(1, round(2 * S) + 1)}, "K")
                c.paint({(x0 + k, yy + 1 + k // 3) for k in range(1, round(2 * S))}, "K")
        # the big hanging belly, out the front and down to the floor
        s = P["sag"]
        pts = [(22, 35), (16 - b * .3, 39), (12 - b * .8, 45.5), (9.5 - b, 52 + s * .2), (10 - b * .8, 57.5 + s * .3),
               (14, 60.6 + s * .3), (21, 61.6 + s * .3), (28, 60.6), (32.5, 55), (32.5, 46), (28.5, 38)]
        _belly(c, P, pts, body, body_ol, 22, 37, (15 - b * .6, 44),
               [(9 - b, 52 + s * .2), (13, 54.5 + s * .3), (19, 55.4 + s * .3), (25, 54.5)])
        fx, fy = P["flop"]
        nx, ny = (math.floor(v) for v in _canvas_pt(c, 13 - b * .8 + fx * .6, 54 + s * .3 + fy * .6))
        c.paint({(nx, ny - 1), (nx, ny), (nx, ny + 1), (nx + 1, ny)}, "g")
        c.paint({(nx + 3, ny - 5), (nx + 2, ny - 8), (nx + 4, ny - 10), (nx + 5, ny - 3)}, "g")
        c.xf = _foot_xf(P["foot_l"], o)                 # near foot, planted beside the belly
        fl = c.ellipse(29, 60.8, 4.2, 2)
        c.blob(fl, depth=1)
        c.place({(27, 61), (30, 61)}, "g")
        _claws(c, {p for p in fl if p[0] < min(x for x, _ in fl) + (max(x for x, _ in fl) - min(x for x, _ in fl)) * .45})
        c.xf = X
    else:
        # cute round belly + tiny belly button
        belly = c.ellipse(24.5 - b * .6, 48, 7.5 + b * .5, 9.5 + b * .3) & body
        belly -= {p for p in body if any(q in body_ol for q in [(p[0]+dx, p[1]+dy) for dx in (-1, 0, 1, -2) for dy in (-1, 0, 1, 2)])}
        c.paint(belly, "B")
        c.paint(c.outline_of(belly) & body - body_ol, "L")
        c.place({(23, 49)}, "g")

    # soft highlight along the top of the head / back
    c.place({(28, 9), (29, 8), (30, 8), (31, 8), (32, 8), (33, 8), (27, 10)}, "L")
    c.place({(46, 22), (47, 23), (48, 25)}, "L")

    _pink_shadow(c, c.ellipse(50, 54.5, 3.8, 2.6) & body)       # tiny pink shadow low on the rump

    # ---------------------------------------------------------- BUTT HAIRS
    c.place({(57, 44), (58, 45), (57, 47), (58, 48), (57, 50), (58, 51),
             (56, 53), (57, 54), (54, 57), (55, 58)}, "K")
    c.place({(51, 47), (52, 48), (49, 50), (50, 51), (52, 51), (53, 52),
             (47, 54), (48, 55), (50, 54), (51, 55)}, "g")
    if P["hair"]:                     # his: longer strands all round the rump + more fuzz + chest tuft
        for y, dy in ((43, 0), (48, 1), (53, 1)):                              # strands out of the rump edge
            yy = c.at(50, y)[1]
            xs = [x for (x, y2) in body_ol if y2 == yy]
            if xs:
                x0 = max(xs)
                c.paint({(x0 + k, yy + (dy * k) // 2) for k in range(1, 3 + y % 2)}, "K")
        for x in (51, 45):                                                      # ...and out of its bottom curve
            xx = c.at(x, 58)[0]
            ys = [y2 for (x2, y2) in body_ol if x2 == xx]
            if ys:
                y0 = max(ys)
                c.paint({(xx + k, y0 + k) for k in range(1, 3)}, "K")
        c.place({(53, 44), (54, 45), (45, 51), (46, 52), (52, 57), (53, 58)}, "g")
        c.place({(21 - round(b * .5), 37), (20 - round(b * .5), 39), (21 - round(b * .5), 40),
                 (22 - round(b * .5), 38)}, "g")

    # ---------------------------------------------------------- EAR (round, pink dot)
    ear = c.ellipse(40.5, 8.5, 3.8, 3.6)
    c.paint(c.outline_of(ear) - (body - body_ol), "K")
    c.paint(ear, "G")
    a = (40.5, 8.5)
    if mon:
        inner_ear = c.ellipse(39.7, 8.8, 1.8, 1.8)
        c.paint(inner_ear, "P"); c.paint(c.shade(inner_ear, c.outline_of(inner_ear), 1), "q")
    else:
        c.place({(41, 11), (42, 11), (43, 10), (43, 9)}, "K", anchor=a)     # inner rim
        c.place({(39, 8), (40, 8), (39, 9), (40, 9)}, "P", anchor=a)
        c.place({(39, 8)}, "p", anchor=a)

    # ---------------------------------------------------------- TEETH (two big buck teeth under the snout)
    n = P["nose"]
    if mon:
        _monster_teeth(c, 12, 23 + P["teeth"], 5.2 + P["teeth_len"])
    else:
        c.stamp(12, 23 + P["teeth"], _teeth_rows(3, P["teeth_len"]))

    # ---------------------------------------------------------- NOSE (big round pink nose)
    nose = c.ellipse(7, 20.5, 4.8 + n, 4.8 + n)
    nose_ol = c.outline_of(nose)
    c.paint(nose_ol, "K"); c.paint(nose, "P")
    c.paint(c.shade(nose, nose_ol, depth=1), "q")
    if mon:
        c.paint(c.ellipse(5, 18.5, 1.4, 1.2), "p")
    else:
        c.place(_scaled({(4, 18), (5, 18), (4, 19), (5, 17)}, 7, 20.5, 1 + n / 4.8), "p", anchor=(7, 20.5))

    # ---------------------------------------------------------- EYES
    if mon:
        # far eye: a little bloodshot ball bulging up off the snout; near eye: the full grumpy red one + bags
        _monster_eye(c, 20, 10.2, 2, 1.8, "wide" if P["eyes"] == "wide" else "sly", -1, (-.4, .2))
        _eyebags(c, 27.8, 15.8, 3.3, 2.9, P["bags"], -1)
        _monster_eye(c, 27.6, 15.2, 3.3, 2.9, P["eyes"], -1, (-.8, .35))
    else:
        c.place({(19, 8), (20, 8), (18, 9), (19, 9), (20, 9), (21, 9)}, "K")   # far eye bump on the snout
        c.place(_side_eye(P["eyes"]), "K", anchor=(27.5, 16))
        if P["lash"] and P["eyes"] in LASH_EYES:
            c.place(_lash(_side_eye(P["eyes"]), 1), "K", anchor=(27.5, 16))
    if P["blush"]:
        c.place({(25, 19), (26, 19), (27, 19), (28, 19), (26, 20), (27, 20)}, "r", anchor=(27, 19))
    if P["sweat"]:
        c.place({(36, 6), (35, 7), (36, 7), (35, 8), (36, 8), (37, 8), (36, 9)}, "U", anchor=(36, 7))
        c.place({(37, 7), (37, 9), (36, 10), (35, 9)}, "u", anchor=(36, 7))
        c.place({(36, 5), (34, 7), (34, 8), (38, 8), (38, 9), (37, 10), (35, 10), (34, 9), (37, 6)}, "K", anchor=(36, 7))

    # ---------------------------------------------------------- WHISKERS
    w = P["whisk"]
    if mon:                                     # longer scraggly ones, drawn as lines so they scale
        for (x0, y0), (x1, y1), kink in (((11.5, 14.2), (8.2, 10.8), 0), ((13.5, 13.4), (11, 9.2), 0),
                                          ((15.6, 12.6), (14.4, 8.2), 0), ((22, 20.6), (29.5, 21.4), -.6),
                                          ((22, 22.6), (29, 25.2), 0), ((21, 24.6), (25.5, 29.6), .8)):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2 + kink
            a, m, z = (_canvas_pt(c, x, y) for x, y in ((x0, y0), (mx, my), (x1, y1 - w)))
            c.paint(_line(a, m) | _line(m, z), "K")
    else:
        c.place({(11, 14), (10, 13), (9, 12),
                 (13, 13), (12, 12), (12, 11), (11, 10),
                 (15, 12), (15, 11), (14, 10), (14, 9)}, "K", (0, -w))
        c.place({(22, 20), (23, 20), (24, 21), (25, 21), (26, 21),
                 (22, 22), (23, 22), (24, 23), (25, 23), (26, 24),
                 (21, 24), (22, 25), (23, 26), (24, 27)}, "K", (0, -w), anchor=(22, 23))

    # ---------------------------------------------------------- LEGS IN THE AIR (death pose, drawn sideways:
    # the frame is rotated afterwards so "left" becomes "up")
    if P["legs"]:
        legs = [((22, 53), (9, 50)), ((27, 58), (13, 60))] if P["legs"] == 2 else \
               [((22, 53), (13, 47)), ((27, 58), (16, 62))]
        for (x0, y0), (x1, y1) in legs:
            leg, _ = c.tube(*_tail([(x0, y0), ((2*x0+x1)/3, (2*y0+y1)/3), ((x0+2*x1)/3, (y0+2*y1)/3), (x1, y1)],
                                   X, (0, 0), (0, 0, 0, 0), (x0, y0)), r_start=1.5, r_end=1.5)
            fx, fy = X.fwd(x1, y1)
            c.xf = None
            foot = c.ellipse(fx - 1, fy, 1.9, 2.6)
            c.xf = X
            m = leg | foot
            c.paint(c.outline_of(m) - (body - body_ol), "K"); c.paint(m, "G")
            c.paint(c.shade(m, c.outline_of(m), 1), "g")

    if P["spray"]:
        _spray(c, 4, 21, [(-6, -6, True), (-9, 0, True), (-6, 6, True), (-11, -4, False),
                          (-3, -9, False), (-11, 5, False), (-13, 1, False), (-3, 9, False)])
    c.xf = None


DRAW = {"front": draw_front, "back": draw_back, "side": draw_side}
