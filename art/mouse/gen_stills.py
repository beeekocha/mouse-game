"""
Mouse still sprites: side (faces left), front and back, 64x64, plus all three on one sheet.
The drawing itself lives in mouse_rig.py, so stills and animations never drift apart.

Run:  python art/mouse/gen_stills.py
Out:  previews/mouse/  mouse.png, mouse_front.png, mouse_back.png (+ _x8 enlarged, .txt pixel maps),
                       mouse_sheet.png (all views side by side)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # art/ -> pixkit
from PIL import Image

from pixkit import Canvas, PREVIEWS
from mouse_rig import draw_side, draw_front, draw_back

OUT = PREVIEWS / "mouse"


def main():
    imgs = []
    for name, draw in (("mouse", draw_side), ("mouse_front", draw_front), ("mouse_back", draw_back)):
        c = Canvas(64, 64)
        draw(c)
        imgs.append(c.save(name, OUT))

    S, pad = 6, 16
    sheet = Image.new("RGBA", (len(imgs) * (64 * S + pad) + pad, 64 * S + 2 * pad + 80), (60, 44, 40, 255))
    for i, im in enumerate(imgs):
        x = pad + i * (64 * S + pad)
        sheet.alpha_composite(im.resize((64 * S, 64 * S), Image.NEAREST), (x, pad))
        sheet.alpha_composite(im, (x + 64 * S // 2 - 32, 64 * S + pad + 8))   # 1x actual size
    sheet.save(OUT / "mouse_sheet.png")
    print("ok ->", OUT)


if __name__ == "__main__":
    main()
