"""
Level 2 - the kitchen (top-down 3/4 view, same pixel style and helpers as the bedroom).
She runs in here to make him KARAK (strong tea boiled with milk, cardamom and sugar).
He follows her in (through the door - not by opening it).

Writes to assets/rooms/kitchen/ (loaded by the game):
  kitchen_bg.png        480x320 background: walls, checkered tile floor, mat, window, clock... (never covers anyone)
  prop_<name>.png       furniture sprites, drawn in depth order with the mice
  overlays              brass mortar + pestle (pounding cardamom), running tap, the karak pan on the stove
                        (empty / water / tea boiling / milk boiling / ready, foaming up), burner flame,
                        the door (open / shut / smashed in)
  item_* / fx_*         carried things (glass of karak, milk bottle), the glass on the floor (full -> empty),
                        cheese crumb
  kitchen.json          where every prop goes + its solid footprint + the spots the level script uses
and to previews/rooms/:
  kitchen.png (+ _x2)   the room with everything in place

Run:  python art/rooms/gen_kitchen.py
"""
import json
import math
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))              # art/ -> pixkit
sys.path.insert(0, str(Path(__file__).resolve().parent))                  # gen_bedroom (shared helpers)

from PIL import Image, ImageDraw

from pixkit import ASSETS, PREVIEWS
from gen_bedroom import (PC, R, face, sprite, darker, paste_canvas, tint, draw_key, KEY_E, light_shape,
                         INK, WD, BRASS, BRASS_SH, BRASS_HI, CREAM, CREAM_SH, CREAM_HI, RED, RED_SH, RED_HI,
                         BLUE, BLUE_SH, BLUE_HI, GREEN, GREEN_SH, GLASS, GLASS_SH, GLASS_HI, SILVER, SILVER_SH,
                         SILVER_HI, CH_TOP, CH_SIDE, CH_SH, CH_HOLE, CH_RIND, LEAF, LEAF_SH, LEAF_HI, TERRA,
                         TERRA_SH, TERRA_HI, SKY, SUN, QUILT, SWALL, SWALL_HI, SWALL_SEAM, BEAM, BEAM_HI)

ROOM = ASSETS / "rooms" / "kitchen"
PREV = PREVIEWS / "rooms"
W, H = 480, 320
SIDE, TOP, BOTTOM = 16, 64, 304

# ------------------------------------------------------------------------------- colours
TILE_A, TILE_B, GROUT = (236, 224, 196), (164, 184, 146), (196, 184, 158)
TILE_A_SH, TILE_B_SH = (222, 208, 178), (150, 170, 132)
PAINT, PAINT_SH = (238, 212, 142), (220, 192, 122)                    # butter-yellow wall
SPLASH, SPLASH_SH, SPLASH_HI = (226, 236, 240), (186, 204, 214), (250, 252, 252)
SPLASH_BLUE = (120, 160, 200)
ENAMEL, ENAMEL_SH, ENAMEL_HI = (240, 238, 230), (198, 196, 190), (255, 255, 250)
MINT, MINT_SH, MINT_HI, MINT_DK = (172, 214, 196), (132, 178, 160), (206, 236, 222), (104, 150, 134)
STEEL, STEEL_SH, STEEL_HI, STEEL_DK = (178, 186, 196), (138, 146, 158), (222, 228, 236), (96, 102, 114)
BLACK, BLACK_HI = (44, 40, 44), (84, 80, 86)
TEA, TEA_SH, TEA_HI = (150, 64, 36), (108, 42, 22), (186, 96, 58)          # strong black tea
KARAK, KARAK_SH, FOAM = (206, 148, 92), (168, 110, 64), (244, 228, 202)    # ...boiled up with milk
CARDAMOM, CARDAMOM_SH = (156, 182, 100), (106, 136, 64)
MILK, MILK_SH = (250, 250, 244), (216, 216, 208)
FLAME, FLAME_HI = (96, 140, 255), (190, 220, 255)
WATER, WATER_HI = (150, 205, 246), (226, 244, 255)
CLOTH_A, CLOTH_B = (240, 236, 228), (214, 86, 78)


def solid_box(c, x0, y_top, x1, y_front, y_base, top, top_hi, top_sh, front, front_sh, front_hi=None):
    """a counter / box seen from the front-top: top surface [y_top, y_front), front face [y_front, y_base)"""
    face(c, x0, y_front - 1, x1, y_base, front, hi=front_hi, sh=front_sh)
    face(c, x0, y_top, x1, y_front + 1, top, hi=top_hi, sh=top_sh)


# =============================================================================== PROPS
def draw_fridge():
    """a rounded retro mint fridge: freezer + fridge door, chrome handles, magnets and a drawing"""
    c = PC(50, 94)
    body = c.poly([(2, 12), (6, 2), (44, 2), (48, 12), (48, 92), (2, 92)], smooth=1)
    c.blob(body, MINT, MINT_SH, depth=2)
    c.paint({(x, y) for x, y in body if y < 14}, MINT_HI)                 # rounded top catches the light
    c.paint({(x, y) for x, y in body if 3 <= x <= 4 and 14 <= y <= 88}, MINT_HI)
    c.paint(R(3, 34, 47, 35), MINT_DK)                                     # door split
    c.paint(R(3, 35, 47, 36), MINT_HI)
    for y0, y1 in ((18, 30), (42, 66)):                                    # chrome handles
        face(c, 40, y0, 44, y1, STEEL, hi=STEEL_HI, sh=STEEL_SH)
    face(c, 4, 88, 46, 94, BLACK, hi=BLACK_HI)                             # kick plate
    # magnets: a cheese, a heart, a little drawing of two mice
    sprite(c, 10, 40, [".KKKK.",
                       "KyyyyK",
                       "KyoyyK",
                       "KyyyoK",
                       ".KKKK."], {"K": "K", "y": CH_TOP, "o": CH_HOLE})
    sprite(c, 22, 20, [".KK.KK.",
                       "KrrKrrK",
                       "KrrrrrK",
                       ".KrrrK.",
                       "..KrK..",
                       "...K..."], {"K": "K", "r": RED})
    face(c, 12, 50, 34, 72, (252, 250, 244), sh=(220, 216, 208))           # kid's drawing
    for cx in (19, 27):                                                    # two grey blobs with ears
        c.paint(c.ellipse(cx, 63, 3.5, 4), (150, 150, 156))
        c.paint({(cx - 2, 58), (cx + 2, 58)}, (150, 150, 156))
        c.paint({(cx - 1, 62), (cx + 1, 62)}, "K")
    c.paint({(23, 56), (22, 55), (24, 55)}, RED)                           # a heart between them
    c.paint(R(14, 69, 33, 70), LEAF)
    face(c, 21, 47, 25, 51, RED, sh=RED_SH)                                # magnet holding it
    return c


