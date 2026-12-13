"""
Small effects, same pixel style as the mouse (1px ink, light from the top-left).

  fart_puff    the big double-jump fart cloud: pops out, billows up lumpy, breaks apart into
               little clouds with wavy stink lines rising off them, fades to wisps
  fart_trail   small puffs she leaves behind while she rockets up

Run:  python art/fx/gen_fx.py
Out:  assets/fx/<name>.png (strips, left->right) + fx.json (frame size, frame times, origin)
      previews/fx/<name>.gif + <name>_x6.png
"""
import json
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # art/ -> pixkit
from PIL import Image

from pixkit import Canvas, PALETTE, ASSETS, PREVIEWS

OUT = ASSETS / "fx"
PREV = PREVIEWS / "fx"

PALETTE.update({
    "F": (190, 206, 104),    # fart green
    "f": (140, 160, 72),     # shade
    "h": (228, 238, 160),    # highlight
    "b": (122, 120, 58),     # murky specks
    "d": (120, 140, 70),     # wisp / stink line (no outline)
})


def cloud(w, h, circles, inked=True, specks=0, stink=(), seed=0):
    """circles: (cx, cy, r); stink: list of (x, y_bottom, length, phase) wavy lines rising"""
    rnd = random.Random(seed)
    c = Canvas(w, h)
    m = set()
    for cx, cy, r in circles:
        m |= c.ellipse(cx, cy, r, r * .82)
    if inked:
        c.blob(m, "F", "f", depth=2)
        for cx, cy, r in circles:                                     # each lump gets its own top-left shine
            if r >= 3.5:
                c.paint(c.ellipse(cx - r * .38, cy - r * .38, r * .32, r * .24) & m, "h")
        inner = [p for p in m if all((p[0] + dx, p[1] + dy) in m for dx in (-2, 2) for dy in (-2, 2))]
        for p in rnd.sample(inner, min(specks, len(inner))):
            c.paint({p}, "b")
    else:
        c.paint(m, "d")
    for x, yb, length, ph in stink:                                    # ~ wavy stink lines
        wave = [0, 1, 1, 0, -1, -1]
        c.paint({(x + wave[(i + ph) % 6], yb - i) for i in range(length)}, "d")
    return c.image()


# big cloud: (circles, inked, specks, stink lines), frame times
FART = [
    ([(20, 20, 3.5)], True, 0, ()),
    ([(18, 20, 5.5), (23, 18, 5), (21, 23, 4.5)], True, 2, ()),
    ([(15, 20, 7), (24, 16, 7), (26, 23, 6), (18, 25, 5.5), (10, 23, 4)], True, 5, ()),
    ([(13, 19, 7.5), (24, 14, 7.5), (29, 22, 6.5), (19, 26, 6), (8, 24, 4.5), (31, 13, 4)], True, 8,
     [(14, 10, 5, 0), (26, 5, 5, 2)]),
    ([(11, 18, 6.5), (25, 12, 7), (31, 22, 6), (19, 27, 5.5), (6, 25, 4), (34, 12, 3.5), (18, 18, 4)], True, 7,
     [(12, 9, 7, 1), (25, 3, 6, 3), (33, 13, 5, 0)]),
    ([(8, 17, 5), (25, 10, 5.5), (33, 22, 4.5), (18, 28, 4.5), (4, 26, 3), (36, 11, 2.5)], True, 4,
     [(9, 9, 6, 2), (24, 2, 6, 4), (34, 15, 6, 1)]),
    ([(6, 16, 2.5), (25, 9, 3), (35, 22, 2.5), (18, 30, 2), (2, 27, 1.5)], False, 0,
     [(8, 11, 4, 3), (34, 17, 4, 2)]),
]
FART_MS = [50, 60, 80, 110, 130, 150, 170]
FART_SIZE = (40, 34)
FART_ORIGIN = (20, 20)

TRAIL = [
    ([(8, 8, 2.5)], True, 0, ()),
    ([(7, 8, 3.5), (10, 7, 3)], True, 1, ()),
    ([(6, 8, 3.5), (11, 6, 3.5), (9, 10, 3)], True, 2, ()),
    ([(5, 8, 2.5), (12, 5, 2.5), (9, 11, 2)], True, 0, ()),
    ([(4, 8, 1.5), (12, 4, 1.5), (9, 12, 1.2)], False, 0, ()),
]
TRAIL_MS = [50, 70, 90, 110, 120]
TRAIL_SIZE = (16, 16)
TRAIL_ORIGIN = (8, 8)


def build(name, spec, size, ms, origin, meta):
    w, h = size
    frames = [cloud(w, h, circ, ink, sp, st, seed=i) for i, (circ, ink, sp, st) in enumerate(spec)]
    strip = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        strip.alpha_composite(f, (i * w, 0))
    strip.save(OUT / f"{name}.png")
    meta[name] = {"file": f"{name}.png", "frame_size": [w, h], "frames": len(frames), "durations_ms": ms,
                  "origin": list(origin), "note": "origin = where it comes out (put it at her butt)"}
    big = []
    for f in frames:
        b = Image.new("RGBA", (w * 6, h * 6), (60, 44, 40, 255))
        b.alpha_composite(f.resize((w * 6, h * 6), Image.NEAREST))
        big.append(b)
    big[0].save(PREV / f"{name}.gif", save_all=True, append_images=big[1:], duration=ms, loop=0, disposal=2)
    sheet = Image.new("RGBA", strip.size, (60, 44, 40, 255))
    sheet.alpha_composite(strip)
    sheet.resize((strip.width * 6, h * 6), Image.NEAREST).save(PREV / f"{name}_x6.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    meta = {}
    build("fart_puff", FART, FART_SIZE, FART_MS, FART_ORIGIN, meta)
    build("fart_trail", TRAIL, TRAIL_SIZE, TRAIL_MS, TRAIL_ORIGIN, meta)
    (OUT / "fx.json").write_text(json.dumps(meta, indent=2))
    print("ok ->", OUT)


if __name__ == "__main__":
    main()
