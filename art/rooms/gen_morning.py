"""Chapter 3. A cutaway of the flat. The mirror covers the left side during his routine."""

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "husband"))
from gen_bedroom import (
    ASSETS,
    BRASS,
    CREAM,
    CREAM_SH,
    INK,
    PREVIEWS,
    QUILT,
    RED,
    WD,
    draw_bed,
    draw_door,
    draw_door_open,
    draw_doormat,
    draw_dresser,
    draw_floor,
    draw_plant,
    draw_rug,
    draw_side_walls,
    draw_top_wall,
    paste_canvas,
    quilt_px,
)
from gen_kitchen import draw_sink, draw_stove, draw_wall_clock
from morning_cab import palm, skyline, taxi

ROOM = ASSETS / "rooms" / "morning"
PREV = PREVIEWS / "rooms"
WHITE, YELLOW, TEAL, MINT = "#fff9e9", "#ffce53", "#347476", "#86d6bb"


def tile(w, h):
    im = Image.new("RGBA", (w, h))
    return im, ImageDraw.Draw(im)


def board():
    im, d = tile(94, 50)
    for x, end in ((17, 76), (76, 17)):
        d.line((x, 11, end, 48), INK, 4)
        d.line((x, 11, end, 48), "#afafc2", 2)
        d.line((x - 5, 48, x + 5, 48), INK, 2)
    d.rounded_rectangle((0, 0, 93, 14), 7, TEAL, INK)
    d.rounded_rectangle((2, 1, 91, 9), 4, MINT)
    for x in range(7, 87, 6):
        d.line((x, 3, x + 3, 6), WHITE)
    return im


def laundry(folded=False):
    im, d = tile(62, 40)
    for i, c in enumerate(("#8baae4", "#ea7491", WHITE)):
        if folded:
            y = 29 - i * 7
            d.rounded_rectangle((12, y, 51, y + 8), 3, c, INK)
            d.line((18, y + 5, 47, y + 5), CREAM_SH)
        else:
            x, y = ((2, 21), (28, 17), (12, 8))[i]
            d.polygon(
                [
                    (x, y + 12),
                    (x + 3, y + 3),
                    (x + 13, y + 1),
                    (x + 15, y + 5),
                    (x + 19, y),
                    (x + 30, y + 4),
                    (x + 33, y + 12),
                    (x + 26, y + 11),
                    (x + 26, y + 18),
                    (x + 5, y + 16),
                    (x + 6, y + 10),
                ],
                c,
                INK,
            )
            d.line([(x + 8, y + 10), (x + 13, y + 13), (x + 17, y + 9)], "#958599")
    return im


def ironing():
    im, d = tile(91, 35)
    d.polygon(
        [
            (7, 14),
            (20, 5),
            (32, 4),
            (38, 9),
            (46, 4),
            (61, 7),
            (68, 15),
            (57, 20),
            (54, 16),
            (54, 34),
            (21, 34),
            (21, 17),
            (17, 19),
        ],
        WHITE,
        INK,
    )
    d.line([(30, 5), (34, 13), (38, 9), (43, 13), (47, 5)], "#867b99")
    d.line((38, 11, 38, 33), CREAM_SH)
    for y in (16, 22, 28):
        d.point((40, y), INK)
        d.line((22, y, 31, y + 3), CREAM_SH)
    return im


def iron():
    im, d = tile(26, 17)
    d.rounded_rectangle((8, 1, 23, 12), 3, RED, INK)
    d.rectangle((11, 4, 19, 7), "#f8d9c1", INK)
    d.polygon([(1, 13), (8, 7), (23, 7), (24, 15), (0, 15)], "#db474e", INK)
    d.line((2, 13, 23, 13), "#c4dcdf", 2)
    d.line((11, 9, 17, 9), WHITE)
    return im


