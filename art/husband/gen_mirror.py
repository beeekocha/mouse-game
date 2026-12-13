"""Chapter 3 quiff for the playable mouse. The close-up atlas is separate original artwork."""

import sys
from pathlib import Path

from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mouse"))
from gen_anims import ANIMS, VIEWS, pose_for, strip
from gen_husband import BUILD, FRAME, ORIGIN
from mouse_rig import DRAW, _body_xf
from pixkit import ASSETS, PALETTE, Canvas

OUT = ASSETS / "husband"
K, WHITE = PALETTE["K"], PALETTE["W"]
HAIR, LOCK, GLEAM = "#262036", "#464266", "#8b9ebd"


def draw_quiff(im, view, p):
    side = view == "side"
    xf = _body_xf(p, 36, 61, ORIGIN) if side else _body_xf(p, 31.5, 62, ORIGIN)
    x, y = map(round, xf.fwd(32, 7 if side else 9))
    d = ImageDraw.Draw(im)

    def path(points, color, edge=None):
        d.polygon([(x + a, y + b) for a, b in points], color, edge)

    if side:
        path(
            [
                (-10, 2),
                (-11, -4),
                (-9, -8),
                (-4, -9),
                (9, -6),
                (16, -8),
                (13, -4),
                (17, -4),
                (13, 0),
                (5, 2),
                (2, 0),
                (-4, 0),
                (-6, 3),
            ],
            HAIR,
            K,
        )
        path([(-9, -2), (-8, -6), (-5, -7), (5, -5), (13, -6), (6, -4), (-5, -4)], LOCK)
    else:
        path(
            [
                (-9, 4),
                (-11, -3),
                (-9, -8),
                (-4, -9),
                (8, -7),
                (12, -9),
                (10, -5),
                (13, -6),
                (9, 0),
                (8, 4),
                (5, 1),
                (0, 3),
                (-6, 1),
            ],
            HAIR,
            K,
        )
        path([(-9, -1), (-8, -6), (-4, -7), (8, -5), (0, -4), (-6, -4)], LOCK)
    d.line((x - 7, y - 4, x - 4, y - 7), GLEAM, 2)
    d.line((x - 4, y - 4, x - 2, y - 6), WHITE)


def worn_out(im, p, opened, lipstick, smile):
    """A tongue that hangs further out on the exhale, plus two little cheek prints."""
    xf = _body_xf(p, 31.5, 62, ORIGIN)
    x, y = map(round, xf.fwd(31.5, 27.5))
    d = ImageDraw.Draw(im)
    if lipstick:
        for a, b in [(-14, 3), (10, 1), (-7, -13)]:
            d.line(
                [
                    (x + a, y + b),
                    (x + a + 2, y + b - 1),
                    (x + a + 3, y + b),
                    (x + a + 4, y + b - 1),
                    (x + a + 6, y + b),
                ],
                "#bd294d",
                2,
            )
            d.line((x + a + 1, y + b + 2, x + a + 5, y + b + 2), "#e74660")
    if smile:
        d.arc((x - 10, y + 1, x + 10, y + 10), 0, 180, K, 2)
        return
    y += 6
    d.ellipse((x - 6, y - 1, x + 6, y + 7), "#54233b", K)
    d.rectangle((x - 3, y, x + 2, y + 2), WHITE)
    d.line((x, y, x, y + 2), K)
    bottom = y + 10 + opened * 4
    d.rounded_rectangle((x, y + 4, x + 7, bottom), 3, "#f47b92", K)
    d.line((x + 3, y + 5, x + 3, bottom - 3), "#b0425d")
    d.point((x + 5, bottom - 2), "#ffc0bb")


def pucker(im, p, offset):
    d = ImageDraw.Draw(im)
    x, y = map(round, _body_xf(p, 36, 61, offset).fwd(7, 20.5))
    x += 3
    for dy in (5, 8):
        d.ellipse((x - 6, y + dy, x + 3, y + dy + 4), "#ec466d", K)
    d.line((x - 4, y + 6, x - 2, y + 6), "#ffdac8")


