"""
The HUSBAND in his normal (not-monster) form: drawn with the very same rig as her (mouse_rig.py),
just a bit taller, a slightly bigger belly and a hairy butt. Every one of her animations works for him too.

Run:  python art/husband/gen_husband.py
Out:  previews/husband/  husband.png, husband_front.png, husband_back.png (+ _x8, .txt),
                         husband_sheet.png (front / side / back), with_her.png (him next to her, to compare),
                         anim/ preview gifs + anim_sheet.png
      assets/husband/    husband_<anim>_<view>.png strips + husband_anims.json (same anims as hers)
"""
import sys
from pathlib import Path
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART)); sys.path.insert(0, str(ART / "mouse"))
from PIL import Image

from pixkit import Canvas, ASSETS, PREVIEWS
from mouse_rig import DRAW, pose
import gen_anims

# what makes him him - change these to tweak his build everywhere
BUILD = dict(lash=0,       # no eyelash (that's hers)
             tall=.1,      # 10% taller than her
             wide=.03,     # a touch broader
             belly=1.6,    # px his tummy sticks out further (just a bit)
             hair=1)       # hairy butt (+ chest tuft, hip fuzz)

STILL, STILL_O = 72, 4     # stills: 72x72, ground at y 66
FRAME, ORIGIN = 96, 16     # animation frames: 96x96 (hers are 80x80), more room since he's bigger
OUT = PREVIEWS / "husband"
BG = (60, 44, 40, 255)


def stills():
    imgs = {}
    for name, view in (("husband", "side"), ("husband_front", "front"), ("husband_back", "back")):
        c = Canvas(STILL, STILL)
        DRAW[view](c, pose(**BUILD), STILL_O)
        imgs[view] = c.save(name, OUT)

    # front / side / back sheet
    S, pad = 6, 16
    sheet = Image.new("RGBA", (3 * (STILL * S + pad) + pad, STILL * S + 2 * pad + 88), BG)
    for i, view in enumerate(("side", "front", "back")):
        x = pad + i * (STILL * S + pad)
        sheet.alpha_composite(imgs[view].resize((STILL * S, STILL * S), Image.NEAREST), (x, pad))
        sheet.alpha_composite(imgs[view], (x + STILL * S // 2 - STILL // 2, STILL * S + pad + 8))
    sheet.save(OUT / "husband_sheet.png")

    # him next to her, same ground line, to judge the size difference
    S, pad = 5, 12
    pairs = Image.new("RGBA", (3 * (2 * STILL * S + pad) + pad, STILL * S + 2 * pad), BG)
    for i, view in enumerate(("side", "front", "back")):
        her = Canvas(STILL, STILL)
        DRAW[view](her, pose(), STILL_O)
        x = pad + i * (2 * STILL * S + pad)
        for j, im in enumerate((her.image(), imgs[view])):
            pairs.alpha_composite(im.resize((STILL * S, STILL * S), Image.NEAREST), (x + j * (STILL * S - 40), pad))
    pairs.save(OUT / "with_her.png")


def main():
    stills()
    gen_anims.main(name_prefix="husband", out=ASSETS / "husband", prev=OUT / "anim", build=BUILD,
                   frame=FRAME, origin=ORIGIN, projectile=False)
    print("ok ->", OUT)


if __name__ == "__main__":
    main()
