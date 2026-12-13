"""Side-by-side: your drawings vs the sprite.  python art/compare.py"""
from PIL import Image
from pathlib import Path
here = Path(__file__).parent
memes = here.parent.parent / "memes"
a = Image.open(memes / "stonk-up.png").convert("RGBA")
b = Image.open(memes / "work-mouse.png").convert("RGBA")
m = Image.open(here / "out" / "mouse.png")
h = 420
a = a.resize((int(a.width*h/a.height), h)); b = b.resize((int(b.width*h/b.height), h))
spr = m.resize((h, h), Image.NEAREST)
sheet = Image.new("RGBA", (a.width + b.width + h + 40 + 140, h + 20), (245, 245, 245, 255))
x = 10
for im in (a, b):
    sheet.alpha_composite(im, (x, 10)); x += im.width + 10
bg = Image.new("RGBA", (h, h), (60, 44, 40, 255)); bg.alpha_composite(spr)
sheet.alpha_composite(bg, (x, 10)); x += h + 10
sheet.alpha_composite(m, (x, 10)); sheet.alpha_composite(m.resize((128, 128), Image.NEAREST), (x, 90))
sheet.save(here / "out" / "compare.png")
