"""
MONSTER HUSBAND - him, woken up too early: a huge grumpy mouse with red eyes and a floppy belly.
Art: assets/monster/ (made by art/monster/gen_monster.py - the same rig as the normal mice, drawn 1.9x bigger).

How he hunts you:
  - he HEARS you: running, walking, jumping, sneezing and farting make noise (Mouse.noise = how far it
    carries). Sneaking (or standing still) is silent - if you're quiet and not right next to him he goes
    to where he last heard you, then searches the room sniffing around.
  - CHARGE: when you're a bit away he scrapes the floor with a foot, snorts... and charges in a straight line.
    Jump over him, or step aside: he smashes into furniture (it's gone) or the wall and gets dazed.
  - BELLY FLOP: when you're close he hops up and slams his belly into the floor: a shockwave rolls out.
    Jump to dodge it.
  - anything that's in his way when he walks, he smashes.
  - if he catches you: TICKLE - he squashes you against his belly and jiggles it (the level runs that,
    you lose a heart).
  - a booger in the eye dazes him for a moment (then he's wiser for a few seconds).
  - her tail whip makes him flinch and stumble back; the SPIN finisher dazes him (with the same
    few seconds of being wiser afterwards). Rolling through him = he can't grab her.

The level reads `events` after every update: ("stomp",), ("boom",), ("pound", x, y), ("smash_prop", prop),
("caught",), ("say", text).
"""
import json
import math
import random

import pygame

from mouse import load_anims
from settings import MONSTER_DIR, VIEW_W

BOX = (28, 10, 3)             # his feet box: half width, up, down (feet planted wide, belly between them)
HOLD_Z = 18                   # how high he holds you while tickling: squashed against his belly
WALK_SPEED = 64
SEARCH_SPEED = 44
CHARGE_SPEED = 255
SEE = 62                      # px: this close he notices you even if you're quiet
POUND_RANGE = 54
CHARGE_RANGE = (95, 270)
UNSMASHABLE = {"bed"}


