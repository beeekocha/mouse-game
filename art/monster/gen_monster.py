"""
MONSTER HUSBAND (v3: "him, woken up too early") - stills + every animation the game uses.

Built from the very same rig as him and her (art/mouse/mouse_rig.py), so he is still clearly HIM:
same head-and-body bean, round ears, big pink nose, buck teeth, whiskers, ringed tail, hairy butt.
The `monster` build keys turn him into the monster version:
  - bloodshot RED eyes under heavy grumpy half-shut lids + angry brows (a bit cross-eyed)
  - tired eyebags (`bags`) - he did not get his sleep
  - a big hanging BELLY that flops (`sag`, pose key `flop`)
  - bed-head, a bite out of one ear, scraggly fur, longer scraggly whiskers, his normal teeth (bigger),
    little claws, feet planted wide
...and he is drawn S times bigger: the rig is drawn on a canvas that scales everything about the ground
point, so shapes get bigger but outlines stay 1px crisp.

He has no arms (the mouse never had any): the ground pound is a BELLY FLOP and he tickles you by
squashing you against his belly and jiggling it, whiskers going wild.

Run:  python art/monster/gen_monster.py
Out:  assets/monster/    monster_<anim>_<view>.png strips + monster_anims.json (loaded by the game)
      previews/monster/  monster_sheet.png (side | front | back), monster_<view>.png (1x),
                         with_them.png (her, him, the monster - same ground line),
                         monster_<anim>.gif (front | side | back), anim_sheet.png (every frame)

Frames are FRAME_W x FRAME_H; origin = point between the feet on the ground. Side view faces LEFT.
monster_anims.json also has "points" (px from the origin): "eye" per view (where a booger splats)
and "head_top" (how high his head reaches, for speech bubbles).
"""
import json
import math
import sys
from pathlib import Path
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART)); sys.path.insert(0, str(ART / "mouse")); sys.path.insert(0, str(ART / "husband"))
from PIL import Image, ImageDraw

from pixkit import Canvas, ASSETS, PREVIEWS, bezier
from mouse_rig import DRAW, pose, _body_xf
from gen_husband import BUILD as HUSBAND

OUT = ASSETS / "monster"
PREV = PREVIEWS / "monster"
BG = (60, 44, 40, 255)
VIEWS = ("front", "side", "back")

S = 1.9                                # how much bigger than the normal mouse rig he is drawn
BUILD = dict(HUSBAND,
             monster=1,
             wide=.12,                 # heftier than him
             belly=3,                  # px the belly pushes out
             sag=2,                    # px it hangs lower
             bags=1)                   # one soft pouch under each eye

O = 90                                 # rig offset: the authored 64-box sits at (O, O) before scaling
FRAME_W, FRAME_H = 200, 182            # final frame (room for stretching, leaning, hopping, belly flops)
ORIGIN = (100, 152)                    # ground point between the feet, in the frame
GROUND = {"front": 62, "back": 62, "side": 61}           # each view's authored ground line
PIVOT_X = {"front": 31.5, "back": 31.5, "side": 36}      # each view's body pivot (see mouse_rig)


class Grow:
    """the pose transform, then a uniform scale S about the ground point"""

    def __init__(self, inner, s, g):
        self.inner, self.s, (self.gx, self.gy) = inner, s, g

    def fwd(self, u, v):
        if self.inner is not None:
            u, v = self.inner.fwd(u, v)
        return self.gx + self.s * (u - self.gx), self.gy + self.s * (v - self.gy)

    def inv(self, u, v):
        u, v = self.gx + (u - self.gx) / self.s, self.gy + (v - self.gy) / self.s
        return self.inner.inv(u, v) if self.inner is not None else (u, v)


