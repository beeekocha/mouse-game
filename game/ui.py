"""Text and little HUD bits: a hand-drawn pixel font (crisp, matches the pixel art), toasts, bars."""
import pygame

INK = (26, 22, 24)
# the text palette - every screen uses only these
TEXT = (250, 240, 220)            # normal text
GOLD = (255, 226, 120)            # headings, keys, what matters
DANGER = (255, 140, 150)          # bad news
DIM = (170, 160, 150)             # done / secondary
PANEL, PANEL_EDGE = (20, 14, 12, 215), (120, 84, 56)

# ============================================================================ the pixel font
# Hand-drawn to match the pixel art: caps 7 px tall, x-height 5, descenders 2 below the line.
# Each glyph: rows top to bottom ("#" = ink); a glyph's width is the length of its rows.
# Rows after the 7th hang below the baseline (g, j, p, q, y, the comma...).
_G = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": "###|.#.|.#.|.#.|.#.|.#.|###", "J": "..###|...#.|...#.|...#.|#..#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|##..#|##..#|#.#.#|#..##|#..##|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "a": "....|....|.##.|...#|.###|#..#|.###", "b": "#...|#...|###.|#..#|#..#|#..#|###.",
    "c": "....|....|.###|#...|#...|#...|.###", "d": "...#|...#|.###|#..#|#..#|#..#|.###",
    "e": "....|....|.##.|#..#|####|#...|.###", "f": "..##|.#..|###.|.#..|.#..|.#..|.#..",
    "g": "....|....|.###|#..#|#..#|#..#|.###|...#|.##.", "h": "#...|#...|###.|#..#|#..#|#..#|#..#",
    "i": "#|.|#|#|#|#|#", "j": "..#|...|..#|..#|..#|..#|..#|..#|##.",
    "k": "#...|#...|#..#|#.#.|##..|#.#.|#..#", "l": "#.|#.|#.|#.|#.|#.|.#",
    "m": ".....|.....|##.#.|#.#.#|#.#.#|#.#.#|#.#.#", "n": "....|....|###.|#..#|#..#|#..#|#..#",
    "o": "....|....|.##.|#..#|#..#|#..#|.##.", "p": "....|....|###.|#..#|#..#|#..#|###.|#...|#...",
    "q": "....|....|.###|#..#|#..#|#..#|.###|...#|...#", "r": "...|...|#.#|##.|#..|#..|#..",
    "s": "....|....|.###|#...|.##.|...#|###.", "t": ".#..|.#..|###.|.#..|.#..|.#..|..##",
    "u": "....|....|#..#|#..#|#..#|#..#|.###", "v": ".....|.....|#...#|#...#|#...#|.#.#.|..#..",
    "w": ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#.", "x": "....|....|#..#|#..#|.##.|#..#|#..#",
    "y": "....|....|#..#|#..#|#..#|#..#|.###|...#|.##.", "z": "....|....|####|...#|.##.|#...|####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": ".#.|##.|.#.|.#.|.#.|.#.|###",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": ".###.|#....|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|....#|.###.",
    " ": "...|...|...|...|...|...|...", ".": ".|.|.|.|.|.|#", ",": "..|..|..|..|..|.#|.#|#.",
    "!": "#|#|#|#|#|.|#", "?": ".###.|#...#|....#|...#.|..#..|.....|..#..", "'": "#|#|.|.|.|.|.",
    '"': "#.#|#.#|...|...|...|...|...", ":": ".|.|#|.|.|.|#", ";": "..|..|.#|..|..|.#|.#|#.",
    "-": "...|...|...|###|...|...|...", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "=": "....|....|####|....|####|....|....", "_": ".....|.....|.....|.....|.....|.....|.....|#####",
    "(": ".#|#.|#.|#.|#.|#.|.#", ")": "#.|.#|.#|.#|.#|.#|#.", "[": "##|#.|#.|#.|#.|#.|##",
    "]": "##|.#|.#|.#|.#|.#|##", "/": "....#|...#.|...#.|..#..|.#...|.#...|#....",
    "*": ".....|#.#.#|.###.|#####|.###.|#.#.#|.....", "#": ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.",
    "&": ".##..|#..#.|#.#..|.#...|#.#.#|#..#.|.##.#", "%": "##..#|##..#|...#.|..#..|.#...|#..##|#..##",
    "~": ".....|.....|.....|.##.#|#.##.|.....|.....", "<": "...#|..#.|.#..|#...|.#..|..#.|...#",
    ">": "#...|.#..|..#.|...#|..#.|.#..|#...", "|": "#|#|#|#|#|#|#",
}
GLYPH_H, BASE_H = 9, 7                   # full height incl. descenders / cap height
_glyphs = {ch: g.split("|") for ch, g in _G.items()}
_cache = {}


def scale_for(size):
    """point sizes -> pixel scale of the bitmap font. Use only these:
    16 = body text (1x)   26 = headings (2x)   40 = big titles (3x)   60 = the game's name (5x)"""
    return 1 if size < 24 else 2 if size < 34 else 3 if size < 50 else size // 12