def cheer():
    """Lisa gets jazz hands for exactly this occasion."""
    frames = []
    for i in range(6):
        kiss = i >= 4
        view = "side" if kiss else "front"
        p = pose_for(
            view,
            {
                "eyes": "closed" if kiss else "sparkle" if i < 2 else "wink",
                "blush": True,
                "lean": 2 if i % 2 else -2,
                "sx": 1.1 if i % 2 else 1.02,
                "sy": 0.87 if i % 2 else 0.96,
                "tail": (3, -14),
                "tail_lift": 7,
                "foot_l": (-2, -2),
                "foot_r": (2, 0),
            },
        )
        c = Canvas(80, 80)
        DRAW[view](c, p, 8)
        im = c.image()
        d = ImageDraw.Draw(im)
        if kiss:
            pucker(im, p, 8)
        else:
            for side in (-1, 1):
                x = 40 + side * 26
                y = 40 + side * (5 if i % 2 else -5)
                for w, ink in ((5, K), (3, "#ffb7ae")):
                    d.line((x - side * 9, 52, x, y + 2), ink, w)
                    for j in (-3, -1, 1, 3):
                        d.line((x, y, x + 2 * j, y - 8 + abs(j)), ink, w)
                d.ellipse((x - 4, y - 3, x + 4, y + 3), "#ffb7ae")
                d.line((x + side * 8, y - 5, x + side * 12, y - 8), "#ffffba", 2)
                d.line((x + side * 9, y, x + side * 12, y), "#ffffba", 2)
        frames.append(im)
    strip(frames).save(ASSETS / "mouse" / "morning_cheer.png")

    # He has exactly enough energy to reciprocate once.
    p = pose_for("side", {"eyes": "closed", "blush": True, "sy": 0.85, "sx": 1.05, "tail": (-3, -6)}, BUILD)
    c = Canvas(FRAME, FRAME)
    DRAW["side"](c, p, ORIGIN)
    im = c.image()
    draw_quiff(im, "side", p)
    pucker(im, p, ORIGIN)
    x, y = map(round, _body_xf(p, 36, 61, ORIGIN).fwd(25, 27))
    d = ImageDraw.Draw(im)
    d.line([(x, y), (x + 2, y - 1), (x + 4, y), (x + 6, y - 1), (x + 8, y)], "#c82b50", 2)
    d.line((x + 1, y + 2, x + 6, y + 2), "#e74660")
    im.save(OUT / "slick_kiss.png")


def dressed():
    """Render the quiff at the right angle and height for each gait and jump pose."""
    moves = {name: ANIMS[name][0] for name in ("idle", "walk", "run", "sneak", "jump", "fart")}
    breath = [
        (250, {"eyes": "squeeze", "sweat": True, "sx": 1.12, "sy": 0.76, "tail": (-2, 7)}),
        (340, {"eyes": "closed", "sweat": True, "sx": 1.06, "sy": 0.84, "nose": 1, "tail": (2, 5)}),
    ]
    moves.update(
        pant=breath,
        spent=breath,
        bliss=[
            (180, {"eyes": "closed", "blush": True, "sx": 1.06, "sy": 0.87, "tail": (2, -3)}),
            (180, {"eyes": "closed", "blush": True, "sx": 1.09, "sy": 0.84, "tail": (0, -6)}),
        ],
        shuffle=[
            (300, {"eyes": "squeeze", "sx": 1.08, "sy": 0.86, "sweat": True, "lean": -3, "foot_r": (5, -7)}),
            (320, {"eyes": "closed", "sx": 1.06, "sy": 0.9, "lean": 3, "foot_l": (-4, -4)}),
        ],
        ball=[
            (
                180,
                {
                    "eyes": "closed",
                    "sx": 1.06,
                    "sy": 0.75,
                    "foot_l": (4, -6),
                    "foot_r": (-4, -6),
                    "tail": (-10, -12),
                },
            )
        ],
    )
    for anim, poses in moves.items():
        frames = []
        for view in VIEWS if anim in ANIMS else ("front",):
            for i, (_, kw) in enumerate(poses):
                p = pose_for(view, kw, BUILD)
                c = Canvas(FRAME, FRAME)
                DRAW[view](c, p, ORIGIN)
                im = c.image()
                draw_quiff(im, view, p)
                if anim not in ANIMS:
                    worn_out(im, p, int(i == 0 and anim != "ball"), anim != "pant", anim == "bliss")
                frames.append(im)
        strip(frames).save(OUT / f"slick_{anim}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    dressed()
    cheer()
