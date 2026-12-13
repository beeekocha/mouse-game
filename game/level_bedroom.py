"""
Level 1 - the bedroom.

  1. Night. You and your husband are asleep in bed (he's the lump on the left, snoring Zzz).
     The alarm clock rings. You open your eyes. Press an arrow key / WASD to get up.
  2. Morning jobs: turn off the alarm (E next to it) and open the curtains (E under the window).
  3. WAKE HIM UP. Five ways, each works once, each makes him grumpier (see husband.py):
       - sneeze a booger on him (F)                 - fart-jump next to the bed: you bounce on him
       - alarm clock next to his ear (carry it, E)  - splash him with your glass of water
       - tickle his nose with thread from the spool - (cheese? he eats it in his sleep. Doesn't count.)
  4. The fifth one... he TRANSFORMS: the bed shakes, the quilt bulges, he bursts out as a HUGE monster
     mouse, leaps down, ROARS.
  5. ESCAPE: the door is locked - the key is in the button jar on the dresser. Grab it, get out the door.
     He hunts you by sound (sneak = silent!), charges, pounds the floor, smashes the furniture.
     If he catches you he tickles you (-1 heart). 3 hearts. Tickled to death = R to retry from the monster.
"""
import math
import random

import pygame

from fx import Bit, Booger, Puff, Shockwave, dot
from husband import SleepingHusband
from lighting import Darkness, glow
from monster import Monster
from settings import VIEW_W, VIEW_H, KEYS_MOVE, KEYS_USE, KEYS_SNEEZE, MOUSE_DIR
import ui

ITEM_METHOD = {"clock": "clock", "glass": "water", "thread": "thread", "cheese": "cheese"}
HINTS = {
    "booger": "Psst... a big sneeze (F) right at his snout?",
    "bounce": "Psst... stand by his side of the bed and jump + fart (Space, Space)!",
    "clock": "Psst... that alarm clock would sound GREAT next to his ear.",
    "water": "Psst... there's a glass of water on your nightstand.",
    "thread": "Psst... a bit of thread from the spool tickles noses.",
}
HEARTS = 3
DIRS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def strip(path, n, size=16):
    sheet = pygame.image.load(path).convert_alpha()
    return [sheet.subsurface((i * size, 0, size, size)).copy() for i in range(n)]


