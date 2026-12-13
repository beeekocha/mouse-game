"""
Mouse game - run:  python game/main.py
(art comes from assets/ - rebuild it with  python art/build_all.py)

Level 1: the bedroom. You wake up next to your snoring husband, the alarm is ringing and it's dark.
Get up, turn off the alarm, open the curtains... then wake HIM up. Bad idea. Then run.
Level 2: the kitchen. He followed you. Fight him off (tail whips!) while you make him COFFEE - the only
thing that turns him back into his normal self.          python game/main.py kitchen  -> start at level 2

Controls
  WASD / arrow keys   move (diagonals work)        Shift (hold)  run (noisy!)
  Ctrl or C (hold)    sneak (silent)                Space         jump (steer in the air)
                                                    Space again   in the air: fart double jump!
  E / Enter           use (shown by the E icon)     F / X         sneeze a booger
  R                   retry (from the monster once you've reached him)
  Shift+R             start the level over          F1  collision boxes     Esc  quit
 level 2 (the kitchen fight):
  J / Z               tail whip (press again: whip, whip, SPIN)
  K / L               dodge roll (can't be hurt while rolling)
  F / X               MEGA SNEEZE (costs half the sniffles meter - land whips to fill it)
  E (hold)            grind the beans / fill the pot;  E  brew, pour, give him the coffee

Code: settings.py (constants, keys) - mouse.py (player) - room.py (room, collisions, draw order)
      lighting.py (darkness) - sfx.py (sounds) - mouse_sounds.py (steps / squeaks) - ui.py (text, HUD)
      fx.py (clouds, debris, shockwaves, boogers) - husband.py (him asleep, getting grumpier)
      monster.py (him awake: the monster mouse) - level_bedroom.py (the level script)
      boss.py (him in the kitchen: the boss fight) - level_kitchen.py (level 2 script)
"""
import sys

import pygame

from settings import VIEW_W, VIEW_H, FPS, KEYS_JUMP, KEYS_DEBUG, KEYS_RESTART
from mouse import Mouse, load_anims
from room import Room
from sfx import Sfx
from level_bedroom import BedroomIntro
from level_kitchen import KitchenLevel
from mouse_sounds import MouseSounds
from fx import load_fx


LEVELS = {"bedroom": (BedroomIntro, "Mouse - the bedroom"), "kitchen": (KitchenLevel, "Mouse - coffee time")}


def new_level(name, anims, origin, sfx, fx, checkpoint=None):
    pygame.mixer.stop() if pygame.mixer.get_init() else None
    cls, caption = LEVELS[name]
    pygame.display.set_caption(caption)
    room = Room(name)
    mouse = Mouse(anims, origin, 0, 0)
    mouse.fart_fx, mouse.trail_fx = fx["fart_puff"], fx["fart_trail"]
    level = cls(room, mouse, sfx, checkpoint)
    level.name = name
    mouse.sounds = MouseSounds(mouse, room, sfx)
    return room, mouse, level


def main():
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    screen = pygame.display.set_mode((VIEW_W, VIEW_H), pygame.SCALED | pygame.RESIZABLE)
    view = pygame.Surface((VIEW_W, VIEW_H))             # the room is drawn here, then shaken onto the screen
    pygame.display.set_caption("Mouse - the bedroom")
    clock = pygame.time.Clock()

    anims, origin = load_anims()
    sfx = Sfx()
    fx = load_fx()
    first = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in LEVELS else "bedroom"
    room, mouse, level = new_level(first, anims, origin, sfx, fx)
    debug = False

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key in KEYS_DEBUG:
                    debug = not debug
                elif e.key in KEYS_RESTART:
                    shift = e.mod & pygame.KMOD_SHIFT
                    room, mouse, level = new_level(level.name, anims, origin, sfx, fx,
                                                   None if shift else level.retry_point)
                elif e.key in KEYS_JUMP and level.control:
                    mouse.jump()
                else:
                    level.key(e.key)

        if getattr(level, "next_level", None):
            room, mouse, level = new_level(level.next_level, anims, origin, sfx, fx)
            continue

        if getattr(level, "hitstop", 0) > 0:                # a hit landed: freeze the world for a moment
            level.hitstop -= dt
        else:
            keys = pygame.key.get_pressed()
            level.update(dt, keys)
            room.update(dt)
            if not mouse.hidden:
                mouse.update(dt, keys, room, control=level.control)
            mouse.sounds.update(dt)

        room.draw(view, [mouse] + mouse.puffs + level.actors(), debug)
        level.draw(view)
        room.draw_hint(view)
        screen.fill((0, 0, 0))
        screen.blit(view, level.shake_offset())
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
