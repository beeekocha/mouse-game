"""
The title-screen poses of the two mice (both will be playable, it's the family game).

HER - magical-girl moment: big shiny anime eyes (or a wink), blushing, cutely SQUISHED (shorter + a bit
rounder, never slimmer than her normal self), tail swishing. No props: the stars and hearts around her are
effects drawn by the game (game/title.py). Also used for her secret wake-up move in level 1.

HIM - fast asleep floating in mid-air, standing up, a glass of karak balanced on his head (the game draws
the glass, the snot bubble and the Zzz). Frames: breathe in, breathe out, and STARTLED (the bubble popped).

Run:  python art/mouse/gen_title.py
Out:  assets/mouse/title_pose.png        4 frames, 80x80 (same frame / origin as her other anims: 40, 72)
      assets/husband/title_pose.png      3 frames, 96x96 (same frame as his anims)
      assets/husband/title_pose.json     per frame: where his nose and the top of his head are (frame px)
      previews/mouse/title_pose.png, previews/husband/title_pose.png   enlarged
"""
import json
import sys
from pathlib import Path
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART)); sys.path.insert(0, str(ART / "husband"))
from PIL import Image

from pixkit import Canvas, ASSETS, PREVIEWS
from mouse_rig import DRAW, pose, _body_xf
from gen_husband import BUILD as HIS_BUILD

BG = (84, 52, 110, 255)

HER = dict(frame=80, o=8, out="mouse", frames=[
    # sparkle eyes, squish down / bounce up; then a wink, squish / bounce. sx > 1: rounder, never slimmer
    dict(eyes="sparkle", blush=True, sx=1.06, sy=.91, lean=-2, tail=(6, -16), tail_lift=8,
         foot_l=(-3, -2), foot_r=(3, -4), whisk=2, teeth=1),
    dict(eyes="sparkle", blush=True, sx=1.1, sy=.86, lean=-1, tail=(9, -12), tail_lift=6,
         foot_l=(-5, -1), foot_r=(5, -2), whisk=1, teeth=1, nose=1),
    dict(eyes="wink", blush=True, sx=1.05, sy=.92, lean=2, tail=(2, -18), tail_lift=10,
         foot_l=(-3, -4), foot_r=(3, -2), whisk=2, teeth=1),
    dict(eyes="wink", blush=True, sx=1.09, sy=.87, lean=3, tail=(5, -14), tail_lift=7,
         foot_l=(-5, -2), foot_r=(5, -1), whisk=1, teeth=1, nose=1),
])

HIM = dict(frame=96, o=16, out="husband", frames=[
    dict(HIS_BUILD, eyes="closed", sx=1.0, sy=1.0, tail=(0, 6), foot_l=(-1, 0), foot_r=(1, 0)),   # in...
    dict(HIS_BUILD, eyes="closed", sx=1.04, sy=.96, tail=(1, 8), teeth=1, nose=1,                  # ...out
         foot_l=(-1, 1), foot_r=(1, 1)),
    dict(HIS_BUILD, eyes="wide", sx=.95, sy=1.08, tail=(6, -14), tail_lift=6, teeth=2, whisk=3,    # !!?
         sweat=True, foot_l=(-4, -3), foot_r=(4, -3)),
])


def render(spec):
    F, o = spec["frame"], spec["o"]
    frames, anchors = [], []
    for P in spec["frames"]:
        c = Canvas(F, F)
        full = pose(**P)
        DRAW["front"](c, full, o)
        frames.append(c.image())
        X = _body_xf(full, 31.5, 62, o)
        anchors.append({"nose": [round(v, 1) for v in X.fwd(31.5, 27.5)],
                        "head": [round(v, 1) for v in X.fwd(31.5, 8.6)]})
    strip = Image.new("RGBA", (F * len(frames), F), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        strip.alpha_composite(f, (i * F, 0))
    out, prev = ASSETS / spec["out"], PREVIEWS / spec["out"]
    out.mkdir(parents=True, exist_ok=True)
    prev.mkdir(parents=True, exist_ok=True)
    strip.save(out / "title_pose.png")
    big = Image.new("RGBA", strip.size, BG)
    big.alpha_composite(strip)
    big.resize((strip.width * 5, strip.height * 5), Image.NEAREST).save(prev / "title_pose.png")
    print("ok ->", out / "title_pose.png")
    return anchors


def main():
    render(HER)
    anchors = render(HIM)
    (ASSETS / "husband" / "title_pose.json").write_text(json.dumps({"frame": HIM["frame"], "frames": anchors}, indent=1))


if __name__ == "__main__":
    main()
