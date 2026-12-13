"""All mouse views on one sheet.  python art/sheet.py  ->  art/out/mouse_sheet.png"""
from pathlib import Path
from PIL import Image
out = Path(__file__).parent / "out"
views = ["mouse", "mouse_front", "mouse_back"]
S, pad = 6, 16
imgs = [Image.open(out / f"{v}.png") for v in views]
sheet = Image.new("RGBA", (len(imgs) * (64 * S + pad) + pad, 64 * S + 2 * pad + 80), (60, 44, 40, 255))
for i, im in enumerate(imgs):
    x = pad + i * (64 * S + pad)
    sheet.alpha_composite(im.resize((64 * S, 64 * S), Image.NEAREST), (x, pad))
    sheet.alpha_composite(im, (x + 64 * S // 2 - 32, 64 * S + pad + 8))   # 1x actual size
sheet.save(out / "mouse_sheet.png")
