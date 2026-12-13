"""
Level 1 - the bedroom.

  1. Night. You and your husband are asleep in bed (he's the lump on the left, snoring Zzz).
     The alarm clock rings. You open your eyes... he's SQUEEZING you in his sleep, tail wrapped round you.
     Tap the arrow keys / WASD to wriggle free (he squeezes back now and then), then you hop out of bed.
  2. Morning jobs: turn off the alarm (E next to it) and open the curtains (E under the window).
  3. WAKE HIM UP. Any TWO of these (each way works once, each makes him grumpier, see husband.py):
       - sneeze a booger on him (F)                 - fart-jump next to the bed: you bounce on him
       - alarm clock next to his ear (carry it, E)  - splash him with your glass of water
       - tickle his nose with thread from the spool - tail-slap him (J, on his side of the bed)
       - (cheese? he eats it in his sleep. Doesn't count.)
  4. ...he STILL won't get up. So she uses her SECRET TECHNIQUE: an anime magical-girl cut-in
     ("IN THE NAME OF THE MORNING...") and a flying belly-slam from the ceiling. That does it:
     he TRANSFORMS - the bed shakes, the quilt bulges, he bursts out as a HUGE monster mouse, leaps
     down, ROARS. (You can move again as soon as you've landed from your jump back.)
  5. ESCAPE: the door is locked - the key is in the button jar on the dresser. Grab it, get out the door.
     He hunts you by sound (sneak = silent!), charges, pounds the floor, smashes the furniture.
     Her moves are the same as in the kitchen (combat.py): whip makes him stumble, the SPIN dazes him,
     roll through him, boogers in the eye. Caught = tickled (-1 heart); shockwaves -1/2.
     3 hearts (in halves). Tickled to death = R to retry from the monster.
"""
import math
import random

import pygame

from combat import Combat, strip
from fx import Bit, Puff, Shockwave, Sparkles, Charms, sunburst, dot
from husband import SleepingHusband
from lighting import Darkness, glow
from monster import Monster
from settings import VIEW_W, VIEW_H, KEYS_MOVE, KEYS_LEFT, KEYS_RIGHT, KEYS_USE, MOUSE_DIR
import ui

ITEM_METHOD = {"clock": "clock", "glass": "water", "thread": "thread", "cheese": "cheese"}
HINTS = {
    "booger": "Psst... how about a big sneeze (F), right on his snout?",
    "bounce": "Psst... stand by his side of the bed and jump + fart (Space, Space)!",
    "clock": "Psst... that alarm clock would sound GREAT right by his ear.",
    "water": "Psst... there's a glass of water on your nightstand. Just saying.",
    "thread": "Psst... a bit of thread from the spool is GREAT for tickling noses.",
    "whip": "Psst... stand on his side of the bed and give him a tail slap (J).",
}
HEARTS = 3                          # 6 half hearts, like the kitchen
WAKE_NEEDED = 2                     # wake-ups before she loses patience and uses her secret technique
FREE_PER_TAP = .16                  # wriggling free of his sleepy squeeze: each arrow tap...
FREE_DECAY = .12                    # ...it slips back this much per second if you stop...
SQUEEZE_BACK = .08                  # ...and every few seconds he squeezes tighter
CUDDLE_TALK = ["mmh... my big cheese...", "nnno... stay...", "five more minutes... with you...",
               "mmh... warm...", "*squeeze*", "zzz... mine..."]
