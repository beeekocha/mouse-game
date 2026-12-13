"""Lisa's chores and the little tornado she leaves in her wake."""

import math
import random

import pygame
import ui
from fx import Sparkles, twinkle
from settings import VIEW_W

# Caption, destination, facing, sound on completion, layers removed, layers added.
JOBS = (
    ("Making the bed", 301, 155, "up", "swish", ("duvet",), ()),
    ("Cooking breakfast", 402, 117, "up", "ding", (), ("pan",)),
    ("Doing laundry", 337, 222, "left", "squish", ("laundry",), ()),
    ("Ironing shirts", 366, 218, "right", "swish", ("shirt",), ("folded",)),
    ("Mopping the floor", 347, 176, "right", "squish", ("prints",), ()),
    ("Packing two lunches", 404, 115, "up", "pickup", ("pan",), ("packed",)),
    ("Watering the plant", 300, 228, "left", "pour", (), ("flowers",)),
    ("Booking the cab", 427, 113, "up", "cab", (), ()),
)
# Deal one absurd side job between each pair of real chores. Once the main work is
# finished, keep drawing from the shuffled deck until he takes the selfie.
PILLOW = "Fluffing his pillow"
SOCK = "Catching a runaway sock"
CLOCK = "Buying you five minutes"
BUNNY = "Herding dust bunnies"
TEA = "Saving the karak"
KEYS = "Finding both sets of keys"
PLANT = "Teaching the plant to dance"
TOWER = "Building Burj Laundry"
TRAFFIC = "Checking Sheikh Zayed Road"
MAIL = "Clearing the inbox"
TOAST = "Catching the toast"
BREEZE = "Turning down the AC"
EXTRAS = (
    (PILLOW, 321, 153, "up", "boing", (), ()),
    (SOCK, 326, 205, "left", "squeak", (), ()),
    (CLOCK, 361, 110, "right", "ding", (), ()),
    (BUNNY, 323, 169, "right", "pop", (), ()),
    (TEA, 311, 186, "down", "gulp", (), ()),
    (KEYS, 409, 125, "right", "pickup", (), ()),
    (PLANT, 302, 228, "left", "giggle", (), ()),
    (TOWER, 354, 222, "right", "ding", (), ()),
    (TRAFFIC, 444, 121, "left", "cab", (), ()),
    (MAIL, 347, 184, "down", "whoosh", (), ()),
    (TOAST, 363, 123, "up", "pop", (), ()),
    (BREEZE, 318, 209, "left", "swish", (), ()),
)
DASH, FINISH, PERIOD = 0.29, 1.16, 1.38
INK, GOLD, RED = ui.INK, ui.GOLD, "#dc5367"


def outlined(surf, color, rect, r=3):
    pygame.draw.rect(surf, color, rect, border_radius=r)
    pygame.draw.rect(surf, INK, rect, 1, border_radius=r)