def draw_counter_grinder():
    """wooden counter cabinet; a tin of loose tea + a sugar jar on top (the mortar itself is an overlay)"""
    c = PC(66, 56)
    solid_box(c, 0, 0, 66, 16, 54, WD["lt"], WD["hi"], WD["md"], WD["md"], WD["dk"])
    c.paint(R(1, 1, 65, 3), (214, 168, 120))                               # butcher-block top edge
    for x in range(8, 66, 11):
        c.paint(R(x, 3, x + 1, 15), WD["md"])
    for x0 in (4, 34):                                                     # two cupboard doors
        face(c, x0, 20, x0 + 28, 50, WD["lt"], hi=WD["hi"], sh=WD["md"])
        face(c, x0 + 4, 24, x0 + 24, 46, WD["md"], sh=WD["dk"])
        kx = x0 + 23 if x0 == 4 else x0 + 3
        c.paint(R(kx, 33, kx + 2, 37), BRASS)
        c.paint({(kx, 33)}, BRASS_HI)
    face(c, 2, 52, 64, 56, WD["dk"])                                       # toe kick
    # tin of loose black tea (red, gold bands, a tea leaf on the front), left end of the counter
    face(c, 6, 2, 18, 13, RED, hi=RED_HI, sh=RED_SH)
    face(c, 5, 0, 19, 3, BRASS, hi=BRASS_HI, sh=BRASS_SH)                  # lid
    c.paint(R(7, 11, 18, 12), BRASS)
    c.blob(c.ellipse(12, 7, 2.6, 1.8), LEAF, LEAF_SH, depth=1)             # tea leaf
    c.paint({(10, 8), (11, 7), (13, 6)}, LEAF_SH)
    # little sugar jar
    face(c, 22, 5, 28, 13, GLASS, hi=GLASS_HI, sh=GLASS_SH)
    c.paint(R(23, 8, 27, 12), (252, 250, 246))
    face(c, 21, 3, 29, 6, BLUE, sh=BLUE_SH)
    for bx, by in ((33, 11), (35, 13), (30, 12)):                          # spilled cardamom pods
        c.paint({(bx, by), (bx + 1, by)}, CARDAMOM)
        c.paint({(bx + 1, by + 1)}, CARDAMOM_SH)
    return c


def draw_mortar(frame):
    """brass mortar + pestle for crushing the cardamom; frame 0..3 = pestle up, coming down, BONK, back up"""
    c = PC(26, 34)
    lift = [8, 4, 0, 3][frame]
    body = c.poly([(5, 21), (21, 21), (19, 28), (16, 30), (10, 30), (7, 28)], smooth=1)
    c.blob(body, BRASS, BRASS_SH, depth=1)
    face(c, 9, 29, 17, 33, BRASS_SH, hi=BRASS)                             # foot
    c.paint({(7, y) for y in range(23, 27)} | {(8, 27)}, BRASS_HI)         # shine
    mouth = c.ellipse(13, 21, 7.5, 2.4)
    c.paint(c.outline_of(mouth), "K")
    c.paint(mouth, darker(BRASS_SH, .7))
    c.paint({(10, 21), (11, 22), (14, 21), (16, 22)}, CARDAMOM)            # crushed pods inside
    c.paint({(12, 21), (15, 22)}, CARDAMOM_SH)
    # the pestle: a fat brass stick leaning right, its bottom end down in the bowl
    stick, _ = c.tube((13, 23 - lift), (15, 16 - lift), (17, 10 - lift), (19, 4 - lift), r_start=1.7, r_end=2.3)
    stick = {(x, y) for x, y in stick if y <= 21 and 0 <= y}
    c.blob(stick, BRASS, BRASS_SH, depth=1)
    c.paint({(x, y) for x, y in stick if (x + y) % 9 == 0}, BRASS_HI)
    if frame == 2:                                                          # BONK: bits of cardamom fly out
        c.paint({(4, 17), (5, 15), (21, 16), (22, 18), (8, 14)}, CARDAMOM)
        c.paint({(3, 16), (20, 14)}, CARDAMOM_SH)
    return c


def draw_stove():
    """white enamel stove: back panel with dials, two burners on top, oven door with a window"""
    c = PC(62, 66)
    face(c, 0, 0, 62, 10, ENAMEL, hi=ENAMEL_HI, sh=ENAMEL_SH)              # back panel
    for i, kx in enumerate((10, 22, 40, 52)):
        c.blob(c.ellipse(kx, 5, 2.5, 2.5), BLACK, BLACK, depth=1)
        c.paint({(kx, 3), (kx, 4)}, ENAMEL)
    face(c, 28, 2, 36, 8, (40, 46, 44))                                    # little clock: 6:00!
    c.paint({(30, 4), (30, 5), (30, 6), (31, 4), (31, 6), (31, 5)}, (120, 240, 150))
    c.paint({(33, 4), (34, 4), (33, 5), (34, 6), (33, 6)}, (120, 240, 150))
    solid_box(c, 0, 9, 62, 24, 62, ENAMEL, ENAMEL_HI, ENAMEL_SH, ENAMEL, ENAMEL_SH)
    for bx in (16, 46):                                                    # burners
        c.paint(c.ellipse(bx, 16, 11, 4.6), BLACK)
        ring = c.ellipse(bx, 16, 8, 3.2) - c.ellipse(bx, 16, 5, 1.8)
        c.paint(ring, BLACK_HI)
        c.paint(c.ellipse(bx, 16, 2.5, 1), BLACK_HI)
    face(c, 4, 27, 58, 33, ENAMEL, hi=ENAMEL_HI, sh=ENAMEL_SH)             # handle bar
    c.paint(R(8, 29, 54, 31), STEEL)
    c.paint(R(8, 29, 54, 30), STEEL_HI)
    face(c, 6, 35, 56, 58, ENAMEL_SH, hi=ENAMEL, sh=darker(ENAMEL_SH, .85))
    face(c, 14, 39, 48, 54, (52, 44, 46))                                  # oven window
    c.paint({(16, 41), (17, 41), (18, 41), (16, 42)}, (110, 100, 104))
    c.paint(R(15, 50, 47, 53), (120, 72, 46))                              # something baking: a cheese tart
    c.paint(R(18, 50, 44, 51), CH_TOP)
    face(c, 3, 61, 10, 66, BLACK)
    face(c, 52, 61, 59, 66, BLACK)
    return c