class Monster:
    box = BOX
    hw = BOX[0]
    unsmashable = UNSMASHABLE                 # furniture he walks around / bounces off instead of smashing

    def __init__(self, sfx, x=0, y=0):
        self.anims, self.origin = load_anims(MONSTER_DIR, "monster_anims.json")
        pts = json.loads((MONSTER_DIR / "monster_anims.json").read_text())["points"]
        ex, ey = pts["eye"]["front"]
        sx, sy = pts["eye"]["side"]
        self.eye = {"down": (ex, ey), "left": (sx, sy), "right": (-sx, sy)}    # where a booger splats
        self.head_top = pts["head_top"]                                        # for speech bubbles
        self.hold_z = HOLD_Z
        self.sfx = sfx
        self.x, self.y, self.z = x, y, 0.0
        self.facing = "down"
        self.anim, self.frame, self.t, self.done = "idle", 0, 0.0, False
        self.state, self.timer = "idle", 0.0
        self.on_top = False
        self.hop = None
        self.events = []
        self.aware, self.last_heard = False, None
        self.charge_cd, self.smash_cd = 2.2, 1.0
        self.charge_dir = (0.0, 0.0)
        self.push_t, self.detour_t, self.detour = 0.0, 0.0, (0.0, 0.0)
        self.smash_prop = None
        self.daze_immune, self.goo_t = 0.0, 0.0
        self.hit_flash, self.knock = 0.0, (0.0, 0.0)   # whipped: white flash + stumbling back
        self.roll_grace = 0.0                       # she just rolled through him: he can't grab her yet
        self._whites = {}
        self.wander = None
        self.hit_done = False
        meta = self.anims["smash"]["down"].extra
        self.hit_frame = meta.get("hit_frame", 2)

    # ------------------------------------------------------------ helpers
    def play(self, name, force=False):
        if force or name != self.anim:
            self.anim, self.frame, self.t, self.done = name, 0, 0.0, False

    def face(self, dx, dy):
        if abs(dx) > abs(dy) * .8:
            self.facing = "right" if dx > 0 else "left"
        elif dy or dx:
            self.facing = "down" if dy > 0 else "up"

    def set(self, state, timer=0.0):
        self.state, self.timer = state, timer

    def say(self, text):
        self.events.append(("say", text))

    def _snd(self, name, vol=1.0):
        self.sfx.play(name, volume=vol, pan=self.x / VIEW_W)

    @property
    def busy(self):
        """doing something you can't interrupt (cutscene / tickling)"""
        return self.state in ("hop", "roar", "grab", "gloat", "frozen")

    # ------------------------------------------------------------ things the level does to him
    def jump_down(self, start, end, z0=26, height=34):
        """the intro: leaps off the bed onto the floor"""
        self.x, self.y = start
        self.hop = dict(start=start, end=end, z0=z0, height=height, t=0.0, secs=.55)
        self.z, self.on_top = z0, True
        self.face(end[0] - start[0], end[1] - start[1])
        self.play("smash", force=True)
        self.frame = 1                                      # hopping up (frame 2 = coming down)
        self.set("hop")

    def roar(self):
        self.facing = "down"
        self.play("roar", force=True)
        self.set("roar")
        self._snd("roar")

    def blind(self):
        """booger in the eye"""
        if self.daze_immune > 0 or self.busy or self.state == "dazed":
            return False
        self.goo_t, self.daze_immune = 1.7, 4.5
        self.daze(1.7)
        self.say("EWW!!  MY EYES!")
        self._snd("grunt")
        return True

    def whipped(self, spin, fx, fy):
        """her tail whip landed (from fx, fy). False if it can't touch him right now"""
        if self.busy or self.state in ("land",) or self.z > 12:
            return False
        self.hit_flash = .1
        dx, dy = self.x - fx, self.y - fy
        d = math.hypot(dx, dy) or 1
        self.knock = (dx / d * (110 if spin else 70), dy / d * (80 if spin else 50))
        if spin and self.daze_immune <= 0 and self.state != "dazed":
            self.daze_immune = 4.5
            self.daze(1.3)
            self.say(random.choice(["OW!  MY TAIL!", "OOF!", "...did you just SPIN at me?!"]))
            self._snd("grunt")
        elif self.state in ("chase", "search", "windup", "idle"):
            self.play("dazed", force=True)
            self.set("flinch", .28)                         # stagger: cancels a wind-up
            self.aware, self.last_heard = True, (fx, fy)
        return True

    def daze(self, secs):
        self.play("dazed")
        self.set("dazed", secs)

    def grab(self):
        self.facing = "down"
        self.play("grab", force=True)
        self.set("grab")

    def let_go(self):
        self.play("idle")
        self.facing = "down"
        self.set("gloat", 1.1)
        self.charge_cd = max(self.charge_cd, 1.6)
        self.say(random.choice(["HAHAHA!", "TICKLE TIME!", "NEVER WAKE ME UP!"]))

    def freeze(self):
        self.play("idle")
        self.set("frozen")

    # ------------------------------------------------------------ update
    def _advance(self, dt):
        anim = self.anims[self.anim][self.facing]
        before = self.frame
        self.t += dt * 1000
        while not self.done and self.t >= anim.durations[self.frame]:
            self.t -= anim.durations[self.frame]
            if self.frame + 1 < len(anim.frames):
                self.frame += 1
            elif anim.loop:
                self.frame = 0
            else:
                self.done = True
        if self.frame != before and self.anim in ("walk", "charge") and self.frame in (0, 2):
            self._snd("stomp", .9 if self.anim == "charge" else .6)
            self.events.append(("stomp",))

    def update(self, dt, room, mouse):
        self.events.clear()
        self.charge_cd = max(0.0, self.charge_cd - dt)
        self.smash_cd = max(0.0, self.smash_cd - dt)
        self.daze_immune = max(0.0, self.daze_immune - dt)
        self.goo_t = max(0.0, self.goo_t - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.roll_grace = max(0.0, self.roll_grace - dt)
        kx, ky = self.knock
        if abs(kx) + abs(ky) > 1 and self.z <= 0:
            self.x, self.y = room.move(self.x, self.y, kx * dt, ky * dt, BOX)
            self.knock = (kx * (1 - 9 * dt), ky * (1 - 9 * dt))
        self.timer -= dt
        self._advance(dt)
        getattr(self, "_" + self.state)(dt, room, mouse)

    # ---- hearing
    def _listen(self, mouse):
        d = math.hypot(mouse.x - self.x, mouse.y - self.y)
        if mouse.hidden or mouse.pinned:
            return False, d
        hears = d < max(mouse.noise, SEE)
        if hears:
            self.aware, self.last_heard = True, (mouse.x, mouse.y)
        return hears, d

    def _caught(self, mouse):
        if getattr(mouse, "action", None) == "roll":
            self.roll_grace = .4
        if (mouse.hidden or mouse.pinned or mouse.invuln > 0 or self.roll_grace > 0 or mouse.z > 14
                or mouse.hop):
            return False
        if abs(mouse.x - self.x) < 26 and abs(mouse.y - self.y) < 14:
            self.events.append(("caught",))
            return True
        return False

    def _walk_to(self, dt, room, tx, ty, speed):
        """walk toward (tx, ty) sliding along furniture; smashes what's in the way. Returns distance left"""
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 2:
            self.play("idle")
            return d
        ux, uy = dx / d, dy / d
        if self.detour_t > 0:                               # stuck on the bed: step sideways for a bit
            self.detour_t -= dt
            ux, uy = self.detour
        step = min(d, speed * dt)
        nx, ny = room.move(self.x, self.y, ux * step, uy * step, BOX)
        moved = math.hypot(nx - self.x, ny - self.y)
        self.x, self.y = nx, ny
        self.face(ux, uy)
        self.play("walk")
        if moved < step * .3:
            self.push_t += dt
            if self.push_t > .35:
                self.push_t = 0.0
                props = [p for p in room.props_at(self.x + ux * 4, self.y + uy * 4, BOX, grow=2)
                         if p.name not in self.unsmashable]
                if props:                                   # SMASH whatever's in the way
                    self.smash_prop = props[0]
                    self._start_smash(props[0].solid[0] + props[0].solid[2] - 2 * self.x,
                                      props[0].solid[1] + props[0].solid[3] - 2 * self.y)
                else:
                    side = random.choice((-1, 1))
                    self.detour, self.detour_t = (-uy * side, ux * side), .8
        else:
            self.push_t = 0.0
        return d

    def _start_smash(self, dx, dy):
        self.face(dx, dy)
        self.play("smash", force=True)
        self.hit_done = False
        self.set("smash")
        self._snd("grunt")

    # ---- states
    def _idle(self, dt, room, mouse):
        self.play("idle")

    def _frozen(self, dt, room, mouse):
        self.play("idle")

    def _hop(self, dt, room, mouse):
        h = self.hop
        h["t"] += dt
        k = min(1.0, h["t"] / h["secs"])
        (x0, y0), (x1, y1) = h["start"], h["end"]
        self.x, self.y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        self.z = h["z0"] * (1 - k) + h["height"] * math.sin(math.pi * k)
        self.frame, self.done = (1 if k < .5 else 2), False
        if k >= 1:
            self.z, self.hop, self.on_top = 0.0, None, False
            self.events.append(("boom",))
            self._snd("boom")
            self.play("smash", force=True)
            self.frame = 3
            self.set("land", .45)

    def _land(self, dt, room, mouse):
        if self.timer <= 0:
            self.roar()

    def _roar(self, dt, room, mouse):
        if self.done:
            self.aware, self.last_heard = True, (mouse.x, mouse.y)
            self.smash_cd, self.charge_cd = max(self.smash_cd, 1.4), max(self.charge_cd, 2.0)   # a head start
            self.set("chase")

    def _gloat(self, dt, room, mouse):
        if self.timer <= 0:
            self.set("chase")

    def _grab(self, dt, room, mouse):
        pass                                                # the level runs the tickling

    def _dazed(self, dt, room, mouse):
        self.play("dazed")
        if self.timer <= 0:
            self.set("chase")

    def _flinch(self, dt, room, mouse):
        if self.timer <= 0:
            self.charge_cd = max(self.charge_cd, .6)
            self.set("chase")

    def _chase(self, dt, room, mouse):
        hears, d = self._listen(mouse)
        if self._caught(mouse):
            return
        if not self.last_heard:
            self.set("search")
            return
        if hears and d < POUND_RANGE and self.smash_cd <= 0:
            self.smash_prop = None
            self._start_smash(mouse.x - self.x, mouse.y - self.y)
            return
        if hears and CHARGE_RANGE[0] < d < CHARGE_RANGE[1] and self.charge_cd <= 0:
            self.face(mouse.x - self.x, mouse.y - self.y)
            self.play("windup", force=True)
            self.set("windup", .8)
            self._snd("grunt", .7)
            return
        left = self._walk_to(dt, room, *self.last_heard, WALK_SPEED)
        if left < 10 and not hears:                         # got there... nobody. Where did she go?
            self.set("search", random.uniform(4, 6))
            self.wander = None
            self.say(random.choice(["*sniff sniff*", "Where are you?!", "I can SMELL you..."]))

    def _search(self, dt, room, mouse):
        hears, d = self._listen(mouse)
        if hears:
            self.say(random.choice(["THERE you are!", "GOTCHA!", "I HEARD THAT!"]))
            self._snd("grunt")
            self.set("chase")
            return
        if self._caught(mouse):
            return
        if self.wander is None or self.timer <= 0 or math.hypot(self.wander[0] - self.x, self.wander[1] - self.y) < 8:
            fx0, fy0, fx1, fy1 = room.floor
            self.wander = (random.uniform(fx0 + 30, fx1 - 30), random.uniform(fy0 + 40, fy1 - 10))
            self.timer = random.uniform(2.5, 4)
        self._walk_to(dt, room, *self.wander, SEARCH_SPEED)

    def _windup(self, dt, room, mouse):
        self.face(mouse.x - self.x, mouse.y - self.y)
        if self.timer <= 0:
            dx, dy = mouse.x - self.x, mouse.y - self.y
            d = math.hypot(dx, dy) or 1
            self.charge_dir = (dx / d, dy / d)
            self.face(dx, dy)
            self.play("charge", force=True)
            self.set("charge", 1.25)
            self._snd("whoosh")

    def _charge(self, dt, room, mouse):
        ux, uy = self.charge_dir
        step = CHARGE_SPEED * dt
        nx, ny = room.move(self.x, self.y, ux * step, uy * step, BOX)
        moved = math.hypot(nx - self.x, ny - self.y)
        self.x, self.y = nx, ny
        if self._caught(mouse):
            self.charge_cd = 2.5
            return
        if moved < step * .4:                               # CRASH into something
            props = [p for p in room.props_at(self.x + ux * 4, self.y + uy * 4, BOX, grow=3)]
            smash = [p for p in props if p.name not in self.unsmashable]
            if smash:
                self.events.append(("smash_prop", smash[0]))
                self.daze(1.5)
            else:
                self.events.append(("boom",))
                self._snd("boom", .8)
                self.daze(1.1)
            self.charge_cd = 3.0
            return
        if self.timer <= 0:
            self.charge_cd = 2.4
            self.set("chase")

    def _smash(self, dt, room, mouse):
        if not self.hit_done and self.frame >= self.hit_frame:
            self.hit_done = True
            fx, fy = {"left": (-28, 0), "right": (28, 0), "up": (0, -6), "down": (0, 10)}[self.facing]   # under his belly
            self.events.append(("pound", self.x + fx, self.y + fy))
            self._snd("boom")
            if self.smash_prop is not None and self.smash_prop in room.props:
                self.events.append(("smash_prop", self.smash_prop))
            self.smash_prop = None
        if self.done:
            self.smash_cd = 2.2
            self.set("chase")

    # ------------------------------------------------------------ draw
    def draw(self, surf):
        splat = getattr(self, "splat_img", None)
        anim = self.anims[self.anim][self.facing]
        img = anim.frames[min(self.frame, len(anim.frames) - 1)]
        x, y = round(self.x), round(self.y)
        k = 1 - min(self.z / 60, 1) * .4
        sw, sh = round(96 * k), round(20 * k)
        shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, round(80 * k)), shadow.get_rect())
        surf.blit(shadow, (x - sw // 2, y - 9 + (20 - sh) // 2))
        ox, oy = self.origin
        surf.blit(img, (x - ox, y - oy - round(self.z)))
        if self.hit_flash > 0:                              # whipped: flash white
            if id(img) not in self._whites:
                self._whites[id(img)] = pygame.mask.from_surface(img).to_surface(
                    setcolor=(255, 255, 255, 160), unsetcolor=(0, 0, 0, 0))
            surf.blit(self._whites[id(img)], (x - ox, y - oy - round(self.z)))
        if self.goo_t > 0 and splat is not None and self.facing != "up":
            fx, fy = self.eye[self.facing]                  # one of his red eyes
            surf.blit(splat, (x + fx - 8, y + fy - 8 - round(self.z)))
