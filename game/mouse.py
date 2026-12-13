"""The player mouse: animation loading, walking / running / sneaking / jumping (+ fart double jump),
scripted hops.

Jumping is real physics (up-speed + gravity), tuned so a normal jump is JUMP_HEIGHT high and lasts
JUMP_AIR_TIME. Press jump again in the air: she farts, which kicks her up DOUBLE_JUMP_HEIGHT more.
The jump animation follows the physics: launch pose, rising, falling, landing squash, recover.

Level 2 combat (Cult of the Lamb style, but she's a mouse with no arms - the TAIL is the weapon):
  whip()  tail whip; press again during / right after it to chain: whip, whip, SPIN (the finisher).
          A small lunge forward on every strike. Events: ("whip_hit", step) on the strike frame,
          ("spin_hit", i) twice during the spin. Presses during a swing are buffered.
  roll()  dodge roll: curled up in a ball, fast, invulnerable (`dodge` > 0) for most of it.
          Cancels a whip / spin recovery."""
import json
import math

import pygame

from fx import Puff
from settings import (MOUSE_DIR, SPEED, JUMP_HEIGHT, JUMP_AIR_TIME, DOUBLE_JUMP_HEIGHT,
                      KEYS_LEFT, KEYS_RIGHT, KEYS_UP, KEYS_DOWN, KEYS_RUN, KEYS_SNEAK, held)

JUMP_V = 4 * JUMP_HEIGHT / JUMP_AIR_TIME                  # px/s straight up at take-off
GRAVITY = 2 * JUMP_V / JUMP_AIR_TIME                      # px/s^2
FART_V = math.sqrt(2 * GRAVITY * DOUBLE_JUMP_HEIGHT)      # px/s the fart kicks her up with
# jump frames: 0 crouch, 1 launch, 2 rising, 3 falling, 4 landing squash, 5 recover
F_CROUCH, F_LAUNCH, F_RISE, F_FALL, F_LAND, F_RECOVER = range(6)

WHIP_LUNGE = 75                       # px/s forward while winding up + striking
COMBO_WINDOW = .38                    # s after a whip ends in which the next press continues the combo
WHIP_COOLDOWN = .42                   # s after the spin finisher before you can whip again
SPIN_SECS, SPIN_TURN = .44, .055      # the finisher: how long, how often she turns to the next view
SPIN_HITS = (.08, .26)                # s into the spin when it hits
SPIN_ORDER = ("down", "left", "up", "right")
ROLL_SPEED, ROLL_SECS, ROLL_IFRAMES, ROLL_COOLDOWN = 250, .32, .27, .22
FACING_VEC = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


class Anim:
    def __init__(self, frames, durations_ms, loop, extra):
        self.frames, self.durations, self.loop, self.extra = frames, durations_ms, loop, extra


def load_anims(folder=MOUSE_DIR, json_name="mouse_anims.json"):
    """anims[name][facing] -> Anim, facing = down / up / left / right (side view flipped for right).
    An anim drawn in fewer views (death: side only) falls back to the side view for the others."""
    meta = json.loads((folder / json_name).read_text())
    fw, fh = meta["frame_size"]
    anims = {}
    for name, a in meta["animations"].items():
        anims[name] = {}
        for view, file in a["strips"].items():
            sheet = pygame.image.load(folder / file).convert_alpha()
            frames = [sheet.subsurface((i * fw, 0, fw, fh)).copy() for i in range(a["frames"])]
            if view == "side":
                anims[name]["left"] = Anim(frames, a["durations_ms"], a["loop"], a)
                anims[name]["right"] = Anim([pygame.transform.flip(f, True, False) for f in frames],
                                            a["durations_ms"], a["loop"], a)
            else:
                anims[name]["down" if view == "front" else "up"] = Anim(frames, a["durations_ms"], a["loop"], a)
        for facing in ("down", "up"):
            anims[name].setdefault(facing, anims[name].get("left"))
    return anims, tuple(meta["origin"])


