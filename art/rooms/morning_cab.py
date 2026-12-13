"""The bedroom window looks out on the same skyline as the cab ride."""

import math
import random

from gen_bedroom import INK, PC, draw_front, pose
from gen_husband import BUILD
from PIL import Image, ImageDraw


def skyline():
    sky = Image.new("RGB", (480, 320))
    d = ImageDraw.Draw(sky)
    rnd = random.Random(6)
    colors = ["#74b8dd", "#8ec6e2", "#aacfe5", "#c9d8e3", "#f6d6be", "#ffcd94", "#ffb388"]
    for y in range(216):
        i, mix = divmod(y, 36)
        d.line((0, y, 480, y), colors[i])
        if mix >= 27:
            for x in range((y % 2) * 2, 480, 4):
                if rnd.randrange(9) < mix - 26:
                    d.point((x, y), colors[i + 1])
    for r, col in [(43, "#ffdea9"), (39, "#ffefb0"), (34, "#fff8da")]:
        d.ellipse((349 - r, 100 - r, 349 + r, 100 + r), col)
    for x, y in [(32, 65), (293, 48), (416, 98), (119, 108), (255, 86)]:
        for dx, r in [(0, 6), (11, 11), (20, 8), (33, 5)]:
            d.ellipse((x + dx - r, y - 2 * r, x + dx + r, y), "#fff1de")
        d.rectangle((x - 16, y - 5, x + 51, y), "#ffefda")
        d.line((x - 22, y + 4, x + 26, y + 4), "#ffebd2", 2)
    for x in range(0, 480, 9):
        y = rnd.randint(115, 182)
        d.rectangle((x, y, x + rnd.randint(7, 21), 219), "#cd9a99")
    for x in range(-5, 480, 22):
        h = rnd.randint(37, 100)
        if 126 < x < 216 or 297 < x < 395:
            h -= 22
        y = 205 - h
        d.rectangle((x + 3, y - 6, x + 11, y), "#7b7290")
        d.rectangle((x, y, x + 18, 217), "#746e8e")
        d.rectangle((x + 13, y, x + 18, 217), "#b48e99")
        for wy in range(y + 3, 204, 6):
            for dx in (2, 6, 10, 15):
                d.line((x + dx, wy, x + dx, wy + 2), rnd.choice(["#ffdf9f", "#a59eb6", "#827d99"]))
    # Tapering setbacks, glass ribbons, long asymmetric spire.
    d.line((155, 9, 155, 88), "#45496a")
    for i in range(13):
        w = i * 2 + 1
        y = 37 + i * 10
        x = 155 - w + (-2 if i % 3 == 2 else 0)
        d.rectangle((x, y, 155 + w, 207), "#4a5477")
        d.rectangle((155 + w // 2, y + 1, 155 + w, 207), "#e1b5af")
        for wy in range(y + 3, 207, 4):
            d.line((x + 1, wy, 155 + w - 1, wy), "#8897af")
        d.line((155, y, 155, 207), "#bfcede")
        d.line((x + 1, y + 1, x + 1, 207), "#9faac0")
    for x, y in [(42, 41), (62, 36), (51, 32), (234, 71), (246, 63)]:
        d.line([(x - 4, y - 2), (x, y), (x + 3, y - 3)], "#634761")
    d.rectangle((0, 202, 480, 319), "#46445c")
    for y, col, h in [(206, "#ffce9e", 8), (214, "#996b6e", 4), (218, "#63556b", 66), (287, "#d99d87", 5)]:
        d.rectangle((0, y, 480, y + h), col)
    return sky


def palm():
    im = Image.new("RGBA", (100, 160))
    d = ImageDraw.Draw(im)
    d.polygon([(48, 159), (56, 159), (47, 53), (43, 53)], "#513e57")
    for y in range(64, 160, 6):
        x = 44 + (y - 53) // 12
        d.line((x, y, x + 3, y - 2), "#936164")
    for i in range(10):
        a = math.tau * i / 10
        for j in range(45):
            x = round(45 + j * math.cos(a))
            y = round(52 + j * math.sin(a) + j * j / 94)
            k = round(9 * math.sin(j * math.pi / 45))
            d.line((x, y, x + int(math.cos(a) * k), y + k + (j % 3) * 2), "#2b4856", 2)
            d.point((x, y), "#608076")
    return im


def taxi():
    """A cream cab with a red roof. Wheels and passengers bob with the suspension in-game."""
    im = Image.new("RGBA", (256, 121))
    d = ImageDraw.Draw(im)
    cream, light, shade, red = "#ffe7b7", "#fff6da", "#d3916a", "#d94545"
    d.polygon([(31, 62), (52, 17), (65, 12), (164, 12), (187, 20), (214, 60)], red, INK)
    d.polygon([(40, 57), (56, 22), (166, 22), (184, 27), (205, 57)], "#774c56", INK)
    d.rounded_rectangle((98, 0, 136, 15), 4, "#ffbe40", INK, 2)
    for i, row in enumerate(
        ["11110110010010111", "01001001010010010", "01001111001100010", "01001001010010010", "01001001010010111"]
    ):
        for j, c in enumerate(row):
            if c == "1":
                d.rectangle((101 + j * 2, 3 + i * 2, 102 + j * 2, 4 + i * 2), INK)
    for x, him in [(82, False), (131, True), (169, False)]:
        c = PC(80, 80)
        if x == 169:
            from mouse_rig import draw_side

            draw_side(c, pose(lash=0), 8)
            head = c.image().transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        else:
            draw_front(c, pose(**BUILD, eyes="closed") if him else pose(eyes="sparkle", blush=True), 8)
            head = c.image()
        im.alpha_composite(head, (x - 40, 18 if not him else 23))
        if him:
            d.polygon(
                [(x - 10, 35), (x - 12, 29), (x - 8, 26), (x + 4, 29), (x + 12, 27), (x + 9, 35), (x, 37)],
                "#29253e",
                INK,
            )
            d.line((x - 8, 31, x - 4, 28), "#9db4d3", 2)
            for a in (-13, 8):
                d.line(
                    [(x + a, 52), (x + a + 2, 51), (x + a + 3, 52), (x + a + 4, 51), (x + a + 6, 52)], "#c82b50", 2
                )
                d.line((x + a + 1, 54, x + a + 5, 54), "#e74660")
    d.line((157, 23, 157, 58), INK, 6)
    d.line((157, 23, 157, 58), red, 3)
    d.polygon([(166, 24), (183, 26), (208, 57), (199, 57)], "#a7d7e0", INK)
    d.line((46, 25, 184, 25), INK, 1)
    d.polygon(
        [(4, 86), (8, 65), (36, 56), (211, 56), (244, 66), (253, 87), (252, 99), (233, 104), (23, 104), (3, 98)],
        cream,
        INK,
        2,
    )
    d.line([(9, 67), (38, 59), (210, 59), (242, 68)], light, 3)
    d.rectangle((6, 91, 250, 98), shade)
    d.rectangle((4, 97, 251, 102), INK)
    for x in range(16, 236, 5):
        y = 70 + (x // 5 % 2) * 5
        d.rectangle((x, y, x + 4, y + 4), "#433349")
    for x in (62, 155, 209):
        d.line((x, 58, x, 93), shade)
    for x in (71, 163):
        d.rounded_rectangle((x, 62, x + 10, 65), 1, shade, INK)
    d.rounded_rectangle((126, 69, 150, 85), 6, red, INK)
    d.polygon([(130, 81), (136, 73), (145, 73), (141, 76), (137, 76), (142, 81)], light)
    d.rounded_rectangle((8, 70, 15, 81), 2, red, INK)
    d.rounded_rectangle((235, 71, 249, 78), 2, "#fffab7", INK)
    for x in (0, 238):
        d.rounded_rectangle((x, 89, x + 17, 97), 2, "#aaa1ac", INK)
        d.line((x + 2, 91, x + 15, 91), light)
    for x in (48, 207):
        for r, col in [(22, INK), (19, "#373042"), (13, INK), (11, "#a5a5bc"), (7, "#635c79"), (4, light)]:
            d.ellipse((x - r, 98 - r, x + r, 98 + r), col)
    return im
