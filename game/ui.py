"""Text and little HUD bits (crisp, non-antialiased so they match the pixel art)."""
import pygame

INK = (26, 22, 24)
TEXT = (250, 240, 220)
_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def text(surf, msg, pos, color=TEXT, size=16, center=False, outline=INK):
    """text with a 1px dark outline so it reads on any background"""
    f = font(size)
    img = f.render(msg, False, color)
    x, y = pos
    if center:
        x -= img.get_width() // 2
    if outline:
        ol = f.render(msg, False, outline)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            surf.blit(ol, (x + dx, y + dy))
    surf.blit(img, (x, y))
    return img.get_width()


class Toast:
    """a message that shows for a while at the bottom of the room"""

    def __init__(self):
        self.msg, self.t = None, 0.0

    def show(self, msg, secs=3.5):
        self.msg, self.t = msg, secs

    def update(self, dt):
        if self.t > 0:
            self.t -= dt

    def draw(self, surf, y=240):
        if self.msg and self.t > 0:
            text(surf, self.msg, (surf.get_width() // 2, y), center=True)


def checklist(surf, title, items, pos=(20, 70)):
    """items: list of (label, done)"""
    x, y = pos
    w = 8 + max(font(15).size(label)[0] for label, _ in items) + 14
    h = 14 + 12 * len(items) + 4
    box = pygame.Surface((max(w, font(15).size(title)[0] + 12), h), pygame.SRCALPHA)
    box.fill((20, 14, 12, 170))
    surf.blit(box, (x, y))
    pygame.draw.rect(surf, (120, 84, 56), (x, y, box.get_width(), h), 1)
    text(surf, title, (x + 6, y + 3), color=(246, 210, 120), size=15)
    for i, (label, done) in enumerate(items):
        iy = y + 16 + 12 * i
        pygame.draw.rect(surf, TEXT, (x + 6, iy + 1, 7, 7), 1)
        if done:
            pygame.draw.lines(surf, (140, 220, 110), False, [(x + 7, iy + 4), (x + 9, iy + 6), (x + 13, iy)], 2)
        text(surf, label, (x + 17, iy), color=(170, 160, 150) if done else TEXT, size=15, outline=None)


def bubble(surf, msg, pos, size=15):
    """speech bubble with a little tail pointing down at pos (x, y)"""
    f = font(size)
    w, h = f.size(msg)
    x, y = pos
    bw, bh = w + 10, h + 6
    bx = min(max(4, x - bw // 2), surf.get_width() - bw - 4)
    by = max(2, y - bh - 5)
    pygame.draw.rect(surf, INK, (bx - 1, by - 1, bw + 2, bh + 2), border_radius=4)
    pygame.draw.rect(surf, (252, 248, 236), (bx, by, bw, bh), border_radius=4)
    tx = min(max(bx + 6, x), bx + bw - 7)
    pygame.draw.polygon(surf, INK, [(tx - 4, by + bh), (tx + 4, by + bh), (tx, by + bh + 6)])
    pygame.draw.polygon(surf, (252, 248, 236), [(tx - 3, by + bh - 1), (tx + 3, by + bh - 1), (tx, by + bh + 4)])
    surf.blit(f.render(msg, False, INK), (bx + 5, by + 4))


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