class BedroomIntro:
    def __init__(self, room, mouse, sfx, checkpoint=None):
        self.room, self.mouse, self.sfx = room, mouse, sfx
        self.spots = room.spots
        self.dark = Darkness((VIEW_W, VIEW_H))
        self.rage = Darkness((VIEW_W, VIEW_H), color=(160, 10, 0), alpha=84)
        self.rage.amount = self.rage.target = 0.0
        self.rage.fade_speed = .5
        self.toast = ui.Toast()
        self.state, self.t = "asleep", 0.0
        self.alarm_on, self.curtains_open, self.chores_done = True, False, False
        self.curtain_t = 0.0
        self.sun_alpha = 0.0
        self.icon_t = 0.0
        self.husband = SleepingHusband(room, sfx)
        self.monster = None
        self.boogers, self.bits, self.waves = [], [], []
        self.later = []                     # [secs, fn] - things that happen a moment later
        self.carry = None                   # clock / glass / thread / cheese / key
        self.clock_at, self.glass_there, self.cheese_eaten = "right", True, False
        self.ringing = False
        self.key_taken, self.key_floor = False, None
        self.hearts = HEARTS
        self.shake = 0.0
        self.checkpoint = None
        self.hint_t = 25.0
        self.monster_say, self.monster_say_t = None, 0.0
        self.tf_t, self.burst = 0.0, False
        self.bounce_step = 0
        self.tickle_t, self.giggle_t = 0.0, 0.0
        self.end_t = 0.0
        self.booger_fly = strip(MOUSE_DIR / "booger_fly.png", 2)
        self.booger_splat = strip(MOUSE_DIR / "booger_splat.png", 3)
        self.next_level = None              # main.py switches to it (after the win: the kitchen)

        ov = room.overlays
        ov["wife_asleep"].show()
        ov["clock"].show(frame=1, play=True, cycle=[1, 2], ms=70)
        ov["glass"].show()
        room.decor["window"].show(frame=0)
        room.decor["door"].show(frame=0)
        room.floor_light = [[room.light["sunbeam"], 0]]
        mouse.hidden = True
        mouse.x, mouse.y = self.spots["wife_in_bed"]
        if checkpoint == "escape":
            self._skip_to_monster()
        else:
            sfx.play("alarm", loops=-1)

    # ------------------------------------------------------------ input
    @property
    def control(self):
        return self.state in ("play", "escape")

    @property
    def retry_point(self):
        """what R restarts from: the monster fight once you've reached it (unless you won)"""
        return self.checkpoint if self.state != "won" else None

    def key(self, key):
        if self.state == "won" and self.end_t > .9 and key in KEYS_USE:
            self.next_level = "kitchen"
        elif self.state == "awake" and key in KEYS_MOVE:
            self.get_up()
        elif self.control and key in KEYS_USE:
            self.use()
        elif self.control and key in KEYS_SNEEZE:
            self.mouse.sneeze()

    def _in(self, name):
        return self.room.in_zone(self.mouse, self.spots[name]["use_from"])

    def usable(self):
        """what the E key would do where the mouse is standing (or None)"""
        m = self.mouse
        if m.hidden or m.hop or m.pinned or m.action:
            return None
        if self.state == "play":
            if self.alarm_on and self._in("alarm"):
                return "alarm"
            if not self.curtains_open and self._in("curtains"):
                return "curtains"
            if not self.chores_done:
                return None
            if self._in("husband") and not self.husband.awake:
                return "husband"
            if self._in("alarm") and self.carry is None and (self.clock_at == "right" or self.glass_there):
                return "alarm"
            if self._in("spool") and self.carry is None and "thread" not in self.husband.tried:
                return "spool"
            if self._in("cheese") and self.carry is None and not self.cheese_eaten:
                return "cheese"
        elif self.state == "escape":
            if not self.key_taken and self.key_floor is None and self.room.prop("dresser") and self._in("dresser"):
                return "dresser"
            if self.key_floor and math.hypot(m.x - self.key_floor[0], m.y - self.key_floor[1]) < 22:
                return "key_floor"
            if self._in("door"):
                return "door"
        return None

    def icon_pos(self, spot):
        if spot == "key_floor":
            return self.key_floor[0] - 5, self.key_floor[1] - 26
        return self.spots[spot]["icon"]

    def use(self):
        spot = self.usable()
        if spot == "alarm":
            if self.alarm_on:
                self.alarm_off()
            elif self.clock_at == "right":
                self.room.overlays["clock"].hide()
                self.clock_at = "carried"
                self.pick("clock", "The alarm clock! Now... where's his ear?")
            elif self.glass_there:
                self.room.overlays["glass"].hide()
                self.glass_there = False
                self.pick("glass", "A nice cold glass of water...")
        elif spot == "curtains":
            self.open_curtains()
        elif spot == "husband":
            self.use_on_husband()
        elif spot == "spool":
            self.pick("thread", "A bit of thread. Ticklish, isn't it?")
        elif spot == "cheese":
            self.pick("cheese", "*nibble*  A chunk of the cheese stool.")
        elif spot in ("dresser", "key_floor"):
            self.key_taken, self.key_floor = True, None
            self.pick("key", "GOT THE KEY!  Now get to the DOOR!")
        elif spot == "door":
            if self.carry == "key":
                self.escape()
            else:
                self.toast.show("LOCKED!  The key... it's in the button jar on the dresser!", 4)
                self.sfx.play("click")

    def pick(self, item, msg):
        self.carry = item
        self.mouse.carry = self.room.fx[item]
        self.sfx.play("pickup")
        self.toast.show(msg, 3.5)

    def drop_carry(self):
        self.carry, self.mouse.carry = None, None

    def after(self, secs, fn):
        self.later.append([secs, fn])

    # ------------------------------------------------------------ story beats: the morning
    def get_up(self):
        ov = self.room.overlays
        ov["wife_awake"].hide()
        ov["wife_gone"].show()
        m = self.mouse
        m.hidden = False
        m.x, m.y = self.spots["wife_in_bed"]
        m.hop_to(*self.spots["get_up_landing"], z0=12, height=16, facing="right")
        self.state = "hop"

    def alarm_off(self):
        self.alarm_on = False
        self.room.overlays["clock"].show(frame=0)
        self.sfx.stop("alarm")
        self.sfx.play("click")
        self.toast.show("*click*  Blessed silence." if not self.curtains_open else "*click*  Much better.")
        self.check_chores()

    def open_curtains(self):
        self.curtains_open = True
        self.curtain_t = 0.0
        self.room.decor["window"].show(frame=1)
        self.dark.target = 0.0
        self.sfx.play("swish")
        self.toast.show("Good morning, sunshine!")
        self.check_chores()

    def check_chores(self):
        if not self.alarm_on and self.curtains_open:
            self.chores_done = True
            self.toast.show("...and he is STILL snoring.  Time to WAKE HIM UP!", 6)
            self.hint_t = 30.0

    # ------------------------------------------------------------ waking him up
    def use_on_husband(self):
        item = self.carry
        h = self.husband
        if item is None:
            self.toast.show("He's out cold. Bring something from around the room... or sneeze on him (F).", 4)
            return
        self.drop_carry()
        if item == "clock":
            self.clock_at = "left"
            self.room.overlays["clock_left"].show(frame=1, play=True, cycle=[1, 2], ms=70)
            self.sfx.play("alarm", loops=-1)
            self.toast.show("RIIIIING!  Right next to his ear.")
            self.ringing = True

            def slap():
                self.sfx.stop("alarm")
                self.sfx.play("slap")
                self.room.overlays["clock_left"].show(frame=0)
                self.ringing = False
                self.poke("clock")
            self.after(1.8, slap)
        elif item == "glass":
            self.sfx.play("splash")
            x, y = h.head
            for _ in range(22):
                b = Bit(dot((150, 205, 246), 1, (88, 142, 214)), x + random.uniform(-6, 6), y + 40, 40,
                        random.uniform(-70, 70), random.uniform(-10, 30), random.uniform(40, 150), bounces=0)
                b.on_top = True
                self.bits.append(b)
            self.toast.show("SPLASH!")
            self.after(.4, lambda: self.poke("water"))
        elif item == "thread":
            self.toast.show("Tickle tickle tickle...")
            h.say("hah... HAAH...", 1.2)

            def choo():
                self.sfx.play("sleep_sneeze")
                h.say("CHOOO!", 1.0)
                h.jolt(.4, 2)
                self.after(.9, lambda: self.poke("thread"))
            self.after(1.0, choo)
        elif item == "cheese":
            self.cheese_eaten = True
            h.say("*sniff sniff* ...nom nom nom", 2.5)
            self.sfx.play("mumble", volume=.7)
            self.after(2.4, lambda: self.toast.show("He ATE it.  In his sleep.  ...and he's still snoring.", 4))

    def poke(self, method):
        """a wake-up attempt landed: he gets grumpier"""
        h = self.husband
        r = h.poke(method)
        self.hint_t = 25.0
        if r == "transform":
            self.start_transform()
        elif r == "ok":
            if h.grumpy == 3 and self._in("husband"):
                kx = -200 if self.mouse.x < 200 else 200
                if self.mouse.hurt(kx, 90):
                    self.sfx.play("hurt")
                    self.toast.show("OW!  He swatted you with his tail!")
            elif h.grumpy == 4:
                self.rage.target = .35
                self.toast.show("Uh-oh... that's not a happy eye.  One more and he's UP.", 5)
            elif method == "booger":
                self.toast.show("Bullseye!  Right on the snout.")

    def start_bounce(self):
        """fart-jumped next to his side of the bed: land on his belly, BOING, bounce off"""
        self.state, self.bounce_step = "bounce", 0
        m = self.mouse
        m.hop_to(*self.spots["on_husband"], z0=m.z, height=26, keep_top=True)

    def bounce_landed(self):
        m = self.mouse
        if self.bounce_step == 0:
            self.bounce_step = 1
            self.sfx.play("boing")
            self.husband.jolt(.3, 2)
            x, y = self.husband.head
            if m.fart_fx:
                p = Puff(m.fart_fx, x + 4, y + 12, x, 200, vx=-6, vy=4)
                p.on_top = True
                m.puffs.append(p)
            self.toast.show("BOING!  ...pfffrrt.")
            self.after(.25, lambda: m.hop_to(*self.spots["bounce_landing"], z0=0, height=22, facing="down"))
        else:
            self.state = "play"
            self.poke("bounce")

    # ------------------------------------------------------------ the transformation
    def start_transform(self):
        self.state, self.tf_t, self.burst = "transform", 0.0, False
        self.drop_carry()
        self.husband.hide()
        ov = self.room.overlays
        ov["husband_bulge"].show(frame=0)
        self.sfx.play("rumble")
        self.sfx.play("growl")
        self.rage.target = 1.0
        self.toast.show("Uh-oh.", 2)
        m = self.mouse
        m.keep_top = False
        if m.hop:                                           # mid-bounce: land first, then jump away
            self.after(.5, self.jump_back)
        else:
            self.jump_back()

    def jump_back(self):
        """EEK! - she leaps away from the bed in fright"""
        m = self.mouse
        if m.pinned or m.hidden:
            return
        tx, ty = self.room.move(m.x, max(m.y, 150), 90 if m.x < 300 else 40, 60)
        m.on_top = m.on_top or m.y < 150
        m.hop_to(tx, ty, z0=m.z, height=20, facing="up")
        self.sfx.play("hurt", pan=m.x / VIEW_W)

    def update_transform(self, dt):
        self.tf_t += dt
        ov = self.room.overlays
        if not self.burst:
            f = min(2, int(self.tf_t / .6))
            bulge = ov["husband_bulge"]
            bulge.frame = f
            amp = 1 + f
            bulge.offset = (random.randint(-amp, amp), random.randint(-1, 1))
            self.shake = max(self.shake, .8 + f)
            if f == 1 and self.tf_t - dt < .6:
                self.sfx.play("growl")
            if self.tf_t >= 1.9:
                self.burst_out()
        elif self.monster.state == "chase":
            self.start_escape()

    def burst_out(self):
        self.burst = True
        ov = self.room.overlays
        bulge = ov["husband_bulge"]
        self.shatter(bulge.frames[bulge.frame], bulge.pos, base=112, power=.8, tile=9)
        bulge.hide()
        ov["husband_torn"].show()
        self.sfx.play("crash")
        self.shake = 7
        self.monster = Monster(self.sfx)
        self.monster.splat_img = self.booger_splat[0]
        self.monster.jump_down(tuple(self.spots["on_husband"]), tuple(self.spots["monster_land"]))
        self.toast.show("!!!", 2)

    # ------------------------------------------------------------ the escape
    def start_escape(self):
        self.state = "escape"
        self.checkpoint = "escape"
        self.rage.target = 1.0
        self.toast.show("RUN!!  The door's locked - the KEY is in the button jar on the dresser!", 6)

    def _skip_to_monster(self):
        """retry: start right at the monster (morning done, he's out of bed)"""
        room, ov = self.room, self.room.overlays
        self.alarm_on, self.curtains_open, self.chores_done = False, True, True
        ov["clock"].show(frame=0)
        ov["wife_asleep"].hide()
        ov["wife_gone"].show()
        room.decor["window"].show(frame=2)
        self.dark.amount = self.dark.target = 0.0
        self.sun_alpha = 255
        room.floor_light[0][1] = 255
        self.husband.grumpy = 5
        self.husband.hide()
        ov["husband_torn"].show()
        self.rage.amount = self.rage.target = 1.0
        m = self.mouse
        m.hidden = False
        m.x, m.y, m.facing = 330, 236, "up"
        self.monster = Monster(self.sfx, *self.spots["monster_land"])
        self.monster.splat_img = self.booger_splat[0]
        self.monster.roar()
        self.state = "escape"
        self.checkpoint = "escape"
        self.toast.show("RUN!!  The door's locked - the KEY is in the button jar on the dresser!", 6)

    def monster_events(self):
        mon = self.monster
        for ev in mon.events:
            kind = ev[0]
            if kind == "stomp":
                self.shake = max(self.shake, 1.0 if mon.anim == "walk" else 2.0)
            elif kind == "boom":
                self.shake = max(self.shake, 5)
                self.dust(mon.x, mon.y, 12)
            elif kind == "pound":
                self.waves.append(Shockwave(ev[1], ev[2]))
                self.shake = max(self.shake, 6)
                self.dust(ev[1], ev[2], 14)
            elif kind == "smash_prop":
                self.destroy_prop(ev[1])
            elif kind == "caught" and self.state == "escape":
                self.start_tickle()
            elif kind == "say":
                self.monster_say, self.monster_say_t = ev[1], 2.4

    def hurt_her(self, kx, ky):
        if self.state != "escape":
            return
        if self.mouse.hurt(kx, ky):
            self.hearts -= 1
            self.sfx.play("hurt")
            if self.hearts <= 0:
                self.after(.5, self.die)

    def start_tickle(self):
        self.state, self.tickle_t, self.giggle_t = "tickle", 0.0, 0.0
        self.hearts -= 1
        self.mouse.pin("laugh", "down")
        self.mouse.on_top = True                            # squashed against his belly, in front of everything
        self.monster.grab()
        self.monster_say, self.monster_say_t = "TICKLE TICKLE TICKLE!", 2.2

    def update_tickle(self, dt):
        m, mon = self.mouse, self.monster
        self.tickle_t += dt
        m.x, m.y = mon.x, mon.y + 2
        m.z = min(mon.hold_z, self.tickle_t * 140)   # up against his jiggling belly
        self.giggle_t -= dt
        if self.giggle_t <= 0:
            self.sfx.play("giggle", pan=m.x / VIEW_W)
            self.giggle_t = .55
        self.shake = max(self.shake, .6)
        if self.tickle_t >= 2.3:
            if self.hearts <= 0:
                m.z = 0
                m.y = mon.y + 16
                self.die()
                return
            m.release()
            m.on_top = False
            best = None                                     # drop her where there's the most room
            for dx, dy in ((0, 70), (70, 0), (-70, 0), (0, -70), (50, 50), (-50, 50)):
                x, y = self.room.move(mon.x, mon.y + 2, dx, dy)
                d = math.hypot(x - mon.x, y - mon.y)
                if best is None or d > best[0]:
                    best = (d, x, y)
            m.hop_to(best[1], best[2], z0=m.z, height=14)
            m.invuln = 2.4
            mon.let_go()
            self.state = "escape"

    def die(self):
        self.state = "dead"
        self.end_t = 0.0
        m = self.mouse
        m.hidden = False
        m.pin("death", "left")
        m.z = 0
        if self.monster:
            self.monster.roar()
            self.monster.state = "frozen"

    def escape(self):
        self.state = "won"
        self.end_t = 0.0
        self.drop_carry()
        self.room.decor["door"].show(frame=1)
        self.sfx.play("creak")
        m = self.mouse
        x0, y0, x1, y1 = self.spots["door"]["use_from"]
        m.hop_to((x0 + x1) / 2, y0 + 2, height=10, facing="up")
        self.after(.45, lambda: setattr(m, "hidden", True))
        self.after(.7, lambda: self.sfx.play("win"))
        if self.monster:
            self.monster.freeze()
            self.monster_say, self.monster_say_t = "NOOO!!  ...wait, is that coffee?", 4

    # ------------------------------------------------------------ smashing things
    def shatter(self, img, pos, base, power=1.0, center=None, tile=6):
        """break an image into chunks that fly out and land on the floor (they stay there as debris)"""
        w, h = img.get_size()
        px, py = pos
        cx = center[0] if center else px + w / 2
        n = tile
        for ty in range(0, h, n):
            for tx in range(0, w, n):
                tile = img.subsurface((tx, ty, min(n, w - tx), min(n, h - ty)))
                if tile.get_bounding_rect().width == 0:
                    continue
                sx, sy = px + tx + n / 2, py + ty + n
                floor_y = min(VIEW_H - 18, base + random.uniform(-6, 14))
                z = max(0, floor_y - sy)
                away = (sx - cx) / (w / 2 + 1)
                b = Bit(tile.copy(), sx, floor_y, z, away * random.uniform(40, 120) * power + random.uniform(-20, 20),
                        random.uniform(-10, 50) * power, random.uniform(50, 170) * power, bounces=1, stick=self._stick)
                b.on_top = True
                self.bits.append(b)

    def _stick(self, bit):
        img = bit.img.copy()
        img.fill((205, 195, 190), special_flags=pygame.BLEND_RGB_MULT)      # a bit dusty
        self.room.decals.blit(img, (round(bit.x - img.get_width() / 2), round(bit.y - img.get_height())))

    def destroy_prop(self, prop):
        room = self.room
        if prop not in room.props:
            return
        img = prop.image.copy()
        for layer in prop.layers:
            if layer.visible:
                img.blit(layer.frames[layer.frame], (layer.pos[0] - prop.x, layer.pos[1] - prop.y))
        room.remove_prop(prop)
        self.shatter(img, (prop.x, prop.y), prop.base, center=(self.monster.x, 0) if self.monster else None)
        self.sfx.play("crash", pan=(prop.x + img.get_width() / 2) / VIEW_W)
        self.shake = max(self.shake, 5)
        x0, y0, x1, y1 = prop.solid
        self.dust((x0 + x1) / 2, y1, 10)
        if prop.name == "dresser" and not self.key_taken:
            self.key_floor = ((x0 + x1) / 2, y1 + 14)
            self.toast.show("He smashed the dresser!  The KEY fell out - grab it!", 4)

    def dust(self, x, y, n):
        for _ in range(n):
            b = Bit(dot((214, 196, 170), random.choice((2, 3))), x + random.uniform(-20, 20), y + random.uniform(-4, 6),
                    2, random.uniform(-60, 60), random.uniform(-15, 15), random.uniform(20, 60), bounces=0,
                    life=random.uniform(.35, .7), grav=60, fade=True)
            b.on_top = True
            self.bits.append(b)

    # ------------------------------------------------------------ boogers
    def what_at(self, x, y, z):
        fx0, fy0, fx1, fy1 = self.room.floor
        if not (fx0 <= x <= fx1 and fy0 <= y <= fy1 + 10):
            return "wall"
        mon = self.monster
        if mon and mon.state not in ("hop",) and abs(x - mon.x) < 28 and abs(y - mon.y) < 16 and z < 120:
            return "monster"
        for p in self.room.props:
            x0, y0, x1, y1 = p.solid
            if x0 <= x <= x1 and y0 <= y <= y1:
                if p.name == "bed" and x < 240 and not self.husband.awake:
                    return "husband"
                return p.name
        return None

    def fire_booger(self):
        m = self.mouse
        dx, dy = DIRS[m.facing]
        z = {"down": 22, "up": 32}.get(m.facing, 27)
        self.boogers.append(Booger(self.booger_fly, self.booger_splat, m.x + dx * 13, m.y + max(dy, 0) * 4 + dy * 2,
                                   dx, dy, z))

    def booger_hit(self, b):
        self.sfx.play("splat", volume=.6 if b.hit == "floor" else 1.0, pan=b.x / VIEW_W)
        if b.hit == "husband":
            if self.state == "play" and self.chores_done:
                self.poke("booger")
            else:
                self.husband.say("mmh...", 1.2)
        elif b.hit == "monster" and self.monster:
            self.monster.blind()

    # ------------------------------------------------------------ update
    def update(self, dt, keys=None):
        self.t += dt
        self.icon_t += dt
        self.toast.update(dt)
        self.dark.update(dt)
        self.rage.update(dt)
        self.shake = max(0.0, self.shake - 14 * dt)
        self.monster_say_t -= dt
        room, m = self.room, self.mouse

        for item in self.later[:]:
            item[0] -= dt
            if item[0] <= 0:
                self.later.remove(item)
                item[1]()

        # what the mouse did last frame
        if "sneeze" in m.events:
            self.fire_booger()
        if "double_jump" in m.events and self.state == "play" and self.chores_done and self._in("husband") \
                and "bounce" not in self.husband.tried and not self.husband.awake:
            self.start_bounce()
        if "hop_done" in m.events and self.state == "bounce":
            self.bounce_landed()

        if self.state == "asleep" and self.t > 1.6:
            room.overlays["wife_asleep"].hide()
            room.overlays["wife_awake"].show()
            self.state = "awake"
            self.toast.show("Ugh, that alarm...   (press an arrow key to get up)", 99)
        elif self.state == "hop" and not m.hop:
            m.facing = "down"
            self.state = "play"
            self.toast.show("Turn off the alarm and let some light in.", 5)
        elif self.state == "transform":
            self.update_transform(dt)
        elif self.state == "tickle":
            self.update_tickle(dt)
        elif self.state in ("won", "dead"):
            self.end_t += dt

        # hints while you're stuck waking him
        if self.state == "play" and self.chores_done and not self.husband.awake:
            self.hint_t -= dt
            if self.hint_t <= 0:
                self.hint_t = 22.0
                left = self.husband.untried()
                if left:
                    self.toast.show(HINTS[random.choice(left)], 5)

        # curtains slide open: half frame, then open
        if self.curtains_open:
            self.curtain_t += dt
            if self.curtain_t > .18:
                room.decor["window"].show(frame=2)
            self.sun_alpha = min(255, self.sun_alpha + 200 * dt)
            room.floor_light[0][1] = self.sun_alpha

        self.husband.update(dt, alarm_ringing=self.alarm_on or self.ringing)

        if self.monster:
            self.monster.update(dt, room, m)
            self.monster_events()
        for b in self.boogers[:]:
            was = b.splatted
            if not b.update(dt, self.what_at):
                self.boogers.remove(b)
            elif b.splatted and not was:
                self.booger_hit(b)
        self.bits = [b for b in self.bits if b.update(dt)]
        for w in self.waves[:]:
            if not w.update(dt):
                self.waves.remove(w)
            elif not w.hit_done and w.reaches(m.x, m.y) and m.z < 4 and not m.pinned and not m.hidden:
                w.hit_done = True
                d = math.hypot(m.x - w.x, m.y - w.y) or 1
                self.hurt_her((m.x - w.x) / d * 220, (m.y - w.y) / d * 220)
        room.floor_fx = self.waves

    # ------------------------------------------------------------ draw
    def actors(self):
        out = list(self.boogers) + list(self.bits)
        if self.monster:
            out.append(self.monster)
        return out

    def shake_offset(self):
        s = round(self.shake)
        return (random.randint(-s, s), random.randint(-s, s)) if s else (0, 0)

    def lights(self):
        m = self.mouse
        out = []
        if m.hidden:
            x, y = self.spots["wife_in_bed"]
            out.append((x, y - 40, 34, .8))                    # you, in bed
        else:
            x, y = m.light_pos
            out.append((x, y, 50, .85))
        if self.alarm_on:
            out.append((313, 46, 22, .55 if self.room.overlays["clock"].frame == 1 else .4))
        if not self.curtains_open:
            out.append((116, 24, 20, .6))                       # dawn through the gap
        else:
            out.append((116, 24, 70, 1))
        return out

    def draw(self, surf):
        self.dark.draw(surf, self.lights())
        if not self.curtains_open:
            glow(surf, self.room.light["slit_beam"], (0, 0), .22 * self.dark.amount)
        if self.rage.amount > 0:                              # red rage tint, pulsing like a heartbeat
            a = self.rage.amount
            self.rage.amount = a * (.8 + .2 * math.sin(self.t * 5))
            self.rage.draw(surf, [])
            self.rage.amount = a
        if self.key_floor:
            key = self.room.fx["key"]
            surf.blit(key, (round(self.key_floor[0] - key.get_width() / 2), round(self.key_floor[1] - 8)))
        self.husband.draw(surf, ui.bubble)
        if self.monster and self.monster_say_t > 0 and self.monster_say:
            ui.bubble(surf, self.monster_say, (round(self.monster.x), round(self.monster.y - self.monster.z) - self.monster.head_top - 4))

        spot = self.usable()
        if spot:
            x, y = self.icon_pos(spot)
            bob = round(math.sin(self.icon_t * 6) * 1.5)
            surf.blit(self.room.fx["key_e"], (x, y + bob))

        if self.state in ("play", "bounce") and not self.chores_done:
            ui.checklist(surf, "Morning", [("Turn off the alarm", not self.alarm_on),
                                           ("Open the curtains", self.curtains_open)], pos=(20, 256))
        if self.monster and self.state in ("escape", "tickle", "dead", "won"):
            ui.hearts(surf, self.hearts, HEARTS, pos=(86, 259), scale=1)
            ui.checklist(surf, "ESCAPE!", [("Grab the key (dresser)", self.key_taken),
                                           ("Get out the door", self.state == "won")], pos=(20, 256))
        self.toast.draw(surf)
        if self.state == "dead" and self.end_t > 1.2:
            ui.title(surf, "TICKLED TO DEATH", "R - try again        Shift+R - start over", color=(255, 140, 150))
        elif self.state == "won" and self.end_t > .9:
            ui.title(surf, "YOU ESCAPED!", "He'll calm down after his coffee... probably.")
            ui.text(surf, "Enter - next: COFFEE TIME (the kitchen)        R - play again",
                    (VIEW_W // 2, VIEW_H // 2 + 18), size=16, center=True, color=(255, 226, 120))
