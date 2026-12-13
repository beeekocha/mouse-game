"""
BOSS: the monster husband in the kitchen (level 2) - a boss fight in the spirit of Cult of the Lamb.

He's the same Monster as in level 1 (monster.py: walking, smashing things in his way, charging, tickling)
plus a GRUMPINESS bar (his health) that her tail whips knock down, and attacks that are always
telegraphed with red marks on the floor first:
  - CHARGE      red lane: he paws the floor, locks on... and charges, ploughing straight through chairs, the
                table, crates... Crashes into the counters / walls -> dazed (free hits!).
  - BELLY FLOP  red circle around him (when you're close): SLAM + a shockwave ring (jump or roll it).
  - LEAP        red circle under YOU: he jumps up and belly-flops down right there. Move!
  - SNOT        "hah... HAAH..." ACHOO: a fan of giant boogers (phase 2: a ring of them). Roll through them.
  - TICKLE GRAB red circle right in front of him (when you're close): he lunges - caught = tickled
                (the level runs the tickling). Unlike level 1, just bumping into him doesn't count.
PHASE 2 at half grumpiness: he roars, moves faster, attacks more often, sneezes rings, chains charges.
At 0 he is WORN OUT: sits panting for a while (that's your chance to give him the coffee), then gets
up again a bit grumpy if you didn't.
The coffee: drink() (slurping), then morph() shrinks him back into his normal self (level runs the timing).

The level reads `events` after every update (on top of the Monster ones):
  ("slam", x, y, radius)      belly flop landed here (direct hit inside radius + shockwave)
  ("rammed", ux, uy)          his charge ran her over
  ("glob", x, y, ux, uy)      spawn one of his giant boogers flying (ux, uy)
  ("phase2",) ("tired",) ("recovered",)
"""
import math
import random

import pygame

from fx import Telegraph
from monster import Monster, BOX, POUND_RANGE
from mouse import load_anims
from settings import HUSBAND_DIR

MAX_HP = 160
PHASE2_AT = MAX_HP // 2
TIRED_SECS = 9.0
RECOVER_HP = round(MAX_HP * .4)   # he gets back up this grumpy if you don't give him the coffee in time
SPEED = {1: 60, 2: 76}
CHARGE_SPEED = {1: 250, 2: 285}
ATTACK_CD = {1: (1.5, 2.3), 2: (.8, 1.3)}
FLOP_PREP = {1: .55, 2: .4}
GRAB_PREP = {1: .55, 2: .42}
GRAB_R = 30                       # tickle grab reach (floor px, in front of him)
STAND_OFF = 46                    # he walks up to about here and then attacks (no bumping into her)
WINDUP = {1: .95, 2: .7}
LEAP_PREP = {1: .5, 2: .38}
LEAP_SECS = {1: .75, 2: .62}
FLOP_R, LEAP_R = 50, 56           # direct-hit radius of the belly flop / the leap landing (floor px)
GROW = 1.9                        # how much bigger the monster is drawn than the normal husband (gen_monster.S)
SNOUT = {"down": (0, 10, 58), "up": (0, -8, 70), "left": (-38, 2, 56), "right": (38, 2, 56)}   # dx, dy, z
NO_HIT = ("hop", "land", "roar", "phase", "tired", "leap", "grab", "frozen", "drink", "morph", "husband")
FRONT = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}