def measure(msg, size=16):
    """(width, height) of msg in pixels"""
    s = scale_for(size)
    w = sum(len(_glyphs.get(ch, _glyphs["?"])[0]) + 1 for ch in msg) - 1 if msg else 0
    return max(0, w) * s, GLYPH_H * s


def render(msg, color=TEXT, size=16):
    """msg as a crisp pixel-font surface (transparent background)"""
    key = (msg, color, size)
    if key in _cache:
        return _cache[key]
    s = scale_for(size)
    w, _ = measure(msg, size)
    img = pygame.Surface((max(1, w // s), GLYPH_H), pygame.SRCALPHA)
    x = 0
    for ch in msg:
        rows = _glyphs.get(ch, _glyphs["?"])
        for r, row in enumerate(rows):
            for c, px in enumerate(row):
                if px == "#":
                    img.set_at((x + c, r), color)
        x += len(rows[0]) + 1
    if s > 1:
        img = pygame.transform.scale(img, (img.get_width() * s, GLYPH_H * s))
    if len(_cache) > 600:
        _cache.clear()
    _cache[key] = img
    return img


class _Font:
    """stand-in for pygame.font.Font, so old code (font(15).size / .render) keeps working"""

    def __init__(self, size):
        self.pt = size

    def size(self, msg):
        return measure(msg, self.pt)

    def render(self, msg, _aa=False, color=TEXT):
        return render(msg, color, self.pt)


def font(size):
    return _Font(size)


def text(surf, msg, pos, color=TEXT, size=16, center=False, outline=INK, shadow=True):
    """pixel text with a dark outline (and a drop shadow under it) so it reads on any background"""
    img = render(msg, color, size)
    x, y = pos
    if center:
        x -= img.get_width() // 2
    if outline:
        ol = render(msg, outline, size)
        t = 1 if scale_for(size) == 1 else 2
        if shadow and t > 1:                                    # big text: a drop shadow too
            surf.blit(ol, (x, y + t + 1))
            surf.blit(ol, (x + 1, y + t + 1))
        for dx in range(-t, t + 1):
            for dy in range(-t, t + 1):
                if dx or dy:
                    surf.blit(ol, (x + dx, y + dy))
    surf.blit(img, (x, y))
    return img.get_width()


def wrap(msg, width, size=16):
    """split msg into lines that fit in width px"""
    lines, line = [], ""
    for word in msg.split(" "):
        test = (line + " " + word) if line else word
        if line and measure(test.strip(), size)[0] > width:
            lines.append(line.rstrip())
            line = word
        else:
            line = test
    lines.append(line.rstrip())
    return lines


def panel(surf, rect, edge=PANEL_EDGE, fill=PANEL):
    """the dark box every message sits on, so text reads the same on any background"""
    x, y, w, h = rect
    box = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(box, fill, (0, 0, w, h), border_radius=3)
    surf.blit(box, (x, y))
    pygame.draw.rect(surf, edge, (x, y, w, h), 1, border_radius=3)


def message(surf, msg, center_x, y, color=TEXT, max_w=420):
    """a message on a dark panel (wrapped to max_w); returns the panel rect"""
    lines = wrap(msg, max_w)
    w = max(measure(l)[0] for l in lines)
    h = 12 * len(lines) - 3
    rect = (center_x - w // 2 - 6, y - 4, w + 12, h + 8)
    panel(surf, rect)
    for i, line in enumerate(lines):
        surf.blit(render(line, color, 16), (center_x - measure(line)[0] // 2, y + 12 * i))
    return rect


class Toast:
    """a message that shows for a while, on a dark panel (fades in / out)"""

    def __init__(self):
        self.msg, self.t = None, 0.0

    def show(self, msg, secs=3.5):
        self.msg, self.t = msg, secs

    def update(self, dt):
        if self.t > 0:
            self.t -= dt

    def draw(self, surf, y=236):
        if self.msg and self.t > 0:
            message(surf, self.msg, surf.get_width() // 2, y)


def checklist(surf, title, items, pos=(20, 70)):
    """items: list of (label, done)"""
    x, y = pos
    w = 8 + max(measure(label, 15)[0] for label, _ in items) + 16
    h = 17 + 12 * len(items) + 3
    bw = max(w, measure(title, 15)[0] + 14)
    box = pygame.Surface((bw, h), pygame.SRCALPHA)
    box.fill((20, 14, 12, 180))
    surf.blit(box, (x, y))
    pygame.draw.rect(surf, (120, 84, 56), (x, y, bw, h), 1)
    text(surf, title, (x + 6, y + 4), color=(246, 210, 120), size=15)
    pygame.draw.line(surf, (120, 84, 56), (x + 4, y + 15), (x + bw - 5, y + 15))
    for i, (label, done) in enumerate(items):
        iy = y + 19 + 12 * i
        pygame.draw.rect(surf, (150, 140, 130) if done else TEXT, (x + 6, iy, 7, 7), 1)
        if done:
            pygame.draw.lines(surf, (140, 220, 110), False, [(x + 7, iy + 3), (x + 9, iy + 5), (x + 13, iy - 1)], 2)
        surf.blit(render(label, (150, 140, 130) if done else TEXT, 15), (x + 18, iy))


def bubble(surf, msg, pos, size=15):
    """speech bubble with a little tail pointing down at pos (x, y)"""
    f = font(size)
    w, h = f.size(msg)
    x, y = pos
    bw, bh = w + 10, h + 5
    bx = min(max(4, x - bw // 2), surf.get_width() - bw - 4)
    by = max(2, y - bh - 5)
    pygame.draw.rect(surf, INK, (bx - 1, by - 1, bw + 2, bh + 2), border_radius=4)
    pygame.draw.rect(surf, (252, 248, 236), (bx, by, bw, bh), border_radius=4)
    tx = min(max(bx + 6, x), bx + bw - 7)
    pygame.draw.polygon(surf, INK, [(tx - 4, by + bh), (tx + 4, by + bh), (tx, by + bh + 6)])
    pygame.draw.polygon(surf, (252, 248, 236), [(tx - 3, by + bh - 1), (tx + 3, by + bh - 1), (tx, by + bh + 4)])
    surf.blit(f.render(msg, False, INK), (bx + 5, by + 3))


HEART = [".KK.KK.",
         "KRRKRRK",
         "KRRRRRK",
         ".KRRRK.",
         "..KRK..",
         "...K..."]


def hearts(surf, n, total, pos=(8, 6), scale=2):
    """her lives, top-left: full red hearts, empty ones grey"""
    x, y = pos
    for i in range(total):
        col = (226, 52, 72) if i < n else (90, 80, 84)
        for r, row in enumerate(HEART):
            for c, ch in enumerate(row):
                if ch != ".":
                    pygame.draw.rect(surf, INK if ch == "K" else col,
                                     (x + (c + i * 8) * scale, y + r * scale, scale, scale))


def title(surf, msg, sub=None, color=(255, 226, 120)):
    """big centred message (win / lose)"""
    cx, cy = surf.get_width() // 2, surf.get_height() // 2 - 30
    shade = pygame.Surface((surf.get_width(), 70), pygame.SRCALPHA)
    shade.fill((12, 8, 10, 170))
    surf.blit(shade, (0, cy - 8))
    text(surf, msg, (cx, cy), color=color, size=40, center=True)
    if sub:
        text(surf, sub, (cx, cy + 32), size=17, center=True)


# ============================================================================ level 2: the kitchen fight
def half_hearts(surf, halves, total, pos=(8, 6), scale=2):
    """her lives in half hearts (Cult of the Lamb style): full / half / empty"""
    x, y = pos
    for i in range(total):
        fill = min(2, max(0, halves - 2 * i))                     # 2 = full, 1 = left half, 0 = empty
        for r, row in enumerate(HEART):
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                if ch == "K":
                    col = INK
                elif fill == 2 or (fill == 1 and c <= 3):
                    col = (226, 52, 72)
                else:
                    col = (90, 80, 84)
                pygame.draw.rect(surf, col, (x + (c + i * 8) * scale, y + r * scale, scale, scale))


def bar(surf, x, y, w, frac, color, h=4, back=(40, 30, 30), trail=None, trail_col=(255, 240, 220)):
    """little inked progress bar (frac 0..1); trail = where it was a moment ago (shown lighter)"""
    pygame.draw.rect(surf, INK, (x - 1, y - 1, w + 2, h + 2))
    pygame.draw.rect(surf, back, (x, y, w, h))
    if trail is not None and trail > frac:
        pygame.draw.rect(surf, trail_col, (x, y, round(w * min(1, trail)), h))
    if frac > 0:
        pygame.draw.rect(surf, color, (x, y, max(1, round(w * min(1, frac))), h))
        pygame.draw.line(surf, tuple(min(255, v + 60) for v in color), (x, y), (x + max(0, round(w * min(1, frac))) - 1, y))


def boss_bar(surf, name, frac, trail, sub=None, color=(214, 44, 52)):
    """the boss's bar across the top of the screen with his name over it"""
    w = 220
    x = (surf.get_width() - w) // 2
    y = 18
    text(surf, name, (surf.get_width() // 2, y - 13), color=(255, 226, 200), size=15, center=True)
    bar(surf, x, y, w, frac, color, h=7, trail=trail)
    for k in (.5,):                                                # phase marker
        mx = x + round(w * k)
        pygame.draw.line(surf, INK, (mx, y), (mx, y + 6))
    if sub:
        text(surf, sub, (surf.get_width() // 2, y + 10), color=(230, 210, 190), size=13, center=True)


def meter(surf, frac, cost, pos, label="SNIFFLES"):
    """her sneeze meter (Cult of the Lamb's fervour): green, a notch where one mega sneeze is"""
    x, y = pos
    w = 52
    ready = frac >= cost
    bar(surf, x, y, w, frac, (130, 206, 70) if ready else (88, 140, 52), h=4)
    n = round(1 / cost)
    for i in range(1, n):
        mx = x + round(w * cost * i)
        pygame.draw.line(surf, INK, (mx, y), (mx, y + 3))
    text(surf, label, (x + w + 5, y - 3), color=(186, 236, 130) if ready else (150, 170, 130), size=13)
