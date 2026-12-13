"""
Her moves - the SAME in every level. The level only decides what a hit does to whoever got hit.

  J / Z   tail whip; press again to chain: whip, whip, SPIN (the finisher hits twice, all round)
  K / L   dodge roll: curled up in a ball, nothing can hurt her mid-roll
  F / X   sneeze: one booger... or, with half the SNIFFLES meter saved up, a MEGA SNEEZE: three in a fan.
          The meter fills slowly by itself, and fast when her whips land.
  Aim assist: if he's close (and roughly in front of her), whips turn to him and boogers fly at him.

The level owns one Combat and:
  - passes her keys to key(key, target)          (target = whoever she's fighting, or None)
  - calls update(dt, target, what_at, on_splat) every frame; it returns the strikes that happened
    this frame: [(step, spin, (x, y), reach)] - step 1, 2, 3 = whip, whip, spin
  - draws the boogers / slashes / sparks (actors()) and the HUD (draw_hud)
"""
import math
import random

import pygame

from fx import Booger, Slash, Spark
from settings import (MOUSE_DIR, VIEW_W, KEYS_ATTACK, KEYS_ROLL, KEYS_SNEEZE,
                      KEYS_LEFT, KEYS_RIGHT, KEYS_UP, KEYS_DOWN, held)
import ui

SNEEZE_COST = .5                                  # of the sniffles meter, for a MEGA sneeze
SNIFFLE_REGEN = .03                               # per second, all by itself
SNIFFLE_PER_HIT = {1: .11, 2: .12, 3: .09}        # whip, whip, each spin hit
AIM_WHIP = 110                                    # px: he's this close -> she turns to him to whip
AIM_SNEEZE = (230, .62)                           # px, radians: he's this close and this far off her nose
DIRS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def strip(path, n, size=16):
    sheet = pygame.image.load(path).convert_alpha()
    return [sheet.subsurface((i * size, 0, size, size)).copy() for i in range(n)]