class BigCanvas(Canvas):
    """a Canvas that draws the rig S times bigger (shapes scale, 1px outlines stay 1px)"""

    def __init__(self, view, s=S):
        self.S = s
        self.G = (31.5 + O, GROUND[view] + O)
        super().__init__(round(2 * self.G[0]), self.G[1] + 34)

    @property
    def xf(self):
        return self._xf

    @xf.setter
    def xf(self, v):
        self._xf = v if v is None or isinstance(v, Grow) else Grow(v, self.S, self.G)

    def mask(self, fn, bbox=None):
        """only scan the shape's box (the full canvas is big)"""
        xf, out = self.xf, set()
        if bbox is None:
            xs, ys = range(self.W), range(self.H)
        else:
            corners = [(bbox[0] - 1, bbox[1] - 1), (bbox[2] + 2, bbox[1] - 1),
                       (bbox[0] - 1, bbox[3] + 2), (bbox[2] + 2, bbox[3] + 2)]
            if xf is not None:
                corners = [xf.fwd(x, y) for x, y in corners]
            xs = range(max(0, int(min(x for x, _ in corners)) - 2), min(self.W, int(max(x for x, _ in corners)) + 3))
            ys = range(max(0, int(min(y for _, y in corners)) - 2), min(self.H, int(max(y for _, y in corners)) + 3))
        for y in ys:
            for x in xs:
                if xf is None:
                    sx, sy = x, y
                else:
                    u, v = xf.inv(x + .5, y + .5)
                    sx, sy = u - .5, v - .5
                if fn(sx, sy):
                    out.add((x, y))
        return out

    def tube(self, p0, p1, p2, p3, r_start=1.4, r_end=1.0, split=.55):
        """tails / hair: the rig passes unscaled canvas points - scale them (and the thickness) too"""
        gx, gy, s = self.G[0], self.G[1], self.S
        q = [(gx + s * (x - gx), gy + s * (y - gy)) for x, y in (p0, p1, p2, p3)]
        pts = list(bezier(*q))
        out = set()
        for i, (x, y) in enumerate(pts):
            r = ((r_start + (r_end - r_start) * i / len(pts)) if split is None else
                 (r_start if i < len(pts) * split else r_end)) * s
            k = int(r) + 2
            for yy in range(int(y) - k, int(y) + k + 1):
                for xx in range(int(x) - k, int(x) + k + 1):
                    if (xx + .5 - x) ** 2 + (yy + .5 - y) ** 2 <= r * r:
                        out.add((xx, yy))
        return out, pts


def to_canvas(view, P, x, y):
    """where an authored point of the posed monster lands on his big canvas"""
    G = (31.5 + O, GROUND[view] + O)
    return Grow(_body_xf(P, PIVOT_X[view], GROUND[view], O), S, G).fwd(x, y)


# ============================================================================  DAZED STARS
STAR = {(0, 0): "z", (1, 0): "Z", (-1, 0): "Z", (0, 1): "Z", (0, -1): "Z", (2, 0): "Z", (-2, 0): "Z",
        (0, 2): "Z", (0, -2): "Z"}
HEAD = {"front": (31.5, 5), "back": (31.5, 5), "side": (35, 3)}


