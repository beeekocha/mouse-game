"""Small one-shot effects (fart clouds...). Frames come from assets/fx/ (made by art/fx/gen_fx.py)."""
import json
import math
import random

import pygame

from settings import ASSETS

FX_DIR = ASSETS / "fx"


class FxAnim:
    def __init__(self, frames, durations, origin):
        self.frames, self.durations, self.origin = frames, durations, origin


def load_fx():
    meta = json.loads((FX_DIR / "fx.json").read_text())
    out = {}
    for name, d in meta.items():
        sheet = pygame.image.load(FX_DIR / d["file"]).convert_alpha()
        fw, fh = d["frame_size"]
        frames = [sheet.subsurface((i * fw, 0, fw, fh)).copy() for i in range(d["frames"])]
        out[name] = FxAnim(frames, d["durations_ms"], tuple(d["origin"]))
    return out


class Puff:
    """plays an FxAnim once at a screen point, drifting. x, y = floor point used for draw order."""
    on_top = False

    def __init__(self, anim, sx, sy, depth_x, depth_y, vx=0.0, vy=0.0, flip=False):
        self.anim, self.sx, self.sy, self.vx, self.vy = anim, sx, sy, vx, vy
        self.x, self.y = depth_x, depth_y
        self.frame, self.t, self.alive = 0, 0.0, True
        self.frames = [pygame.transform.flip(f, True, False) for f in anim.frames] if flip else anim.frames

    def update(self, dt):
        self.sx += self.vx * dt
        self.sy += self.vy * dt
        self.t += dt * 1000
        while self.alive and self.t >= self.anim.durations[self.frame]:
            self.t -= self.anim.durations[self.frame]
            self.frame += 1
            if self.frame >= len(self.frames):
                self.alive = False
                self.frame = len(self.frames) - 1
        return self.alive

    def draw(self, surf):
        ox, oy = self.anim.origin
        surf.blit(self.frames[self.frame], (round(self.sx) - ox, round(self.sy) - oy))


# ============================================================================ particles
GRAVITY = 420                                   # px/s^2 for flying bits


class Bit:
    """a little thing flying through the air: a chunk of smashed furniture, a water drop, a dust puff.
    x, y = floor point under it (draw order), z = height. When it lands it bounces, then either
    sticks to the floor (stick(bit) is called - e.g. stamp it onto the room's decals) or vanishes."""
    on_top = False

    def __init__(self, img, x, y, z, vx, vy, vz, bounces=1, stick=None, life=None, grav=GRAVITY, fade=False):
        self.img, self.x, self.y, self.z = img, x, y, z
        self.vx, self.vy, self.vz = vx, vy, vz
        self.bounces, self.stick, self.grav, self.fade = bounces, stick, grav, fade
        self.life = self.life0 = life
        self.alive = True

    def update(self, dt):
        if self.life is not None:
            self.life -= dt
            if self.life <= 0:
                return False
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vz -= self.grav * dt
        if self.z <= 0 and self.vz < 0:
            self.z = 0
            if self.bounces > 0:
                self.bounces -= 1
                self.vz *= -.35
                self.vx *= .5
                self.vy *= .5
            else:
                if self.stick:
                    self.stick(self)
                return False
        return True

    def draw(self, surf):
        img = self.img
        if self.fade and self.life is not None:
            img = img.copy()
            img.set_alpha(round(255 * max(0, self.life / self.life0)))
        surf.blit(img, (round(self.x - img.get_width() / 2), round(self.y - self.z - img.get_height())))


def dot(color, r=1, outline=None):
    """a tiny round particle image"""
    size = 2 * r + (2 if outline else 0)
    img = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2
    if outline:
        pygame.draw.circle(img, outline, (c, c), r + 1)
    pygame.draw.circle(img, color, (c, c), r)
    return img