class Mouse:
    def __init__(self, anims, origin, x, y):
        self.anims, self.origin = anims, origin
        self.x, self.y, self.z = x, y, 0.0      # z = height above the floor (jump)
        self.facing = "down"
        self.state = "idle"
        self.frame, self.t, self.done = 0, 0.0, False
        self.paused = False                     # sneaking on the spot: hold the crouch pose
        self.jump_speed = SPEED["walk"]
        self.jump_t = 0.0
        self.hidden = False                     # e.g. still in bed (drawn as part of the bed instead)
        self.on_top = False                     # draw above all furniture (hopping out of bed)
        self.hop = None                         # scripted jump: dict(start, end, z0, height)
        self.air, self.air_t, self.vz = None, 0.0, 0.0   # jump phase: crouch / air / land
        self.double_used = False
        self.events = []                        # things that happened, e.g. "double_jump" (read + cleared by MouseSounds)
        self.queued = []                        # events from key presses between updates (e.g. "double_jump"), kept for the next update
        self.fart_fx = None                     # FxAnims for the fart cloud + trail puffs (set by the game)
        self.trail_fx = None
        self.puffs = []
        self.fart_t = None                      # ms into the fart face animation (None = not farting)
        self.trail_left, self.trail_t = 0, 0.0  # small puffs still to leave behind while rocketing up
        self.action = None                      # "attack" (sneeze) / "hit" (knocked back): plays once, no walking
        self.knock = (0.0, 0.0)                 # knock-back speed while hit
        self.invuln = 0.0                       # s of blinking after getting hurt (can't be hurt again)
        self.sneeze_cd = 0.0
        self.sneezed = False                    # booger already fired during this sneeze
        self.pinned = False                     # held by the level (being tickled, dead): only the animation runs
        self.carry = None                       # image of the thing she's carrying (drawn above her head)
        self.keep_top = False
        # level 2 combat
        self.combo, self.combo_t, self.combo_buf = 0, 0.0, False
        self.whip_cd, self.struck = 0.0, False
        self.spin_t, self.spin_hits, self.spin_from = 0.0, 0, "down"
        self.roll_v, self.roll_t, self.roll_cd = (0.0, 0.0), 0.0, 0.0
        self.dodge = 0.0                        # s of invulnerability left (rolling)
        self.blockers = []                      # (x, y, half w, half depth): her lunge stops short of these (him)

        jump = anims["jump"]["down"]
        a0, a1 = jump.extra.get("airborne_frames", [1, len(jump.frames) - 2])
        self.air_start = sum(jump.durations[:a0])               # ms into the jump when the feet leave
        self.air_len = sum(jump.durations[a0:a1 + 1])           # ms in the air

    # ------------------------------------------------------------ actions
    def set_state(self, state, frame=0):
        if state != self.state:
            self.state, self.frame, self.t, self.done = state, frame, 0.0, False

    def jump(self):
        """jump - or, if already in the air, the fart double jump (once per jump)"""
        if self.hop:
            return
        if self.state == "jump":
            if self.air == "air" and not self.double_used:
                self.double_jump()
            return
        # keep the speed you had when you jumped (a running jump goes further)
        self.jump_speed = SPEED["run"] if self.state == "run" else SPEED["walk"]
        self.set_state("jump")
        self.air, self.air_t, self.vz = "crouch", 0.0, 0.0
        self.double_used = False
        self.paused = False

    def double_jump(self):
        self.double_used = True
        self.vz = FART_V
        self.air_t = 0.0                        # show the launch (stretched, wide-eyed) pose again
        self.frame = F_LAUNCH
        self.queued.append("double_jump")             # (jump() runs before update(), which clears events)
        self.fart_t = 0.0                       # strain -> POP -> aaah -> smug face
        self.trail_left, self.trail_t = 4, 0.07
        self._puff(self.fart_fx, speed=14)

    def _puff(self, anim, speed):
        """a cloud out of her butt: behind her in the side view, towards us in the back view,
        hidden behind her in the front view"""
        if not anim:
            return
        back = {"left": (13, -12, 1), "right": (-13, -12, 1), "up": (0, -8, 1), "down": (0, -18, -1)}
        dx, dy, depth = back[self.facing]
        away = 1 if dx > 0 else -1 if dx < 0 else 0
        self.puffs.append(Puff(anim, self.x + dx, self.y - self.z + dy, self.x, self.y + depth,
                               vx=away * speed, vy=10, flip=away < 0))

    def sneeze(self):
        """ACHOO: plays the sneeze; the booger flies on the spray frame (event "sneeze")"""
        if self.pinned or self.hop or self.action or self.state == "jump" or self.sneeze_cd > 0 or self.hidden:
            return False
        self.action, self.sneezed, self.sneeze_cd = "attack", False, .75
        self.state = None
        self.set_state("attack")
        return True

    # ---- level 2 combat
    def whip(self, aim=None):
        """tail whip. aim: a facing to turn to first (the level points her at the monster if he's close)"""
        if self.pinned or self.hop or self.hidden or self.state == "jump":
            return False
        if self.action in ("whip", "spin"):
            self.combo_buf = True               # pressed mid-swing: chain it when this one ends
            return False
        if self.action or self.whip_cd > 0:
            return False
        step = self.combo + 1 if self.combo_t > 0 and self.combo < 3 else 1
        self._start_swing(step, aim, self.queued)          # (whip() runs before update(), which clears events)
        return True

    def _start_swing(self, step, aim=None, events=None):
        if aim:
            self.facing = aim
        self.combo, self.combo_t, self.combo_buf, self.struck = step, 0.0, False, False
        self.state = None
        if step < 3:
            self.action = "whip"
            self.set_state("whip")
        else:
            self.action = "spin"
            self.spin_t, self.spin_hits, self.spin_from = 0.0, 0, self.facing
            self.set_state("spin")
        (self.events if events is None else events).append(("swing", step))

    def roll(self, dx, dy):
        """dodge roll toward (dx, dy) (or the way she faces). Cancels a whip / spin"""
        if self.pinned or self.hop or self.hidden or self.roll_cd > 0 or self.state == "jump":
            return False
        if self.action and self.action not in ("whip", "spin"):
            return False
        if not (dx or dy):
            dx, dy = FACING_VEC[self.facing]
        d = math.hypot(dx, dy)
        self.roll_v = (dx / d * ROLL_SPEED, dy / d * ROLL_SPEED)
        if abs(dx) >= abs(dy):
            self.facing = "right" if dx > 0 else "left"
        else:
            self.facing = "down" if dy > 0 else "up"
        self.action, self.roll_t, self.dodge = "roll", 0.0, ROLL_IFRAMES
        self.combo, self.combo_t, self.combo_buf = 0, 0.0, False
        self.state = None
        self.set_state("roll")
        self.queued.append("roll")
        return True

    def hurt(self, kx, ky):
        """knocked back (kx, ky px/s). False if she's still blinking from the last hit (or rolling)"""
        if self.invuln > 0 or self.pinned or self.dodge > 0:
            return False
        self.combo, self.combo_t, self.combo_buf = 0, 0.0, False
        self.action, self.knock, self.invuln = "hit", (kx, ky), 1.6
        self.air, self.z, self.fart_t, self.trail_left = None, 0.0, None, 0
        self.hop, self.on_top = None, False
        self.state = None
        self.set_state("hit")
        return True

    def pin(self, anim, facing=None):
        """the level takes over: play `anim` (laugh / death) and nothing else"""
        self.pinned, self.action = True, None
        self.air, self.fart_t, self.trail_left, self.hop = None, None, 0, None
        if facing:
            self.facing = facing
        self.state = None
        self.set_state(anim)

    def release(self):
        self.pinned = False
        self.set_state("idle")

    @property
    def noise(self):
        """how far away (px) he can hear her right now"""
        if self.hidden or self.pinned:
            return 0
        if self.state == "jump" and self.double_used:
            return 400                              # a fart is LOUD
        return {"run": 300, "walk": 115, "jump": 150, "attack": 260, "hit": 200}.get(self.state, 0)

    def hop_to(self, x, y, z0=0.0, height=16, facing=None, keep_top=False):
        """scripted jump from where the mouse is (z0 px up, e.g. on the bed) to (x, y) on the floor
        (keep_top: stay drawn above the furniture after landing - e.g. landing ON the bed)"""
        self.hop = dict(start=(self.x, self.y), end=(x, y), z0=z0, height=height)
        self.z = z0
        self.air, self.fart_t, self.trail_left = None, None, 0
        self.keep_top = keep_top
        self.on_top = True
        if facing:
            self.facing = facing
        self.state = None
        self.set_state("jump")
        self.jump_t = 0.0

    # ------------------------------------------------------------ update
    def _advance(self, dt):
        anim = self.anims[self.state][self.facing]
        self.t += dt * 1000
        while not self.done and self.t >= anim.durations[self.frame]:
            self.t -= anim.durations[self.frame]
            if self.frame + 1 < len(anim.frames):
                self.frame += 1
            elif anim.loop:
                self.frame = 0
            else:
                self.done = True

    def update(self, dt, keys, room, control=True):
        self.events = self.queued               # (the level read last frame's events before this update)
        self.queued = []
        self.puffs = [p for p in self.puffs if p.update(dt)]
        self.invuln = max(0.0, self.invuln - dt)
        self.sneeze_cd = max(0.0, self.sneeze_cd - dt)
        self.dodge = max(0.0, self.dodge - dt)
        self.whip_cd = max(0.0, self.whip_cd - dt)
        self.roll_cd = max(0.0, self.roll_cd - dt)
        if self.combo_t > 0:
            self.combo_t -= dt
            if self.combo_t <= 0:
                self.combo = 0
        if self.pinned:
            self._advance(dt)
            return
        if self.action in ("whip", "spin", "roll"):
            self._combat(dt, room)
            return
        if self.action:
            if self.action == "hit":
                kx, ky = self.knock
                self.x, self.y = room.move(self.x, self.y, kx * dt, ky * dt)
                self.knock = (kx * (1 - 6 * dt), ky * (1 - 6 * dt))
            self._advance(dt)
            if self.action == "attack" and not self.sneezed and self.frame >= self.anims["attack"]["down"].extra.get(
                    "spawn_projectile_on_frame", 2):
                self.sneezed = True
                self.events.append("sneeze")
            if self.done:
                self.action = None
                self.set_state("idle")
            return
        dx = held(keys, KEYS_RIGHT) - held(keys, KEYS_LEFT) if control else 0
        dy = held(keys, KEYS_DOWN) - held(keys, KEYS_UP) if control else 0
        moving = bool(dx or dy) and not self.hop
        sneaking, running = control and held(keys, KEYS_SNEAK), control and held(keys, KEYS_RUN)

        # ---- choose the state
        if self.state == "jump":
            speed = self.jump_speed
        else:
            if sneaking:
                gait = "sneak"
            elif moving:
                gait = "run" if running else "walk"
            else:
                gait = "idle"
            self.set_state(gait)
            self.paused = gait == "sneak" and not moving
            if self.paused:
                self.frame, self.t = 1, 0.0         # both feet down, crouched
            speed = SPEED.get(gait, 0)

        # ---- move
        if moving:
            v = pygame.Vector2(dx, dy).normalize() * speed * dt
            self.x, self.y = room.move(self.x, self.y, v.x, v.y)
            if dx:
                self.facing = "right" if dx > 0 else "left"
            else:
                self.facing = "down" if dy > 0 else "up"

        # ---- jump: physics (normal jumps) or a timed arc (scripted hop)
        if self.state == "jump" and not self.hop:
            self._jump_physics(dt)
            return
        if self.state == "jump":
            self.jump_t += dt * 1000
            k = (self.jump_t - self.air_start) / self.air_len
            if self.hop:
                h = self.hop
                kk = min(max(k, 0.0), 1.0)
                (x0, y0), (x1, y1) = h["start"], h["end"]
                self.x, self.y = x0 + (x1 - x0) * kk, y0 + (y1 - y0) * kk
                self.z = h["z0"] * (1 - kk) + h["height"] * math.sin(math.pi * kk)
            else:
                self.z = JUMP_HEIGHT * math.sin(math.pi * k) if 0 < k < 1 else 0.0

        # ---- advance the animation
        anim = self.anims[self.state][self.facing]
        if not self.paused:
            self.t += dt * 1000
            while not self.done and self.t >= anim.durations[self.frame]:
                self.t -= anim.durations[self.frame]
                if self.frame + 1 < len(anim.frames):
                    self.frame += 1
                elif anim.loop:
                    self.frame = 0
                else:
                    self.done = True
        if self.state == "jump" and self.done:
            self.z = 0.0
            if self.hop:
                self.x, self.y = self.hop["end"]
                self.hop, self.on_top = None, self.keep_top
                self.events.append("hop_done")
            self.set_state("idle")          # next update picks walk / run / sneak from the keys

    def _combat(self, dt, room):
        """whip / spin / roll: the moves of the kitchen fight"""
        if self.action == "roll":
            self.roll_t += dt
            k = max(0.0, 1 - self.roll_t / ROLL_SECS * .55)         # slows down a little toward the end
            vx, vy = self.roll_v
            self.x, self.y = room.move(self.x, self.y, vx * k * dt, vy * k * dt)
            self._advance(dt)
            if self.roll_t >= ROLL_SECS:
                self.action, self.roll_cd = None, ROLL_COOLDOWN
                self.set_state("idle")
            return
        if self.action == "spin":
            self.spin_t += dt
            i = SPIN_ORDER.index(self.spin_from) + int(self.spin_t / SPIN_TURN)
            self.facing = SPIN_ORDER[i % 4]
            while self.spin_hits < len(SPIN_HITS) and self.spin_t >= SPIN_HITS[self.spin_hits]:
                self.events.append(("spin_hit", self.spin_hits))
                self.spin_hits += 1
            if self.spin_t >= SPIN_SECS:
                self.facing = self.spin_from
                self.action, self.combo, self.combo_buf = None, 0, False
                self.whip_cd = WHIP_COOLDOWN
                self.set_state("idle")
            return
        # whip: lunge forward while winding up + striking, hit on the strike frame
        anim = self.anims["whip"][self.facing]
        strike = anim.extra.get("strike_frame", 1)
        fx, fy = FACING_VEC[self.facing]
        nx, ny = self.x + fx * 6, self.y + fy * 4
        blocked = any(abs(nx - bx) < hw and abs(ny - by) < hd for bx, by, hw, hd in self.blockers)
        if self.frame <= strike and not blocked:
            self.x, self.y = room.move(self.x, self.y, fx * WHIP_LUNGE * dt, fy * WHIP_LUNGE * dt)
        self._advance(dt)
        if not self.struck and self.frame >= strike:
            self.struck = True
            self.events.append(("whip_hit", self.combo))
        if self.done:
            self.action = None
            self.set_state("idle")
            if self.combo_buf:
                self._start_swing(self.combo + 1)
            else:
                self.combo_t = COMBO_WINDOW

    def _jump_physics(self, dt):
        durs = self.anims["jump"]["down"].durations
        self.air_t += dt * 1000
        if self.fart_t is not None:
            self.fart_t += dt * 1000
            if self.fart_t >= sum(self.anims["fart"]["down"].durations):
                self.fart_t = None
        if self.trail_left:                     # a little trail of puffs while she shoots up
            self.trail_t -= dt
            if self.trail_t <= 0:
                self._puff(self.trail_fx, speed=6)
                self.trail_left -= 1
                self.trail_t = 0.06
        if self.air == "crouch":
            self.frame = F_CROUCH
            if self.air_t >= durs[F_CROUCH]:
                self.air, self.air_t, self.vz = "air", 0.0, JUMP_V
        if self.air == "air":
            self.z += self.vz * dt
            self.vz -= GRAVITY * dt
            if self.z <= 0 and self.vz < 0:
                self.z, self.vz = 0.0, 0.0
                self.air, self.air_t = "land", 0.0
                self.events.append("landed")
                self.fart_t, self.trail_left = None, 0
            elif self.air_t < durs[F_LAUNCH]:
                self.frame = F_LAUNCH
            else:
                self.frame = F_RISE if self.vz > 0 else F_FALL
        if self.air == "land":
            self.frame = F_LAND if self.air_t < durs[F_LAND] else F_RECOVER
            if self.air_t >= durs[F_LAND] + durs[F_RECOVER]:
                self.air = None
                self.set_state("idle")          # next update picks walk / run / sneak from the keys

    # ------------------------------------------------------------ draw
    @property
    def light_pos(self):
        """middle of the body on screen (for lights / icons)"""
        return self.x, self.y - self.z - 26

    def draw(self, surf):
        if self.hidden:
            return
        if self.invuln > 0 and not self.pinned and int(self.invuln * 12) % 2:
            return                              # blinking after a hit
        img = self.anims[self.state][self.facing].frames[self.frame]
        if self.fart_t is not None:             # the funny fart face replaces the jump frames for a moment
            fart = self.anims["fart"][self.facing]
            i, t = 0, self.fart_t
            while i < len(fart.durations) - 1 and t >= fart.durations[i]:
                t -= fart.durations[i]
                i += 1
            img = fart.frames[i]
        ox, oy = self.origin
        x, y = round(self.x), round(self.y)

        # shadow stays on the floor and shrinks / fades while in the air
        if not self.hop or self.z < self.hop["z0"] + 2:
            k = 1 - min(self.z / JUMP_HEIGHT, 1) * 0.45
            sw, sh = round(40 * k), max(4, round(10 * k))
            shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (0, 0, 0, round(70 * k)), shadow.get_rect())
            surf.blit(shadow, (x - sw // 2, y - 6 + (10 - sh) // 2))

        surf.blit(img, (x - ox, y - oy - round(self.z)))
        if self.carry is not None:              # carried thing bobbing above her head
            bob = 1 if self.state in ("walk", "run") and self.frame % 2 else 0
            c = self.carry
            surf.blit(c, (x - c.get_width() // 2, y - round(self.z) - 60 - c.get_height() + bob))