def draw_stars(c, view, P, step):
    """three little stars circling over his head (step 0..3 turns them)"""
    hx, hy = to_canvas(view, P, *HEAD[view])
    for i in range(3):
        a = (i / 3 + step / 12) * 2 * math.pi
        sx, sy = round(hx + 20 * math.cos(a)), round(hy - 6 + 5 * math.sin(a))
        pix = {(sx + dx, sy + dy): col for (dx, dy), col in STAR.items()}
        ol = {(x + dx, y + dy) for x, y in pix for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(pix)
        c.paint(ol, "K")
        for p, col in pix.items():
            c.paint({p}, col)


# ============================================================================  ANIMATIONS
def F(ms, **kw):
    """one frame: time in ms + pose keys; `front=`, `side=`, `back=` dicts override per view"""
    return ms, kw


# IDLE - heavy breathing (the belly heaves), a long tired blink, then an angry snort
IDLE = [
    F(300),
    F(260, sx=1.03, sy=.98, bob=1, flop=(0, 2), tail=(2, 0)),
    F(300, flop=(0, -1), tail=(3, 2)),
    F(320, sx=1.03, sy=.98, bob=1, flop=(0, 2), tail=(1, 1), eyes="closed"),
    F(110, nose=.8, whisk=1, sx=.98, sy=1.02, flop=(0, -2), eyes="wide"),
    F(220, nose=.3, whisk=1, flop=(0, 1)),
]

# WALK - heavy waddle: rocks over the planted foot, the belly swings out the other way and flops on every step
WALK = [
    F(170, lean=-3, sx=1.04, sy=.96, bob=1, foot_r=(0, -3), tail=(3, 0), flop=(3, 3),
      side=dict(lean=-1, foot_l=(-3, 0), foot_r=(3, -2), flop=(2, 3))),
    F(150, bob=-1, sx=.98, sy=1.03, tail=(1, -1), flop=(1, -2),
      side=dict(foot_r=(0, -2), flop=(1, -2))),
    F(170, lean=3, sx=1.04, sy=.96, bob=1, foot_l=(0, -3), tail=(-3, 0), flop=(-3, 3),
      side=dict(lean=-1, foot_l=(3, -2), foot_r=(-3, 0), flop=(2, 3))),
    F(150, bob=-1, sx=.98, sy=1.03, tail=(-1, -1), flop=(-1, -2),
      side=dict(foot_l=(0, -2), flop=(1, -2))),
]

# CHARGE - head down, full speed, whiskers swept back, belly bouncing wildly
CHARGE = [
    F(95, lean=-4, sx=1.06, sy=.93, bob=2, foot_r=(0, -4), whisk=-1, tail=(5, 3), flop=(4, 4),
      side=dict(lean=-8, foot_l=(-5, 0), foot_r=(5, -3), tail=(6, 5), flop=(3, 4))),
    F(95, bob=-2, foot_l=(0, -1), foot_r=(0, -1), sx=.96, sy=1.05, whisk=-1, tail=(2, -2), flop=(0, -3),
      side=dict(lean=-7, tail=(7, 3), flop=(2, -3))),
    F(95, lean=4, sx=1.06, sy=.93, bob=2, foot_l=(0, -4), whisk=-1, tail=(-5, 3), flop=(-4, 4),
      side=dict(lean=-8, foot_l=(5, -3), foot_r=(-5, 0), tail=(6, 7), flop=(3, 4))),
    F(95, bob=-2, foot_l=(0, -1), foot_r=(0, -1), sx=.96, sy=1.05, whisk=-1, tail=(-2, -2), flop=(0, -3),
      side=dict(lean=-7, tail=(7, 3), flop=(2, -3))),
]

# WINDUP - about to charge: crouched, snorting, scraping the floor with a foot like a bull
WINDUP = [
    F(130, sx=1.07, sy=.93, bob=2, nose=.7, whisk=1, foot_r=(3, -2), flop=(0, 3),
      side=dict(lean=-5, foot_r=(4, -2), flop=(1, 3))),
    F(130, sx=1.07, sy=.93, bob=2, nose=.2, foot_r=(-2, 0), flop=(0, 1),
      side=dict(lean=-5, foot_r=(-3, 0), flop=(0, 1))),
]

# ROAR - draws himself up: eyes bulging, nose flared, teeth out, whiskers bristling, belly bounces
ROAR = [
    F(160, sx=1.05, sy=.95, bob=2, eyes="squeeze", flop=(0, 3)),
    F(140, sx=.97, sy=1.05, bob=-1, eyes="wide", teeth=1, whisk=1, flop=(0, -3), tail=(0, -3)),
    F(650, sx=1.02, sy=1.06, bob=-1, eyes="wide", teeth=2, teeth_len=1, nose=.8, whisk=3, tail=(0, -6), flop=(0, 1)),
    F(160, sx=1.0, sy=1.04, eyes="wide", teeth=2, teeth_len=1, nose=.5, whisk=2, tail=(0, -4), flop=(0, -1)),
    F(200, teeth=1, flop=(0, 2)),
]

# SMASH - BELLY FLOP: crouch, hop up, SLAM the belly into the floor (hit frame 2), it bounces back up.
#         (the leap off the bed uses frame 1 going up and frame 2 coming down, frame 3 on landing)
SMASH = [
    F(260, sx=1.08, sy=.92, bob=3, eyes="sly", flop=(0, 2), side=dict(lean=-3)),
    F(90, sx=.93, sy=1.08, bob=-6, foot_l=(0, -6), foot_r=(0, -6), eyes="wide", whisk=2, tail=(0, -5), flop=(0, 3),
      side=dict(lean=-4)),
    F(90, sx=1.15, sy=.87, bob=3, eyes="squeeze", whisk=3, teeth=1, tail=(0, 4), flop=(0, 6),
      side=dict(lean=-6, flop=(-2, 5))),
    F(380, sx=1.06, sy=.95, bob=2, flop=(0, -3), whisk=1, side=dict(lean=-4, flop=(1, -3))),
    F(200, sx=1.02, sy=.99, flop=(0, 1)),
]

# DAZED - ran into something / booger in the eye: spiral eyes, stars circling, wobbling, belly sloshing
DAZED = [
    F(140, eyes="dazed", stars=0, lean=-2, tail=(0, 4), flop=(2, 1)),
    F(140, eyes="dazed", stars=1, lean=0, tail=(2, 4), flop=(0, 2)),
    F(140, eyes="dazed", stars=2, lean=2, tail=(0, 4), flop=(-2, 1)),
    F(140, eyes="dazed", stars=3, lean=0, tail=(-2, 4), flop=(0, 2)),
]

# GRAB - got you! squashes you against his belly and JIGGLES it, whiskers going wild (tickle tickle)
GRAB = [
    F(110, sx=1.04, sy=.97, bob=1, eyes="squeeze", blush=True, teeth=1, whisk=2, flop=(4, 1), tail=(3, -2)),
    F(110, sx=1.0, sy=1.01, eyes="squeeze", blush=True, teeth=1, whisk=-1, flop=(-4, 1), tail=(-3, -2)),
]

# SNEEZE - level 2 attack: "hah... HAAH..." (nose swells, head back) then ACHOO: a spray of giant boogers
#          (the game spawns them on frame 2)
SNEEZE = [
    F(240, sx=.98, sy=1.04, nose=1.0, eyes="closed", whisk=1, flop=(0, -1), side=dict(lean=2)),
    F(300, sx=.95, sy=1.08, bob=-2, nose=2.2, eyes="squeeze", whisk=2, tail=(0, -4), flop=(0, -2),
      side=dict(lean=4)),
    F(130, sx=1.13, sy=.88, bob=3, nose=-.5, eyes="squeeze", teeth=2, teeth_len=1, whisk=-1, spray=True,
      tail=(0, 4), flop=(0, 6), side=dict(lean=-6, flop=(-2, 5))),
    F(320, sx=1.02, sy=.99, eyes="sly", flop=(0, -2), side=dict(lean=-2)),
]

# TIRED - worn out (level 2: his grumpiness bar is empty): slumped, panting, sweating, eyes drooping
TIRED = [
    F(280, sx=1.08, sy=.9, bob=3, eyes="sly", sweat=True, teeth=1, tail=(2, 6), flop=(0, 4), whisk=-1),
    F(280, sx=1.05, sy=.93, bob=2, eyes="sly", sweat=True, teeth=1, tail=(1, 6), flop=(0, 1), whisk=-1),
    F(280, sx=1.08, sy=.9, bob=3, eyes="closed", sweat=True, teeth=1, tail=(0, 6), flop=(0, 4), whisk=-1),
    F(280, sx=1.05, sy=.93, bob=2, eyes="sly", sweat=True, teeth=1, tail=(1, 6), flop=(0, 1), whisk=-1),
]

# DRINK - head down to the mug on the floor: slurping coffee, eyes shut, happy blush
DRINK = [
    F(260, sx=1.05, sy=.91, bob=5, eyes="closed", blush=True, whisk=1, nose=.4, flop=(0, 3), tail=(2, -2)),
    F(260, sx=1.06, sy=.9, bob=6, eyes="closed", blush=True, whisk=2, nose=.7, flop=(0, 4), tail=(-2, -2)),
]

ANIMS = {"idle": (IDLE, True), "walk": (WALK, True), "charge": (CHARGE, True), "windup": (WINDUP, True),
         "roar": (ROAR, False), "smash": (SMASH, False), "dazed": (DAZED, True), "grab": (GRAB, True),
         "sneeze": (SNEEZE, False), "tired": (TIRED, True), "drink": (DRINK, True)}


def pose_for(view, kw):
    base = dict(BUILD)
    base.update({k: v for k, v in kw.items() if k not in VIEWS and k != "stars"})
    base.update(kw.get(view, {}))
    return pose(**base)


def render(view, P, stars=None):
    c = BigCanvas(view)
    DRAW[view](c, P, O)
    if stars is not None:
        draw_stars(c, view, P, stars)
    img = c.image()
    x0 = math.floor(c.G[0] - ORIGIN[0] + .5)
    y0 = c.G[1] - ORIGIN[1]
    return img.crop((x0, y0, x0 + FRAME_W, y0 + FRAME_H))


# ============================================================================  OUTPUT
def strip(frames):
    w, h = frames[0].size
    s = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.alpha_composite(f, (i * w, 0))
    return s


def save_gif(path, rows, times, scale=2, pad=8):
    w, h = rows[0][0].size
    W = len(rows) * (w * scale + pad) + pad
    H = h * scale + 2 * pad
    pics = []
    for i in range(len(times)):
        bg = Image.new("RGBA", (W, H), BG)
        for j, frames in enumerate(rows):
            bg.alpha_composite(frames[i].resize((w * scale, h * scale), Image.NEAREST), (pad + j * (w * scale + pad), pad))
        pics.append(bg.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=96))
    pics[0].save(path, save_all=True, append_images=pics[1:], duration=times, loop=0, disposal=2)


