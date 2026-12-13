"""
The mouse's sounds, driven by her animation (so they always match what you see):

  walk   soft tip-tap footsteps on the frames where a foot lands (0 and 2)
  run    the same steps faster + louder, an excited "ee-ee!" when you start running,
         and now and then a squeak while you keep running
  sneak  barely-there tiptoes (sneaking is about being quiet)
  jump   "wheee!" on take-off, a little thump on landing
  double jump   pfrrrt!
Floor matters: knocks on the floorboards, muffled pats on the rug.
"""
import random

from settings import VIEW_W

STEP_FRAMES = (0, 2)                                   # walk / run / sneak: a foot lands
STEP_VOLUME = {"walk": .55, "run": .8, "sneak": .18}
JUMP_LAND_FRAME = 4
RUN_SQUEAK_COOLDOWN = 1.5                              # s before another start-running "ee-ee!"
RUN_SQUEAK_EVERY = (2.5, 5.0)                          # s between random squeaks while running


class MouseSounds:
    def __init__(self, mouse, room, sfx):
        self.mouse, self.room, self.sfx = mouse, room, sfx
        self.last = (None, None)
        self.cooldown = 0.0
        self.chatter = random.uniform(*RUN_SQUEAK_EVERY)

    def _play(self, name, volume=1.0):
        self.sfx.play(name, volume=volume, pan=self.mouse.x / VIEW_W)

    def update(self, dt):
        m = self.mouse
        if m.hidden or m.pinned:
            return
        if "double_jump" in m.events:
            self._play("fart")
        if "sneeze" in m.events:
            self._play("achoo")
        if "roll" in m.events:
            self._play("roll")
        for ev in m.events:
            if isinstance(ev, tuple) and ev[0] == "swing":
                self._play("whip", 1.0 if ev[1] < 3 else 1.2)
        self.cooldown = max(0.0, self.cooldown - dt)

        # now and then a squeak while running
        if m.state == "run":
            self.chatter -= dt
            if self.chatter <= 0:
                self._play("squeak", .8)
                self.chatter = random.uniform(*RUN_SQUEAK_EVERY)
        else:
            self.chatter = random.uniform(*RUN_SQUEAK_EVERY)

        now = (m.state, m.frame)
        if now == self.last:
            return
        (was_state, _), self.last = self.last, now
        state, frame = now

        # footsteps, on the frames where a foot lands
        if state in STEP_VOLUME and frame in STEP_FRAMES and not (state == "sneak" and m.paused):
            floor = "step_rug" if self.room.surface_at(m.x, m.y) == "rug" else "step_wood"
            self._play(floor, STEP_VOLUME[state] * random.uniform(.85, 1.0))

        # "ee-ee!" when you start running (not every time - there's a cooldown)
        if state == "run" and was_state not in ("run", "jump") and self.cooldown <= 0:
            self._play("squeak_run")
            self.cooldown = RUN_SQUEAK_COOLDOWN

        # jump: "wheee!" on take-off, thump on landing
        if state == "jump" and was_state != "jump":
            self._play("squeak_jump")
        if state == "jump" and frame == JUMP_LAND_FRAME:
            self._play("land", .8)
