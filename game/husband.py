"""
The husband while he's still in bed, and how grumpy he is getting.

Every different way of waking him (sneeze on him, fart-bounce on him, alarm clock by his ear, splash of
water, tickle his nose with thread, tail slap) works ONCE and makes him one step grumpier. Cheese doesn't
count: he eats it in his sleep. After two of them the level takes over (her secret technique), so in
play he only ever gets to grumpy 2; 3 and 4 are still here for the cut-scene / testing.

  At the very start he's snuggled up against her, squeezing her in his sleep (cuddle()) -
  the level makes her wriggle free.

  grumpy 0  snoring
         1  *SNORT* - jolts, then snores even louder
         2  mumbles "five more minutes...", rolls over
         3  "GO. AWAY." - pulls the quilt over his head, swats you with his tail
         4  silence... one glowing red eye peeks out from under the quilt
         5  -> he turns into the MONSTER (the level runs that)
"""
import math
import random

from settings import VIEW_W

WAKE_METHODS = ("booger", "bounce", "clock", "water", "thread", "whip")
TO_TRANSFORM = 5                          # (the level normally steps in long before this)
OVERLAY = {0: "husband", 1: "husband", 2: "husband_rolled", 3: "husband_hiding", 4: "husband_peek"}
ALL_OVERLAYS = ("husband", "husband_cuddle", "husband_rolled", "husband_hiding", "husband_peek", "husband_bulge", "husband_torn")
REACTION = {
    1: ("*SNORT*", "snort", .45),
    2: ("mmh... five more minutes...", "mumble", .35),
    3: ("GO.  AWAY.", "mumble", .6),
    4: ("...", "growl", .25),
}
SLEEP_TALK = ["mmh... cheese...", "zzz... no... MY cheese...", "*smack smack*", "mrrmph..."]


class Zzz:
    def __init__(self, img, x, y):
        self.img, self.x0, self.y0, self.t = img, x, y, 0.0
        self.life = 2.4

    def update(self, dt):
        self.t += dt
        return self.t < self.life

    def draw(self, surf):
        x = self.x0 + 4 * math.sin(self.t * 2.6) + self.t * 5
        y = self.y0 - self.t * 13
        if self.t < self.life - .4 or int(self.t * 10) % 2:       # blink out at the end
            surf.blit(self.img, (round(x), round(y)))


class SleepingHusband:
    def __init__(self, room, sfx):
        self.room, self.sfx = room, sfx
        self.grumpy = 0
        self.tried = set()
        self.zzz, self.zzz_t, self.zzz_big = [], 0.0, False
        self.quiet = 0.0                    # s with no snoring (just after a jolt)
        self.fast = False                   # snores faster (alarm ringing / after the snort)
        self.say_text, self.say_t = None, 0.0
        self.shake_t, self.shake_amp = 0.0, 0
        self.talk_t = random.uniform(9, 14)
        self.awake = False                  # bursting out (the level hides him)
        self.cuddling = False               # squeezing her in his sleep (start of the level)
        self.show()

    # ------------------------------------------------------------ state
    @property
    def overlay(self):
        if self.cuddling:
            return self.room.overlays["husband_cuddle"]
        return self.room.overlays[OVERLAY[min(self.grumpy, 4)]]

    def show(self):
        for name in ALL_OVERLAYS:
            self.room.overlays[name].hide()
        self.overlay.show(play=True)

    def cuddle(self, on):
        self.cuddling = on
        self.show()

    def hide(self):
        for name in ALL_OVERLAYS:
            self.room.overlays[name].hide()
            self.room.overlays[name].offset = (0, 0)
        self.awake = True

    @property
    def head(self):
        x, y = self.room.spots["husband_head"]
        if self.cuddling:
            return x + 22, y - 2
        return (x - 12, y - 2) if self.grumpy == 2 else (x - 4, y - 10) if self.grumpy >= 3 else (x, y)

    def say(self, text, secs=2.6):
        self.say_text, self.say_t = text, secs

    def jolt(self, secs=.4, amp=2):
        self.shake_t, self.shake_amp = secs, amp

    def poke(self, method):
        """a wake-up attempt. Returns "again" (already tried that), "cheese" (fail), "ok" (grumpier),
        or "transform" (that was the last straw)"""
        if method == "cheese":
            return "cheese" if method not in self.tried else "again"
        if method in self.tried:
            self.say("zzz... *snore*", 1.6)
            return "again"
        self.tried.add(method)
        self.grumpy += 1
        if self.grumpy >= TO_TRANSFORM:
            return "transform"
        text, snd, vol = REACTION[self.grumpy]
        self.show()
        self.say(text, 3.2)
        self.jolt(.5, 2 if self.grumpy < 3 else 3)
        self.sfx.play(snd, volume=1.0 if vol > .3 else .8, pan=self.head[0] / VIEW_W)
        if self.grumpy == 3:
            self.sfx.play("slap", pan=self.head[0] / VIEW_W)
        self.quiet = 2.0 if self.grumpy < 4 else 1e9            # level 4: no more snoring. Uh-oh.
        self.fast = True
        return "ok"

    def untried(self):
        return [m for m in WAKE_METHODS if m not in self.tried]

    # ------------------------------------------------------------ update / draw
    def update(self, dt, alarm_ringing=False):
        if self.say_t > 0:
            self.say_t -= dt
        if self.awake:
            return
        ov = self.overlay
        if self.shake_t > 0:
            self.shake_t -= dt
            ov.offset = (random.randint(-self.shake_amp, self.shake_amp), random.randint(-1, 1))
        else:
            ov.offset = (0, 0)

        # snoring + Zzz (faster while the alarm rings - he's dreaming of bells)
        self.quiet -= dt
        self.zzz_t -= dt
        if self.quiet <= 0 and self.zzz_t <= 0:
            self.zzz_t = 1.0 if (alarm_ringing or self.fast) else 1.3      # >= breath-in length, so they don't overlap
            self.zzz_big = not self.zzz_big
            x, y = self.head
            img = self.room.fx["z_big" if self.zzz_big else "z_small"]
            self.zzz.append(Zzz(img, x + random.randint(-3, 3), y))
            # big Z = the loud breath in 'HHRRRNK', small Z = the breath out 'pshhh-weee~'
            vol = .9 if self.fast else .65
            self.sfx.play("snore_in" if self.zzz_big else "snore_out", volume=vol, pan=x / VIEW_W)
        self.zzz = [z for z in self.zzz if z.update(dt)]

        # now and then he talks in his sleep
        if self.grumpy < 3 and not self.cuddling:          # (the level does his cuddle mumbling)
            self.talk_t -= dt
            if self.talk_t <= 0:
                self.talk_t = random.uniform(12, 20)
                self.say(random.choice(SLEEP_TALK), 2.2)

    def draw(self, surf, bubble):
        for z in self.zzz:
            z.draw(surf)
        if self.say_t > 0 and self.say_text:
            x, y = self.head
            bubble(surf, self.say_text, (x, y - 6))
