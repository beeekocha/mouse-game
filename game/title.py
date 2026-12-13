"""The start screen: MOUSER - the big little life of two mice (the bedroom + the kitchen are just the
first chapters). Spinning pink anime rays and a big cheese moon behind the two of them:
  HER  floating in a cutely squished magical-girl pose (sparkly eyes / wink), hearts and stars popping up
       around her, twirling every few seconds in a burst of them.
  HIM  floating next to her FAST ASLEEP, standing up, a glass of karak balanced on his head. A snot bubble
       swells and shrinks with every snore until it POPS: he jolts awake, the glass does a full flip in the
       air and lands back on his head without spilling a drop... and he's asleep again.
The menu offers a new game, chapter skips, help and quit.

Arrows / W S choose, Enter / Space / E pick (or the mouse: hover + click). Esc goes back / quits.
main.py reads `choice` after every update: a level name -> start that level, "quit" -> close.
"""
import json
import math
import random

import pygame

from settings import VIEW_W, VIEW_H, MOUSE_DIR, HUSBAND_DIR, ROOMS_DIR, KEYS_UP, KEYS_DOWN, KEYS_USE, KEYS_JUMP
from combat import strip
from fx import Sparkles, Charms, sunburst
import ui

GAME_TITLE = "MOUSER"
TAGLINE = "the big little life of two mice"
MENU = [("Start game", "bedroom"), ("Skip to level 2: the kitchen", "kitchen"),
        ("Skip to level 3: getting ready", "morning"),
        ("How to play", "help"), ("Quit", "quit")]
GOLD, SOFT, DIM, PINK = ui.GOLD, ui.TEXT, ui.DIM, (255, 190, 205)
TWIRL_EVERY, TWIRL_SECS = 3.2, .6
HER = (62, 186)                      # where she floats (centre of the pose)
HIM = (182, 176)                     # where he floats (asleep)
MOON = (122, 146, 76)                # the cheese moon behind them: x, y, radius
SHADOW_Y = 268
MENU_X = 356                         # centre of the title + menu column

# his snooze: snore in / out (the bubble swells on every snore out), POP on the 3rd one, then he's startled
BREATH, BREATHS, STARTLE = 2.4, 3, 1.5
POP_AT = BREATHS * BREATH - BREATH / 2          # at the top of the last snore out
NAP = POP_AT + STARTLE                          # one whole loop
FLIP = .6                                       # the glass's flip off his head (s)
BUBBLE = ((205, 236, 255, 140), (70, 116, 160), (255, 255, 255))      # fill, rim, shine

HELP = [                                            # (kind, left, right)
    ("head", "HER MOVES  (levels 1 and 2)", ""),
    ("key", "WASD / arrows", "move          Shift (hold) run - he hears it!"),
    ("key", "C / Ctrl (hold)", "sneak - totally silent"),
    ("key", "Space", "jump     (again in the air: fart jump!)"),
    ("key", "J", "tail whip   (J J J = whip, whip, SPIN)"),
    ("key", "K", "dodge roll - nothing can touch you mid-roll"),
    ("key", "F", "sneeze a booger - in his eye, he's dazed"),
    ("key", "", "half a SNIFFLES bar saved up = MEGA SNEEZE (3 boogers)"),
    ("key", "E", "use / pick up / hold to work"),
    ("gap", "", ""),
    ("head", "LEVEL 1 - THE BEDROOM", ""),
    ("note", "Wake him up (try a couple of things...). Then RUN.", ""),
    ("gap", "", ""),
    ("head", "LEVEL 2 - THE KITCHEN", ""),
    ("note", "Fight him off while you make him karak.", ""),
    ("gap", "", ""),
    ("head", "LEVEL 3 - GETTING READY", ""),
    ("note", "Tap A to wash. Drag the brush or hold A. Help Lisa roll him to the cab!", ""),
    ("gap", "", ""),
    ("foot", "R  retry      Shift+R  restart the level      Esc  menu", ""),
]