def draw_pot(state, frame=0):
    """the karak pan on the left burner (steel saucepan, long black handle).
    state: empty / water / tea (dark, boiling) / milk (caramel, boiling) / ready (foam rising over the rim)"""
    c = PC(26, 40)
    body = c.poly([(4, 28), (20, 28), (19, 37), (5, 37)], smooth=0)
    c.blob(body, STEEL, STEEL_SH, depth=1)
    c.paint({(5, y) for y in range(30, 36)} | {(6, y) for y in range(30, 33)}, STEEL_HI)
    handle = c.poly([(20, 29), (25, 27), (25, 29), (20, 31)], smooth=0)
    c.blob(handle, BLACK, BLACK, depth=1)
    c.paint({(22, 28), (23, 28)}, BLACK_HI)
    mouth = c.ellipse(12, 28, 8, 2.6)
    c.paint(c.outline_of(mouth), "K")
    rim = c.outline_of(mouth)
    inside = mouth
    liquid = {"empty": None, "water": (WATER, WATER_HI), "tea": (TEA, TEA_HI),
              "milk": (KARAK, FOAM), "ready": (KARAK, FOAM)}[state]
    if liquid is None:
        c.paint(inside, STEEL_DK)
        c.paint({(x, y) for x, y in inside if y > 28}, STEEL_SH)
    else:
        col, hi = liquid
        c.paint(inside, col)
        rnd = random.Random(frame * 5 + len(state))
        if state in ("tea", "milk", "ready"):                               # rolling boil
            for _ in range(5 if state != "tea" else 4):
                bx, by = rnd.randint(7, 17), rnd.randint(27, 29)
                c.paint({(bx, by), (bx + 1, by)}, hi)
        else:
            c.paint({(8, 27), (9, 27)}, hi)
    c.paint(rim, STEEL_DK)
    if state == "ready":                                                    # foam climbing over the rim
        foam = c.ellipse(12, 26 - frame, 8.5, 3.2 + frame * .4)
        c.blob(foam, FOAM, KARAK, depth=1)
        c.paint({(x, y) for x, y in foam if y >= 27 - frame and (x + y) % 3 == 0}, KARAK)
        c.paint({(5, 29), (5, 30), (19, 29), (19, 30), (19, 31)}, FOAM)     # drips down the side
    if state in ("tea", "milk", "ready"):
        n = {"tea": 2, "milk": 3, "ready": 4}[state]
        rnd = random.Random(frame * 7 + n)
        for i in range(n):                                                  # steam
            sx = 10 + rnd.randint(-4, 4) + i
            sy = 20 - i * 4 - frame * 2
            puff = c.ellipse(sx, sy, 1.8 + i * .4, 1.5)
            c.paint(c.outline_of(puff), (200, 200, 204))
            c.paint(puff, (248, 248, 250))
    return c


def draw_flame(frame):
    """blue gas flame ring around the pot's burner (drawn with the stove, under the pot)"""
    c = PC(26, 12)
    rnd = random.Random(frame)
    for i in range(14):
        a = i / 14 * 2 * math.pi
        x = 13 + 10 * math.cos(a)
        y = 6 + 4 * math.sin(a)
        hgt = rnd.randint(1, 3)
        c.paint({(round(x), round(y) - k) for k in range(hgt)}, FLAME)
        c.paint({(round(x), round(y) - hgt)}, FLAME_HI)
    return c


def draw_sink():
    """sink counter: steel basin with a tap, dish rack with plates, a mug tree with mugs"""
    c = PC(80, 56)
    solid_box(c, 0, 0, 80, 16, 54, (214, 168, 120), (232, 192, 146), WD["lt"], WD["md"], WD["dk"])
    basin = c.poly([(16, 3), (52, 3), (52, 14), (16, 14)], smooth=1)
    c.blob(basin, STEEL, STEEL_SH, depth=1)
    c.paint(c.poly([(18, 5), (50, 5), (50, 13), (18, 13)], smooth=1), STEEL_DK)
    c.paint(c.poly([(19, 6), (49, 6), (49, 12), (19, 12)], smooth=1), STEEL_SH)
    c.paint({(33, 10), (34, 10), (33, 11), (34, 11)}, BLACK)               # drain
    face(c, 32, 0, 36, 3, STEEL, hi=STEEL_HI)                              # tap
    for x0 in (4, 42):                                                     # cupboard doors
        face(c, x0, 20, x0 + 34, 50, WD["lt"], hi=WD["hi"], sh=WD["md"])
        face(c, x0 + 4, 24, x0 + 30, 46, WD["md"], sh=WD["dk"])
        kx = x0 + 29 if x0 == 4 else x0 + 3
        c.paint(R(kx, 33, kx + 2, 37), BRASS)
        c.paint({(kx, 33)}, BRASS_HI)
    c.paint(R(6, 24, 40, 25), WD["dk"])                                    # little towel bar + towel
    face(c, 10, 23, 20, 36, CLOTH_B, sh=darker(CLOTH_B, .75))
    c.paint(R(11, 27, 19, 28) | R(11, 31, 19, 32), CLOTH_A)
    face(c, 2, 52, 78, 56, WD["dk"])
    # mug tree on the right with two mugs
    c.paint(R(66, 0, 68, 13), WD["dk"])
    face(c, 62, 12, 72, 15, WD["md"])
    for mx, my, col in ((58, 2, RED), (68, 5, BLUE)):
        face(c, mx, my, mx + 7, my + 7, col, hi=darker(col, 1.2), sh=darker(col, .75))
        c.paint({(mx - 1, my + 2), (mx - 1, my + 3), (mx - 1, my + 4)}, "K")
    # a plate in the dish rack on the left
    c.paint(R(3, 2, 13, 3), STEEL_DK)
    for px in (4, 7, 10):
        face(c, px, -4 + 4, px + 2, 9, CREAM, sh=CREAM_SH)
    return c