def small(view, build):
    """her / him at normal size, same frame + origin as the monster (for size comparisons)"""
    c = Canvas(FRAME_W, FRAME_H)
    o = ORIGIN[0] - 32
    DRAW[view](c, pose(**build), o)
    out = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    out.alpha_composite(c.image(), (0, ORIGIN[1] - (GROUND[view] + o)))
    return out


def points(stills):
    """spots the game needs, in px from the origin"""
    P = pose(**BUILD)
    eye = {}
    for view, (x, y) in (("front", (38.6, 18.2)), ("side", (27.6, 15.2))):
        cx, cy = to_canvas(view, P, x, y)
        eye[view] = [round(cx - (31.5 + O)), round(cy - (GROUND[view] + O))]
    top = stills["front"].getbbox()[1]
    return {"eye": eye, "head_top": ORIGIN[1] - top}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("monster_*.png")) + list(PREV.glob("monster_*.gif")):
        old.unlink()                                    # no strips / gifs left over from older versions

    stills = {v: render(v, pose(**BUILD)) for v in ("side", "front", "back")}
    meta = {"frame_size": [FRAME_W, FRAME_H], "origin": list(ORIGIN),
            "note": "origin = point between the feet on the ground. Side view faces left: flip for right.",
            "points": points(stills), "animations": {}}
    rows = []
    for name, (frames, loop) in ANIMS.items():
        times = [ms for ms, _ in frames]
        per_view = {}
        for view in VIEWS:
            imgs = [render(view, pose_for(view, kw), kw.get("stars")) for _, kw in frames]
            per_view[view] = imgs
            strip(imgs).save(OUT / f"monster_{name}_{view}.png")
            rows.append((f"{name} {view}", imgs))
        save_gif(PREV / f"monster_{name}.gif", [per_view[v] for v in VIEWS], times)
        meta["animations"][name] = {"loop": loop, "durations_ms": times, "frames": len(frames),
                                    "strips": {v: f"monster_{name}_{v}.png" for v in VIEWS}}
        print(f"{name:7s} {len(frames)} frames x {len(VIEWS)} views")
    meta["animations"]["smash"]["hit_frame"] = 2
    meta["animations"]["sneeze"]["hit_frame"] = 2
    (OUT / "monster_anims.json").write_text(json.dumps(meta, indent=2))

    # stills: 1x pngs + big side | front | back sheet
    for v, im in stills.items():
        im.save(PREV / f"monster_{v}.png")
    sc, pad = 3, 12
    sheet = Image.new("RGBA", (3 * (FRAME_W * sc + pad) + pad, FRAME_H * sc + 2 * pad), BG)
    for i, v in enumerate(("side", "front", "back")):
        sheet.alpha_composite(stills[v].resize((FRAME_W * sc, FRAME_H * sc), Image.NEAREST), (pad + i * (FRAME_W * sc + pad), pad))
    sheet.save(PREV / "monster_sheet.png")

    # her, him, the monster on one ground line (front + side)
    sc, cut = 3, 50
    cols = []
    for v in ("front", "side"):
        cols += [small(v, {}), small(v, HUSBAND), stills[v]]
    W = FRAME_W - 2 * cut
    row = Image.new("RGBA", (len(cols) * W * sc + 2 * pad, FRAME_H * sc + 2 * pad), BG)
    for i, im in enumerate(cols):
        im = im.crop((cut, 0, FRAME_W - cut, FRAME_H))
        row.alpha_composite(im.resize((W * sc, FRAME_H * sc), Image.NEAREST), (pad + i * W * sc, pad))
    row.save(PREV / "with_them.png")

    # every frame on one page, 1x
    lab = 90
    cols = max(len(f) for _, f in rows)
    page = Image.new("RGBA", (lab + cols * FRAME_W, len(rows) * FRAME_H), BG)
    d = ImageDraw.Draw(page)
    for r, (label, frames) in enumerate(rows):
        d.text((6, r * FRAME_H + FRAME_H // 2), label, fill=(240, 230, 220, 255))
        for i, f in enumerate(frames):
            page.alpha_composite(f, (lab + i * FRAME_W, r * FRAME_H))
    page.save(PREV / "anim_sheet.png")
    print("ok ->", OUT)


if __name__ == "__main__":
    main()