class Shockwave:
    """ring on the floor expanding from a ground pound. hit(x, y) -> True once when the ring passes (x, y)"""

    def __init__(self, x, y, r_max=84, secs=.38):
        self.x, self.y, self.r, self.r_max, self.secs, self.t = x, y, 6.0, r_max, secs, 0.0
        self.hit_done = False

    def update(self, dt):
        self.t += dt
        self.r = 6 + (self.r_max - 6) * min(1, self.t / self.secs)
        return self.t < self.secs + .15

    def reaches(self, x, y):
        """is (x, y) on the ring right now (the floor is seen at an angle: ring is squashed vertically)"""
        d = ((x - self.x) ** 2 + ((y - self.y) * 2) ** 2) ** .5
        return abs(d - self.r) < 12

    def draw(self, surf):
        k = 1 - min(1, self.t / (self.secs + .15))
        for w, col, a in ((5, (90, 60, 40), 120), (2, (250, 236, 200), 220)):
            rect = pygame.Rect(0, 0, 2 * self.r, self.r)
            rect.center = (self.x, self.y)
            ring = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(ring, col + (round(a * k),), ring.get_rect(), w)
            surf.blit(ring, rect.topleft)


class Booger:
    """her sneeze projectile: flies straight, slowly drops, splats on whatever it hits.
    The level decides what it hit (check() is given a function that says what is at a floor point)."""
    on_top = False
    SPEED = 240

    def __init__(self, fly, splat, x, y, dx, dy, z=26):
        self.fly, self.splat = fly, splat
        self.x, self.y, self.z = x, y, z
        self.vx, self.vy, self.vz = dx * self.SPEED, dy * self.SPEED * .75, 20.0
        self.t, self.frame, self.splatted = 0.0, 0, False
        self.hit = None                         # what it hit: "floor", "wall", a prop name, "husband", "monster"

    def burst(self, what):
        if not self.splatted:
            self.splatted, self.hit, self.t, self.frame = True, what, 0.0, 0

    def update(self, dt, what_at):
        """what_at(x, y, z) -> None or name of what's there"""
        self.t += dt
        if self.splatted:
            durs = [.07, .09, .3]
            while self.frame < 3 and self.t >= durs[self.frame]:
                self.t -= durs[self.frame]
                self.frame += 1
            return self.frame < 3
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vz -= 90 * dt
        if self.z <= 0:
            self.z = 0
            self.burst("floor")
        else:
            hit = what_at(self.x, self.y, self.z)
            if hit:
                self.burst(hit)
        self.frame = int(self.t / .12) % 2
        return True

    def draw(self, surf):
        img = (self.splat if self.splatted else self.fly)[min(self.frame, 2 if self.splatted else 1)]
        surf.blit(img, (round(self.x) - 8, round(self.y - self.z) - 8))


# ============================================================================ level 2: the kitchen fight

ANGLE = {"right": 0.0, "down": math.pi / 2, "left": math.pi, "up": -math.pi / 2}


class Slash:
    """white crescent swoosh of her tail whip (Cult of the Lamb style), or a ring for the spin finisher.
    Follows the mouse (pass her as `who`)."""
    on_top = True

    def __init__(self, who, facing, step, ring=False):
        self.who, self.facing, self.step, self.ring = who, facing, step, ring
        self.x, self.y = who.x, who.y
        self.t, self.life = 0.0, (.2 if ring else .15)

    def update(self, dt):
        self.t += dt
        self.x, self.y = self.who.x, self.who.y
        return self.t < self.life

    def draw(self, surf):
        k = min(1.0, self.t / self.life)
        a = round(255 * (1 - k) ** .7)
        img = pygame.Surface((120, 90), pygame.SRCALPHA)
        cx, cy = 60, 50
        if self.ring:
            for r, w, col in ((35 + 14 * k, 8, (110, 70, 50)), (34 + 14 * k, 6, (255, 236, 168)),
                              (30 + 14 * k, 2, (255, 255, 255))):
                rect = pygame.Rect(0, 0, 2 * r, r)
                rect.center = (cx, cy)
                pygame.draw.ellipse(img, col + (a,), rect, max(1, round(w * (1 - k))))
            surf.blit(img, (round(self.x) - cx, round(self.y) - 14 - cy))
            return
        base = ANGLE[self.facing]
        span = math.radians(150)
        sweep = 1 if self.step % 2 else -1                     # alternate the swing direction
        R = 26 + 4 * k
        n = 16
        outer, inner = [], []
        for i in range(n + 1):
            u = i / n
            ang = base + sweep * (u - .5) * span
            w = 9 * math.sin(math.pi * u) * (1 - .4 * k) + .5
            ox, oy = math.cos(ang), math.sin(ang) * .62
            outer.append((cx + ox * R, cy + oy * R))
            inner.append((cx + ox * (R - w), cy + oy * (R - w)))
        pts = outer + inner[::-1]
        pygame.draw.polygon(img, (255, 236, 168, a), pts)                  # warm white swoosh...
        pygame.draw.polygon(img, (110, 70, 50, round(a * .8)), pts, 1)     # ...with a dark edge so it reads on anything
        pygame.draw.lines(img, (255, 255, 250, a), False, outer[2:-2], 2)
        fx, fy = math.cos(base), math.sin(base)
        surf.blit(img, (round(self.x + fx * 6) - cx, round(self.y - 22 + fy * 6) - cy))