def draw_tap(frame):
    """water running from the tap into the basin"""
    c = PC(6, 12)
    for y in range(12):
        x = 2 + (1 if (y + frame) % 4 == 0 else 0)
        c.paint({(x, y), (x + 1, y)}, WATER)
        if (y + frame) % 3 == 0:
            c.paint({(x, y)}, WATER_HI)
    c.paint({(0, 10), (5, 9), (1, 11), (4, 11)}, WATER_HI)                 # splashes
    return c


def draw_shelf():
    """tall open pantry shelf: jars, a cheese wheel, bread, a stack of bowls"""
    c = PC(62, 94)
    face(c, 0, 0, 62, 92, WD["md"], hi=WD["lt"], sh=WD["dk"])
    c.paint(R(4, 4, 58, 88), WD["xd"] if "xd" in WD else WD["dk"])         # dark inside
    for y in (26, 50, 74):                                                 # the shelves
        face(c, 3, y, 59, y + 4, WD["lt"], hi=WD["hi"], sh=WD["md"])
    # top shelf: jars of rice, beans, sugar
    for jx, fill in ((7, CREAM), (22, TEA), (37, (250, 250, 250))):
        face(c, jx, 10, jx + 12, 26, GLASS, sh=GLASS_SH)
        c.paint(R(jx + 1, 15, jx + 11, 25), fill)
        face(c, jx - 1, 8, jx + 13, 11, RED, sh=RED_SH)
        c.paint({(jx + 2, 13), (jx + 2, 14)}, GLASS_HI)
    # middle shelf: a cheese wheel + bread
    c.blob(c.ellipse(18, 44, 12, 6), CH_SIDE, CH_SH)
    c.paint(c.ellipse(18, 41, 11, 3.5), CH_TOP)
    c.paint(c.ellipse(14, 41, 2, 1) | c.ellipse(22, 42, 1.5, 1), CH_HOLE)
    loaf = c.ellipse(44, 44, 11, 6)
    c.blob(loaf, (204, 146, 80), (164, 108, 56))
    c.paint({(38, 41), (42, 40), (46, 40), (50, 41)}, (232, 186, 120))
    # bottom shelf: stacked bowls + a jug
    for i, by in enumerate((70, 66, 62)):
        face(c, 8 + i, by, 30 - i, by + 4, CREAM, hi=CREAM_HI, sh=CREAM_SH)
    face(c, 38, 58, 52, 74, TERRA, hi=TERRA_HI, sh=TERRA_SH)
    c.paint(R(40, 62, 50, 64), CREAM)
    # floor-level drawer
    face(c, 4, 78, 58, 89, WD["lt"], hi=WD["hi"], sh=WD["md"])
    c.paint(R(29, 82, 33, 84), BRASS)
    return c