class Boss(Monster):
    depth_bias = -14                # little her stays drawn in front of his big belly unless she's behind him

    def __init__(self, sfx, x, y, unsmashable=()):
        super().__init__(sfx, x, y)
        self.unsmashable = set(unsmashable)
        self.hp = self.trail = float(MAX_HP)
        self.trail_t = 0.0
        self.phase = 1
        self.attack_cd = 2.0
        self.last_attack = None
        self.again = 0                      # phase 2: chain another charge / sneeze right away
        self.flash_t, self.tele_t = 0.0, 0.0
        self.aim, self.lane = (0.0, 1.0), 0.0
        self.target, self.leap = None, None
        self.push = (0.0, 0.0)
        self.mode = "monster"               # "husband" once the coffee kicked in
        self.morph_k, self.morph_show = 1.0, False
        self.monster_head = self.head_top
        self.hus_anims, self.hus_origin = load_anims(HUSBAND_DIR, "husband_anims.json")
        hus = self.hus_anims["idle"]["down"].frames[0]
        self.hus_head = self.hus_origin[1] - hus.get_bounding_rect().top
        self._white = {}
        self.pending, self._updating = [], False    # events from hurt() (called between updates)
        self.chained = False
        self.ploughed = set()                       # furniture this charge already ran through

    # ------------------------------------------------------------ helpers
    @property
    def busy(self):
        return self.state in NO_HIT + ("gloat", "serve")

    @property
    def speed(self):
        return SPEED[self.phase]

    def _emit(self, ev):
        (self.events if self._updating else self.pending).append(ev)

    def say(self, text):
        self._emit(("say", text))

    def attack_done(self):
        lo, hi = ATTACK_CD[self.phase]
        self.attack_cd = random.uniform(lo, hi)
        self.set("chase")

    def _caught(self, mouse):
        if mouse.dodge > 0:
            return False
        return super()._caught(mouse)

    def _lane_length(self, room, ux, uy, most=330):
        """how far a charge along (ux, uy) gets before he crashes into a counter / the wall (for the red lane;
        he ploughs straight through the furniture he can smash)"""
        fx0, fy0, fx1, fy1 = room.floor
        hw, up, down = BOX
        x, y, d, step = self.x, self.y, 0.0, 6
        while d < most:
            nx, ny = x + ux * step, y + uy * step
            if not (fx0 + hw <= nx <= fx1 - hw and fy0 + up <= ny <= fy1 - down):
                break
            if any(p.name in self.unsmashable for p in room.props_at(nx, ny, BOX)):
                break
            x, y, d = nx, ny, d + step
        return max(d, 20)

    # ------------------------------------------------------------ things the level does to him
    def hurt(self, dmg, fx, fy):
        """a hit landed (from her at fx, fy). False if he can't be hurt right now"""
        if self.state in NO_HIT or self.z > 12 or self.mode != "monster" or self.hp <= 0:
            return False
        self.hp = max(0.0, self.hp - dmg)
        self.flash_t, self.trail_t = .1, .5
        dx, dy = self.x - fx, self.y - fy
        d = math.hypot(dx, dy) or 1
        self.push = (dx / d * 70, dy / d * 50)
        if self.hp <= 0:
            self.wear_out()
        elif self.phase == 1 and self.hp <= PHASE2_AT:
            self.phase = 2
            self.facing = "down"
            self.play("roar", force=True)
            self.set("phase")
            self._snd("roar")
            self.say("I'M! NOT! A MORNING! MOUSE!!")
            self._emit(("phase2",))
        return True

    def wear_out(self):
        self.hp = 0.0
        self.z, self.hop, self.leap, self.on_top = 0.0, None, None, False
        self.facing = "down"
        self.play("tired", force=True)
        self.set("tired", TIRED_SECS)
        self.say("*huff*...  *puff*...")
        self._snd("grunt", .6)
        self._emit(("tired",))

    def serve(self):
        """she put the coffee down in front of him: he stops getting up again"""
        self.set("serve")

    def drink(self):
        self.facing = "down"
        self.play("drink", force=True)
        self.set("drink")

    def morph(self, k, show_husband):
        """shrinking back: k = monster scale (1 -> 1/GROW), show_husband = flicker to his normal self"""
        self.state = "morph"
        self.morph_k, self.morph_show = k, show_husband
        self.head_top = round((self.hus_head * GROW if show_husband else self.monster_head) * k)

    def become_husband(self):
        self.mode, self.state = "husband", "husband"
        self.anim, self.frame, self.t, self.done = "idle", 0, 0.0, False
        self.facing = "down"
        self.head_top = self.hus_head

    # ------------------------------------------------------------ update
    def update(self, dt, room, mouse):
        self.flash_t = max(0.0, self.flash_t - dt)
        self.tele_t += dt
        self.trail_t -= dt
        if self.trail_t <= 0 and self.trail > self.hp:
            self.trail = max(self.hp, self.trail - 60 * dt)
        px, py = self.push
        if abs(px) + abs(py) > 1 and self.z <= 0:
            self.x, self.y = room.move(self.x, self.y, px * dt, py * dt, BOX)
            self.push = (px * (1 - 10 * dt), py * (1 - 10 * dt))
        if self.mode == "husband":
            self.events.clear()
            self._advance_husband(dt)
            return
        self._updating = True
        super().update(dt, room, mouse)
        self._updating = False
        if self.pending:
            self.events[:0] = self.pending
            self.pending = []

    def _advance_husband(self, dt):
        anim = self.hus_anims[self.anim][self.facing]
        self.t += dt * 1000
        while self.t >= anim.durations[self.frame]:
            self.t -= anim.durations[self.frame]
            self.frame = (self.frame + 1) % len(anim.frames)

    # ---- states (the Monster ones: hop, land, idle, frozen, grab, gloat, search...)
    def _roar(self, dt, room, mouse):
        if self.done:
            self.attack_cd = max(self.attack_cd, 1.2)
            self.set("chase")

    def _phase(self, dt, room, mouse):
        if self.done:
            self.attack_cd = .6
            self.set("chase")

    def _dazed(self, dt, room, mouse):
        self.play("dazed")
        if self.timer <= 0:
            self.attack_cd = .5
            self.set("chase")

    def _tired(self, dt, room, mouse):
        self.play("tired")
        if self.timer <= 0:
            self.hp = self.trail = float(RECOVER_HP)
            self.roar()
            self.say("...still... GRUMPY!!")
            self.events.append(("recovered",))

    def _serve(self, dt, room, mouse):
        pass                                                # the level runs the coffee scene

    def _drink(self, dt, room, mouse):
        self.play("drink")

    def _morph(self, dt, room, mouse):
        pass

    def _chase(self, dt, room, mouse):
        if mouse.hidden:
            self.play("idle")
            return
        self.attack_cd -= dt
        dx, dy = mouse.x - self.x, mouse.y - self.y
        d = math.hypot(dx, dy)
        if self.attack_cd <= 0 and not mouse.pinned:
            self._pick_attack(room, mouse, d)
            return
        if math.hypot(dx, dy * 1.6) > STAND_OFF:
            self._walk_to(dt, room, mouse.x, mouse.y, self.speed)
        else:                                               # close enough: glare at her, wait for the attack
            self.face(dx, dy)
            self.play("idle")
            self.attack_cd = min(self.attack_cd, .5)

    def _pick_attack(self, room, mouse, d):
        self.chained = self.again > 0 and self.last_attack in ("charge", "sneeze")
        if self.chained:
            self.again -= 1
            choice = self.last_attack
        else:
            if d < 70:                                      # she's right there
                weights = {"flop": 3, "grab": 2.2, "sneeze": 1.4, "leap": .8 if self.phase == 2 else 0}
            else:
                weights = {"charge": 3 if 80 < d < 320 else 0, "leap": 2 if self.phase == 1 else 3, "sneeze": 2.5}
            if self.last_attack in weights:
                weights[self.last_attack] *= .3             # don't do the same thing over and over
            choice = random.choices(list(weights), list(weights.values()))[0]
            if self.phase == 2 and choice in ("charge", "sneeze") and random.random() < .45:
                self.again = 1
        self.last_attack = choice
        self.tele_t = 0.0
        self.face(mouse.x - self.x, mouse.y - self.y)
        if choice == "flop":
            self.play("smash", force=True)
            self.set("flop_prep", FLOP_PREP[self.phase])
            self._snd("grunt")
        elif choice == "grab":
            self.play("windup", force=True)
            self.set("grab_prep", GRAB_PREP[self.phase])
            self._snd("growl", .5)
            self.say(random.choice(["C'mere, you...", "TICKLE TIME!", "Hehehe..."]))
        elif choice == "charge":
            dx, dy = mouse.x - self.x, mouse.y - self.y
            dd = math.hypot(dx, dy) or 1
            self.aim = (dx / dd, dy / dd)
            self.lane = self._lane_length(room, *self.aim)
            self.ploughed = set()
            self.play("windup", force=True)
            self.set("windup", WINDUP[self.phase] * (.7 if self.chained else 1))
            self._snd("grunt", .7)
        elif choice == "leap":
            self.play("smash", force=True)
            self.set("leap_prep", LEAP_PREP[self.phase])
            self.target = self._leap_target(room, mouse)
            self._snd("grunt")
            self.say(random.choice(["INCOMING!", "BELLY FLOP!", "HRRNNGH-"]))
        else:
            self.play("sneeze", force=True)
            self.set("sneeze")
            self.hit_done, self.achoo_played = False, False
            self.say("hah... HAAAH...")

    def _leap_target(self, room, mouse):
        fx0, fy0, fx1, fy1 = room.floor
        x = min(max(mouse.x, fx0 + BOX[0] + 2), fx1 - BOX[0] - 2)
        y = min(max(mouse.y, fy0 + 42), fy1 - BOX[2] - 2)       # never onto the counters along the wall
        return x, y

    # ---- belly flop (close)
    def _flop_prep(self, dt, room, mouse):
        self.frame, self.t = 0, 0.0                         # hold the crouch while the red circle shows
        if self.timer <= 0:
            self.play("smash", force=True)
            self.frame = 1
            self.hit_done = False
            self.smash_prop = None
            self.set("smash")

    def _smash(self, dt, room, mouse):
        if not self.hit_done and self.frame >= self.hit_frame:
            self.hit_done = True
            self.events.append(("slam", self.x, self.y + 4, FLOP_R))
            self._snd("boom")
            if self.smash_prop is not None and self.smash_prop in room.props:
                self.events.append(("smash_prop", self.smash_prop))
            self.smash_prop = None
        if self.done:
            self.attack_done()

    # ---- tickle grab (close): red circle in front of him, then a short lunge
    def grab_spot(self):
        fx, fy = FRONT[self.facing]
        return self.x + fx * 34, self.y + fy * 16

    def _grab_prep(self, dt, room, mouse):
        if self.timer > .18:
            self.face(mouse.x - self.x, mouse.y - self.y)
        if self.timer <= 0:
            self.play("charge", force=True)
            self.set("lunge", .24)

    def _lunge(self, dt, room, mouse):
        fx, fy = FRONT[self.facing]
        self.x, self.y = room.move(self.x, self.y, fx * 150 * dt, fy * 110 * dt, BOX)
        gx, gy = self.grab_spot()
        if (not mouse.hidden and not mouse.pinned and mouse.dodge <= 0 and mouse.invuln <= 0 and mouse.z < 14
                and not mouse.hop and math.hypot(mouse.x - gx, (mouse.y - gy) * 1.8) < GRAB_R):
            self.events.append(("caught",))
            return
        if self.timer <= 0:
            self.attack_done()

    # ---- charge
    def _windup(self, dt, room, mouse):
        if self.timer > .28:                                # tracks her... then locks on
            dx, dy = mouse.x - self.x, mouse.y - self.y
            d = math.hypot(dx, dy) or 1
            self.aim = (dx / d, dy / d)
        self.face(*self.aim)
        self.lane = self._lane_length(room, *self.aim)
        if self.timer <= 0:
            self.charge_dir = self.aim
            self.play("charge", force=True)
            self.set("charge", 1.4)
            self.hit_done = False
            self._snd("whoosh")

    def _charge(self, dt, room, mouse):
        ux, uy = self.charge_dir
        step = CHARGE_SPEED[self.phase] * dt
        nx, ny = room.move(self.x, self.y, ux * step, uy * step, BOX)
        moved = math.hypot(nx - self.x, ny - self.y)
        self.x, self.y = nx, ny
        if (not self.hit_done and not mouse.hidden and not mouse.pinned and mouse.z < 14 and mouse.dodge <= 0
                and mouse.invuln <= 0 and abs(mouse.x - self.x) < 30 and abs(mouse.y - self.y) < 15):
            self.hit_done = True
            self.events.append(("rammed", ux, uy))
        if moved < step * .4:
            props = room.props_at(self.x + ux * 4, self.y + uy * 4, BOX, grow=3)
            smash = [p for p in props if p.name not in self.unsmashable]
            if smash:                                       # plough right through it
                for p in smash:
                    if p not in self.ploughed:
                        self.ploughed.add(p)
                        self.events.append(("smash_prop", p))
                        self._snd("grunt", .6)
            else:                                           # CRASH
                self.events.append(("boom",))
                self._snd("boom", .8)
                self.daze(1.8)                              # bounced off the counter: free hits!
                self.say(random.choice(["OOF!", "MY HEAD...", "WHO PUT THAT THERE?!"]))
                self.again = 0
            return
        if self.timer <= 0:
            self.attack_done()

    # ---- leap: jump up and belly-flop down where she stands
    def _leap_prep(self, dt, room, mouse):
        self.frame, self.t = 0, 0.0
        self.target = self._leap_target(room, mouse)        # follows her until he jumps
        self.face(self.target[0] - self.x, self.target[1] - self.y)
        if self.timer <= 0:
            self.leap = dict(start=(self.x, self.y), end=self.target, t=0.0, secs=LEAP_SECS[self.phase], height=72)
            self.on_top = True
            self.tele_t = 0.0
            self.set("leap")
            self._snd("whoosh")

    def _leap(self, dt, room, mouse):
        h = self.leap
        h["t"] += dt
        k = min(1.0, h["t"] / h["secs"])
        (x0, y0), (x1, y1) = h["start"], h["end"]
        self.x, self.y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        self.z = h["height"] * math.sin(math.pi * k)
        self.anim, self.frame, self.done = "smash", (1 if k < .5 else 2), False
        if k >= 1:
            self.z, self.leap, self.on_top = 0.0, None, False
            for p in room.props_at(self.x, self.y, BOX):      # landed on furniture: it's gone
                if p.name not in self.unsmashable:
                    self.events.append(("smash_prop", p))
            self.events.append(("slam", self.x, self.y + 2, LEAP_R))
            self.events.append(("boom",))
            self._snd("boom")
            self.frame, self.t = 3, 0.0
            self.set("leap_land", .55 if self.phase == 1 else .4)

    def _leap_land(self, dt, room, mouse):
        if self.timer <= 0:
            self.attack_done()

    # ---- snot barrage
    def _sneeze(self, dt, room, mouse):
        if self.frame < self.hit_frame:
            self.face(mouse.x - self.x, mouse.y - self.y)
        if not self.achoo_played and self.frame >= 1:
            self.achoo_played = True
            self._snd("big_achoo")
        if not self.hit_done and self.frame >= self.hit_frame:
            self.hit_done = True
            sx, sy, _ = SNOUT[self.facing]
            ox, oy = self.x + sx, self.y + sy
            base = math.atan2(mouse.y - oy, mouse.x - ox)
            if self.phase == 1:
                angles = [base + math.radians(a) for a in (-32, -16, 0, 16, 32)]
            else:
                n = 12
                off = random.random() * math.pi / n
                angles = [base + off + i / n * 2 * math.pi for i in range(n)] + [base]
            for a in angles:
                self.events.append(("glob", ox, oy, math.cos(a), math.sin(a)))
        if self.done:
            self.attack_done()

    # ------------------------------------------------------------ telegraphs (red marks on the floor)
    def telegraphs(self):
        s, t = self.state, self.tele_t
        if s == "flop_prep":
            return [Telegraph("circle", self.x, self.y + 4, r=FLOP_R, t=t, lock=self.timer < .18)]
        if s in ("grab_prep", "lunge"):
            gx, gy = self.grab_spot()
            return [Telegraph("circle", gx, gy, r=GRAB_R + 4, t=t, lock=s == "lunge" or self.timer < .18)]
        if s == "windup":
            return [Telegraph("lane", self.x, self.y, dx=self.aim[0], dy=self.aim[1], length=self.lane, t=t,
                              lock=self.timer < .28)]
        if s in ("leap_prep", "leap") and self.target:
            return [Telegraph("circle", self.target[0], self.target[1] + 2, r=LEAP_R, t=t, lock=s == "leap")]
        return []

    # ------------------------------------------------------------ draw
    def _white_of(self, img):
        key = id(img)
        if key not in self._white:
            m = pygame.mask.from_surface(img)
            self._white[key] = m.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
        return self._white[key]

    def _shadow(self, surf, w, h, k=1.0):
        x, y = round(self.x), round(self.y)
        sw, sh = max(4, round(w * k)), max(3, round(h * k))
        shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, round(80 * k)), shadow.get_rect())
        surf.blit(shadow, (x - sw // 2, y - 9 + round((h - sh) / 2)))

    def draw(self, surf):
        x, y = round(self.x), round(self.y)
        if self.mode == "husband" or (self.state == "morph" and self.morph_show):
            k = 1.0 if self.mode == "husband" else self.morph_k * GROW
            img = self.hus_anims[self.anim if self.mode == "husband" else "idle"][self.facing].frames[
                self.frame if self.mode == "husband" else 0]
            ox, oy = self.hus_origin
            self._shadow(surf, 46 * k, 11 * k)
            if k != 1:
                img = pygame.transform.scale(img, (round(img.get_width() * k), round(img.get_height() * k)))
            surf.blit(img, (x - round(ox * k), y - round(oy * k)))
            return
        anim = self.anims[self.anim][self.facing]
        img = anim.frames[min(self.frame, len(anim.frames) - 1)]
        k = self.morph_k if self.state == "morph" else 1.0
        zk = 1 - min(self.z / 80, 1) * .45
        self._shadow(surf, 96 * k, 20 * k, zk)
        ox, oy = self.origin
        if k != 1:
            img = pygame.transform.scale(img, (round(img.get_width() * k), round(img.get_height() * k)))
        pos = (x - round(ox * k), y - round(oy * k) - round(self.z))
        surf.blit(img, pos)
        if self.flash_t > 0 and k == 1:
            white = self._white_of(img)
            white.set_alpha(160)
            surf.blit(white, pos)
        splat = getattr(self, "splat_img", None)
        if self.goo_t > 0 and splat is not None and self.facing != "up" and k == 1:
            fx, fy = self.eye[self.facing]
            surf.blit(splat, (x + fx - 8, y + fy - 8 - round(self.z)))