class Telegraph:
    """red warning painted on the floor before one of his attacks (drawn under everything else).
    circle: (x, y, r)    lane: from (x, y) along (dx, dy) for `length` px, his body wide.
    `lock` = the attack is coming NOW: brighter."""

    def __init__(self, kind, x, y, r=0.0, dx=0.0, dy=0.0, length=0.0, t=0.0, lock=False):
        self.kind, self.x, self.y, self.r = kind, x, y, r
        self.dx, self.dy, self.length, self.t, self.lock = dx, dy, length, t, lock

    def draw(self, surf):
        pulse = .5 + .5 * math.sin(self.t * 18)
        fill_a = round((95 if self.lock else 55) + 35 * pulse)
        img = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        fill, edge = (230, 36, 36, fill_a), (255, 86, 70, 200 if self.lock else 150)
        if self.kind == "circle":
            rect = pygame.Rect(0, 0, 2 * self.r, self.r)
            rect.center = (round(self.x), round(self.y))
            pygame.draw.ellipse(img, fill, rect)
            pygame.draw.ellipse(img, edge, rect, 2)
            grow = min(1.0, self.t / .5)                             # inner ring shrinks in: "it lands HERE"
            inner = rect.inflate(-2 * self.r * (1 - grow), -self.r * (1 - grow))
            if inner.width > 4:
                pygame.draw.ellipse(img, (255, 120, 100, 120), inner, 1)
        else:
            px, py = -self.dy * 28, self.dx * 14                         # his feet: wide, not deep
            x0, y0 = self.x, self.y
            x1, y1 = x0 + self.dx * self.length, y0 + self.dy * self.length
            pts = [(x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)]
            pygame.draw.polygon(img, fill, pts)
            pygame.draw.polygon(img, edge, pts, 2)
            for i in range(1, 4):                                        # chevrons pointing the way
                u = (i / 4 + self.t * .8) % 1
                mx, my = x0 + self.dx * self.length * u, y0 + self.dy * self.length * u
                tip = (mx + self.dx * 8, my + self.dy * 8)
                pygame.draw.lines(img, (255, 150, 130, 150), False,
                                  [(mx + px * .5, my + py * .5), tip, (mx - px * .5, my - py * .5)], 2)
        surf.blit(img, (0, 0))