def breakfast(packed=False):
    im, d = tile(62, 24)
    for x, c in [(15, "#de766c"), (45, "#58ad9b")]:
        if packed:
            d.rounded_rectangle((x - 11, 8, x + 11, 19), 3, c, INK)
            d.rounded_rectangle((x - 12, 5, x + 12, 11), 2, CREAM, INK)
            d.rectangle((x - 3, 9, x + 3, 13), BRASS, INK)
            d.line((x - 9, 7, x + 6, 7), WHITE)
        else:
            d.ellipse((x - 11, 8, x + 11, 19), "#635469", INK)
            d.ellipse((x - 11, 6, x + 11, 16), "#39313b", INK)
            d.line((x + 8, 9, x + 14, 5), INK, 3)
            d.ellipse((x - 8, 7, x + 7, 14), WHITE)
            d.ellipse((x - 3, 7, x + 3, 12), YELLOW, "#d89332")
            d.point((x - 1, 8), WHITE)
    return im


def duvet():
    im, d = tile(104, 98)
    d.polygon([(6, 40), (38, 37), (56, 55), (86, 40), (96, 42), (96, 91), (7, 91)], CREAM_SH, INK)
    d.polygon([(10, 54), (38, 48), (54, 66), (89, 48), (96, 54), (96, 90), (9, 90)], CREAM)
    for x, y, rot in [(3, 24, 11), (50, 31, -21)]:
        pillow, p = tile(46, 24)
        p.rounded_rectangle((1, 1, 44, 22), 6, WHITE, INK)
        p.line([(6, 5), (10, 9), (11, 8)], CREAM_SH)
        p.line([(42, 16), (35, 15), (31, 16)], CREAM_SH)
        im.alpha_composite(pillow.rotate(rot, expand=True), (x, y))
    # Rumpled checkered quilt drooping off one corner, a strip of sheet still showing.
    for x in range(3, 101):
        fold = round(4 * math.sin(x / 7) + 2 * math.sin(x / 3))
        top = 58 + round(x * 0.24) + fold
        for y in range(top, 98):
            col = quilt_px(x + (y - top) // 3, y - fold)
            if y == top or x in (3, 100):
                col = INK
            elif y < top + 5:
                col = WHITE if y < top + 3 else CREAM_SH
            d.point((x, y), col)
    return im


def blossoms():
    im, d = tile(36, 34)
    for x, y in [(10, 14), (23, 7), (26, 24)]:
        for dx, dy in [(-3, 0), (3, 0), (0, 3), (0, -3)]:
            d.ellipse((x + dx - 3, y + dy - 3, x + dx + 3, y + dy + 3), "#ff86a7", "#a7436a")
        d.ellipse((x - 2, y - 2, x + 2, y + 2), YELLOW)
    return im


def tracks():
    im, d = tile(114, 73)
    for x, y in [(8, 62), (27, 64), (30, 40), (49, 43), (70, 20), (90, 29), (103, 10)]:
        for dx, dy, r in [(0, 0, 4), (-5, -4, 1), (0, -6, 2), (5, -5, 1)]:
            d.ellipse((x + dx - r, y + dy - r, x + dx + r, y + dy + r), "#815037")
    return im


def background(sky):
    im = Image.new("RGB", (480, 320))
    draw_floor(im)
    draw_top_wall(im)
    draw_side_walls(im)
    d = ImageDraw.Draw(im)
    # Wide window, linen curtains, the skyline at sunrise.
    d.rectangle((95, 3, 239, 54), WD["md"], INK, 2)
    im.paste(sky.crop((0, 0, 480, 208)).resize((136, 45), Image.NEAREST), (99, 6))
    for x in (105, 166, 225):
        d.line((x, 5, x, 51), WD["dk"], 3)
        d.line((x, 5, x, 51), WD["hi"])
    for x in (95, 224):
        d.rectangle((x, 5, x + 15, 52), QUILT[0], INK)
        for dx in range(3, 15, 4):
            d.line((x + dx, 6, x + dx, 51), "#803735")
        d.rectangle((x, 31, x + 15, 35), BRASS, INK)
    d.rectangle((93, 51, 241, 55), WD["lt"], INK)
    paste_canvas(im, draw_wall_clock(), 370, 2)
    paste_canvas(im, draw_door(), 416, 2)
    d.rectangle((428, 20, 450, 30), YELLOW, INK)
    for x in range(430, 449, 4):
        d.rectangle((x, 22, x + 1, 24), INK)
        d.rectangle((x + 2, 25, x + 3, 27), INK)
    paste_canvas(im, draw_doormat(), 416, 66)
    paste_canvas(im, draw_rug(), 39, 149)
    shade, sd = tile(480, 320)
    sd.polygon([(98, 65), (226, 65), (104, 245), (16, 245), (16, 190)], (255, 231, 167, 44))
    for x, y, w in [(22, 87, 59), (117, 110, 80), (244, 137, 104), (350, 94, 63), (373, 210, 78), (249, 235, 33)]:
        sd.ellipse((x, y - 8, x + w, y + 5), (54, 22, 22, 86))
    im.paste(shade, (0, 0), shade)
    return im


def main():
    ROOM.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    sky = skyline()
    bg = background(sky)

    def save(name, im):
        im.save(ROOM / (name + ".png"))
        return name + ".png"

    data = {
        "background": save("morning_bg", bg),
        "floor": [16, 64, 464, 304],
        "surfaces": {"rug": [139, 189, 97, 37]},
        "props": [],
        "overlays": {},
        "decor": {},
        "fx": {},
        "spots": {"exit": [406, 64, 462, 110]},
        "hint": "A  get ready       R  restart       Esc  menu",
    }
    sink = draw_sink().image()
    d = ImageDraw.Draw(sink)
    d.rectangle((53, 4, 66, 12), TEAL, INK)
    d.rectangle((52, 2, 67, 6), YELLOW, INK)
    for name, im, pos, solid in [
        ("dresser", draw_dresser().image(), (22, 4), (23, 64, 81, 88)),
        ("sink", sink, (117, 55), (117, 64, 197, 111)),
        ("bed", draw_bed().image(), (244, 4), (245, 64, 347, 138)),
        ("stove", draw_stove().image(), (350, 28), (350, 64, 412, 94)),
        ("board", board(), (363, 162), (370, 192, 449, 211)),
        ("plant", draw_plant().image(), (245, 174), (250, 224, 276, 236)),
    ]:
        data["props"].append(
            {"name": name, "image": save("prop_" + name, im), "pos": pos, "solid": solid, "base": solid[3]}
        )
        bg.paste(im, pos, im)
    for name, im, pos, attach in [
        ("duvet", duvet(), (244, 4), "bed"),
        ("pan", breakfast(), (350, 32), "stove"),
        ("packed", breakfast(True), (350, 32), "stove"),
        ("shirt", ironing(), (363, 153), "board"),
        ("iron", iron(), (426, 151), "board"),
        ("folded", laundry(True), (362, 135), "board"),
        ("flowers", blossoms(), (245, 167), "plant"),
        ("laundry", laundry(), (279, 183), None),
        ("prints", tracks(), (325, 98), None),
        ("open", draw_door_open().image(), (416, 2), None),
    ]:
        layer = {"frames": [save(name, im)], "pos": pos}
        if attach:
            layer["attach"] = attach
        data["overlays" if attach else "decor"][name] = layer
        if name in ("packed", "iron", "folded", "flowers"):
            bg.paste(im, pos, im)
    for name, im in [("skyline", sky), ("taxi", taxi()), ("palm", palm())]:
        data["fx"][name] = save(name, im)
    (ROOM / "morning.json").write_text(json.dumps(data, indent=2))
    bg.save(PREV / "morning.png")


if __name__ == "__main__":
    main()
