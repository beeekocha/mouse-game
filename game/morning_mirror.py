"""Animated mirror close-ups and the husband's tiny morning challenges."""

import math

import pygame
import ui
from fx import sunburst, twinkle
from morning_portraits import brush_props, lipstick, portraits

PINK = (255, 168, 191)
MINT = (144, 230, 206)


def center(surf, msg, x, y, color=ui.TEXT, size=16):
    img = ui.render(msg, color, size)
    surf.blit(img, (x - img.get_width() // 2, y))


def vanity():
    """Inlaid wood, bevelled brass and a row of warm dressing-room bulbs."""
    out = pygame.Surface((236, 304))
    out.fill((45, 28, 31))
    rect = pygame.draw.rect
    rect(out, "#995037", (2, 2, 232, 300), border_radius=5)
    rect(out, "#de8b5b", (3, 3, 230, 298), 2, border_radius=4)
    rect(out, "#462931", (6, 6, 224, 224), border_radius=3)
    rect(out, "#ffcb7a", (8, 8, 220, 220), 1)
    for y in range(18, 228, 25):
        for x in (4, 231):
            for r, color in [(4, "#412334"), (3, "#ffb655"), (2, "#fff1bd")]:
                pygame.draw.circle(out, color, (x, y), r)
            out.set_at((x - 1, y - 1), "white")
    rect(out, "#573037", (5, 232, 226, 66), border_radius=3)
    rect(out, "#291a26", (7, 234, 222, 62), border_radius=3)
    rect(out, "#b97956", (7, 234, 222, 62), 1, border_radius=3)
    return out


# stage: time before the prompt, dialogue, and a list of (seconds, exposure).
# c = cuts, w = wash, h = hair, t = tired. The last exposure holds for input.
BEATS = {
    "look": (
        2.05,
        "Oh. Is that... me?",
        "It's just a little water, babe.",
        [(0, "c0"), (0.78, "w0"), (0.86, "c1"), (0.95, "w1"), (1.08, "c0")],
    ),
    "splash": (
        1.85,
        "It got on my FACE.",
        "I know. You're doing so well.",
        [(0, "w2"), (0.16, "c1"), (0.27, "w3"), (0.58, "c1"), (0.81, "w4"), (1.12, "w5")],
    ),
    "shake": (
        1.35,
        "Is there a towel?",
        "You're standing on it.",
        [(0, "w3"), (0.28, "c1"), (0.46, "w4"), (0.8, "w5")],
    ),
    "clean": (
        2.55,
        "Be honest. Would you date me?",
        "I'm married to you, babe.",
        [(0, "w7"), (0.12, "w6"), (0.21, "w7"), (0.29, "w6"), (0.42, "w8"), (0.89, "c2")],
    ),
    "wax": (
        2.8,
        "I used the amount it said.",
        "You used the whole pea?",
        [(0, "c2"), (0.53, "h0"), (1.23, "h1"), (1.86, "h2")],
    ),
    "fringe": (1.85, "Lisa? The lights went out.", "I can still see you.", [(0, "h3"), (0.24, "h4")]),
    "curl": (
        2.5,
        "One of them keeps getting up.",
        "You two have a lot in common.",
        [(0, "h6"), (0.22, "h5"), (0.68, "h6"), (0.86, "h7")],
    ),
    "pose": (
        2.15,
        "Quick. Before it moves.",
        "You look so nice, babe!",
        [(0, "h8"), (0.27, "h7"), (0.44, "h8"), (0.77, "c3"), (1.86, "t0"), (2.06, "c3")],
    ),
    "tired": (
        5.5,
        "I'm absolutely exhausted.",
        "Stay there. I'll come get you.",
        [
            (0, "h8"),
            (0.18, "t0"),
            (0.34, "c3"),
            (0.9, "t1"),
            (1.36, "t2"),
            (1.89, "t3"),
            (2.2, "t4"),
            (3.14, "t3"),
            (3.38, "t2"),
            (3.76, "t5"),
        ],
    ),
}

TAPS = {
    "look": ("Splash", "splash"),
    "splash": ("Rinse", "shake"),
    "clean": ("Dab wax", "wax"),
    "pose": ("Selfie", "tired"),
}
# start, drag vector, alternative keyboard key, next beat, middle of stroke
STROKES = {
    "wax": ((103, 30), (0, 84), pygame.K_DOWN, "fringe", "h3"),
    "fringe": ((46, 66), (137, 0), pygame.K_RIGHT, "curl", "h6"),
    "curl": ((121, 23), (0, 68), pygame.K_DOWN, "pose", "h8"),
}
CUES = {
    "look": [(1.02, "snort")],
    "splash": [(0.13, "splash"), (0.98, "pop")],
    "shake": [(0, "splash"), (0.6, "squish")],
    "clean": [(0, "swish"), (0.85, "sparkle")],
    "wax": [(0, "squish"), (0.53, "splat"), (1.23, "pop"), (1.86, "boing")],
    "fringe": [(0.24, "slap")],
    "curl": [(0.22, "boing"), (0.85, "pop")],
    "pose": [(0, "swish"), (0.27, "pop"), (0.77, "sparkle")],
    "tired": [(0, "click"), (0.15, "smooch"), (0.9, "skid"), (1.88, "yawn"), (3.75, "grunt")],
}


def portrait_cut(surf, image, t, warm=True):
    colors = ((238, 156, 136), (255, 208, 148)) if warm else ((66, 78, 68), (104, 118, 86))
    sunburst(surf, (240, 153), t * 0.33, colors=colors)
    pygame.draw.rect(surf, ui.INK, (86, 0, 308, 304))
    surf.blit(image, (90, 2))


def hairbrush():
    """Little lacquered paddle, with a brass ferrule, in a horizontal grip."""
    im = pygame.Surface((64, 28), pygame.SRCALPHA)
    rect = pygame.draw.rect
    rect(im, ui.INK, (25, 7, 39, 10), border_radius=4)
    rect(im, "#b04946", (26, 9, 36, 6), border_radius=3)
    rect(im, "#faac68", (33, 10, 24, 2))
    rect(im, ui.GOLD, (30, 8, 5, 8))
    for x in range(4, 30, 4):
        rect(im, ui.INK, (x, 15, 3, 11))
        rect(im, "#ead3ab", (x + 1, 17, 1, 8))
        pygame.draw.circle(im, "#ee7083", (x + 1, 25), 1)
    for i, c in enumerate((ui.INK, "#ad4343", "#ef8871")):
        rect(im, c, (i, 4 + i, 33 - 2 * i, 14 - 2 * i), border_radius=5)
    rect(im, "#ffedaa", (5, 7, 19, 2))
    return im


class Mirror:
    def __init__(self, sfx):
        self.sfx = sfx
        self.faces, self.scare = portraits()
        self.props, self.prints = brush_props(), lipstick()
        self.frame, self.brush = vanity(), hairbrush()
        self.shakes = 0
        self.enter("look")

    def enter(self, step):
        self.step, self.t = step, 0.0
        self.stroke = 0.0
        self.drag = None
        self.swing = 0.0
        self.flash = 0.0

    @property
    def ready(self):
        return self.t >= BEATS[self.step][0]

    @property
    def done(self):
        return self.step == "tired" and self.ready

    @property
    def close_up(self):
        return any(
            a <= self.t < b
            for a, b in {
                "look": [(0, 1.64)],
                "clean": [(0, 1.48)],
                "wax": [(1.86, 2.48)],
                "pose": [(0.77, 1.49)],
                "tired": [(0, 0.67), (2.09, 3.35)],
            }.get(self.step, ())
        )

    @property
    def face(self):
        if self.step == "shake" and self.shakes:
            return "w6" if self.shakes % 2 else "w7"
        if self.step in STROKES and self.stroke > 0.35:
            return STROKES[self.step][-1]
        frames = BEATS[self.step][-1]
        face = next(name for tm, name in reversed(frames) if self.t >= tm)
        # Small double-takes while waiting. No scaling or warping of the portraits.
        if self.ready and self.t % 3.4 < 0.16:
            return {"c0": "w1", "w5": "w4", "c2": "w8", "c3": "t0", "h7": "h6"}.get(face, face)
        return face

    def key(self, key):
        if not self.ready:
            return
        if self.step in TAPS and key in (pygame.K_a, pygame.K_SPACE):
            self.sfx.play("click", pan=0.25)
            self.enter(TAPS[self.step][1])
        elif self.step == "shake":
            side = (pygame.K_RIGHT, pygame.K_LEFT)[self.shakes % 2]
            if key in (side, pygame.K_a, pygame.K_SPACE):
                self.shakes += 1
                self.swing = 0.23
                self.sfx.play("squish", pan=0.1 if side == pygame.K_LEFT else 0.45)
                if self.shakes == 4:
                    self.enter("clean")

    def pointer(self, e):
        if e.type == pygame.WINDOWFOCUSLOST:
            self.drag = None
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.ready or not pygame.Rect(0, 0, 236, 304).collidepoint(e.pos):
                return
            if self.step in STROKES:
                self.drag = e.pos
            else:
                self.key(pygame.K_a)
        elif self.drag is not None and e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
            if e.type == pygame.MOUSEBUTTONUP and e.button != 1:
                return
            dx, dy = STROKES[self.step][1]
            x, y = self.drag
            self.drag = e.pos if e.type == pygame.MOUSEMOTION else None
            self.advance(((e.pos[0] - x) * dx + (e.pos[1] - y) * dy) / (dx * dx + dy * dy))

    def advance(self, delta):
        if delta <= 0:
            return
        old = self.stroke
        self.stroke = min(1.0, old + delta)
        if old == 0 or int(old * 4) != int(self.stroke * 4):
            self.sfx.play("brush", pan=0.23, volume=0.65)
        if math.isclose(self.stroke, 1.0):
            self.enter(STROKES[self.step][3])

    def update(self, dt, keys):
        last, self.t = self.t, self.t + dt
        self.swing = max(0.0, self.swing - dt)
        self.flash = max(0.0, self.flash - dt)
        for when, sound in CUES[self.step]:
            if last <= when < self.t:
                self.sfx.play(sound, pan=0.25, volume=0.78)
                if self.step == "tired" and when == 0:
                    self.flash = 0.12
        if (
            self.step in STROKES
            and self.ready
            and keys is not None
            and any(keys[key] for key in (pygame.K_a, pygame.K_SPACE, STROKES[self.step][2]))
        ):
            self.advance(dt / 1.05)

    def splash(self, surf, x, y):
        """Drops fan out and fall under gravity, with a smaller second splash."""
        for i in range(22):
            t = (0.23 - self.swing if self.swing else self.t) - i % 4 * 0.032
            if not 0 < t < 0.73:
                continue
            vx = (80 + 22 * (i % 7)) * (-1 if i % 2 else 1)
            vy = -120 - i * 37 % 180
            p = round(x + vx * t), round(y + vy * t + 450 * t * t)
            r = max(1, round((3 + i % 4) * (1 - t)))
            pygame.draw.circle(surf, "#5589bd", p, r + 1)
            pygame.draw.circle(surf, "#a9e4ff", p, r)
            pygame.draw.circle(surf, "white", (p[0] - 1, p[1] - 1), 1)

    def wax(self, surf):
        # The wax flies up from his side of the sink.
        k = min(1.0, self.t / 0.53)
        x = round(44 + 75 * k)
        y = round(265 - 220 * k - 75 * math.sin(math.pi * k))
        points = [
            (x - 12, y + 2),
            (x - 8, y - 4),
            (x - 1, y - 6),
            (x - 4, y - 13),
            (x + 5, y - 9),
            (x + 9, y - 4),
            (x + 12, y + 3),
            (x + 5, y + 2),
            (x, y + 5),
            (x - 6, y + 2),
        ]
        pygame.draw.polygon(surf, "#a3e9f4", points)
        pygame.draw.polygon(surf, "#405982", points, 1)
        pygame.draw.lines(surf, "white", False, [(x - 6, y - 2), (x + 2, y - 5), (x + 1, y - 8)], 2)

    def draw_brush(self, surf):
        (sx, sy), (dx, dy), _, _, _ = STROKES[self.step]
        k = self.stroke
        ox, oy = (0, 1) if dy else (1, 0)
        # Trail ends in the arrowhead. A tiny nudge demos the motion before the first input.
        for i in range(1, 10):
            if i / 10 > k:
                pygame.draw.circle(surf, ui.INK, (sx + i * dx // 10, sy + i * dy // 10), 2)
                pygame.draw.circle(surf, ui.GOLD, (sx + i * dx // 10, sy + i * dy // 10), 1)
        x, y = sx + dx, sy + dy
        triangle = [
            (x - ox * 6 - oy * 7, y - oy * 6 - ox * 7),
            (x + ox * 7, y + oy * 7),
            (x - ox * 6 + oy * 7, y - oy * 6 + ox * 7),
        ]
        pygame.draw.polygon(surf, ui.GOLD, triangle)
        pygame.draw.polygon(surf, ui.INK, triangle, 1)
        nudge = round(4 * math.sin(6 * self.t)) if not self.drag and k == 0 else 0
        img = self.brush if dy else pygame.transform.rotate(self.brush, 90)
        x, y = round(sx + k * dx) + nudge * ox, round(sy + k * dy) + nudge * oy
        surf.blit(img, (x - 16, y - 18) if dy else (x - 19, y - 47))
        ui.bar(surf, 55, 286, 128, k, MINT)

    def prompt(self, surf):
        if self.step == "tired":
            center(surf, "EXHAUSTED" if self.t > 1.1 else "PERFECT", 118, 264, ui.GOLD, 26)
        elif not self.ready:
            # Hold the expression for a beat before offering the next action.
            for i in range(3):
                pygame.draw.circle(
                    surf, ui.GOLD if int(self.t * 6) % 3 == i else (115, 81, 69), (109 + 9 * i, 273), 2
                )
        elif self.step in STROKES:
            self.draw_brush(surf)
            down = STROKES[self.step][1][1]
            center(surf, "Drag down" if down else "Drag right", 118, 263, ui.GOLD, 26)
        elif self.step == "shake":
            center(surf, "Shake dry!", 118, 258, ui.GOLD, 26)
            center(surf, ("Right" if self.shakes % 2 == 0 else "Left") + f"  or tap A    {self.shakes}/4", 118, 280)
        else:
            y = 260 + round(1.3 * math.sin(6 * self.t))
            pygame.draw.rect(surf, "#ae6045", (35, y + 3, 24, 23), border_radius=4)
            pygame.draw.rect(surf, ui.GOLD, (35, y, 24, 23), border_radius=4)
            center(surf, "A", 47, y + 4, ui.INK, 26)
            center(surf, TAPS[self.step][0], 137, 265, ui.GOLD, 26)

    def draw_portrait(self, surf, face, size, *, cut_time=None):
        """Keep the grooming effects inside the glass, on their own layer."""
        if size == 300:
            portrait_cut(
                surf, self.faces[size][face], self.t if cut_time is None else cut_time, self.step != "look"
            )
            canvas = surf.subsurface((90, 2, 300, 300))
        else:
            canvas = surf.subsurface((10, 10, 216, 216))
            canvas.blit(self.faces[size][face], (0, 0))
        if (face, size) in self.props:
            canvas.blit(*self.props[face, size])
        if face in ("h1", "h7"):
            # The same stubborn curl, now peeking out of the pompadour.
            x, y = (0.55, 0.155) if face == "h1" else (0.465, 0.109)
            points = []
            for i in range(32):
                a = i * 0.19
                dx = math.sin(a) * 0.036
                dy = (1 - math.cos(a)) * 0.037 + 0.043 * i / 32
                points.append((round((x + dx) * size), round((y - dy) * size)))
            pygame.draw.lines(canvas, (41, 24, 22), False, points, 3)
            pygame.draw.lines(canvas, (120, 82, 57), False, points[1:13])
        if face == "t6":
            canvas.blit(*self.prints[0])
        elif face in ("t7", "t8"):
            canvas.blits(self.prints)

    def draw(self, surf, label, count):
        step, t = self.step, self.t
        if self.close_up:
            if step == "look" and t < 0.52:
                surf.blit(self.scare[int(t >= 0.16)], (0, 0))
                return
            self.draw_portrait(surf, self.face, 300)
            if self.flash:
                veil = pygame.Surface((480, 304))
                veil.fill("white")
                veil.set_alpha(round(185 * self.flash / 0.12))
                surf.blit(veil, (0, 0))
            if step == "pose":
                twinkle(surf, 218, 33, 4 + round(4 * abs(math.sin(t * 10))))
            return
        surf.blit(self.frame, (0, 0))
        self.draw_portrait(surf, self.face, 216)
        if step in ("splash", "shake"):
            self.splash(surf, 118, 139)
        if step == "wax" and t < 1.23:
            self.wax(surf)
        if step in ("pose", "clean"):
            for i, (x, y) in enumerate(((22, 114), (193, 28), (55, 207), (203, 174), (104, 25))):
                size = round(5 * math.sin(4 * t + i * 1.4))
                if size > 0:
                    twinkle(surf, x, y, size)
        _, him, lisa, _ = BEATS[step]
        if step == "tired" and t < 2.09:
            him, lisa = "How long was I in there?", "I just saw you age."
        elif step == "wax" and t > 2.45:
            him, lisa = "It said extra hold.", "It's holding on to the ceiling."
        elif step == "fringe" and t > 4.4:
            him, lisa = "Are you still there?", "Babe, brush to the right."
        center(surf, him, 118, 242)
        self.prompt(surf)
        ui.panel(surf, (242, 241, 223, 57), fill=(35, 23, 30, 245))
        surf.blit(ui.render("LISA", PINK), (252, 249))
        surf.blit(ui.render(lisa), (252, 263))
        pygame.draw.line(surf, (104, 75, 65), (252, 277), (454, 277))
        surf.blit(ui.render(label, MINT), (252, 283))
        counter = ui.render(f"{count} done", ui.GOLD)
        surf.blit(counter, (454 - counter.get_width(), 283))