class Glob:
    """HIS sneeze: a giant booger flying straight at a fixed height until it splats on something.
    The level checks if it hit her (x, y = floor point under it)."""
    on_top = False

    def __init__(self, fly, splat, x, y, ux, uy, z=24, speed=120, z_rest=20):
        self.fly, self.splat = fly, splat
        self.x, self.y, self.z, self.z_rest = x, y, z, z_rest
        self.vx, self.vy = ux * speed, uy * speed * .8
        self.t, self.frame, self.splatted, self.age = 0.0, 0, False, 0.0
        self.hit = None

    def burst(self, what):
        if not self.splatted:
            self.splatted, self.hit, self.t, self.frame = True, what, 0.0, 0

    def update(self, dt, what_at):
        self.t += dt
        self.age += dt
        if self.splatted:
            durs = [.07, .09, .25]
            while self.frame < 3 and self.t >= durs[self.frame]:
                self.t -= durs[self.frame]
                self.frame += 1
            return self.frame < 3
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.z > self.z_rest:                                         # out of his snout, down to her height
            self.z = max(self.z_rest, self.z - 130 * dt)
        hit = what_at(self.x, self.y, self.z)
        if hit or self.age > 4:
            self.burst(hit or "floor")
        self.frame = int(self.t / .1) % 2
        return True

    def draw(self, surf):
        img = (self.splat if self.splatted else self.fly)[min(self.frame, 2 if self.splatted else 1)]
        w, h = img.get_size()
        if not self.splatted:                                            # its shadow on the floor
            pygame.draw.ellipse(surf, (40, 30, 30), (round(self.x) - 7, round(self.y) - 2, 14, 5))
        surf.blit(img, (round(self.x) - w // 2, round(self.y - self.z) - h // 2))


class Spark:
    """little white star burst where a hit lands"""
    on_top = True

    def __init__(self, x, y, z, big=False):
        self.x, self.y, self.z, self.big = x, y, z, big
        self.t, self.life = 0.0, .14 if not big else .2
        self.rot = random.random() * math.pi

    def update(self, dt):
        self.t += dt
        return self.t < self.life

    def draw(self, surf):
        k = self.t / self.life
        r = (6 + 10 * k) * (1.5 if self.big else 1)
        cx, cy = self.x, self.y - self.z
        for i in range(6):
            a = self.rot + i / 6 * 2 * math.pi
            r0 = r * .4
            p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
            p1 = (cx + math.cos(a) * r, cy + math.sin(a) * r)
            pygame.draw.line(surf, (255, 255, 240) if i % 2 else (255, 220, 120), p0, p1, 2 if k < .5 else 1)
        if k < .4:
            pygame.draw.circle(surf, (255, 255, 255), (round(cx), round(cy)), round(4 * (1 - k)))


class Pickup:
    """something lying on the floor to walk over (a cheese crumb: half a heart)"""
    on_top = False

    def __init__(self, img, x, y, kind="crumb", vx=0.0, vy=0.0):
        self.img, self.x, self.y, self.kind = img, x, y, kind
        self.z, self.vx, self.vy, self.vz = 10.0, vx, vy, 90.0
        self.t = random.random() * 3

    def update(self, dt, room):
        self.t += dt
        if self.z > 0 or self.vz > 0:                                    # pops out, bounces down
            self.x, self.y = room.move(self.x, self.y, self.vx * dt, self.vy * dt, (5, 3, 2))
            self.z += self.vz * dt
            self.vz -= 420 * dt
            if self.z <= 0:
                self.z, self.vz, self.vx, self.vy = 0.0, 0.0, 0.0, 0.0
        return True

    def draw(self, surf):
        bob = round(math.sin(self.t * 4) * 1.5) if self.z <= 0 else 0
        pygame.draw.ellipse(surf, (60, 44, 36), (round(self.x) - 6, round(self.y) - 3, 12, 4))
        surf.blit(self.img, (round(self.x - self.img.get_width() / 2), round(self.y - self.z - self.img.get_height() - 2 + bob)))


# ============================================================================ anime moments (title, her secret move)
def sunburst(surf, center, angle, colors=((255, 182, 214), (255, 222, 236)), n=16, alpha=255):
    """the anime 'magical moment' background: rays spinning out of a point"""
    w, h = surf.get_size()
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    layer.fill(colors[1] + (alpha,))
    cx, cy = center
    r = math.hypot(w, h)
    for i in range(n):
        a0 = angle + i * 2 * math.pi / n
        a1 = a0 + math.pi / n
        pygame.draw.polygon(layer, colors[0] + (alpha,), [(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)),
                                                          (cx + r * math.cos(a1), cy + r * math.sin(a1))])
    surf.blit(layer, (0, 0))


def twinkle(surf, x, y, size, color=(255, 255, 255)):
    """a 4-pointed pixel sparkle (size 1..4)"""
    x, y = round(x), round(y)
    if size <= 1:
        surf.set_at((x, y), color)
        return
    pygame.draw.line(surf, color, (x - size, y), (x + size, y))
    pygame.draw.line(surf, color, (x, y - size), (x, y + size))
    if size >= 3:
        pygame.draw.rect(surf, color, (x - 1, y - 1, 3, 3))


class Sparkles:
    """twinkling stars that pop up around a point (or the whole screen) and fade"""

    def __init__(self, rate=12, colors=((255, 255, 255), (255, 236, 140), (255, 190, 225))):
        self.rate, self.colors, self.items, self.acc = rate, colors, [], 0.0

    def burst(self, x, y, n=14, spread=40):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            s = random.uniform(30, 120)
            self.items.append([x, y, math.cos(a) * s, math.sin(a) * s * .8, 0.0, random.uniform(.4, .8),
                               random.choice(self.colors)])

    def update(self, dt, area=None):
        """area = (x0, y0, x1, y1): keep popping new ones in there"""
        if area:
            self.acc += self.rate * dt
            while self.acc >= 1:
                self.acc -= 1
                x0, y0, x1, y1 = area
                self.items.append([random.uniform(x0, x1), random.uniform(y0, y1), 0, -6, 0.0,
                                   random.uniform(.5, 1.1), random.choice(self.colors)])
        for s in self.items[:]:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[2] *= 1 - 3 * dt
            s[3] *= 1 - 3 * dt
            s[4] += dt
            if s[4] >= s[5]:
                self.items.remove(s)

    def draw(self, surf):
        for x, y, _, _, t, life, col in self.items:
            k = t / life
            size = 3 if k < .3 else 2 if k < .7 else 1      # pop big, then shrink away
            twinkle(surf, x, y, size if int(t * 14) % 3 else max(1, size - 1), col)


# ---------------------------------------------------------------------------- hearts + stars
HEART = [".KK.KK.",
         "KpPKPPK",
         "KpPPPPK",
         "KPPPPqK",
         ".KPPqK.",
         "..KqK..",
         "...K..."]
STAR = ["....K....",
        "...KZK...",
        "...KWK...",
        "KKKKZZKKK",
        "KZWZZZZzK",
        ".KZZZZzK.",
        "..KZZzK..",
        ".KZzKKzK.",
        ".KzK..KK.",
        ".KK......"]
CHARM_INK = {"K": (26, 22, 24), "P": (240, 72, 124), "p": (255, 168, 200), "q": (186, 40, 88),
             "Z": (255, 228, 90), "z": (214, 160, 40), "W": (255, 255, 240)}


def _pixel_sprite(rows, scale):
    img = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.set_at((x, y), CHARM_INK[ch])
    return pygame.transform.scale_by(img, scale) if scale != 1 else img


class Charms:
    """little pixel hearts and stars that pop up around someone, float up wobbling and blink out
    (the anime 'she's SO cute' effect)"""

    def __init__(self, rate=3.0, heart_share=.5):
        self.rate, self.heart_share, self.items, self.acc = rate, heart_share, [], 0.0
        self.sprites = {(kind, s): _pixel_sprite(rows, s) for kind, rows in (("heart", HEART), ("star", STAR))
                        for s in (1, 2)}

    def _new(self, x, y, vx, vy, life):
        kind = "heart" if random.random() < self.heart_share else "star"
        scale = 2 if random.random() < .45 else 1
        self.items.append(dict(x=x, y=y, vx=vx, vy=vy, t=0.0, life=life, img=self.sprites[(kind, scale)],
                               small=self.sprites[(kind, 1)], phase=random.uniform(0, 6.3),
                               wob=random.uniform(4, 10)))

    def burst(self, x, y, n=10, speed=(60, 140), start=0):
        """fly out of (x, y) - from `start` px out, so they don't cover whoever is in the middle"""
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            s = random.uniform(*speed)
            self._new(x + math.cos(a) * start, y + math.sin(a) * start * .9,
                      math.cos(a) * s, math.sin(a) * s * .8 - 20, random.uniform(.9, 1.5))

    def update(self, dt, area=None, around=None):
        """keep popping new ones in an area = (x0, y0, x1, y1), or around = (x, y, r0, r1): in a ring
        round someone (so they don't cover her face)"""
        if area or around:
            self.acc += self.rate * dt
            while self.acc >= 1:
                self.acc -= 1
                if around:
                    cx, cy, r0, r1 = around
                    a, r = random.uniform(0, 2 * math.pi), random.uniform(r0, r1)
                    x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * .9
                else:
                    x0, y0, x1, y1 = area
                    x, y = random.uniform(x0, x1), random.uniform(y0, y1)
                self._new(x, y, 0, -random.uniform(14, 26), random.uniform(1.4, 2.4))
        for p in self.items[:]:
            p["t"] += dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vx"] *= 1 - 2.5 * dt
            p["vy"] += (-22 - p["vy"]) * min(1, 2.5 * dt)              # settles into a gentle float up
            if p["t"] >= p["life"]:
                self.items.remove(p)

    def draw(self, surf):
        for p in self.items:
            t, k = p["t"], p["t"] / p["life"]
            if k > .75 and int(t * 16) % 2:                             # blink out at the end
                continue
            img = p["small"] if t < .08 else p["img"]                   # pop in small, then full size
            x = p["x"] + math.sin(t * 3 + p["phase"]) * p["wob"]
            surf.blit(img, img.get_rect(center=(round(x), round(p["y"]))))
