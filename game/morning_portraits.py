"""Chapter 3 mirror sprite loading. Keep the supplied artwork fixed between expressions."""

import pygame
from settings import HUSBAND_DIR

# The unwashed mouse stays absolutely still. Only two small eye sprites change.
# Rows and columns in mirror_eyes.png: sleepy / shut, glance left / glance right.
SLEEPY, SHUT, LEFT, RIGHT = range(4)
BEFORE = {
    "c0": (None, None),  # The supplied portrait, untouched
    "w0": (SLEEPY, SLEEPY),
    "w1": (None, SLEEPY),
    "w2": (SLEEPY, SHUT),
    "c1": (SHUT, SHUT),
    "w3": (SHUT, SHUT),
    "w4": (SLEEPY, None),
    "w5": (None, None),
    "w6": (RIGHT, RIGHT),
    "w7": (LEFT, LEFT),
}


def before_portraits(result):
    """Frame the face from the original 1752 x 2336 painting without stretching it."""
    original = pygame.image.load(HUSBAND_DIR / "mirror_before.png").convert()
    face = original.subsurface((0, 60, 1752, 1752))
    eyes = pygame.image.load(HUSBAND_DIR / "mirror_eyes.png")
    cell_w, cell_h = eyes.get_width() // 2, eyes.get_height() // 2
    # Feather the narrow edge of each eyelid into the existing eye socket.
    mask = pygame.Surface((82, 58), pygame.SRCALPHA)
    for inset in range(9):
        pygame.draw.ellipse(
            mask, (255, 255, 255, round(255 * inset / 8)), mask.get_rect().inflate(-2 * inset, -2 * inset)
        )
    # The eye centres in the square camera view and the corresponding sprite cells.
    anchors = ((596, 707, 184), (1156, 707, 359))
    for size, frames in result.items():
        base = pygame.transform.smoothscale(face, (size, size))
        scale = size / face.get_width()
        patches = {}
        for side, (x, y, sx) in enumerate(anchors):
            for state in range(4):
                sy = 237 if state < 2 else 234
                rect = mask.get_rect(center=(sx + state % 2 * cell_w, sy + state // 2 * cell_h))
                patch = eyes.subsurface(rect).convert_alpha()
                patch.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                patch = pygame.transform.smoothscale(patch, (round(254 * scale), round(180 * scale)))
                patches[side, state] = (patch, patch.get_rect(center=(round(x * scale), round(y * scale))))
        for name, pair in BEFORE.items():
            frame = base.copy()
            for side, state in enumerate(pair):
                if state is not None:
                    frame.blit(*patches[side, state])
            frames[name] = frame


# All clean expressions start with one of the two supplied paintings. The animation
# sheet supplies small eye and lip sprites only, never a replacement head.
BLINK, LOOK_UP, STARTLED, WINK, BLANK, DROWSY, YAWN, GAPE, SPENT = range(9)
# Lower half of the supplied sheet, eye sprite, lip sprite.
AFTER = {
    "w8": ("c2", BLINK, None),
    "c2": ("c2", None, None),
    "h0": ("c2", LOOK_UP, None),
    "h1": ("c2", LOOK_UP, STARTLED),
    "h2": ("c2", STARTLED, STARTLED),
    "h3": ("c2", BLINK, WINK),
    "h4": ("c2", STARTLED, STARTLED),
    "h5": ("c2", LOOK_UP, STARTLED),
    "h6": ("c2", BLINK, DROWSY),
    "h7": ("c3", LOOK_UP, STARTLED),
    "h8": ("c3", BLINK, WINK),
    "c3": ("c3", None, None),
    "t0": ("c3", WINK, None),
    "t1": ("c3", BLANK, BLANK),
    "t2": ("c3", DROWSY, DROWSY),
    "t3": ("c3", BLINK, YAWN),
    "t4": ("c3", GAPE, GAPE),
    "t5": ("c3", SPENT, SPENT),
    "t6": ("c3", DROWSY, BLANK),
    "t7": ("c3", STARTLED, STARTLED),
    "t8": ("c3", BLINK, None),
}


def expression_layers(sheet, size):
    """Register the two eyes and mouth independently to keep the original nose and moustache."""
    scale = size / 1024

    def sprite(cell, src, dst, radius):
        rect = pygame.Rect(src).move(cell % 3 * 418, cell // 3 * 418)
        tile = sheet.subsurface(rect).convert_alpha()
        mask = pygame.Surface(rect.size, pygame.SRCALPHA)
        for i in range(6):
            pygame.draw.rect(
                mask, (255, 255, 255, 51 * i), mask.get_rect().inflate(-2 * i, -2 * i), border_radius=radius
            )
        tile.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        target = pygame.Rect(*(round(z * scale) for z in dst))
        return pygame.transform.smoothscale(tile, target.size), target

    eyes, lips = {}, {}
    for i in range(9):
        eyes[i] = (
            sprite(i, (158, 161, 88, 58), (389, 421, 203, 126), 22),
            sprite(i, (266, 162, 62, 55), (648, 425, 133, 117), 17),
        )
        # Allow the mouth to open vertically under the moustache through the yawn.
        h, height = {YAWN: (64, 147), GAPE: (91, 186), SPENT: (79, 168)}.get(i, (48, 118))
        lips[i] = sprite(i, (199, 274, 96, h), (480, 692, 240, height), 14)
    return eyes, lips


def portraits():
    result = {216: {}, 300: {}}
    before_portraits(result)
    supplied = pygame.image.load(HUSBAND_DIR / "mirror_maker.png").convert()
    acting = pygame.image.load(HUSBAND_DIR / "mirror_acting.png")
    for size, frames in result.items():
        originals = {
            name: pygame.transform.smoothscale(supplied.subsurface((x, 1024, 1024, 1024)), (size, size))
            for name, x in (("c2", 0), ("c3", 1024))
        }
        eyes, lips = expression_layers(acting, size)
        for key, (base, look, mouth) in AFTER.items():
            frame = originals[base].copy()
            if look is not None:
                frame.blits(eyes[look])
            if mouth is not None:
                frame.blit(*lips[mouth])
            frames[key] = frame
    return result, tuple(
        pygame.transform.smoothscale(supplied.subsurface(rect), (480, 304))
        for rect in [(0, 244, 1024, 648), (72, 319, 880, 557)]
    )


# Temporary props are drawn on top of the portraits. The finished pompadour is in the upload.
# Sprites map to the same 1024-pixel canvas as the supplied mouse.
WIGS = {
    "h2": (0, (66, 0, 926, 448)),
    "h3": (1, (-19, -12, 877, 509)),
    "h4": (2, (151, -8, 845, 665)),
    "h5": (3, (159, 0, 778, 480)),
    "h6": (1, (159, -12, 874, 509)),
}


def brush_props():
    sheet = pygame.image.load(HUSBAND_DIR / "mirror_wigs.png").convert_alpha()
    props = {}
    for key, (index, box) in WIGS.items():
        img = sheet.subsurface((index % 2 * 768, index // 2 * 512, 768, 512))
        if key == "h6":
            img = pygame.transform.flip(img, True, False)
        for size in (216, 300):
            dest = pygame.Rect(*(round(z * size / 1024) for z in box))
            props[key, size] = (pygame.transform.smoothscale(img, dest.size), dest)
    return props


def lipstick():
    """Little red lip prints, used only during the kiss cutaway."""
    lips = pygame.Surface((38, 22), pygame.SRCALPHA)
    color = (182, 18, 54, 197)
    pygame.draw.polygon(
        lips, color, [(0, 10), (11, 2), (15, 2), (19, 5), (23, 2), (27, 2), (37, 10), (25, 9), (19, 11), (13, 9)]
    )
    pygame.draw.polygon(
        lips, color, [(0, 11), (12, 12), (19, 14), (25, 12), (37, 11), (27, 19), (19, 21), (11, 19)]
    )
    stamps = []
    for x, y, angle in [
        (130, 170, 24),
        (147, 102, -14),
        (192, 106, 22),
        (57, 77, -27),
        (149, 242, -35),
        (187, 253, 10),
        (117, 212, 26),
        (193, 176, -23),
        (247, 78, 32),
    ]:
        mark = pygame.transform.rotozoom(lips, angle, 0.85)
        stamps.append((mark, mark.get_rect(center=(x, y))))
    return stamps
