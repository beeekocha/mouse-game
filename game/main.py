"""
MOUSER  (the big little life of two mice) - run:  python game/main.py   (opens on the title screen)
(art comes from assets/ - rebuild it with  python art/build_all.py)

Level 1: the bedroom. You wake up next to your snoring husband, the alarm is ringing and it's dark.
He's squeezing you in his sleep - wriggle free (tap the arrow keys). Turn off the alarm, open the
curtains... then try to wake HIM up. Twice. Then she loses patience: SECRET TECHNIQUE. Bad idea. Run.
Level 2: the kitchen. He followed you. Fight him off while you make him KARAK - the only thing that
turns him back into his normal self.
Level 3: the morning rush. Wash up, brush his hair, then Lisa rolls him to the cab.
    python game/main.py bedroom / kitchen / morning  -> skip the menu, straight into that level

Chapter 3 - Tap A to wash and add wax. Drag the brush or hold A. Tap A to kiss Lisa back.
  Take one step with Right, then hold Right to roll and press E at the door.

Chapters 1 and 2 - her moves are the same in both levels (combat.py)
  WASD / arrow keys   move (diagonals work)        Shift (hold)  run (noisy!)
  Ctrl or C (hold)    sneak (silent)                Space         jump (steer in the air)
                                                    Space again   in the air: fart double jump!
  J / Z               tail whip (press again: whip, whip, SPIN)
  K / L               dodge roll (can't be hurt / grabbed while rolling)
  F / X               sneeze a booger; half the SNIFFLES meter saved up = MEGA SNEEZE (3 boogers).
                      The meter fills by itself, faster when your whips land.
  E / Enter           use (shown by the E icon);  hold E in the kitchen: crush / fill / milk
  R                   retry (from the monster / the fight once you've reached it)
  Shift+R             start the level over          F1  collision boxes     Esc  back to the menu

Code: settings.py (constants, keys) - mouse.py (player) - combat.py (her moves, shared) - room.py (room,
      collisions, draw order) - lighting.py (darkness) - sfx.py (sounds) - mouse_sounds.py (steps / squeaks)
      ui.py (pixel font, text panels, HUD) - fx.py (clouds, debris, shockwaves, boogers, sparkles)
      husband.py (him asleep, getting grumpier) - monster.py (him awake: the monster mouse)
      level_bedroom.py (the level script) - boss.py (him in the kitchen: the boss fight)
      level_kitchen.py (level 2 script) - level_morning.py (level 3) - title.py (start screen / menu)
"""
import sys

import pygame

from settings import VIEW_W, VIEW_H, FPS, KEYS_JUMP, KEYS_DEBUG, KEYS_RESTART
from mouse import Mouse, load_anims
from room import Room
from sfx import Sfx
from level_bedroom import BedroomIntro
from level_kitchen import KitchenLevel
from level_morning import MorningLevel
from mouse_sounds import MouseSounds
from fx import load_fx
from title import TitleScreen, GAME_TITLE


LEVELS = {"bedroom": (BedroomIntro, GAME_TITLE.title() + " - the bedroom"),
          "kitchen": (KitchenLevel, GAME_TITLE.title() + " - karak time"),
          "morning": (MorningLevel, GAME_TITLE.title() + " - getting ready")}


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
    clock = pygame.time.Clock()

    anims, origin = load_anims()
    sfx = Sfx()
    fx = load_fx()
    title = room = mouse = level = None

    def to_title():
        pygame.mixer.stop() if pygame.mixer.get_init() else None
        pygame.display.set_caption(GAME_TITLE.title())
        return TitleScreen(anims, sfx)

    if len(sys.argv) > 1 and sys.argv[1] in LEVELS:              # straight into a level (for testing)
        room, mouse, level = new_level(sys.argv[1], anims, origin, sfx, fx)
    else:
        title = to_title()
    debug = False

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000, 0.05)

        # ---- the start screen
        if title:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN:
                    title.key(e.key)
                elif e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                    title.mouse(e)
            title.update(dt)
            if title.choice == "quit":
                running = False
            elif title.choice in LEVELS:
                room, mouse, level = new_level(title.choice, anims, origin, sfx, fx)
                title = None
                continue
            title.draw(view)
            screen.fill((0, 0, 0))
            screen.blit(view, (0, 0))
            pygame.display.flip()
            continue

        # ---- playing a level
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                title = to_title()
                break
            elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP,
                            pygame.WINDOWFOCUSLOST) and hasattr(level, "pointer"):
                level.pointer(e)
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
        if title or not running:
            continue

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
