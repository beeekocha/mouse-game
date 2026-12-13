"""
Level 2 - the kitchen: KARAK TIME. A boss fight in the spirit of Cult of the Lamb.

  1. She bursts into the kitchen and slams the door. BASH... BASH... CRASH - the monster comes through it.
  2. FIGHT + MAKE KARAK (strong tea boiled with milk, cardamom and sugar) at the same time:
       J  tail whip - press again for the combo: whip, whip, SPIN (hits all round)
       K  dodge roll - you can't be hurt while rolling (roll THROUGH his boogers and shockwaves)
       F  sneeze a booger; with half the SNIFFLES meter saved up it's a MEGA SNEEZE (three of them).
          The meter fills by itself, and faster when your whips land. A booger in his eye dazes him.
     (her moves are the same as in level 1: see combat.py)
       Space  jump (over shockwaves), E  use / HOLD E to work at the counter
     His attacks are always shown first with RED marks on the floor (see boss.py).
     Hearts are in halves (most hits take half a heart, being tickled a whole one).
     Smash the crate / the bin with your tail (or let him smash them): cheese crumbs heal half a heart.
     The karak:  crush the cardamom (hold E at the mortar)  ->  fill the pan (hold E at the sink)
                 ->  boil the tea (E at the stove, then wait)  ->  milk from the fridge (hold E there)
                 ->  add the milk + boil it up (E at the stove, wait)  ->  pour a glass (E at the stove)
  3. Whip his GRUMPINESS bar down to zero: he's WORN OUT and sits panting for a while.
     Bring him the glass (E next to him)... he slurps it... and shrinks back into his normal self.
     (Too slow? He gets back up, a bit grumpy again.)
"""
import math
import random

import pygame

from boss import Boss, MAX_HP, TIRED_SECS
from combat import Combat
from fx import Bit, Glob, Pickup, Shockwave, Spark, dot
from level_bedroom import BedroomIntro
from lighting import Darkness
from settings import VIEW_W, VIEW_H, KEYS_USE, KEYS_ROLL, held
import ui

HEARTS = 3                                    # 6 half hearts
GRIND_SECS, FILL_SECS, MILK_SECS = 2.0, 1.5, 1.0     # hold E this long at the mortar / sink / fridge
BOIL_SECS = {"tea": 7.0, "milk": 7.0}                  # the tea boils, then again with the milk in
DAMAGE = {1: 3, 2: 3, 3: 3}                   # grumpiness knocked off per hit (the spin hits twice)
BOOGER_DAMAGE = {False: 4, True: 8}           # a plain booger / each of the 3 mega-sneeze ones (a whip does 3)
STEPS = ["grind", "fill", "brew", "milk", "boil", "pour", "tire", "serve"]
STEP_LABEL = {"grind": "Crush cardamom (hold E)", "fill": "Fill the pan (hold E)", "brew": "Boil the tea",
              "milk": "Milk from the fridge (hold E)", "boil": "Add milk, boil it up", "pour": "Pour a glass",
              "tire": "Wear him out (whip!)", "serve": "Give him the karak"}
NEXT_HINT = {
    "grind": "The brass mortar is on the counter by the fridge - HOLD E to crush the cardamom.",
    "fill": "Fill the pan with water at the sink - HOLD E.",
    "brew": "Put the tea on to boil: E at the stove.",
    "milk": "Karak needs MILK - it's in the fridge (HOLD E there).",
    "boil": "Bring the milk to the stove (E) and boil it up.",
    "pour": "Pour a glass at the stove (E).",
    "tire": "Whip him with your tail (J, J, J) until he's worn out!",
    "serve": "He's worn out - bring him the karak (E next to him)!",
}
WORK = {"grinder": ("grind", GRIND_SECS), "sink": ("fill", FILL_SECS), "fridge": ("milk", MILK_SECS)}


def scale2(imgs):
    return [pygame.transform.scale(i, (i.get_width() * 2, i.get_height() * 2)) for i in imgs]


class _Mug:
    """the glass of karak standing on the floor in front of him (drawn in depth order)"""
    on_top = False

    def __init__(self, frames, x, y):
        self.frames, self.x, self.y, self.level = frames, x, y, 2

    def draw(self, surf):
        img = self.frames[self.level]
        surf.blit(img, (round(self.x - img.get_width() / 2), round(self.y - img.get_height())))