class Combat:
    def __init__(self, level, mouse, sfx, sniffles=SNEEZE_COST):
        self.level, self.mouse, self.sfx = level, mouse, sfx
        self.sniffles = sniffles
        self.mega = False                         # the sneeze that's coming is a mega one
        self.boogers, self.fx = [], []
        self.booger_fly = strip(MOUSE_DIR / "booger_fly.png", 2)
        self.booger_splat = strip(MOUSE_DIR / "booger_splat.png", 3)

    # ------------------------------------------------------------ input
    def key(self, key, target=None):
        """one of her combat keys? do it and return True"""
        m = self.mouse
        if key in KEYS_ROLL:
            keys = pygame.key.get_pressed()
            m.roll(held(keys, KEYS_RIGHT) - held(keys, KEYS_LEFT), held(keys, KEYS_DOWN) - held(keys, KEYS_UP))
        elif key in KEYS_ATTACK:
            m.whip(self.aim(target))
        elif key in KEYS_SNEEZE:
            mega = self.sniffles + 1e-6 >= SNEEZE_COST
            if m.sneeze():
                self.mega = mega
                if mega:
                    self.sniffles -= SNEEZE_COST
        else:
            return False
        return True

    def aim(self, target):
        """whip aim assist: the facing that points at him, if he's close"""
        m = self.mouse
        if target is None:
            return None
        dx, dy = target.x - m.x, (target.y - m.y) * 1.6
        if math.hypot(dx, dy) > AIM_WHIP:
            return None
        if abs(dx) > abs(dy):
            return "right" if dx > 0 else "left"
        return "down" if dy > 0 else "up"

    def gain(self, amount):
        self.sniffles = min(1.0, self.sniffles + amount)

    # ------------------------------------------------------------ boogers
    def fire(self, target):
        m = self.mouse
        dx, dy = DIRS[m.facing]
        z = {"down": 22, "up": 32}.get(m.facing, 27)
        sx, sy = m.x + dx * 13, m.y + max(dy, 0) * 4 + dy * 2
        ax, ay = dx, dy / .75                               # (boogers fly 3/4 speed up/down: perspective)
        if target is not None:                              # aim assist: the middle one straight at him
            tx, ty = target.x - sx, target.y - 6 - sy
            d = math.hypot(tx, ty)
            if 0 < d < AIM_SNEEZE[0] and (tx * dx + ty * dy) / d > math.cos(AIM_SNEEZE[1]):
                ax, ay = tx / d, ty / d / .75
        d = math.hypot(ax, ay)
        ax, ay = ax / d, ay / d
        for s in ((-.3, 0, .3) if self.mega else (0,)):
            ux, uy = ax - ay * s, ay + ax * s
            d = math.hypot(ux, uy)
            bg = Booger(self.booger_fly, self.booger_splat, sx, sy, ux / d, uy / d, z)
            bg.mega = self.mega
            self.boogers.append(bg)
        self.mega = False

    @staticmethod
    def hits_body(b, x, y, z):
        """does a booger at floor point (x, y), height z touch his big body? (belly and head too, not
        just his feet: what you see is what you hit)"""
        return abs(x - b.x) < 34 and -26 < y - b.y < 16 and z < getattr(b, "head_top", 120)

    # ------------------------------------------------------------ update
    def update(self, dt, target, what_at, on_splat):
        """returns this frame's strikes: [(step, spin, (x, y), reach)]"""
        m = self.mouse
        if not m.hidden and not m.pinned:
            self.gain(SNIFFLE_REGEN * dt)
        strikes = []
        for ev in m.events:
            if ev == "sneeze":
                self.fire(target)
            elif isinstance(ev, tuple):
                if ev[0] == "swing":
                    self.fx.append(Slash(m, m.facing, ev[1], ring=ev[1] == 3))
                elif ev[0] in ("whip_hit", "spin_hit"):
                    spin = ev[0] == "spin_hit"
                    step = 3 if spin else ev[1]
                    fx, fy = DIRS[m.facing]
                    at = (m.x, m.y) if spin else (m.x + fx * 22, m.y + fy * 14)
                    strikes.append((step, spin, at, 64 if spin else 50))
        for bg in self.boogers[:]:
            was = bg.splatted
            if not bg.update(dt, what_at):
                self.boogers.remove(bg)
            elif bg.splatted and not was:
                on_splat(bg)
        self.fx = [f for f in self.fx if f.update(dt)]
        return strikes

    @staticmethod
    def reaches(strike, x, y):
        step, spin, (px, py), reach = strike
        return math.hypot(x - px, (y - py) * 1.6) < reach

    def landed(self, strike, target):
        """a whip connected with him: spark, thwack, a tiny freeze, a bit of shake, sniffles"""
        step, spin, _, _ = strike
        m = self.mouse
        self.gain(SNIFFLE_PER_HIT[step])
        self.fx.append(Spark((m.x + target.x) / 2, (m.y + target.y) / 2 + 1, 30 + random.uniform(-6, 10), big=spin))
        self.sfx.play("thwack", pan=target.x / VIEW_W)
        lv = self.level
        lv.hitstop = max(getattr(lv, "hitstop", 0), .07 if spin else .05)
        lv.shake = max(lv.shake, 2.5 if spin else 1.6)

    def splat_hit(self, bg, target):
        """a booger got him"""
        self.fx.append(Spark(bg.x, bg.y, bg.z, big=True))
        self.sfx.play("thwack", pan=target.x / VIEW_W)
        lv = self.level
        lv.hitstop = max(getattr(lv, "hitstop", 0), .05)
        lv.shake = max(lv.shake, 2)

    # ------------------------------------------------------------ draw
    def actors(self):
        return list(self.boogers) + list(self.fx)

    def draw_hud(self, surf, halves, total):
        """top-left, the same in every level: hearts (in halves) + the sniffles meter"""
        ui.half_hearts(surf, halves, total, pos=(6, 4), scale=2)
        ui.meter(surf, self.sniffles, SNEEZE_COST, pos=(8, 22))