SPECIAL_LINES = ("IN THE NAME OF THE MORNING...", "...WAKE UP, YOU BIG CHEESEBALL!!")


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
        self.combat = Combat(self, mouse, sfx)      # her moves: whip, roll, sneeze (same as the kitchen)
        self.bits, self.waves = [], []
        self.hitstop = 0.0
        self.later = []                     # [secs, fn] - things that happen a moment later
        self.carry = None                   # clock / glass / thread / cheese / key
        self.clock_at, self.glass_there, self.cheese_eaten = "right", True, False
        self.ringing = False
        self.key_taken, self.key_floor = False, None
        self.hearts = 2 * HEARTS
        self.shake = 0.0
        self.checkpoint = None
        self.hint_t = 25.0
        self.monster_say, self.monster_say_t = None, 0.0
        self.tf_t, self.burst = 0.0, False
        self.bounce_step = 0
        self.tickle_t, self.giggle_t = 0.0, 0.0
        self.end_t = 0.0
        self.booger_splat = self.combat.booger_splat
        self.special_t, self.special_pending = None, False     # her secret wake-up technique
        self.pose = strip(MOUSE_DIR / "title_pose.png", 4, 80)
        self.sparkles = Sparkles(rate=26)
        self.charms = Charms(rate=5)                # hearts + stars round her in the cut-in
        self.her_say, self.her_say_t = None, 0.0
        self.next_level = None              # main.py switches to it (after the win: the kitchen)

        ov = room.overlays
        ov["wife_squeezed"].show(frame=4)  # asleep... in his squeeze
        self.husband.cuddle(True)
        self.free, self.wriggle_t, self.tight_t, self.squeeze_t, self.taps = 0.0, 0.0, 0.0, 2.6, 0
        self.idle_t = 0.0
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
        return self.state in ("play", "escape", "transform")

    @property
    def retry_point(self):
        """what R restarts from: the monster fight once you've reached it (unless you won)"""
        return self.checkpoint if self.state != "won" else None

    def key(self, key):
        if self.state == "won" and self.end_t > .9 and key in KEYS_USE:
            self.next_level = "kitchen"
        elif self.state == "awake" and key in KEYS_MOVE:
            self.get_up()
        elif self.state == "squeezed" and key in KEYS_MOVE:
            self.wriggle(key)
        elif self.control and not self.combat.key(key, self.monster) and key in KEYS_USE:
            self.use()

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
            if self._in("husband") and not self.husband.awake and not self.special_pending:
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
    def wriggle(self, key):
        """one tap of an arrow key while he's squeezing you"""
        self.taps += 1
        self.idle_t = 0.0
        self.free = min(1.0, self.free + FREE_PER_TAP)
        left = key in KEYS_LEFT if key in KEYS_LEFT + KEYS_RIGHT else self.taps % 2   # else: one way, then the other
        self.wriggle_t = .13
        self.room.overlays["wife_squeezed"].show(frame=1 if left else 2)
        if self.taps % 3 == 1:
            self.sfx.play("squeak", volume=.8, pan=.55)
        if self.free >= 1:
            self.break_free()

    def break_free(self):
        self.husband.cuddle(False)
        self.husband.say("mmh... *smack smack*  zzz...", 2.2)
        self.husband.jolt(.3, 1)
        self.sfx.play("boing", volume=.6, pan=.55)
        self.sfx.play("squeak_jump", pan=.55)
        self.toast.show("FREE!", 1.2)
        self.get_up(height=24)

    def update_squeeze(self, dt):
        ov = self.room.overlays["wife_squeezed"]
        self.free = max(0.0, self.free - FREE_DECAY * dt)
        self.wriggle_t -= dt
        self.tight_t -= dt
        self.squeeze_t -= dt
        self.idle_t += dt
        if self.squeeze_t <= 0:                                  # he squeezes tighter
            self.squeeze_t = random.uniform(2.3, 3.3)
            self.tight_t = .5
            self.free = max(0.0, self.free - SQUEEZE_BACK)
            self.husband.say(random.choice(CUDDLE_TALK), 1.8)
            self.husband.jolt(.25, 1)
            self.sfx.play(random.choice(("mumble", "snort")), volume=.6, pan=.45)
            self.sfx.play("squeak", volume=.9, pan=.55)
        if self.tight_t > 0:
            ov.show(frame=3)
        elif self.wriggle_t <= 0 and ov.frame != 0:
            ov.show(frame=0)
        if self.idle_t > 5 and self.taps < 20:
            self.idle_t = 0.0
            self.toast.show("He won't let go!  TAP the arrow keys (or WASD) to wriggle free!", 4)

    def get_up(self, height=16):
        ov = self.room.overlays
        ov["wife_squeezed"].hide()
        ov["wife_awake"].hide()
        ov["wife_gone"].show()
        m = self.mouse
        m.hidden = False
        m.x, m.y = self.spots["wife_in_bed"]
        m.hop_to(*self.spots["get_up_landing"], z0=12, height=height, facing="right")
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
            self.toast.show("...and he's STILL snoring.  Time to WAKE HIM UP!", 6)
            self.hint_t = 30.0

    # ------------------------------------------------------------ waking him up
    def use_on_husband(self):
        item = self.carry
        h = self.husband
        if item is None:
            self.toast.show("He's out cold.  Find something around the room... or just sneeze on him (F).", 4)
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
        """a wake-up attempt landed: he gets grumpier. Two of them, and she's out of patience"""
        h = self.husband
        if self.special_pending or h.awake:
            return
        r = h.poke(method)
        self.hint_t = 25.0
        if r == "transform":
            self.start_transform()
        elif r == "ok":
            if method == "booger":
                self.toast.show("Bullseye!  Right on the snout.")
            elif method == "whip":
                self.toast.show("THWACK!  A tail slap, right on the snout.")
            if h.grumpy >= WAKE_NEEDED:
                self.special_pending = True
                self.after(2.4, self.start_special)

    # ------------------------------------------------------------ her secret technique (the surprise)
    def start_special(self):
        """'...and he rolls over. AGAIN.' - she's had it: an anime cut-in, then a belly-slam from the ceiling"""
        if self.state not in ("play", "bounce"):
            self.after(.5, self.start_special)
            return
        m = self.mouse
        self.drop_carry()
        self.state, self.special_t = "special", 0.0
        m.facing = "down"
        self.her_say, self.her_say_t = "...Fine.  You leave me NO choice.", 2.0
        self.sfx.play("growl", volume=.4)

    def update_special(self, dt):
        t0 = self.special_t
        self.special_t = t = t0 + dt
        m, h = self.mouse, self.husband

        def at(s):
            return t0 < s <= t

        if at(1.6):                                         # CUT-IN: pink rays, her twirling, the catchphrase
            m.hidden = True
            self.sfx.play("sparkle")
            self.sfx.play("squeak_jump")
            self.sparkles.burst(VIEW_W // 2, VIEW_H // 2, 24, 60)
            self.charms.burst(VIEW_W // 2, VIEW_H // 2 - 10, 14, start=60)
        if at(2.6) or at(3.3):
            self.sfx.play("sparkle", volume=.8)
        if 1.6 < t < 4.4:
            self.sparkles.update(dt, (60, 30, VIEW_W - 60, VIEW_H - 30))
            self.charms.update(dt, around=(VIEW_W // 2, VIEW_H // 2 - 10, 70, 110))
        else:
            self.sparkles.update(dt)
            self.charms.update(dt)
        if at(4.4):                                         # back in the room: she's up by the ceiling...
            self.sfx.play("whoosh")
        if at(5.0):                                         # ...SLAM onto his belly
            x, y = self.spots["on_husband"]
            self.sfx.play("boom")
            self.sfx.play("boing")
            self.shake = 7
            self.waves.append(Shockwave(x, y + 30, r_max=70))
            h.jolt(.8, 4)
            self.sparkles.burst(x, y - 10, 20, 50)
            if m.fart_fx:
                p = Puff(m.fart_fx, x + 4, y + 12, x, 200, vx=-6, vy=4)
                p.on_top = True
                m.puffs.append(p)
            self.toast.show("BOING!!", 1.4)
            m.hidden = False
            m.x, m.y = x, y
            m.hop_to(*self.spots["bounce_landing"], z0=24, height=30, facing="down")
        if at(6.0):                                         # ...silence. One red eye.
            h.grumpy = 4
            h.show()
            h.quiet = 1e9
            h.say("...", 1.2)
            self.sfx.play("growl", volume=.6)
            self.rage.target = .35
            self.toast.show("...uh-oh.", 1.8)
        if at(7.2):
            self.state = "play"
            self.start_transform()

    def draw_special(self, surf):
        t = self.special_t
        if t is None or self.state != "special":
            return
        if 1.6 < t < 4.4:                                   # the anime cut-in
            k = min(1.0, (t - 1.6) / .15, (4.4 - t) / .15)
            sunburst(surf, (VIEW_W // 2, VIEW_H // 2 - 10), t * .9, alpha=round(235 * k))
            frame = self.pose[int(t * 5) % 4]
            img = pygame.transform.scale_by(frame, 2)
            spin = 360 * max(0.0, min(1.0, (t - 1.8) / .5)) * 2 if t < 2.3 else 18 * math.sin(t * 5)
            img = pygame.transform.rotate(img, spin)
            y = VIEW_H // 2 - 10 + math.sin(t * 4) * 6
            surf.blit(img, img.get_rect(center=(VIEW_W // 2, round(y))))
            self.sparkles.draw(surf)
            self.charms.draw(surf)
            if t > 2.4:
                ui.text(surf, SPECIAL_LINES[0], (VIEW_W // 2, 30), color=(255, 255, 255), size=26, center=True,
                        outline=(196, 60, 120))
            if t > 3.2:
                ui.text(surf, SPECIAL_LINES[1], (VIEW_W // 2, VIEW_H - 50), color=(255, 236, 140), size=26,
                        center=True, outline=(196, 60, 120))
            return
        if 4.4 <= t < 5.0:                                  # diving down from the ceiling, spinning
            x, y = self.spots["on_husband"]
            k = (t - 4.4) / .6
            img = pygame.transform.rotate(self.pose[0], -720 * k)
            surf.blit(img, img.get_rect(center=(x, round(-30 + (y - 20 + 30) * k * k))))
        self.sparkles.draw(surf)

    def her_strikes(self, strikes):
        m, mon = self.mouse, self.monster
        for strike in strikes:
            if mon and self.combat.reaches(strike, mon.x, mon.y) and mon.whipped(strike[1], m.x, m.y):
                self.combat.landed(strike, mon)
            elif (self.state == "play" and self.chores_done and not self.husband.awake and self._in("husband")
                  and "whip" not in self.husband.tried):
                self.sfx.play("slap", pan=m.x / VIEW_W)
                self.husband.jolt(.4, 2)
                self.after(.3, lambda: self.poke("whip"))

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
        ov["wife_squeezed"].hide()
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

    def hurt_her(self, kx, ky, halves=1):
        if self.state != "escape":
            return
        if self.mouse.hurt(kx, ky):
            self.hearts -= halves
            self.sfx.play("hurt")
            if self.hearts <= 0:
                self.after(.5, self.die)

    def start_tickle(self):
        self.state, self.tickle_t, self.giggle_t = "tickle", 0.0, 0.0
        self.hearts -= 2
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
            self.monster_say, self.monster_say_t = "NOOO!!  ...wait, is that karak?", 4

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
        if mon and mon.state not in ("hop",) and Combat.hits_body(mon, x, y, z):
            return "monster"
        for p in self.room.props:
            x0, y0, x1, y1 = p.solid
            if x0 <= x <= x1 and y0 <= y <= y1:
                if p.name == "bed" and x < 240 and not self.husband.awake:
                    return "husband"
                return p.name
        return None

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

        # what the mouse did last frame (whips, sneezes) + her boogers flying
        self.her_strikes(self.combat.update(dt, self.monster, self.what_at, self.booger_hit))
        if "double_jump" in m.events and self.state == "play" and self.chores_done and self._in("husband") \
                and "bounce" not in self.husband.tried and not self.husband.awake and not self.special_pending:
            self.start_bounce()
        if "hop_done" in m.events and self.state == "bounce":
            self.bounce_landed()

        if self.state == "asleep" and self.t > 1.6:
            room.overlays["wife_squeezed"].show(frame=0)
            self.state = "squeezed"
            self.sfx.play("squeak", pan=.55)
            self.toast.show("Ugh, that alarm... and he's SQUEEZING you!   Tap the arrow keys to wriggle free!", 99)
        elif self.state == "squeezed":
            self.update_squeeze(dt)
        elif self.state == "hop" and not m.hop:
            m.facing = "down"
            self.state = "play"
            self.toast.show("Turn off the alarm and let some light in.", 5)
        elif self.state == "special":
            self.update_special(dt)
        elif self.state == "transform":
            self.update_transform(dt)
        elif self.state == "tickle":
            self.update_tickle(dt)
        elif self.state in ("won", "dead"):
            self.end_t += dt

        # hints while you're stuck waking him
        if self.state == "play" and self.chores_done and not self.husband.awake and not self.special_pending:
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
        self.her_say_t -= dt
        self.bits = [b for b in self.bits if b.update(dt)]
        for w in self.waves[:]:
            if not w.update(dt):
                self.waves.remove(w)
            elif not w.hit_done and w.reaches(m.x, m.y) and m.z < 4 and not m.pinned and not m.hidden:
                w.hit_done = True
                d = math.hypot(m.x - w.x, m.y - w.y) or 1
                self.hurt_her((m.x - w.x) / d * 220, (m.y - w.y) / d * 220, halves=1)
        room.floor_fx = self.waves

    # ------------------------------------------------------------ draw
    def actors(self):
        out = self.combat.actors() + list(self.bits)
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
        if self.her_say_t > 0 and self.her_say and not self.mouse.hidden:
            ui.bubble(surf, self.her_say, (round(self.mouse.x), round(self.mouse.y) - 52))
        if self.monster and self.monster_say_t > 0 and self.monster_say:
            ui.bubble(surf, self.monster_say, (round(self.monster.x), round(self.monster.y - self.monster.z) - self.monster.head_top - 4))

        spot = self.usable()
        if spot:
            x, y = self.icon_pos(spot)
            bob = round(math.sin(self.icon_t * 6) * 1.5)
            surf.blit(self.room.fx["key_e"], (x, y + bob))

        if self.state == "squeezed":
            x, y = self.spots["wife_in_bed"]                     # under the foot of the bed
            ui.text(surf, "WRIGGLE FREE!", (x - 22, y + 44), size=15, center=True, color=(255, 200, 215))
            ui.bar(surf, x - 52, y + 54, 60, self.free, (250, 150, 180), h=5)
        if self.state in ("play", "bounce") and not self.chores_done:
            ui.checklist(surf, "Morning", [("Turn off the alarm", not self.alarm_on),
                                           ("Open the curtains", self.curtains_open)], pos=(20, 256))
        if self.monster and self.state in ("escape", "tickle", "dead", "won"):
            ui.checklist(surf, "ESCAPE!", [("Grab the key (dresser)", self.key_taken),
                                           ("Get out the door", self.state == "won")], pos=(20, 256))
        if self.state not in ("asleep", "squeezed", "special"):
            self.combat.draw_hud(surf, self.hearts, HEARTS)
        self.draw_special(surf)
        if self.state != "special" or not 1.6 < self.special_t < 4.4:
            self.toast.draw(surf)
        if self.state == "dead" and self.end_t > 1.2:
            ui.title(surf, "TICKLED TO DEATH", "R - try again      Shift+R - start over      Esc - menu", color=(255, 140, 150))
        elif self.state == "won" and self.end_t > .9:
            ui.title(surf, "YOU ESCAPED!", "He'll calm down after his karak... probably.")
            ui.text(surf, "Enter - on to level 2: the kitchen      R - play again      Esc - menu",
                    (VIEW_W // 2, VIEW_H // 2 + 18), size=16, center=True, color=(255, 226, 120))