class KitchenLevel:
    # the bedroom's furniture-smashing helpers work here too
    shatter = BedroomIntro.shatter
    _stick = BedroomIntro._stick
    dust = BedroomIntro.dust
    shake_offset = BedroomIntro.shake_offset
    after = BedroomIntro.after

    def __init__(self, room, mouse, sfx, checkpoint=None):
        self.room, self.mouse, self.sfx = room, mouse, sfx
        self.spots = room.spots
        self.rage = Darkness((VIEW_W, VIEW_H), color=(160, 10, 0), alpha=70)
        self.rage.amount = self.rage.target = .0
        self.rage.fade_speed = .4
        self.flash = 0.0                                # white screen flash (the transformation)
        self.toast = ui.Toast()
        self.state, self.t, self.icon_t = "intro", 0.0, 0.0
        self.boss = None
        self.later = []
        self.shake, self.hitstop = 0.0, 0.0
        self.hearts = 2 * HEARTS
        self.combat = Combat(self, mouse, sfx)          # her moves: whip, roll, sneeze (same as level 1)
        self.globs, self.bits, self.waves, self.fx, self.pickups = [], [], [], [], []
        self.mug = None
        self.monster_say, self.monster_say_t = None, 0.0
        self.her_say, self.her_say_t = None, 0.0
        self.progress = {"grind": 0.0, "fill": 0.0, "milk": 0.0}
        self.done = set()                               # finished karak steps
        self.brewing, self.brew_t, self.gurgle_t = None, 0.0, 0.0   # what's boiling: "tea" / "milk" / None
        self.carry = None                               # carrying: "milk" / "glass" / None
        self.working = None                             # mortar / sink / fridge while E is held
        self.steam_t = 0.0
        self.hint_t = 24.0
        self.tickle_t = self.giggle_t = 0.0
        self.serve_t, self.end_t = 0.0, 0.0
        self.checkpoint = None
        self.keys = None
        self.next_level = None
        self.booger_splat = self.combat.booger_splat
        self.glob_fly, self.glob_splat = scale2(self.combat.booger_fly), scale2(self.booger_splat)

        room.floor_light = [[room.light["sunbeam"], 255]]
        room.overlays["grinder"].show(frame=0)          # the mortar on the counter
        room.overlays["pot"].show(frame=0)              # the empty pan on the stove
        room.decor["door"].show(frame=0)                # open: she's coming through it
        mouse.hidden = True
        mouse.x, mouse.y = self.spots["door_in"]
        if checkpoint == "fight":
            self._skip_to_fight()

    # ------------------------------------------------------------ input
    @property
    def control(self):
        return self.state == "fight" and self.working is None

    @property
    def retry_point(self):
        return self.checkpoint if self.state != "won" else None

    def key(self, key):
        if self.state == "won" and self.end_t > .3 and key in KEYS_USE:
            self.next_level = "morning"
            return
        if self.state != "fight":
            return
        if key in KEYS_ROLL and self.working:
            self.stop_work()
        if self.working:
            return
        if not self.combat.key(key, self.target()) and key in KEYS_USE:
            self.use()

    def target(self):
        """who her whips / boogers aim at"""
        b = self.boss
        return b if b and b.mode == "monster" else None

    def _in(self, name):
        return self.room.in_zone(self.mouse, self.spots[name]["use_from"])

    def near_boss(self):
        b, m = self.boss, self.mouse
        return b and math.hypot(m.x - b.x, (m.y - b.y) * 1.4) < 70

    def usable(self):
        m = self.mouse
        if self.state != "fight" or m.hidden or m.hop or m.pinned or m.action or self.working:
            return None
        if self.carry == "glass" and self.boss.state == "tired" and self.near_boss():
            return "him"
        if "grind" not in self.done and self._in("grinder"):
            return "grinder"
        if "fill" not in self.done and self._in("sink"):
            return "sink"
        if "milk" not in self.done and self.carry is None and self._in("fridge"):
            return "fridge"
        if self._in("stove") and not self.brewing:
            if "brew" not in self.done:
                return "stove"
            if "boil" not in self.done and self.carry == "milk":
                return "stove"
            if "boil" in self.done and self.carry is None:
                return "stove"
        return None

    def icon_pos(self, spot):
        if spot == "him":
            b = self.boss
            return round(b.x) - 5, round(b.y) - b.head_top - 30
        return self.spots[spot]["icon"]

    def use(self):
        spot = self.usable()
        if spot in WORK:
            self.working = spot
            if spot == "grinder":
                self.room.overlays["grinder"].show(play=True)
                self.sfx.play("pound", loops=-1)
            elif spot == "sink":
                self.room.overlays["tap"].show(play=True)
                self.sfx.play("pour", loops=-1)
            else:
                self.sfx.play("creak", volume=.6)           # the fridge door
            self.mouse.facing = "up"
        elif spot == "stove":
            if "brew" not in self.done:
                if not {"grind", "fill"} <= self.done:
                    need = [STEP_LABEL[s].split(" (")[0].lower() for s in ("grind", "fill") if s not in self.done]
                    self.toast.show("First: " + " and ".join(need) + "!", 3)
                    self.sfx.play("click")
                    return
                self.start_brew("tea")
            elif "boil" not in self.done:
                self.start_brew("milk")
            else:
                self.pour()
        elif spot == "him":
            self.serve()

    # ------------------------------------------------------------ the karak
    def stop_work(self):
        if self.working == "grinder":
            self.room.overlays["grinder"].show(frame=0)
            self.sfx.stop("pound")
        elif self.working == "sink":
            self.room.overlays["tap"].hide()
            self.sfx.stop("pour")
        self.working = None

    def update_work(self, dt, keys):
        m = self.mouse
        if m.action == "hit" or m.pinned or self.state != "fight" or not (keys and held(keys, KEYS_USE)):
            self.stop_work()
            return
        step, secs = WORK[self.working]
        self.progress[step] += dt / secs
        m.facing = "up"
        if self.progress[step] >= 1:
            self.stop_work()
            self.done.add(step)
            self.sfx.play("pickup")
            if step == "grind":
                self.toast.show("Crushed!  Mmm, cardamom... smells like home.", 3)
            elif step == "fill":
                self.room.overlays["pot"].show(frame=7)
                self.toast.show("Pan's full of water.", 3)
            else:
                self.carry, m.carry = "milk", self.room.fx["milk"]
                self.sfx.play("creak", volume=.5)
                if "brew" in self.done:
                    self.toast.show("Got the milk!  Into the pan with it (E at the stove).", 3.5)
                else:
                    self.toast.show("Got the milk!  It goes in once the tea has boiled.", 3.5)
            if step in ("grind", "fill") and {"grind", "fill"} <= self.done and "brew" not in self.done:
                self.after(1.2, lambda: self.toast.show("Now put the tea on the STOVE (E)!", 3.5))

    def start_brew(self, what):
        self.brewing, self.brew_t = what, 0.0
        pot = self.room.overlays["pot"]
        if what == "tea":
            pot.show(frame=1, play=True, cycle=[1, 2], ms=260)
            self.room.overlays["flame"].show(play=True)
            self.sfx.play("click")
            self.toast.show("Black tea, cardamom, sugar... boiling.  Keep him busy!", 3.5)
        else:
            self.carry, self.mouse.carry = None, None
            pot.show(frame=5, play=True, cycle=[5, 6], ms=240)
            self.sfx.play("pour")
            self.after(.6, lambda: self.sfx.stop("pour"))
            self.toast.show("In goes the milk...  let it boil up!", 3.5)

    def update_brew(self, dt):
        if not self.brewing:
            return
        what, secs = self.brewing, BOIL_SECS[self.brewing]
        self.brew_t += dt
        self.gurgle_t -= dt
        if self.gurgle_t <= 0 and self.brew_t > 2:
            self.sfx.play("gurgle", volume=.5 + .5 * self.brew_t / secs, pan=.47)
            self.gurgle_t = random.uniform(.9, 1.6) * (1.3 - self.brew_t / secs)
        if self.brew_t < secs:
            return
        self.brewing = None
        if what == "tea":                                   # dark and strong; it keeps simmering for the milk
            self.done.add("brew")
            self.sfx.play("ding", pan=.47, volume=.6)
            if self.carry == "milk":
                self.toast.show("The tea's dark and strong.  Now the milk (E at the stove)!", 4)
            else:
                self.toast.show("The tea's dark and strong.  Now the MILK - it's in the fridge!", 4)
        else:
            self.done.add("boil")
            self.room.overlays["pot"].show(frame=3, play=True, cycle=[3, 4], ms=200)
            self.room.overlays["flame"].hide()
            self.sfx.play("ding", pan=.47)
            self.toast.show("KARAK'S READY!  Pour a glass (E at the stove).", 4)

    def pour(self):
        self.carry = "glass"
        self.mouse.carry = self.room.fx["mug"]
        self.done.add("pour")
        self.sfx.play("pour")
        self.after(.5, lambda: self.sfx.stop("pour"))
        if self.boss.state == "tired":
            self.toast.show("He's worn out - quick, give it to him!", 4)
        else:
            self.toast.show("A hot glass of karak.  Now wear him out... and don't spill it!", 4.5)

    def spill(self):
        if not self.carry:
            return
        what = self.carry
        self.carry, self.mouse.carry = None, None
        m = self.mouse
        col = (206, 148, 92) if what == "glass" else (250, 250, 244)
        for _ in range(14):
            b = Bit(dot(col, 1), m.x + random.uniform(-4, 4), m.y, 50, random.uniform(-70, 70),
                    random.uniform(-20, 30), random.uniform(20, 110), bounces=0)
            b.on_top = True
            self.bits.append(b)
        if what == "glass":
            self.done.discard("pour")
            self.toast.show("NOOO, the karak!  Pour another glass at the stove.", 4)
        else:
            self.done.discard("milk")
            self.progress["milk"] = 0.0
            self.toast.show("The milk!  Get another bottle from the fridge.", 4)

    # ------------------------------------------------------------ the intro
    def update_intro(self, dt):
        t0, self.t = self.t, self.t + dt
        m, room = self.mouse, self.room

        def at(s):
            return t0 < s <= self.t
        if at(.2):
            m.hidden = False
            m.x, m.y = self.spots["door_in"]
            m.hop_to(*self.spots["her_landing"], z0=0, height=18, facing="down")
            self.sfx.play("squeak_jump")
        if at(.95):
            room.decor["door"].show(frame=1)
            self.sfx.play("slap")
            self.sfx.play("bash", volume=.5)
            self.shake = 2
            m.facing = "up"
            self.toast.show("*SLAM*   ...phew.", 2)
        if at(2.1):
            m.facing = "down"
            self.toast.show("KARAK.  He needs his KARAK.  NOW.", 2.6)
        for when, power in ((3.3, 4), (4.15, 5)):
            if at(when):
                self.sfx.play("bash")
                self.sfx.play("growl", volume=.7)
                self.shake = power
                room.decor["door"].offset = (random.choice((-2, 2)), 0)
                self.after(.12, lambda: setattr(room.decor["door"], "offset", (0, 0)))
                m.facing = "up"
                self.toast.show("!!!" if when < 4 else "!!!!!!", 1)
        if at(5.0):
            self.burst_in()

    def burst_in(self):
        room = self.room
        door = room.decor["door"]
        self.shatter(door.frames[1], door.pos, base=74, power=.9, tile=7)
        door.show(frame=2)
        self.sfx.play("crash")
        self.sfx.play("boom")
        self.shake = 7
        self.spawn_boss()
        self.boss.jump_down(tuple(self.spots["door_in"]), tuple(self.spots["monster_land"]), z0=0, height=34)
        m = self.mouse
        tx, ty = room.move(m.x, m.y, 84, 20)
        m.hop_to(tx, ty, height=16, facing="left")
        self.sfx.play("hurt")
        self.rage.target = .55
        self.toast.show("HE FOLLOWED YOU!", 2)

    def spawn_boss(self, x=0, y=0):
        self.boss = Boss(self.sfx, x, y, self.room.unsmashable)
        self.boss.splat_img = self.booger_splat[0]

    def start_fight(self):
        self.state = "fight"
        self.checkpoint = "fight"
        self.hint_t = 26.0
        self.toast.show("Make him KARAK!   Fight him off with your tail (J), roll (K) and boogers (F).", 7)

    def _skip_to_fight(self):
        """retry: right at the fight (door smashed, he's in)"""
        self.room.decor["door"].show(frame=2)
        m = self.mouse
        m.hidden = False
        m.x, m.y = self.spots["her_fight_start"]
        m.facing = "left"
        self.spawn_boss(*self.spots["monster_land"])
        self.boss.roar()
        self.rage.amount = self.rage.target = .55
        self.state = "intro_done"

    # ------------------------------------------------------------ combat: her hits
    def her_hits(self, strikes):
        m, b = self.mouse, self.target()
        for strike in strikes:
            step, spin, (px, py), _ = strike
            if b and self.combat.reaches(strike, b.x, b.y) and b.hurt(DAMAGE[step], m.x, m.y):
                self.combat.landed(strike, b)
            # break little furniture with the tail (crate, bin, flour, chairs...)
            box = (26, 18, 18) if spin else (16, 12, 12)
            for p in list(self.room.props_at(px, py, box)):
                if p.name in self.room.breakable:
                    self.destroy_prop(p, (m.x, 0))
                    self.combat.gain(.04)

    def what_at(self, x, y, z, monster=True):
        fx0, fy0, fx1, fy1 = self.room.floor
        if not (fx0 <= x <= fx1 and fy0 <= y <= fy1 + 10):
            return "wall"
        b = self.boss
        if monster and b and b.mode == "monster" and b.z < 20 and Combat.hits_body(b, x, y, z):
            return "monster"
        for p in self.room.props:
            x0, y0, x1, y1 = p.solid
            if x0 <= x <= x1 and y0 <= y <= y1 and z < 40:
                return p.name
        return None

    def booger_hit(self, bg):
        self.sfx.play("splat", volume=.6 if bg.hit == "floor" else 1.0, pan=bg.x / VIEW_W)
        b = self.boss
        if bg.hit == "monster" and b:
            if b.hurt(BOOGER_DAMAGE[getattr(bg, "mega", False)], self.mouse.x, self.mouse.y):
                self.combat.splat_hit(bg, b)
            b.blind()
        elif bg.hit in self.room.breakable:
            p = self.room.prop(bg.hit)
            if p:
                self.destroy_prop(p, (bg.x, 0))

    # ------------------------------------------------------------ combat: his hits
    def hurt_her(self, halves, kx, ky):
        if self.state != "fight":
            return False
        if self.mouse.hurt(kx, ky):
            self.hearts -= halves
            self.sfx.play("hurt")
            self.shake = max(self.shake, 3)
            self.spill()
            if self.working:
                self.stop_work()
            if self.hearts <= 0:
                self.after(.5, self.die)
            return True
        return False

    def boss_events(self):
        b, m = self.boss, self.mouse
        for ev in b.events:
            kind = ev[0]
            if kind == "stomp":
                self.shake = max(self.shake, 1.0 if b.anim == "walk" else 2.0)
            elif kind == "boom":
                self.shake = max(self.shake, 5)
                self.dust(b.x, b.y, 12)
            elif kind == "slam":
                _, x, y, r = ev
                self.waves.append(Shockwave(x, y, r_max=92))
                self.shake = max(self.shake, 6)
                self.dust(x, y, 14)
                if (not m.hidden and m.z < 8 and math.hypot(m.x - x, (m.y - y) * 2) < r):
                    d = math.hypot(m.x - x, m.y - y) or 1
                    if self.hurt_her(2, (m.x - x) / d * 260, (m.y - y) / d * 260):
                        for w in self.waves[-1:]:
                            w.hit_done = True               # (the ring doesn't hit again)
            elif kind == "rammed":
                _, ux, uy = ev
                self.hurt_her(2, ux * 300 - uy * 120, uy * 300 + ux * 120)
            elif kind == "glob":
                _, x, y, ux, uy = ev
                self.globs.append(Glob(self.glob_fly, self.glob_splat, x, y, ux, uy, z=b.z + 52,
                                       speed=118 if b.phase == 1 else 132))
            elif kind == "smash_prop":
                self.destroy_prop(ev[1], (b.x, 0))
            elif kind == "caught" and self.state == "fight":
                self.start_tickle()
            elif kind == "say":
                self.monster_say, self.monster_say_t = ev[1], 2.4
            elif kind == "phase2":
                self.rage.target = 1.0
                self.shake = 8
                self.hitstop = .25
                self.toast.show("Uh-oh... he's getting ANGRIER!", 3)
            elif kind == "tired":
                self.hitstop = .2
                self.sfx.play("sparkle")
                if self.carry == "glass":
                    self.toast.show("He's WORN OUT!  Quick - give him the karak (E next to him)!", 5)
                elif "boil" in self.done:
                    self.toast.show("He's WORN OUT!  Pour a glass at the stove - quick!", 5)
                else:
                    self.toast.show("He's WORN OUT!  Hurry with that karak!", 5)
            elif kind == "recovered":
                self.toast.show("Too slow!  He's back up... and grumpy.", 3.5)
                self.shake = 4

    def start_tickle(self):
        self.state, self.tickle_t, self.giggle_t = "tickle", 0.0, 0.0
        self.hearts -= 2
        self.spill()
        if self.working:
            self.stop_work()
        self.mouse.pin("laugh", "down")
        self.mouse.on_top = True
        self.boss.grab()
        self.monster_say, self.monster_say_t = "TICKLE TICKLE TICKLE!", 2.2

    def update_tickle(self, dt):
        m, b = self.mouse, self.boss
        self.tickle_t += dt
        m.x, m.y = b.x, b.y + 2
        m.z = min(b.hold_z, self.tickle_t * 140)
        self.giggle_t -= dt
        if self.giggle_t <= 0:
            self.sfx.play("giggle", pan=m.x / VIEW_W)
            self.giggle_t = .55
        self.shake = max(self.shake, .6)
        if self.tickle_t >= 2.1:
            if self.hearts <= 0:
                m.z, m.y = 0, b.y + 16
                self.die()
                return
            m.release()
            m.on_top = False
            best = None
            for dx, dy in ((0, 70), (70, 0), (-70, 0), (0, -70), (50, 50), (-50, 50)):
                x, y = self.room.move(b.x, b.y + 2, dx, dy)
                d = math.hypot(x - b.x, y - b.y)
                if best is None or d > best[0]:
                    best = (d, x, y)
            m.hop_to(best[1], best[2], z0=m.z, height=14)
            m.invuln = 2.0
            b.let_go()
            b.attack_cd = max(b.attack_cd, 1.8)
            self.state = "fight"

    def die(self):
        if self.state in ("dead", "won", "serve"):
            return
        self.state = "dead"
        self.end_t = 0.0
        self.stop_work() if self.working else None
        m = self.mouse
        m.hidden = False
        m.pin("death", "left")
        m.z = 0
        self.boss.roar()
        self.boss.state = "frozen"

    # ------------------------------------------------------------ furniture
    def destroy_prop(self, prop, center=None):
        room = self.room
        if prop not in room.props or prop.name in room.unsmashable:
            return
        img = prop.image.copy()
        room.remove_prop(prop)
        self.shatter(img, (prop.x, prop.y), prop.base, center=center)
        self.sfx.play("crash", pan=(prop.x + img.get_width() / 2) / VIEW_W)
        self.shake = max(self.shake, 4)
        x0, y0, x1, y1 = prop.solid
        cx, cy = (x0 + x1) / 2, y1
        self.dust(cx, cy, 10)
        inside = room.breakable.get(prop.name)
        if inside == "flour":
            self.sfx.play("whoosh")
            for _ in range(46):
                b = Bit(dot(random.choice(((250, 250, 246), (236, 232, 222))), random.choice((2, 3))),
                        cx + random.uniform(-14, 14), cy + random.uniform(-6, 8), random.uniform(4, 24),
                        random.uniform(-80, 80), random.uniform(-30, 30), random.uniform(10, 70), bounces=0,
                        life=random.uniform(.6, 1.4), grav=25, fade=True)
                b.on_top = True
                self.bits.append(b)
        elif inside and inside.startswith("crumbs"):
            for _ in range(int(inside.split(":")[1])):
                self.pickups.append(Pickup(room.fx["crumb"], cx + random.uniform(-6, 6), cy + 4,
                                           vx=random.uniform(-60, 60), vy=random.uniform(10, 50)))

    # ------------------------------------------------------------ the karak scene
    def serve(self):
        b, m = self.boss, self.mouse
        self.state, self.serve_t = "serve", 0.0
        self.carry, m.carry = None, None
        b.serve()
        b.facing = "down"
        mx, my = self.room.move(b.x, b.y, 0, 22, (6, 3, 2))
        self.mug = _Mug([self.room.fx[f"mug_floor_{i}"] for i in range(3)], mx, my)
        self.sfx.play("pickup")
        best = None                                         # step back to whichever side has room
        for side in ((1, -1) if m.x >= b.x else (-1, 1)):
            tx, ty = self.room.move(b.x, b.y + 30, side * 60, 0)
            if best is None or abs(tx - b.x) > abs(best[0] - b.x) + 8:
                best = (tx, ty)
        tx, ty = best
        m.hop_to(tx, ty, height=12, facing="left" if tx > b.x else "right")
        self.toast.show("", 0)

    def update_serve(self, dt):
        t0, self.serve_t = self.serve_t, self.serve_t + dt
        b, m = self.boss, self.mouse

        def at(s):
            return t0 < s <= self.serve_t
        if at(.9):
            b.play("idle", force=True)
            self.monster_say, self.monster_say_t = "*sniff sniff*", 1.2
            self.sfx.play("snort", volume=.7)
        if at(2.0):
            b.play("idle", force=True)
            b.frame = 4                                     # eyes pop wide
            self.monster_say, self.monster_say_t = "...is that... KARAK?!", 1.4
        if at(3.2):
            b.drink()
        for s in (3.3, 3.9, 4.5, 5.1):
            if at(s):
                self.sfx.play("slurp", pan=b.x / VIEW_W)
                self.monster_say, self.monster_say_t = "*SLUUURP*", .5
        if self.mug:
            self.mug.level = 2 if self.serve_t < 4.2 else 1 if self.serve_t < 5.3 else 0
        if 3.2 < self.serve_t < 5.6:
            self.steam(self.mug.x, self.mug.y - 14, dt, 12)
        if at(5.8):
            self.sfx.play("gulp", pan=b.x / VIEW_W)
            b.play("idle", force=True)
            b.set("serve")
            self.monster_say, self.monster_say_t = "*gulp*  ...aaaaah.", 1.4
        if at(7.0):
            self.sfx.play("shrink", pan=b.x / VIEW_W)
            self.rage.target = 0.0
        if 7.0 <= self.serve_t < 9.5:                      # shrinking back, flickering between the two of him
            u = (self.serve_t - 7.0) / 2.5
            k = 1 - (1 - 1 / 1.9) * (u * u * (3 - 2 * u))
            rate = 4 + 20 * u
            show = u > .25 and int(self.serve_t * rate) % 2 == 0
            b.morph(k, show or u > .93)
            if random.random() < dt * 30:
                self.fx.append(Spark(b.x + random.uniform(-40, 40) * k, b.y, random.uniform(10, 110) * k))
            if random.random() < dt * 6:
                self.sfx.play("sparkle", volume=.6, pan=b.x / VIEW_W)
            self.shake = max(self.shake, 1.2 * (1 - u))
        if at(9.5):
            b.become_husband()
            self.flash = 1.0
            self.sfx.play("sparkle")
            self.sfx.play("whoosh")
            for i in range(24):                             # poof!
                a = i / 24 * 2 * math.pi
                bit = Bit(dot((250, 250, 250), random.choice((2, 3))), b.x + math.cos(a) * 10, b.y + math.sin(a) * 5,
                          random.uniform(8, 30), math.cos(a) * 90, math.sin(a) * 45, random.uniform(0, 30), bounces=0,
                          life=random.uniform(.5, .9), grav=20, fade=True)
                bit.on_top = True
                self.bits.append(bit)
        if at(10.6):
            self.monster_say, self.monster_say_t = "...Good morning, honey.", 2.4
        if at(13.2):
            b.facing = "left"
            self.monster_say, self.monster_say_t = "Wait.  Did I...", 1.4
        if at(14.4):
            b.facing = "right"
            self.monster_say, self.monster_say_t = "...do all THIS?", 1.6
        if at(16.2):
            b.facing = "down"
            self.her_say, self.her_say_t = "Love you too.  Now CLEAN IT UP.", 2.8
            self.sfx.play("win")
        if at(19.0):
            self.state, self.end_t = "won", 0.0

    def steam(self, x, y, dt, rate):
        self.steam_t -= dt
        if self.steam_t <= 0:
            self.steam_t = 1 / rate
            b = Bit(dot((248, 248, 248), 1, (210, 210, 214)), x + random.uniform(-3, 3), y + 14, 2,
                    random.uniform(-6, 6), 0, random.uniform(14, 26), bounces=0, life=random.uniform(.6, 1.0),
                    grav=-12, fade=True)
            b.on_top = True
            self.bits.append(b)

    # ------------------------------------------------------------ update
    def update(self, dt, keys=None):
        self.keys = keys
        self.t += 0 if self.state == "intro" else dt
        self.icon_t += dt
        self.toast.update(dt)
        self.rage.update(dt)
        self.flash = max(0.0, self.flash - dt * 1.6)
        self.shake = max(0.0, self.shake - 14 * dt)
        self.monster_say_t -= dt
        self.her_say_t -= dt
        room, m, b = self.room, self.mouse, self.boss

        for item in self.later[:]:
            item[0] -= dt
            if item[0] <= 0:
                self.later.remove(item)
                item[1]()

        if self.state == "intro":
            self.update_intro(dt)
        if self.state in ("intro", "intro_done") and b and b.state == "chase":
            self.start_fight()

        # what the mouse did last frame (whips, sneezes) + her boogers flying
        self.her_hits(self.combat.update(dt, self.target(), self.what_at, self.booger_hit))

        if self.state == "tickle":
            self.update_tickle(dt)
        elif self.state == "serve":
            self.update_serve(dt)
        elif self.state in ("won", "dead"):
            self.end_t += dt
        if self.working:
            self.update_work(dt, keys)
        self.update_brew(dt)
        if self.brewing or "brew" in self.done and "pour" not in self.done:
            self.steam(208, 22, dt, 9 if "boil" in self.done else 5)  # out of the pan

        # nudge hints while you're stuck
        if self.state == "fight":
            self.hint_t -= dt
            if self.hint_t <= 0:
                self.hint_t = 22.0
                nxt = self.next_step()
                if nxt and nxt in NEXT_HINT and not (nxt in ("brew", "boil") and self.brewing):
                    self.toast.show(NEXT_HINT[nxt], 5)

        if b:
            b.update(dt, room, m)
            self.boss_events()
            m.blockers = [(b.x, b.y, 50, 18)] if b.mode == "monster" and b.z < 10 else []
        for g in self.globs[:]:
            was = g.splatted
            if not g.update(dt, lambda x, y, z: self.what_at(x, y, z, monster=False)):
                self.globs.remove(g)
                continue
            if g.splatted and not was:
                self.sfx.play("splat", volume=.7, pan=g.x / VIEW_W)
            if (not g.splatted and not m.hidden and abs(g.x - m.x) < 12 and abs(g.y - m.y) < 9 and m.z < 16
                    and self.state == "fight"):
                if self.hurt_her(1, g.vx * 1.4, g.vy * 1.4):
                    g.burst("her")
                    self.sfx.play("splat", pan=g.x / VIEW_W)
        self.bits = [bit for bit in self.bits if bit.update(dt)]
        self.fx = [f for f in self.fx if f.update(dt)]
        for p in self.pickups[:]:
            p.update(dt, room)
            if (p.z <= 0 and not m.hidden and not m.pinned and math.hypot(m.x - p.x, m.y - p.y) < 15
                    and self.hearts < 2 * HEARTS):
                self.pickups.remove(p)
                self.hearts += 1
                self.sfx.play("heal")
                self.toast.show("*nom*  Cheese crumb: +half a heart.", 2)
        for w in self.waves[:]:
            if not w.update(dt):
                self.waves.remove(w)
            elif not w.hit_done and w.reaches(m.x, m.y) and m.z < 4 and not m.pinned and not m.hidden:
                w.hit_done = True
                d = math.hypot(m.x - w.x, m.y - w.y) or 1
                self.hurt_her(1, (m.x - w.x) / d * 220, (m.y - w.y) / d * 220)
        room.floor_fx = (b.telegraphs() if b and self.state == "fight" else []) + self.waves

    def next_step(self):
        for s in STEPS:
            if s == "tire":
                if self.boss and self.boss.state != "tired" and "pour" in self.done:
                    return s
                continue
            if s == "serve":
                return s if self.boss and self.boss.state == "tired" and self.carry == "glass" else None
            if s not in self.done:
                return s
        return None

    # ------------------------------------------------------------ draw
    def actors(self):
        out = self.combat.actors() + list(self.globs) + list(self.bits) + list(self.pickups) + list(self.fx)
        if self.mug:
            out.append(self.mug)
        if self.boss:
            out.append(self.boss)
        return out

    def draw(self, surf):
        if self.rage.amount > 0:                              # red rage tint, pulsing like a heartbeat
            a = self.rage.amount
            self.rage.amount = a * (.8 + .2 * math.sin(self.t * (5 if not self.boss or self.boss.phase == 1 else 8)))
            self.rage.draw(surf, [])
            self.rage.amount = a
        if self.flash > 0:
            white = pygame.Surface(surf.get_size())
            white.fill((255, 255, 255))
            white.set_alpha(round(255 * self.flash))
            surf.blit(white, (0, 0))
        b, m = self.boss, self.mouse

        # bars over the counter while working / brewing
        if self.working:
            step = WORK[self.working][0]
            ui.bar(surf, round(m.x) - 14, round(m.y) - 64, 28, self.progress[step], (240, 200, 90))
        if self.brewing:
            bx, by = self.spots["stove"]["bar"]
            ui.bar(surf, bx - 16, by, 32, self.brew_t / BOIL_SECS[self.brewing],
                   (150, 64, 36) if self.brewing == "tea" else (206, 148, 92))

        if b and self.monster_say_t > 0 and self.monster_say:
            ui.bubble(surf, self.monster_say, (round(b.x), round(b.y - b.z) - b.head_top - 4))
        if self.her_say_t > 0 and self.her_say:
            ui.bubble(surf, self.her_say, (round(m.x), round(m.y) - 52))

        spot = self.usable()
        if spot:
            x, y = self.icon_pos(spot)
            bob = round(math.sin(self.icon_t * 6) * 1.5)
            surf.blit(self.room.fx["key_e"], (x, y + bob))

        if b and self.state in ("fight", "tickle", "dead", "intro_done"):
            sub = None
            if b.state == "tired":
                sub = "WORN OUT!   give him the karak!"
            elif b.phase == 2:
                sub = "(really NOT a morning mouse)"
            ui.boss_bar(surf, "THE MONSTER HUSBAND", b.hp / MAX_HP, b.trail / MAX_HP, sub,
                        color=(120, 150, 220) if b.state == "tired" else (214, 44, 52))
            if b.state == "tired":
                ui.bar(surf, VIEW_W // 2 - 40, 44, 80, b.timer / TIRED_SECS, (150, 190, 250), h=2)
        if self.state in ("fight", "tickle", "dead"):
            self.combat.draw_hud(surf, self.hearts, HEARTS)
            items = []
            for s in STEPS:
                if s == "tire":
                    items.append((STEP_LABEL[s], b is not None and b.state == "tired"))
                elif s == "serve":
                    items.append((STEP_LABEL[s], False))
                else:
                    label = STEP_LABEL[s]
                    if s == {"tea": "brew", "milk": "boil"}.get(self.brewing):
                        label = "Boiling... (%d s)" % math.ceil(BOIL_SECS[self.brewing] - self.brew_t)
                    items.append((label, s in self.done))
            ui.checklist(surf, "Karak for him", items, pos=(20, 186))
        self.toast.draw(surf, y=52)
        if self.state == "dead" and self.end_t > 1.2:
            ui.title(surf, "TICKLED TO DEATH", "R - try again      Shift+R - start the kitchen over      Esc - menu",
                     color=(255, 140, 150))
        elif self.state == "won" and self.end_t > .3:
            ui.title(surf, "GOOD MORNING!", "Karak: the only known cure for a monster husband.")
            ui.text(surf, "Enter - level 3: getting ready      R - replay      Esc - menu",
                    (VIEW_W // 2, VIEW_H // 2 + 18), size=16, center=True, color=(255, 226, 120))
