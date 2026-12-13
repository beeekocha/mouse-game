"""
All mouse animations, built from the posable rig in mouse_rig.py.

Run:  python art/mouse/gen_anims.py
Out:  assets/mouse/        sprite strips + mouse_anims.json (loaded by the game)
      previews/mouse/anim/  preview gifs + anim_sheet.png
        mouse_<anim>_<view>.png   sprite strips, 80x80 frames left->right (engine-ready)
        mouse_<anim>.gif          preview: front | side | back, enlarged
        mouse_death.png / .gif    death (one view)
        booger_fly.png, booger_splat.png, booger.gif   the sneeze projectile (16x16 frames)
        mouse_anims.json          frame size, origin, frame times, loop flags
        anim_sheet.png            every frame on one page

Frames are 80x80: the 64x64 mouse sits in the middle (8px margin) so squash / stretch / lean
never gets cut off. The side view faces LEFT; flip it horizontally for walking right.
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # art/ -> pixkit
from PIL import Image, ImageDraw

from pixkit import Canvas, ASSETS, PREVIEWS
from mouse_rig import DRAW, pose

OUT = ASSETS / "mouse"
PREV = PREVIEWS / "mouse" / "anim"
FRAME, ORIGIN = 80, 8
VIEWS = ("front", "side", "back")
BG = (60, 44, 40, 255)


def F(ms, **kw):
    """one frame: time in ms + pose keys; `front=`, `side=`, `back=` dicts override per view"""
    return ms, kw


def pose_for(view, kw, build=None):
    base = dict(build or {})
    base.update({k: v for k, v in kw.items() if k not in VIEWS})
    base.update(kw.get(view, {}))
    return pose(**base)


# ============================================================================  ANIMATIONS
# WALK - waddle: rock over the planted foot, squash on landing, stretch while passing,
#        tail swings a beat behind, butt cheeks bounce in turn (back view)
WALK = [
    F(130, lean=-2.5, sx=1.03, sy=.97, foot_r=(0, -2), cheek_l=-1, tail=(2, 0),
      side=dict(lean=-1, foot_l=(-2, 0), foot_r=(2, 0), tail=(1, 0))),
    F(130, bob=-1, sx=.98, sy=1.03, tail=(1, 0),
      side=dict(foot_r=(0, -2), tail=(0, -1))),
    F(130, lean=2.5, sx=1.03, sy=.97, foot_l=(0, -2), cheek_r=-1, tail=(-2, 0),
      side=dict(lean=1, foot_l=(2, 0), foot_r=(-2, 0), tail=(-1, 0))),
    F(130, bob=-1, sx=.98, sy=1.03, tail=(-1, 0),
      side=dict(foot_l=(0, -2), tail=(0, 1))),
]

# RUN - same rhythm as the walk but faster and bigger: hard forward lean (side), big
#       squash / stretch, feet lift high, body bounces, tail streams out behind, whiskers swept back
RUN = [
    F(85, lean=-3.5, sx=1.07, sy=.92, foot_l=(-1, 0), foot_r=(1, -3), cheek_l=-2, tail=(3, 1), whisk=-1,
      side=dict(lean=-4, foot_l=(-4, 0), foot_r=(4, 0), tail=(4, 6))),
    F(85, bob=-2, sx=.95, sy=1.07, foot_l=(0, -1), foot_r=(0, -1), tail=(1, -1), whisk=-1,
      side=dict(lean=-3, foot_l=(-1, -1), foot_r=(1, -3), tail=(5, 4))),
    F(85, lean=3.5, sx=1.07, sy=.92, foot_l=(-1, -3), foot_r=(1, 0), cheek_r=-2, tail=(-3, 1), whisk=-1,
      side=dict(lean=-4, foot_l=(4, 0), foot_r=(-4, 0), tail=(4, 8))),
    F(85, bob=-2, sx=.95, sy=1.07, foot_l=(0, -1), foot_r=(0, -1), tail=(-1, -1), whisk=-1,
      side=dict(lean=-3, foot_l=(-1, -3), foot_r=(1, -1), tail=(5, 6))),
]

# SNEAK - low and squashed, sly half-closed eyes, tail held low, slow careful tiptoe,
#         whiskers twitching; side view creeps forward with the head down
_SNK = dict(sx=1.07, sy=.87, eyes="sly", tail=(2, 6))
SNEAK = [
    F(200, **_SNK, lean=-1, foot_l=(0, -1), whisk=1,
      side=dict(lean=-2, foot_l=(-2, -1), foot_r=(1, 0), tail=(6, 10))),
    F(200, **{**_SNK, "sy": .86}, side=dict(lean=-2.5, tail=(6, 11))),
    F(200, **_SNK, lean=1, foot_r=(0, -1), whisk=1,
      side=dict(lean=-2, foot_l=(1, 0), foot_r=(-2, -1), tail=(6, 10))),
    F(200, **{**_SNK, "sy": .86}, side=dict(lean=-2.5, tail=(6, 11))),
]

# JUMP - crouch, launch, airborne (feet tucked), falling (feet reach down), land squash, recover.
# The game lifts the sprite: airborne from the start of frame 1 to the end of frame 3.
JUMP = [
    F(80, sx=1.12, sy=.85, foot_l=(-1, 0), foot_r=(1, 0), tail=(0, 2), whisk=-1, side=dict(lean=1)),
    F(80, sx=.9, sy=1.12, eyes="wide", foot_l=(0, -1), foot_r=(0, -1), tail=(0, 5), whisk=2,
      side=dict(lean=-2, tail=(2, 6))),
    F(170, sx=.95, sy=1.06, eyes="wide", foot_l=(1, -3), foot_r=(-1, -3), tail=(0, 2), whisk=1,
      side=dict(lean=-1, foot_l=(2, -3), foot_r=(-2, -3), tail=(2, 2))),
    F(150, sx=.94, sy=1.08, foot_l=(-1, 1), foot_r=(1, 1), tail=(0, -4), whisk=2,
      side=dict(lean=0, foot_l=(-1, 1), foot_r=(1, 1), tail=(-1, -4))),
    F(80, sx=1.16, sy=.82, eyes="squeeze", teeth=1, foot_l=(-2, 0), foot_r=(2, 0), tail=(0, 3),
      side=dict(lean=1)),
    F(90, sx=.97, sy=1.03, side=dict(lean=0)),
]
JUMP_AIR = (1, 3)        # first and last airborne frame

# IDLE - breathing belly, nose sniff + whisker flick, a blink
IDLE = [
    F(400),
    F(350, sx=1.03),
    F(350),
    F(350, sx=1.03),
    F(70, nose=.8, whisk=1),
    F(70),
    F(70, nose=.8, whisk=1),
    F(450),
    F(90, eyes="closed"),
    F(350),
]

# HIT - flattened like a pancake, teeth pop out, then wobble back
HIT = [
    F(80, sx=1.18, sy=.8, eyes="squeeze", teeth=1, teeth_len=1, foot_l=(-2, 0), foot_r=(2, 0),
      side=dict(sx=1.12)),
    F(80, sx=.93, sy=1.08, eyes="wide", teeth_len=1),
    F(80, sx=1.04, sy=.97),
    F(100),
]

# ATTACK - big sneeze: wind up (nose swells), ACHOO (squash + spray), recover.
# Spawn the booger projectile on frame 3 (index 2).
ATTACK = [
    F(120, sx=.98, sy=1.04, nose=.8, eyes="closed", whisk=1, side=dict(lean=1.5)),
    F(180, sx=.96, sy=1.07, nose=1.6, eyes="squeeze", whisk=2, side=dict(lean=3)),
    F(90, sx=1.12, sy=.86, nose=-.5, eyes="squeeze", teeth=1, teeth_len=1, whisk=-1, spray=True,
      side=dict(lean=-2.5)),
    F(110, sx=.99, sy=1.02, eyes="closed", side=dict(lean=-1)),
    F(120),
]

# FART - the double jump: strain (> < eyes, blushing, sweating, nose swells, butt clenched), POP
#        (stretched, wide eyes, teeth out, tail shoots up), "aaah" (^ ^ blissful relief), smug (sly + blush)
FART = [
    F(90, sx=1.12, sy=.88, eyes="squeeze", nose=.8, teeth=1, whisk=2, blush=True, sweat=True,
      cheek_l=-2, cheek_r=-2, foot_l=(-1, -2), foot_r=(1, -2), tail=(0, -5), side=dict(lean=2, tail=(-3, -6))),
    F(80, sx=.86, sy=1.16, eyes="wide", nose=1.4, teeth=2, teeth_len=1, whisk=3, blush=True,
      cheek_l=1, cheek_r=1, tail=(0, -8), side=dict(lean=-3, tail=(-5, -9))),
    F(170, sx=.96, sy=1.05, eyes="bliss", blush=True, whisk=1, tail=(0, -3), side=dict(lean=-1, tail=(-2, -4))),
    F(220, eyes="sly", blush=True, tail=(1, -2), side=dict(tail=(-1, -2))),
]

# DEATH - jump of surprise, squash, flop over on its back, legs twitch, legs stiff
DEATH = [
    (120, False, dict(sx=.96, sy=1.06, bob=-3, foot_l=(0, -3), foot_r=(0, -3), eyes="wide", whisk=2)),
    (120, False, dict(sx=1.1, sy=.82, eyes="squeeze", teeth_len=1)),
    (70, False, dict(sx=.95, sy=.95, lean=14, eyes="squeeze", legs=1, teeth_len=1)),   # tipping over
    (140, True, dict(legs=1, eyes="squeeze")),
    (120, True, dict(legs=2, eyes="x", teeth_len=1)),
    (120, True, dict(legs=1, eyes="x", teeth_len=1)),
    (1200, True, dict(legs=2, eyes="x", teeth_len=1)),
]

# LAUGH - being tickled: squeezed-shut eyes / happy ^ ^, blushing, teeth out, wriggling side to side
LAUGH = [
    F(90, sx=1.07, sy=.93, lean=-3, eyes="squeeze", blush=True, teeth=1, teeth_len=1, whisk=2, tail=(-3, -2),
      foot_l=(0, -2), cheek_l=-2),
    F(90, sx=.95, sy=1.06, lean=2, eyes="bliss", blush=True, whisk=1, tail=(2, -4), foot_r=(0, -2), cheek_r=-2),
    F(90, sx=1.07, sy=.93, lean=3, eyes="squeeze", blush=True, teeth=1, teeth_len=1, whisk=2, tail=(3, -2),
      foot_r=(0, -2), cheek_r=-2),
    F(90, sx=.95, sy=1.06, lean=-2, eyes="bliss", blush=True, sweat=True, whisk=1, tail=(-2, -4), foot_l=(0, -2),
      cheek_l=-2),
]

# WHIP - tail-whip combo hit (the mice have no arms - the tail IS the weapon): cock the tail back,
#        STRIKE (it lashes up over the head and snaps forward, like a scorpion), recover.
#        The game draws a white slash arc in front of her on the strike frame (index 1).
WHIP = [
    F(70, sx=.95, sy=1.05, eyes="sly", whisk=1, tail=(6, 8), lean=1,
      side=dict(lean=3, tail=(8, 6)), back=dict(tail=(10, 8))),
    F(70, sx=1.1, sy=.9, eyes="squeeze", teeth=1, whisk=-1, tail=(-24, -36), tail_lift=18, lean=-1,
      side=dict(lean=-4, tail=(-50, -18), tail_lift=30), back=dict(tail=(-18, -24), tail_lift=10)),
    F(130, sx=1.03, sy=.97, eyes="sly", tail=(-6, -12), tail_lift=8,
      side=dict(lean=-2, tail=(-24, -4), tail_lift=14), back=dict(tail=(-6, -8), tail_lift=4)),
]
WHIP_STRIKE = 1          # frame index the hit lands on

# SPIN - the combo finisher: she spins round and round with the tail flung straight out (the game
#        turns her through front / side / back several times and draws a ring slash)
SPIN = [
    F(60, sx=1.05, sy=.95, eyes="squeeze", teeth=1, whisk=-1, tail=(12, 14), tail_lift=6,
      side=dict(tail=(11, 24), tail_lift=8), back=dict(tail=(18, 14))),
]

# ROLL - dodge roll: curled up in a tight ball (eyes shut, feet tucked), the game rotates nothing:
#        the 4 frames are the ball turned a quarter each time (see roll_frames)
CURL = dict(sx=1.12, sy=.74, bob=1, eyes="squeeze", whisk=-1, foot_l=(3, -3), foot_r=(-3, -3), tail=(-6, -8),
            side=dict(lean=-3, foot_l=(4, -4), foot_r=(-3, -3), tail=(-10, -2)))
ROLL_MS = 80

ANIMS = {"idle": (IDLE, True), "walk": (WALK, True), "run": (RUN, True), "sneak": (SNEAK, True),
         "jump": (JUMP, False), "hit": (HIT, False), "attack": (ATTACK, False), "fart": (FART, False),
         "laugh": (LAUGH, True), "whip": (WHIP, False), "spin": (SPIN, True)}


# ============================================================================  rendering
def render(view, P, frame=FRAME, origin=ORIGIN):
    c = Canvas(frame, frame)
    DRAW[view](c, P, origin)
    return c.image()


def lying(P, frame=FRAME, origin=ORIGIN, ground=None):
    """side view rotated a quarter turn: on its back, nose to the sky, legs up"""
    img = render("side", P, frame, origin).transpose(Image.ROTATE_270)
    l, t, r, b = img.getbbox()
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(img.crop((l, t, r, b)), ((frame - (r - l)) // 2, ground - (b - t)))
    return out


def roll_frames(img, ground, frame):
    """the curled-up ball turned 0 / 90 / 180 / 270 degrees (forward roll for the side view facing left),
    resting on the ground line"""
    l, t, r, b = img.getbbox()
    ball = img.crop((l, t, r, b))
    out = []
    for k in range(4):
        rot = ball.rotate(90 * k, expand=True)             # counter-clockwise: rolls to the left
        f = Image.new("RGBA", (frame, frame), (0, 0, 0, 0))
        w, h = rot.size
        f.alpha_composite(rot, ((frame - w) // 2, ground - h))
        out.append(f)
    return out


def booger_frames():
    def blob(c, cx, cy, rx, ry):
        m = c.ellipse(cx, cy, rx, ry)
        c.blob(m, "S", "s", 1)
        return m

    fly = []
    for rx, ry in ((4.6, 4.0), (4.0, 4.6)):                  # wobbles as it flies
        c = Canvas(16, 16)
        blob(c, 8, 8, rx, ry)
        c.paint({(6, 6), (7, 6), (6, 7)}, "t")
        fly.append(c.image())
    splat = []
    for main, drops in (((8, 10.5, 6.2, 3.2), [(2, 6, 1.4, 1.4), (14, 5, 1.2, 1.2)]),
                        ((8, 12, 7.2, 2.2), [(1.5, 8, 1.2, 1.2), (14.5, 7.5, 1.2, 1.2), (8, 6, 1, 1)]),
                        ((8, 13, 5.5, 1.5), [(2.5, 12.5, 1, .8), (13.5, 12.5, 1, .8)])):
        c = Canvas(16, 16)
        blob(c, *main)
        for d in drops:
            blob(c, *d)
        c.paint({(int(main[0]) - 2, int(main[1] - main[3]) + 1)}, "t")
        splat.append(c.image())
    return fly, splat


def strip(frames):
    w, h = frames[0].size
    s = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.alpha_composite(f, (i * w, 0))
    return s


def save_gif(path, rows_of_frames, times, scale=4, pad=8):
    """rows_of_frames: list of frame lists shown side by side (e.g. front, side, back)"""
    w, h = rows_of_frames[0][0].size
    W = len(rows_of_frames) * (w * scale + pad) + pad
    H = h * scale + 2 * pad
    pics = []
    for i in range(len(times)):
        bg = Image.new("RGBA", (W, H), BG)
        for j, frames in enumerate(rows_of_frames):
            bg.alpha_composite(frames[i].resize((w * scale, h * scale), Image.NEAREST),
                               (pad + j * (w * scale + pad), pad))
        pics.append(bg.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=64))
    pics[0].save(path, save_all=True, append_images=pics[1:], duration=times, loop=0, disposal=2)


def main(name_prefix="mouse", out=OUT, prev=PREV, build=None, frame=FRAME, origin=ORIGIN, projectile=True):
    """render every animation; the husband calls this too, with his build keys + a bigger frame"""
    OUT, PREV, FRAME = out, prev, frame
    pfx = name_prefix

    def P(view, kw):
        return pose_for(view, kw, build)

    def draw(view, p):
        return render(view, p, frame, origin)

    GROUND = draw("side", pose(**(build or {}))).getbbox()[3]     # bottom of the feet in the frame
    OUT.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    meta = {"frame_size": [FRAME, FRAME], "origin": [FRAME // 2, GROUND],
            "note": "origin = point between the feet on the ground. Side view faces left: flip for right.",
            "animations": {}}
    sheet_rows = []

    for name, (frames, loop) in ANIMS.items():
        times = [ms for ms, _ in frames]
        per_view = {}
        for view in VIEWS:
            imgs = [draw(view, P(view, kw)) for _, kw in frames]
            per_view[view] = imgs
            strip(imgs).save(OUT / f"{pfx}_{name}_{view}.png")
            sheet_rows.append((f"{name} {view}", imgs))
        save_gif(PREV / f"{pfx}_{name}.gif", [per_view[v] for v in VIEWS], times)
        meta["animations"][name] = {"loop": loop, "durations_ms": times, "frames": len(frames),
                                    "strips": {v: f"{pfx}_{name}_{v}.png" for v in VIEWS}}
        print(f"{name:7s} {len(frames)} frames x {len(VIEWS)} views")
    meta["animations"]["attack"]["spawn_projectile_on_frame"] = 2
    meta["animations"]["jump"]["airborne_frames"] = list(JUMP_AIR)
    meta["animations"]["whip"]["strike_frame"] = WHIP_STRIKE

    per_view = {}
    for view in VIEWS:
        imgs = roll_frames(draw(view, P(view, CURL)), GROUND, frame)
        per_view[view] = imgs
        strip(imgs).save(OUT / f"{pfx}_roll_{view}.png")
        sheet_rows.append((f"roll {view}", imgs))
    save_gif(PREV / f"{pfx}_roll.gif", [per_view[v] for v in VIEWS], [ROLL_MS] * 4)
    meta["animations"]["roll"] = {"loop": True, "durations_ms": [ROLL_MS] * 4, "frames": 4,
                                  "strips": {v: f"{pfx}_roll_{v}.png" for v in VIEWS}}
    print("roll    4 frames x 3 views")

    imgs = [lying(P("side", kw), frame, origin, GROUND) if flat else draw("side", P("side", kw))
            for _, flat, kw in DEATH]
    times = [ms for ms, _, _ in DEATH]
    strip(imgs).save(OUT / f"{pfx}_death.png")
    save_gif(PREV / f"{pfx}_death.gif", [imgs], times)
    sheet_rows.append(("death", imgs))
    meta["animations"]["death"] = {"loop": False, "durations_ms": times, "frames": len(imgs),
                                   "strips": {"side": f"{pfx}_death.png"}}
    print(f"death   {len(imgs)} frames")
    if projectile:
        meta["projectile"] = booger(OUT, PREV)
    (OUT / f"{pfx}_anims.json").write_text(json.dumps(meta, indent=2))
    anim_sheet(sheet_rows, FRAME, PREV / "anim_sheet.png")
    print("ok ->", OUT)


def booger(OUT, PREV):
    fly, splat = booger_frames()
    strip(fly).save(OUT / "booger_fly.png")
    strip(splat).save(OUT / "booger_splat.png")
    save_gif(PREV / "booger.gif", [fly + splat], [120, 120, 70, 90, 300], scale=10)
    print("booger  2 fly + 3 splat frames")
    return {"frame_size": [16, 16],
            "fly": {"strip": "booger_fly.png", "durations_ms": [120, 120], "loop": True},
            "splat": {"strip": "booger_splat.png", "durations_ms": [70, 90, 300], "loop": False}}


def anim_sheet(sheet_rows, FRAME, path):
    """overview sheet: every frame, 3x"""
    S, lab = 3, 110
    cols = max(len(f) for _, f in sheet_rows)
    sheet = Image.new("RGBA", (lab + cols * FRAME * S, len(sheet_rows) * FRAME * S), BG)
    d = ImageDraw.Draw(sheet)
    for r, (label, frames) in enumerate(sheet_rows):
        d.text((8, r * FRAME * S + FRAME * S // 2 - 6), label, fill=(240, 230, 220, 255))
        for i, f in enumerate(frames):
            sheet.alpha_composite(f.resize((FRAME * S, FRAME * S), Image.NEAREST), (lab + i * FRAME * S, r * FRAME * S))
    sheet.save(path)


if __name__ == "__main__":
    main()