def draw_table():
    """kitchen table with a red-and-white checked cloth, a plate of cheese and a flower vase"""
    c = PC(96, 62)
    for lx in (6, 86):
        face(c, lx, 34, lx + 5, 62, WD["md"], hi=WD["lt"], sh=WD["dk"])
    top = c.poly([(2, 6), (94, 6), (95, 34), (1, 34)], smooth=1)
    ol = c.outline_of(top)
    c.paint(ol, "K")
    for x, y in top:
        chk = ((x // 6) + (y // 4)) % 2
        c.paint({(x, y)}, CLOTH_B if chk else CLOTH_A)
    for x, y in top:                                                       # cloth hangs over the front edge
        if y >= 26:
            c.paint({(x, y)}, darker(CLOTH_B if ((x // 6) + (y // 4)) % 2 else CLOTH_A, .85))
    for x in range(4, 94, 6):                                              # little scallops on the hem
        c.paint({(x, 35), (x + 1, 35), (x + 2, 35)}, darker(CLOTH_B, .8))
        c.paint({(x + 1, 36)}, "K")
    # plate + cheese
    c.blob(c.ellipse(30, 16, 10, 4), CREAM, CREAM_SH, depth=1)
    w = c.poly([(24, 17), (36, 17), (36, 12), (27, 14)], smooth=0)
    c.blob(w, CH_SIDE, CH_SH, depth=1)
    c.paint({(x, y) for x, y in w if y <= 14}, CH_TOP)
    # vase with a flower
    face(c, 62, 8, 70, 20, BLUE, hi=BLUE_HI, sh=BLUE_SH)
    c.paint(R(65, 0, 66, 8), LEAF_SH)
    c.blob(c.ellipse(65.5, 1.5, 3, 2.4), (246, 200, 80), (214, 150, 40), depth=1)
    c.paint({(65, 1)}, (180, 100, 40))
    return c


def draw_chair(flip=False):
    """little wooden chair (seen from the side of the table)"""
    c = PC(26, 44)
    face(c, 2, 0, 8, 34, WD["md"], hi=WD["lt"], sh=WD["dk"])                # back post
    for y in (4, 12):
        face(c, 2, y, 12, y + 4, WD["lt"], hi=WD["hi"], sh=WD["md"])        # back slats
    face(c, 2, 24, 24, 31, WD["lt"], hi=WD["hi"], sh=WD["md"])              # seat
    c.paint(R(4, 25, 22, 27), (212, 140, 98))                               # cushion stripe
    for lx in (3, 19):
        face(c, lx, 30, lx + 4, 44, WD["md"], sh=WD["dk"])
    if flip:
        c.grid = [row[::-1] for row in c.grid]
    return c


def draw_flour():
    """sack of flour (smash it: poof)"""
    c = PC(34, 36)
    sack = c.poly([(4, 34), (2, 18), (6, 8), (10, 4), (24, 4), (28, 8), (32, 18), (30, 34)], smooth=2)
    c.blob(sack, (240, 234, 220), (206, 196, 176))
    c.paint(c.ellipse(17, 5, 6, 2), (252, 252, 248))                       # flour in the open top
    c.paint({(10, 6), (11, 5), (24, 6), (23, 5)}, (206, 196, 176))
    face(c, 9, 16, 26, 26, BLUE, sh=BLUE_SH)                               # label
    sprite(c, 12, 17, ["..y.y.y..",
                       ".yyyyyyy.",
                       "..yyyyy..",
                       "...ggg...",
                       "....g...."], {"y": (246, 214, 120), "g": (226, 190, 96)})     # a wheat bundle
    c.paint({(5, 28), (6, 30), (28, 27)}, (206, 196, 176))
    return c


def draw_crate():
    """wooden crate full of cheese wedges (smash it: crumbs to eat)"""
    c = PC(40, 34)
    solid_box(c, 0, 4, 40, 14, 34, WD["lt"], WD["hi"], WD["md"], WD["md"], WD["dk"], WD["lt"])
    for i, (wx, wy) in enumerate(((5, 4), (16, 2), (27, 5))):              # wedges poking out
        w = c.poly([(wx, wy + 8), (wx + 10, wy + 8), (wx + 10, wy + 2), (wx + 2, wy + 4)], smooth=0)
        c.blob(w, CH_SIDE, CH_SH, depth=1)
        c.paint({(x, y) for x, y in w if y <= wy + 4}, CH_TOP)
        c.paint(c.ellipse(wx + 5, wy + 6, 1, 1), CH_HOLE)
    for y in (18, 25):
        c.paint(R(1, y, 39, y + 1), WD["dk"])
    for x in (2, 36):
        face(c, x, 13, x + 3, 34, WD["lt"], sh=WD["md"])
    sprite(c, 13, 19, [".KKK.KKK.",
                       "K...K...K",
                       "K...KKK.K",
                       "K...K...K",
                       ".KKK.KKK."], {"K": (92, 52, 32)})              # "CHEESE" brand, kind of
    return c


def draw_bin():
    """metal kitchen bin with a pedal"""
    c = PC(26, 32)
    body = R(2, 6, 24, 31)
    c.blob(body, STEEL, STEEL_SH)
    for x in (7, 12, 17):
        c.paint(R(x, 9, x + 1, 29), STEEL_SH)
    c.paint(R(3, 7, 5, 30), STEEL_HI)
    lid = c.ellipse(13, 6, 12, 4)
    c.blob(lid, STEEL_HI, STEEL, depth=1)
    c.paint(R(11, 1, 16, 3), STEEL_DK)
    face(c, 9, 29, 17, 32, BLACK)
    c.paint({(20, 2), (21, 3), (22, 2)}, CH_RIND)                          # an old cheese rind sticking out
    return c


# ---- carried things / fx
def _tea_glass(c, x0, y0, w, h, fill_from):
    """small waisted tea glass (istikana) at (x0, y0) w x h; karak from row fill_from down (None = empty)"""
    mid = y0 + h * .5
    glass = c.poly([(x0, y0), (x0 + w, y0), (x0 + w - 1.5, mid), (x0 + w, y0 + h), (x0, y0 + h), (x0 + 1.5, mid)],
                   smooth=1)
    ol = c.outline_of(glass)
    c.paint(glass, GLASS)
    if fill_from is not None:
        tea = {(x, y) for x, y in glass if y >= fill_from}
        c.paint(tea, KARAK)
        c.paint({(x, y) for x, y in tea if x >= x0 + w - 3}, KARAK_SH)
        c.paint({(x, y) for x, y in tea if y == fill_from}, FOAM)
    else:
        c.paint({(x, y) for x, y in glass if y >= y0 + h - 2}, darker(KARAK, .9))   # last drops
    c.paint({(x0 + 2, y) for y in range(y0 + 2, y0 + h - 1)}, GLASS_HI)
    c.paint(ol, "K")
    c.paint({(x, y) for x, y in ol if y <= y0}, BRASS_SH)                    # gold rim
    return glass


def draw_mug_item():
    """a glass of hot karak (carried on her head) with a wisp of steam"""
    c = PC(16, 18)
    _tea_glass(c, 4, 6, 8, 11, 8)
    for x, y in ((7, 4), (8, 3), (7, 2), (8, 1), (9, 0)):
        c.paint({(x, y)}, (250, 250, 250))
    return c


def draw_mug_floor(level):
    """the glass of karak put down on the floor for him, on a little saucer: 2 full, 1 half, 0 empty"""
    c = PC(18, 20)
    saucer = c.ellipse(9, 17.5, 8, 2.2)
    c.blob(saucer, CREAM, CREAM_SH, depth=1)
    _tea_glass(c, 4, 4, 10, 13, {2: 6, 1: 11, 0: None}[level])
    return c


def draw_milk():
    """a little glass bottle of milk with a blue cap (carried on her head)"""
    c = PC(12, 18)
    bottle = c.poly([(4, 3), (7, 3), (7, 6), (9, 8), (9, 17), (2, 17), (2, 8), (4, 6)], smooth=1)
    c.blob(bottle, MILK, MILK_SH, depth=1)
    c.paint({(3, y) for y in range(9, 16)}, (255, 255, 255))
    face(c, 3, 1, 8, 4, BLUE, hi=BLUE_HI, sh=BLUE_SH)                       # cap
    face(c, 2, 10, 9, 14, BLUE, sh=BLUE_SH)                                 # label
    c.paint({(5, 11), (6, 12), (4, 12)}, MILK)
    return c


def draw_crumb():
    """cheese crumb pickup (heals half a heart)"""
    c = PC(12, 10)
    w = c.poly([(1, 8), (11, 8), (11, 3), (3, 4)], smooth=0)
    c.blob(w, CH_SIDE, CH_SH, depth=1)
    c.paint({(x, y) for x, y in w if y <= 4}, CH_TOP)
    c.paint(c.ellipse(6, 6, 1, 1), CH_HOLE)
    return c


# ---- the door she came through (top-left wall). Overlay frames: open / shut / smashed in
DOOR_POS = (22, 2)


def _door_frame(c):
    face(c, 0, 0, 46, 62, WD["dk"], hi=WD["md"])


def draw_door(state):
    c = PC(46, 62)
    _door_frame(c)
    if state == "open":
        c.paint(R(4, 4, 42, 62), (34, 24, 22))                             # the dark hallway
        c.paint(R(4, 44, 42, 62), (58, 40, 30))
        face(c, 35, 4, 42, 62, WD["md"], hi=WD["lt"], sh=WD["dk"])          # door leaf edge-on
        c.blob(c.ellipse(37, 30, 1.5, 2), BRASS, BRASS_SH, depth=1)
        return c
    face(c, 4, 4, 42, 62, WD["md"], hi=WD["lt"], sh=WD["dk"])
    for x in (13, 23, 32):
        c.paint(R(x, 5, x + 1, 61), WD["dk"])
    for y0 in (10, 36):
        face(c, 5, y0, 41, y0 + 5, WD["lt"], hi=WD["hi"], sh=WD["md"])
    c.blob(c.ellipse(10, 30, 2.5, 2.5), BRASS, BRASS_SH, depth=1)
    if state == "smashed":                                                 # a monster-shaped hole
        rnd = random.Random(4)
        pts = []
        for i in range(18):
            a = i / 18 * 2 * math.pi
            r = rnd.uniform(.8, 1.15)
            pts.append((23 + 17 * r * math.cos(a), 36 + 24 * r * math.sin(a)))
        hole = c.poly(pts, smooth=0) & R(4, 4, 42, 62)
        c.paint(hole, (34, 24, 22))
        c.paint({(x, y) for x, y in hole if y >= 46}, (58, 40, 30))
        ol = c.outline_of(hole) & R(4, 4, 42, 62)
        c.paint(ol, WD["xd"] if "xd" in WD else WD["dk"])
        for _ in range(10):                                                # splinters
            x, y = rnd.choice(sorted(ol))
            c.paint({(x, y), (x + rnd.choice((-1, 1)), y + rnd.choice((-1, 1)))}, WD["hi"])
    return c


WINDOW_POS = (262, 2)


def draw_window():
    """window over the sink: morning sky, cafe curtains, a pot of herbs on the sill"""
    c = PC(60, 40)
    face(c, 4, 2, 56, 36, WD["lt"], hi=WD["hi"], sh=WD["md"])
    for y in range(5, 33):
        k = (y - 5) / 28 * (len(SKY) - 1)
        i = min(int(k), len(SKY) - 2)
        t = k - i
        col = tuple(int(a + (b - a) * t) for a, b in zip(SKY[i], SKY[i + 1]))
        c.paint(R(7, y, 53, y + 1), col)
    c.paint({(x, y) for x, y in c.ellipse(40, 33, 7, 7) if 5 <= y < 33}, SUN)
    c.paint(R(29, 5, 31, 33) | R(7, 18, 53, 20), WD["lt"])
    c.paint(R(29, 5, 30, 33) | R(7, 18, 53, 19), WD["hi"])
    face(c, 1, 34, 59, 39, WD["lt"], hi=WD["hi"], sh=WD["dk"])            # sill
    for x0 in (6, 38):                                                     # cafe curtains (lower half)
        cur = R(x0, 20, x0 + 16, 33)
        c.blob(cur, CREAM, CREAM_SH, depth=1)
        for fx in range(x0 + 3, x0 + 15, 3):
            c.paint({(fx, y) for y in range(21, 32)}, CREAM_SH)
        c.paint({(x, 32) for x in range(x0, x0 + 16, 2)}, CLOTH_B)
    c.paint(R(5, 19, 55, 20), BRASS)
    # herb pot on the sill
    face(c, 24, 28, 34, 36, TERRA, hi=TERRA_HI, sh=TERRA_SH)
    for lx, ly in ((26, 25), (29, 23), (32, 25), (28, 26), (31, 27)):
        c.blob(c.ellipse(lx, ly, 2, 1.5), LEAF, LEAF_SH, depth=1)
    return c


def draw_wall_clock():
    """round wall clock: ten past six. Way too early."""
    c = PC(24, 24)
    c.blob(c.ellipse(12, 12, 11, 11), RED, RED_SH)
    dial = c.ellipse(12, 12, 8.5, 8.5)
    c.paint(c.outline_of(dial), RED_SH)
    c.paint(dial, CREAM)
    for a in range(12):
        ang = a / 12 * 2 * math.pi
        c.paint({(round(12 + 7 * math.sin(ang) - .5), round(12 - 7 * math.cos(ang) - .5))}, CREAM_SH)
    c.paint({(12, 12), (12, 13), (12, 14), (12, 15), (12, 16)}, "K")      # hour hand on 6
    c.paint({(12, 11), (13, 9), (13, 8), (14, 7), (14, 6)}, "K")          # minute hand on 2
    c.paint({(12, 12)}, RED)
    return c


def draw_shelf_jars():
    """small wall shelf with spice jars (wall decor between the windows)"""
    c = PC(44, 18)
    for i, col in enumerate((RED, CH_SIDE, LEAF, TERRA, BLUE)):
        x = 2 + i * 8
        face(c, x, 4, x + 7, 13, GLASS, sh=GLASS_SH)
        c.paint(R(x + 1, 7, x + 6, 12), col)
        face(c, x, 2, x + 7, 5, darker(col, .8))
    face(c, 0, 12, 44, 16, WD["lt"], hi=WD["hi"], sh=WD["md"])
    c.paint({(6, 17), (37, 17)}, WD["dk"])
    return c


# world placement. solid = [x0, y0, x1, y1] floor footprint, base = front edge (draw order)
PROPS = [
    # name              draw                         top-left      solid footprint           round shadow?
    ("fridge",          draw_fridge,                 (74, 0),      (76, 64, 122, 94),       False),
    ("counter_grinder", draw_counter_grinder,        (124, 38),    (124, 64, 190, 92),      False),
    ("stove",           draw_stove,                  (192, 28),    (192, 64, 254, 92),      False),
    ("sink",            draw_sink,                   (256, 38),    (256, 64, 336, 92),      False),
    ("shelf",           draw_shelf,                  (400, 0),     (400, 64, 462, 94),      False),
    ("table",           draw_table,                  (192, 146),   (196, 178, 284, 208),    False),
    ("chair_l",         lambda: draw_chair(False),   (166, 160),   (168, 186, 190, 204),    False),
    ("chair_r",         lambda: draw_chair(True),    (288, 160),   (290, 186, 312, 204),    False),
    ("flour",           draw_flour,                  (20, 126),    (24, 150, 52, 162),      True),
    ("bin",             draw_bin,                    (424, 130),   (426, 152, 448, 162),    True),
    ("crate",           draw_crate,                  (406, 232),   (406, 250, 446, 266),    False),
]
UNSMASHABLE = ["fridge", "counter_grinder", "stove", "sink", "shelf"]
BREAKABLE = {"table": "crumbs:1", "chair_l": None, "chair_r": None, "flour": "flour", "bin": "crumbs:1", "crate": "crumbs:3"}

GRINDER_POS = (160, 24)       # world top-left of the mortar overlay (on the counter)
POT_POS = (196, 10)           # the karak pan on the stove's left burner
FLAME_POS = (195, 34)
TAP_POS = (288, 40)


# =============================================================================== BACKGROUND
def draw_floor(img):
    """checkered tiles: cream and sage, grout lines, a few chips"""
    d = ImageDraw.Draw(img)
    rnd = random.Random(21)
    T = 16
    for ty, y in enumerate(range(TOP, BOTTOM, T)):
        for tx, x in enumerate(range(SIDE, W - SIDE, T)):
            a = (tx + ty) % 2 == 0
            col, sh = (TILE_A, TILE_A_SH) if a else (TILE_B, TILE_B_SH)
            d.rectangle([x, y, x + T - 1, y + T - 1], col)
            d.line([x, y + T - 1, x + T - 1, y + T - 1], sh)              # tile bevel: bottom / right darker
            d.line([x + T - 1, y, x + T - 1, y + T - 1], sh)
            d.line([x, y, x + T - 2, y], tuple(min(255, v + 8) for v in col))
            if rnd.random() < .12:                                         # speckle / chip
                px, py = x + rnd.randint(3, T - 4), y + rnd.randint(3, T - 4)
                d.point([(px, py), (px + 1, py)], sh)
    for x in range(SIDE, W - SIDE, T):                                     # grout
        d.line([x, TOP, x, BOTTOM], GROUT)
    for y in range(TOP, BOTTOM, T):
        d.line([SIDE, y, W - SIDE, y], GROUT)


def draw_top_wall(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, 5], BEAM)
    d.line([0, 5, W - 1, 5], BEAM_HI)
    d.rectangle([0, 6, W - 1, 31], PAINT)
    d.line([0, 6, W - 1, 6], darker(PAINT, .75))
    for x in range(0, W, 24):                                              # soft painted stripes
        d.rectangle([x, 7, x + 1, 31], PAINT_SH)
    # tiled backsplash
    d.rectangle([0, 32, W - 1, 60], SPLASH)
    d.line([0, 32, W - 1, 32], INK)
    for y in range(33, 61, 7):
        d.line([0, y + 6, W - 1, y + 6], SPLASH_SH)
        off = 0 if ((y - 33) // 7) % 2 == 0 else 5
        for x in range(off, W, 10):
            d.line([x, y, x, y + 5], SPLASH_SH)
            d.point([(x + 2, y + 1)], SPLASH_HI)
    for x in range(0, W, 40):                                              # a row of blue accent tiles
        d.rectangle([x + 1, 47, x + 8, 52], SPLASH_BLUE)
    d.rectangle([0, 61, W - 1, 63], WD["dk"])                              # baseboard
    d.line([0, 61, W - 1, 61], WD["md"])
    d.line([0, 63, W - 1, 63], INK)


def draw_side_walls(img):
    d = ImageDraw.Draw(img)
    for x0, x1, inner in ((0, SIDE - 1, SIDE - 1), (W - SIDE, W - 1, W - SIDE)):
        d.rectangle([x0, 0, x1, H - 1], SWALL)
        for y in range(10, H, 26):
            d.line([x0, y, x1, y], SWALL_SEAM)
        hx = inner - 1 if x0 == 0 else inner + 1
        d.line([hx, 0, hx, H - 1], SWALL_HI)
        d.line([inner, 0, inner, H - 1], INK)
    d.rectangle([0, BOTTOM, W - 1, H - 1], SWALL)
    d.line([0, BOTTOM + 1, W - 1, BOTTOM + 1], SWALL_HI)
    d.line([0, BOTTOM, W - 1, BOTTOM], INK)
    for x in range(30, W, 40):
        d.line([x, BOTTOM + 2, x, H - 1], SWALL_SEAM)
    for x0 in (0, W - SIDE):
        d.rectangle([x0, BOTTOM, x0 + SIDE - 1, H - 1], darker(SWALL, .85))


def draw_mat():
    """striped mat in front of the sink (soft floor: muffled steps)"""
    c = PC(70, 16)
    face(c, 0, 0, 70, 16, BLUE, sh=BLUE_SH)
    for x in range(4, 68, 6):
        c.paint(R(x, 2, x + 3, 14), BLUE_HI)
    c.paint({(x, 15) for x in range(1, 69, 2)} | {(x, 0) for x in range(1, 69, 2)}, CREAM)
    return c


def build_background():
    img = Image.new("RGB", (W, H), SWALL)
    draw_floor(img)
    paste_canvas(img, draw_mat(), 262, 96)
    sh = Image.new("L", (W, H), 0)                                         # furniture shadows
    sd = ImageDraw.Draw(sh)
    for name, _, _, (x0, y0, x1, y1), round_ in PROPS:
        if round_:
            sd.ellipse([x0 - 1, y1 - 9, x1 + 3, y1 + 4], 255)
        else:
            sd.rectangle([x0 + 2, y0, x1 + 3, y1 + 3], 255)
    tint(img, sh, (40, 22, 14), .32)
    for depth, a in ((6, .16), (3, .18)):                                  # soft wall shadow
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rectangle([0, TOP, W, TOP + depth], 255)
        ImageDraw.Draw(m).rectangle([SIDE, TOP, SIDE + depth // 2, BOTTOM], 255)
        tint(img, m, (40, 22, 14), a)
    draw_top_wall(img)
    paste_canvas(img, draw_window(), *WINDOW_POS)
    paste_canvas(img, draw_wall_clock(), 360, 8)
    paste_canvas(img, draw_shelf_jars(), 346, 34)
    draw_side_walls(img)
    return img.convert("RGBA")


def sunbeam():
    """morning sun through the window over the sink, across the floor"""
    return light_shape([(272, TOP + 30), (318, TOP + 30), (340, 230), (276, 230)], (255, 226, 160), 40)


# =============================================================================== main
def save(img, name):
    img.save(ROOM / name)
    return img


def main():
    ROOM.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    bg = save(build_background(), "kitchen_bg.png")

    sprites, props = {}, []
    for name, fn, (x, y), solid, _ in PROPS:
        img = save(fn().image(), f"prop_{name}.png")
        sprites[name] = (img, x, y)
        props.append({"name": name, "image": f"prop_{name}.png", "pos": [x, y], "solid": list(solid),
                      "base": solid[3]})

    grinder = [f"mortar_{i}.png" for i in range(4)]
    for i, f in enumerate(grinder):
        save(draw_mortar(i).image(), f)
    for old in ROOM.glob("grinder_*.png"):
        old.unlink()
    # pot frames: 0 empty, 1-2 tea boiling, 3-4 ready (foaming over), 5-6 milk boiling, 7 water
    pot = ["pot_empty.png", "pot_tea_0.png", "pot_tea_1.png", "pot_ready_0.png", "pot_ready_1.png",
           "pot_milk_0.png", "pot_milk_1.png", "pot_water.png"]
    save(draw_pot("empty").image(), pot[0])
    for i in range(2):
        save(draw_pot("tea", i).image(), pot[1 + i])
        save(draw_pot("ready", i).image(), pot[3 + i])
        save(draw_pot("milk", i).image(), pot[5 + i])
    save(draw_pot("water").image(), pot[7])
    for old in ("pot_cold.png", "pot_brew_0.png", "pot_brew_1.png"):
        (ROOM / old).unlink(missing_ok=True)
    save(draw_milk().image(), "item_milk.png")
    flame = [f"flame_{i}.png" for i in range(2)]
    for i, f in enumerate(flame):
        save(draw_flame(i).image(), f)
    tap = [f"tap_{i}.png" for i in range(2)]
    for i, f in enumerate(tap):
        save(draw_tap(i).image(), f)
    doors = ["door_open.png", "door_closed.png", "door_smashed.png"]
    for f, st in zip(doors, ("open", "closed", "smashed")):
        save(draw_door(st).image(), f)
    save(draw_mug_item().image(), "item_mug.png")
    mug_floor = [f"mug_floor_{i}.png" for i in range(3)]
    for i, f in enumerate(mug_floor):
        save(draw_mug_floor(i).image(), f)
    save(draw_crumb().image(), "item_crumb.png")
    save(sunbeam(), "sunbeam.png")
    save(draw_key(KEY_E).image(), "fx_key_e.png")

    data = {
        "size": [W, H],
        "background": "kitchen_bg.png",
        "floor": [SIDE, TOP, W - SIDE, BOTTOM],
        "note": "solid = floor footprint [x0, y0, x1, y1]; props and actors are drawn in order of their front edge "
                "(base); overlays are drawn right after the prop they are attached to; decor is wall stuff",
        "props": props,
        "unsmashable": UNSMASHABLE,
        "breakable": BREAKABLE,
        "overlays": {
            "grinder": {"attach": "counter_grinder", "pos": list(GRINDER_POS), "frames": grinder, "ms": 90},
            "flame": {"attach": "stove", "pos": list(FLAME_POS), "frames": flame, "ms": 110},
            "pot": {"attach": "stove", "pos": list(POT_POS), "frames": pot, "ms": 260},
            "tap": {"attach": "sink", "pos": list(TAP_POS), "frames": tap, "ms": 80},
        },
        "surfaces": {"rug": [297, 104, 36, 9]},
        "decor": {"door": {"pos": list(DOOR_POS), "frames": doors}},
        "light": {"sunbeam": "sunbeam.png"},
        "fx": {"key_e": "fx_key_e.png", "mug": "item_mug.png", "milk": "item_milk.png", "crumb": "item_crumb.png",
               "mug_floor_0": mug_floor[0], "mug_floor_1": mug_floor[1], "mug_floor_2": mug_floor[2],
               "door_closed": "door_closed.png"},
        "spots": {
            "note": "points in the room the level script uses",
            "door_in": [45, 70],
            "her_landing": [150, 122],
            "monster_land": [86, 200],
            "her_fight_start": [330, 210],
            "fridge": {"use_from": [72, 94, 126, 118], "icon": [94, 6]},
            "grinder": {"use_from": [128, 92, 194, 118], "icon": [168, 2]},
            "stove": {"use_from": [196, 92, 254, 118], "icon": [218, 0], "bar": [223, 6]},
            "sink": {"use_from": [258, 92, 336, 118], "icon": [292, 22]},
        },
    }
    (ROOM / "kitchen.json").write_text(json.dumps(data, indent=2))

    # preview: everything in place, karak boiling
    prev = bg.copy()
    prev.alpha_composite(Image.open(ROOM / "sunbeam.png"))
    prev.alpha_composite(Image.open(ROOM / "door_closed.png"), DOOR_POS)
    for p in sorted(props, key=lambda p: p["base"]):
        img, x, y = sprites[p["name"]]
        prev.alpha_composite(img, (x, y))
        if p["name"] == "counter_grinder":
            prev.alpha_composite(Image.open(ROOM / grinder[2]), GRINDER_POS)
        if p["name"] == "stove":
            prev.alpha_composite(Image.open(ROOM / flame[0]), FLAME_POS)
            prev.alpha_composite(Image.open(ROOM / pot[5]), POT_POS)
        if p["name"] == "sink":
            prev.alpha_composite(Image.open(ROOM / tap[0]), TAP_POS)
    prev.save(PREV / "kitchen.png")
    prev.resize((W * 2, H * 2), Image.NEAREST).save(PREV / "kitchen_x2.png")
    print("wrote", ROOM)


if __name__ == "__main__":
    main()