def extra_action(surf, label, k, lisa):
    """Tiny prop routines. k goes from zero to one while she works."""
    arc = math.sin(math.pi * k)
    bounce = abs(math.sin(2 * math.pi * k))
    cx, cy = round(lisa.x), round(lisa.y - lisa.z)
    if label == PILLOW:
        w = 32 + round(19 * arc)
        x, y = 277, 64 - round(45 * arc)
        outlined(surf, "#fff8df", (x - w // 2, y - 7, w, 15 + round(6 * bounce)), 6)
        pygame.draw.line(surf, "#b89e82", (x - 10, y), (x + 5, y + 2))
        for i in range(9):
            px = x + round((i - 4) * 10 * arc)
            py = y + round(k * k * (i % 4) * 14)
            if px > 239:
                pygame.draw.line(surf, "white", (px, py), (px + 3, py - 3), 2)
    elif label == SOCK:
        x, y = round(255 + 44 * k), 181 - round(12 * abs(math.sin(k * math.pi * 4)))
        for side in (-1, 1):
            pygame.draw.line(surf, INK, (x + side * 3, y + 4), (x + side * 7 * math.cos(k * 19), y + 11), 2)
        outlined(surf, "white", (x - 6, y - 14, 13, 21))
        outlined(surf, "white", (x - 6, y - 2, 22, 9))
        surf.fill(RED, (x - 5, y - 11, 11, 2))
        for a in (0, 4):
            surf.fill(INK, (x + a, y - 7, 2, 3))
        surf.fill("#ff96ac", (x + 10, y, 5, 5))
    elif label == CLOCK:
        for i in (1, 2):
            a = -k * math.tau * i * 1.4
            pygame.draw.line(
                surf, INK, (382, 14), (382 + math.sin(a) * (3 + i * 2), 14 - math.cos(a) * (3 + i * 2)), 2
            )
        ui.text(surf, "+5 min", (396, 9 - round(k * 8)), color=GOLD)
    elif label == BUNNY:
        for i in range(3):
            x = round(456 - 76 * k) - i * 13
            y = 133 + 8 * i - round(14 * abs(math.sin(10 * k + i)))
            for s in (-1, 1):
                pygame.draw.ellipse(surf, INK, (x + s * 3 - 2, y - 13, 5, 10))
                pygame.draw.ellipse(surf, "#c1adad", (x + s * 3 - 1, y - 12, 3, 8))
            outlined(surf, "#dccbc3", (x - 7, y - 6, 15, 12), 6)
            surf.fill(INK, (x - 4, y - 3, 2, 3))
            surf.fill(INK, (x + 1, y - 3, 2, 3))
            surf.fill(RED, (x - 1, y, 2, 2))
        pygame.draw.line(surf, INK, (335, 146), (364, 122), 3)
        pygame.draw.ellipse(surf, "#fff1e1", (355, 103, 23, 32), 2)
    elif label == TEA:
        x, y = cx, cy - 59
        for i in range(3):
            a = i * math.tau / 3 + k * math.tau
            px, py = round(x + 42 * math.cos(a)), round(y - 26 - 25 * math.sin(a))
            outlined(surf, "#f3eeee", (px - 7, py - 12, 15, 19))
            surf.fill("#c37847", (px - 5, py - 8, 11, 12))
            surf.fill("#fff4cc", (px - 4, py - 9, 8, 2))
            pygame.draw.line(surf, "white", (px, py - 15), (px + math.cos(k * 14) * 3, py - 21), 2)
    elif label == KEYS:
        for sign in (-1, 1):
            x, y = round(418 + sign * 21 * math.sin(k * math.tau)), round(64 - 40 * arc)
            pygame.draw.circle(surf, INK, (x, y), 6)
            pygame.draw.circle(surf, GOLD, (x, y), 5, 3)
            pygame.draw.line(surf, INK, (x, y + 5), (x, y + 18), 5)
            pygame.draw.line(surf, GOLD, (x, y + 5), (x, y + 18), 3)
            surf.fill(GOLD, (x, y + 15, 6, 2))
    elif label == PLANT:
        for i in range(3):
            x, y = 248 + i * 11, 174 - round(16 * k + 4 * math.sin(12 * k + i))
            surf.fill(INK, (x, y, 4, 3))
            pygame.draw.lines(surf, INK, False, [(x + 3, y), (x + 3, y - 6), (x + 6, y - 5)], 2)
        for dx in (-4, 4):
            pygame.draw.circle(surf, "white", (263 + dx, 206), 4)
            pygame.draw.circle(surf, INK, (264 + dx, 205), 2)
        pygame.draw.arc(surf, INK, (258, 207, 11, 7), math.pi, math.tau, 2)
    elif label == TOWER:
        # A ribbon window per towel, with the spire balanced on the last one.
        for i in range(int(14 * min(1, k * 1.8))):
            w = 42 - i * 2
            x, y = 395 - w // 2 + round(math.sin(k * 17) * i * 0.7), 147 - i * 7
            outlined(surf, ("#86d6bb", "#ff92ab", "#fff7d0", "#83baff")[i % 4], (x, y, w, 9))
            surf.fill("white", (x + 3, y + 2, w - 7, 1))
            if i == 13:
                pygame.draw.line(surf, INK, (x + 8, y), (x + 8, y - 29), 2)
                twinkle(surf, x + 8, y - 30, 5)
    elif label == TRAFFIC:
        for i in range(6):
            x = round(255 + 24 * i + 17 * min(1, k * 3) + 5 * math.sin(k * 13 + i))
            y = 134 + 11 * (i % 2)
            color = ("#f19d57", "#d95464", "#7bdcd6")[i % 3]
            outlined(surf, color, (x + 4, y - 6, 14, 9))
            outlined(surf, color, (x, y, 23, 9))
            surf.fill("#b6ecfa", (x + 10, y - 4, 5, 4))
            for dx in (5, 17):
                pygame.draw.circle(surf, INK, (x + dx, y + 8), 3)
        ui.text(surf, "BEEP!", (317, 103 - round(7 * bounce)), color=GOLD)
    elif label == MAIL:
        for i in range(7):
            t = (k + i / 7) % 1
            x = round(348 + (1 if i % 2 else -1) * t * 93)
            y = round(120 - t * 90 + 10 * math.sin(15 * t + i))
            outlined(surf, "#ffe7bb", (x - 9, y - 6, 19, 13))
            pygame.draw.lines(surf, "#986547", False, [(x - 8, y - 5), (x, y + 1), (x + 8, y - 5)])
    elif label == TOAST:
        for i in range(2):
            x = round(365 + 30 * (k if i else 1 - k))
            y = round(45 - (34 - i * 13) * arc)
            outlined(surf, "#ad592c", (x - 9, y - 7, 19, 17))
            outlined(surf, "#ffcd77", (x - 7, y - 5, 15, 13))
            pygame.draw.rect(surf, GOLD, (x - 4, y - 3, 8, 6))
    elif label == BREEZE:
        for i in range(14):
            x, y = round(456 - 210 * ((k + i / 14) % 1)), 105 + i * 9
            twinkle(surf, x, y, 3, "#a8e7ff")
            pygame.draw.line(surf, "white", (x + 3, y), (x + 13, y))
        outlined(surf, "#e4fcff", (280, 147, 13, 24))
        surf.fill(RED, (284, 150, 5, 4))
        ui.text(surf, "16 C", (262, 133), color="#a2e6ff")


class Rush:
    def __init__(self, room, lisa, sfx):
        self.lisa, self.sfx = lisa, sfx
        self.layers = {**room.decor, **room.overlays}
        for key in ("duvet", "prints", "shirt", "iron", "laundry"):
            self.layers[key].show()
        self.count, self.main, self.t = 0, 0, 0.0
        self.deck = []
        self.side_job = False
        self.job = None
        self.stars = Sparkles()
        self.wake = []
        self.start = (0, 0)

    @property
    def done(self):
        return self.main == len(JOBS)

    @property
    def label(self):
        if self.done:
            return "Cab downstairs!"
        return self.job[0] if self.job else ""

    def depart(self, ready):
        self.t = 0.0
        # Preserve cause and effect (cook before packing, wash before ironing).
        # Random interludes change on replay. Never delay the cab for an extra.
        if self.main == len(JOBS) - 1:
            self.side_job = not ready
        else:
            self.side_job = bool(self.main and not self.side_job)
        if self.side_job:
            if not self.deck:
                self.deck = random.sample(EXTRAS, len(EXTRAS))
            if abs(self.deck[-1][1] - self.lisa.x) < 32:
                far = max(range(len(self.deck)), key=lambda i: abs(self.deck[i][1] - self.lisa.x))
                self.deck[-1], self.deck[far] = self.deck[far], self.deck[-1]
            self.job = self.deck.pop()
        else:
            self.job = JOBS[self.main]
        m = self.lisa
        self.start = m.x, m.y
        m.facing = "left" if self.job[1] < m.x else "right"
        m.set_state("run")
        self.sfx.play("whoosh", volume=0.8, pan=m.x / VIEW_W)

    def update(self, dt, ready):
        self.stars.update(dt)
        for p in self.wake:
            p[2] += dt
        self.wake = [p for p in self.wake if p[2] < 0.26]
        m = self.lisa
        if self.done:
            m.facing = "left"
            m.set_state("idle")
            m._advance(dt)
            return
        if self.job is None or self.t >= PERIOD:
            self.depart(ready)
        before, self.t = self.t, self.t + dt
        _, x, y, facing, sound, remove, add = self.job
        if self.t < DASH:
            sx, sy = self.start
            k = self.t / DASH
            self.wake.append([m.x, m.y - m.z, 0.0])
            m.x, m.y = sx + (x - sx) * k, sy + (y - sy) * k
            m.z = 18 * math.sin(math.pi * k)
            m._advance(2.7 * dt)
            return
        if before < DASH:
            self.sfx.play("skid", volume=0.55, pan=x / VIEW_W)
            m.facing = facing
            m.set_state("walk")
        m.x, m.y = x, y
        m.z = 4 * abs(math.sin(18 * (self.t - DASH))) if self.t < FINISH else 0
        m._advance(3 * dt)
        if self.t < FINISH:
            k = (self.t - DASH) / (FINISH - DASH)
            if self.job[0] == SOCK:
                m.x -= 36 * (1 - k)
                m.z += 12 * abs(math.sin(math.pi * 4 * k))
            elif self.job[0] == BUNNY:
                m.x += 42 * math.sin(math.pi * k)
            elif self.job[0] == PLANT:
                self.layers["flowers"].offset = (round(5 * math.sin(22 * k)), 0)
                m.z += 15 * abs(math.sin(12 * k))
            elif self.job[0] == BREEZE:
                m.x -= 39 * math.sin(math.pi * k)
                m.z += 23 * math.sin(math.pi * k)
            if remove == ("duvet",):
                self.layers["duvet"].offset = (0, -round(8 * abs(math.sin(15 * self.t))))
            if "shirt" in remove:
                self.layers["iron"].offset = (-round(36 * abs(math.sin(15 * self.t))), 0)
            if "laundry" in remove:
                self.layers["laundry"].offset = (0, -round(15 * abs(math.sin(14 * self.t))))
        if before < FINISH <= self.t:
            for key in remove:
                self.layers[key].hide()
            for key in add:
                self.layers[key].show()
            self.layers["iron"].offset = (0, 0)
            self.stars.burst(x, y - 42, 13)
            self.sfx.play(sound, volume=0.85 if sound == "cab" else 0.6, pan=x / VIEW_W)
            self.count += 1
            if not self.side_job:
                self.main += 1
            self.layers["flowers"].offset = (0, 0)
            m.set_state("idle")

    def wind(self, surf):
        """Draw curved speed streaks through the path she took and little expanding dust rings."""
        if not self.wake:
            return
        for i, (offset, width) in enumerate(((10, 1), (21, 2), (30, 1), (39, 1))):
            pts = [
                (x, y - offset + 3 * math.sin(23 * t))
                for x, y, t in self.wake
                if t < 0.24 - i * 0.025 and math.hypot(x - self.lisa.x, y - self.lisa.y + self.lisa.z) > 15
            ]
            if len(pts) >= 2:
                pygame.draw.lines(surf, (255, 247, 218), False, pts, width)
        for x, y, t in self.wake[::4]:
            r = 2 + round(21 * t)
            pygame.draw.ellipse(surf, (255, 247, 218), (x - r, y - r - 10 * t, 2 * r, r + 2), 1)
        sx, sy = self.start
        for i in range(3):
            r = 8 + self.t * 25
            pygame.draw.arc(
                surf, "white", (sx - r, sy - 12 - i * 7, 2 * r, 9), self.t * 14 + i, self.t * 14 + i + 4, 1
            )

    def draw(self, surf):
        self.wind(surf)
        self.stars.draw(surf)
        if not self.job or self.done or not DASH <= self.t < FINISH:
            return
        # Toss an egg, steam the shirt, push a mop or tip a little watering can.
        k = (self.t - DASH) / (FINISH - DASH)
        label = self.job[0]
        if self.side_job:
            extra_action(surf, label, k, self.lisa)
        elif label == "Cooking breakfast":
            x, y = 365 + round(k * 28), 42 - round(32 * math.sin(math.pi * k))
            pygame.draw.ellipse(surf, "white", (x - 7, y - 3, 14, 7))
            pygame.draw.circle(surf, "#ffc33b", (x, y), 2)
        elif label == "Ironing shirts":
            for i in range(3):
                lift = round((k + i / 3) % 1 * 24)
                pygame.draw.circle(surf, "#fffae9", (409 + i * 6, 153 - lift), 2 + lift // 6, 1)
        elif label == "Mopping the floor":
            x = 389 + round(26 * math.sin(k * 13))
            pygame.draw.line(surf, "#663838", (364, 137), (x, 151), 3)
            pygame.draw.line(surf, "#edb265", (364, 137), (x, 151))
            for dx in range(-8, 9, 3):
                pygame.draw.line(surf, "#d9efff", (x, 149), (x + dx, 158), 3)
        elif label == "Watering the plant":
            pygame.draw.rect(surf, "#468cb7", (276, 166, 15, 11), border_radius=3)
            pygame.draw.line(surf, "#468cb7", (277, 175), (269, 169), 4)
            for i in range(5):
                t = (k * 2 + i / 5) % 1
                pygame.draw.circle(surf, "#87ddff", (269 - 9 * t, 170 + 21 * t * t), 2)
        elif label == "Booking the cab":
            pygame.draw.rect(surf, "#2a2131", (398, 72, 14, 21), border_radius=2)
            pygame.draw.rect(surf, "#84edbc", (400, 74, 10, 14))
            twinkle(surf, 403, 79, 3)