class TitleScreen:
    def __init__(self, mouse_anims, sfx):
        self.sfx = sfx
        self.sel, self.page, self.choice = 0, "menu", None
        self.t = 0.0
        self.items = []                                 # (rect, index) of the menu lines, for the mouse
        self.pose = [pygame.transform.scale_by(f, 2) for f in strip(MOUSE_DIR / "title_pose.png", 4, 80)]
        meta = json.loads((HUSBAND_DIR / "title_pose.json").read_text())
        F = meta["frame"]
        self.him_pose = [pygame.transform.scale_by(f, 2) for f in strip(HUSBAND_DIR / "title_pose.png", 3, F)]
        self.him_at = [{k: ((x - F / 2) * 2, (y - F / 2) * 2) for k, (x, y) in a.items()} for a in meta["frames"]]
        self.glass = pygame.transform.scale_by(pygame.image.load(ROOMS_DIR / "kitchen" / "item_mug.png").convert_alpha(), 2)
        self.sparkles = Sparkles(rate=6)
        self.charms = Charms(rate=2.6)
        self.twirl_at = 1.2
        self.moon = self._cheese_moon(MOON[2])
        self.nap_t = 1.0                                # where he is in his snooze loop
        self.snore_step = -1
        self.drops, self.zs, self.z_t = [], [], .4      # bubble splash, floating Zzz

    @staticmethod
    def _cheese_moon(r):
        """a big crescent moon made of cheese (holes and all)"""
        size = 2 * r + 4
        img = pygame.Surface((size, size), pygame.SRCALPHA)
        c = (size // 2, size // 2)
        pygame.draw.circle(img, (26, 22, 24), c, r + 2)
        pygame.draw.circle(img, (255, 214, 92), c, r)
        pygame.draw.circle(img, (240, 184, 60), (c[0] + 6, c[1] + 6), r - 4, 6)          # shaded rim
        for hx, hy, hr in ((-30, -24, 9), (-44, 14, 7), (-14, 30, 11), (-24, -50, 5), (-50, -6, 4), (-6, 50, 5)):
            pygame.draw.circle(img, (226, 160, 46), (c[0] + hx, c[1] + hy), hr)
            pygame.draw.circle(img, (200, 130, 36), (c[0] + hx + 1, c[1] + hy + 1), hr - 2)
        bite = pygame.Surface((size, size), pygame.SRCALPHA)                              # the crescent cut
        pygame.draw.circle(bite, (0, 0, 0, 255), (c[0] + r * .55, c[1] - r * .35), r * .85)
        img.blit(bite, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        return img

    # ------------------------------------------------------------ input
    def key(self, key):
        if self.page == "help":
            if key in KEYS_USE + KEYS_JUMP + (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.page = "menu"
                self.sfx.play("click", volume=.5)
            return
        if key == pygame.K_ESCAPE:
            self.choice = "quit"
        elif key in KEYS_UP:
            self.move(-1)
        elif key in KEYS_DOWN:
            self.move(1)
        elif key in KEYS_USE + KEYS_JUMP:
            self.pick()

    def mouse(self, e):
        if self.page == "help":
            if e.type == pygame.MOUSEBUTTONDOWN:
                self.page = "menu"
                self.sfx.play("click", volume=.5)
            return
        for rect, i in self.items:
            if rect.collidepoint(e.pos):
                if e.type == pygame.MOUSEMOTION and i != self.sel:
                    self.sel = i
                    self.sfx.play("click", volume=.35)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.sel = i
                    self.pick()

    def move(self, d):
        self.sel = (self.sel + d) % len(MENU)
        self.sfx.play("click", volume=.5)

    def pick(self):
        what = MENU[self.sel][1]
        if what == "help":
            self.page = "help"
            self.sfx.play("click", volume=.6)
        else:
            self.sfx.play("squeak_jump" if what != "quit" else "click")
            self.choice = what

    # ------------------------------------------------------------ update / draw
    def update(self, dt):
        self.t += dt
        hx, hy = HER
        self.sparkles.update(dt, (hx - 70, hy - 90, hx + 70, hy + 60))
        self.charms.update(dt, around=(hx, hy - 12, 52, 72))
        if self.t >= self.twirl_at:                                 # *twirl* - in a burst of hearts + stars
            self.twirl_at = self.t + TWIRL_EVERY
            self.charms.burst(hx, hy - 10, 12, start=44)
            self.sparkles.burst(hx, hy - 10, 16, 70)
            self.sfx.play("sparkle", volume=.35)
        self.update_him(dt)

    def update_him(self, dt):
        before = self.nap_t
        self.nap_t = (self.nap_t + dt) % NAP
        c = self.nap_t
        pan = HIM[0] / VIEW_W
        if c < POP_AT:
            step = int(c / (BREATH / 2))                            # snore out (bubble grows), snore in, ...
            if step != self.snore_step:
                self.snore_step = step
                self.sfx.play("snore_out" if step % 2 == 0 else "snore_in", volume=.22, pan=pan)
            self.z_t -= dt
            if self.z_t <= 0:                                       # Zzz floating up off his head
                self.z_t = 1.1
                hx, hy = self.him_point("head")
                self.zs.append([hx + 18, hy - 30, 0.0, random.choice(("z", "Z"))])
        if before < POP_AT <= c or (c < before and before < POP_AT):           # POP!
            self.snore_step, self.zs = -1, []                       # (he is awake: no more Zzz)
            bx, by, r = self.bubble(POP_AT - 1e-3)
            self.sfx.play("pop", pan=pan)
            self.sfx.play("squeak_jump", volume=.5, pan=pan)
            for _ in range(10):
                a = random.uniform(0, 2 * math.pi)
                v = random.uniform(50, 120)
                self.drops.append([bx + math.cos(a) * r, by + math.sin(a) * r, math.cos(a) * v, math.sin(a) * v - 40, 0.0])
        if before < POP_AT + FLIP <= c:                             # the glass lands back on his head. clink.
            self.sfx.play("click", volume=.7, pan=pan)
        for d in self.drops[:]:
            d[0] += d[2] * dt; d[1] += d[3] * dt; d[3] += 260 * dt; d[4] += dt
            if d[4] > .6:
                self.drops.remove(d)
        for z in self.zs[:]:
            z[2] += dt
            z[0] += (14 + 6 * math.sin(z[2] * 3)) * dt
            z[1] -= 16 * dt
            if z[2] > 2.2:
                self.zs.remove(z)

    # ------------------------------------------------------------ her
    def her(self):
        """her pose right now: frame, angle, position"""
        since = self.t - (self.twirl_at - TWIRL_EVERY)
        twirl = 0 <= since < TWIRL_SECS and self.t > 1.0
        k = min(1.0, since / TWIRL_SECS)
        angle = 360 * (k * k * (3 - 2 * k)) if twirl else 9 * math.sin(self.t * 1.7)    # spin / gentle sway
        frame = int(self.t * 3) % 2 + (2 if (self.t // TWIRL_EVERY) % 2 else 0)        # squish bounce; eyes <-> wink
        y = HER[1] + math.sin(self.t * 2.1) * 6 - (14 * math.sin(math.pi * k) if twirl else 0)
        return self.pose[frame], angle, (HER[0], round(y))

    # ------------------------------------------------------------ him
    def him(self):
        """his pose right now: frame index, angle, position"""
        c = self.nap_t
        if c < POP_AT:
            frame = 1 if (c % BREATH) < BREATH / 2 else 0           # breathing out / in
        else:
            frame = 2 if c - POP_AT < 1.0 else 0                    # !!? ... and back to sleep
        jolt = 0.0
        if POP_AT <= c < POP_AT + .35:
            jolt = -10 * math.sin(math.pi * (c - POP_AT) / .35)
        angle = 5 * math.sin(self.t * .9)
        y = HIM[1] + math.sin(self.t * 1.3 + 1.5) * 5 + jolt
        return frame, angle, (HIM[0], round(y))

    def him_point(self, name):
        """where his nose / the top of his head is on screen right now (follows the tilt)"""
        frame, angle, (x, y) = self.him()
        dx, dy = self.him_at[frame][name]
        a = math.radians(angle)
        return x + dx * math.cos(a) + dy * math.sin(a), y - dx * math.sin(a) + dy * math.cos(a)

    def bubble(self, c=None):
        """the snot bubble: centre + radius in screen px (radius 0 = no bubble)"""
        c = self.nap_t if c is None else c
        if c >= POP_AT:
            return 0, 0, 0
        swell = .5 - .5 * math.cos(2 * math.pi * (c % BREATH) / BREATH)
        r = 2 * (1.5 + 5.5 * (c / POP_AT) ** 1.4 + 2.5 * swell)
        nx, ny = self.him_point("nose")
        return nx - 5 - r * .8, ny + 6 + r * .3, r

    def draw_him(self, surf):
        frame, angle, (x, y) = self.him()
        img = self.him_pose[frame]
        rot = pygame.transform.rotate(img, angle) if abs(angle) > .5 else img
        surf.blit(rot, rot.get_rect(center=(x, y)))

        # the glass of karak on his head (it flips when he jolts awake - not a drop spilled)
        hx, hy = self.him_point("head")
        s = self.nap_t - POP_AT
        spin, lift = angle, 0.0
        if 0 <= s < FLIP:
            k = s / FLIP
            spin, lift = angle - 360 * k, 34 * math.sin(math.pi * k)
        g = pygame.transform.rotate(self.glass, spin)
        a = math.radians(angle)
        gx, gy = hx - 15 * math.sin(a), hy - 15 * math.cos(a) - lift          # its centre sits 15px above the head
        surf.blit(g, g.get_rect(center=(round(gx), round(gy))))

        # the snot bubble
        bx, by, r = self.bubble()
        if r > 1:
            n = round(r / 2)                                    # drawn at 1x, then doubled (pixel art)
            b = pygame.Surface((2 * n + 3, 2 * n + 3), pygame.SRCALPHA)
            c = (n + 1, n + 1)
            pygame.draw.circle(b, BUBBLE[0], c, n)
            pygame.draw.circle(b, BUBBLE[1], c, n, 1)
            if n >= 3:
                sx, sy = c[0] - n // 2, c[1] - n // 2
                b.fill(BUBBLE[2], (sx, sy, 1, 2)); b.fill(BUBBLE[2], (sx + 1, sy - 1, 1, 1))
            b = pygame.transform.scale_by(b, 2)
            surf.blit(b, b.get_rect(center=(round(bx), round(by))))
        for d in self.drops:
            surf.fill((190, 228, 252), (round(d[0]), round(d[1]), 2, 2))
        if 0 <= s < .12:                                       # the pop flash
            bx, by, r = self.bubble(POP_AT - 1e-3)
            for i in range(8):
                a = i * math.pi / 4
                pygame.draw.line(surf, (255, 255, 255), (bx + math.cos(a) * r * .7, by + math.sin(a) * r * .7),
                                 (bx + math.cos(a) * (r + 8), by + math.sin(a) * (r + 8)), 2)
        if 0 <= s < 1.0:
            ui.text(surf, "?!", (round(hx) + 20, round(hy) - 34), color=(255, 255, 255), size=26, center=True)
        for zx, zy, zt, ch in self.zs:
            if zt > 1.7 and int(zt * 12) % 2:
                continue
            ui.text(surf, ch, (round(zx), round(zy)), color=(255, 255, 255), size=16 if ch == "z" else 26)

    def draw_backdrop(self, surf):
        sunburst(surf, (MOON[0], MOON[1]), self.t * .25, colors=((255, 176, 210), (255, 214, 232)), n=18)
        mx, my, r = MOON
        surf.blit(self.moon, (mx - r - 2, my - r - 2 + round(math.sin(self.t * .8) * 2)))

    def draw(self, surf):
        self.draw_backdrop(surf)
        if self.page == "help":
            self.draw_help(surf)
            return

        # soft shadows under the two of them (they float), him, her, then her hearts + stars
        shadow = pygame.Surface((70, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (120, 40, 90, 70), shadow.get_rect())
        for x in (HER[0], HIM[0]):
            surf.blit(shadow, (x - 35, SHADOW_Y))
        self.draw_him(surf)
        img, angle, (hx, hy) = self.her()
        rot = pygame.transform.rotate(img, angle) if abs(angle) > .5 else img
        surf.blit(rot, rot.get_rect(center=(hx, hy)))
        self.sparkles.draw(surf)
        self.charms.draw(surf)

        # the name, wobbling letter by letter, and the tagline
        w = sum(ui.measure(ch, 60)[0] for ch in GAME_TITLE) + 5 * (len(GAME_TITLE) - 1)
        x = MENU_X - w // 2
        for i, ch in enumerate(GAME_TITLE):
            cy = 26 + round(math.sin(self.t * 3 + i * .7) * 3)
            ui.text(surf, ch, (x, cy), color=GOLD, size=60)
            x += ui.measure(ch, 60)[0] + 5
        ui.message(surf, TAGLINE, MENU_X, 84, color=PINK, max_w=240)

        # the menu, on its own panel
        top, step = 122, 26
        ui.panel(surf, (MENU_X - 112, top - 12, 224, step * len(MENU) + 4))
        self.items = []
        for i, (label, _) in enumerate(MENU):
            iy = top + i * step
            on = i == self.sel
            size = 26 if on and ui.measure(label, 26)[0] < 196 else 16
            w, h = ui.measure(label, size)
            ty = iy - (h - 9) // 2
            if on:
                nudge = round(math.sin(self.t * 6) * 2)
                surf.blit(ui.render(">", GOLD), (MENU_X - w // 2 - 12 - nudge, iy))
            surf.blit(ui.render(label, GOLD if on else SOFT, size), (MENU_X - w // 2, ty))
            self.items.append((pygame.Rect(MENU_X - 110, iy - 9, 220, step - 2), i))

        blink = int(self.t * 1.6) % 2 == 0
        ui.message(surf, "W/S or arrows - choose      Enter - start      Esc - quit", VIEW_W // 2, VIEW_H - 18,
                   color=SOFT if blink else DIM)

    def draw_help(self, surf):
        ui.panel(surf, (12, 12, VIEW_W - 24, VIEW_H - 24), fill=(24, 17, 15, 250))
        ui.text(surf, "HOW TO PLAY", (VIEW_W // 2, 20), color=GOLD, size=26, center=True)
        y = 48
        for kind, left, right in HELP:
            if kind == "head":
                surf.blit(ui.render(left, GOLD), (28, y))
            elif kind == "note":
                surf.blit(ui.render(left, PINK), (36, y))
            elif kind == "foot":
                surf.blit(ui.render(left, DIM), (VIEW_W // 2 - ui.measure(left)[0] // 2, y))
            elif kind == "key":
                if left:
                    surf.blit(ui.render(left, GOLD), (36, y))
                surf.blit(ui.render(right, SOFT), (136, y))
            y += 6 if kind == "gap" else 12
        blink = int(self.t * 1.6) % 2 == 0
        txt = "Enter / Esc - back"
        surf.blit(ui.render(txt, SOFT if blink else DIM), (VIEW_W // 2 - ui.measure(txt)[0] // 2, VIEW_H - 28))
