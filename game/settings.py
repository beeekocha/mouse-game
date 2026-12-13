"""Shared constants: screen, speeds, controls, asset folders."""
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MOUSE_DIR = ASSETS / "mouse"
MONSTER_DIR = ASSETS / "monster"
HUSBAND_DIR = ASSETS / "husband"
ROOMS_DIR = ASSETS / "rooms"

VIEW_W, VIEW_H = 480, 320          # logical pixels; the window scales this up with nearest-neighbour
FPS = 60

SPEED = {"walk": 90, "run": 165, "sneak": 42}    # px per second
JUMP_HEIGHT = 22                                 # px at the top of a normal jump
JUMP_AIR_TIME = 0.40                             # s in the air for a normal jump (matches the jump frames)
DOUBLE_JUMP_HEIGHT = 36                          # px the fart boost adds on top of where you are

# the mouse's feet box around its ground point (x, y): what bumps into furniture
FEET_HW, FEET_UP, FEET_DOWN = 13, 6, 2

KEYS_LEFT, KEYS_RIGHT = (pygame.K_a, pygame.K_LEFT), (pygame.K_d, pygame.K_RIGHT)
KEYS_UP, KEYS_DOWN = (pygame.K_w, pygame.K_UP), (pygame.K_s, pygame.K_DOWN)
KEYS_MOVE = KEYS_LEFT + KEYS_RIGHT + KEYS_UP + KEYS_DOWN
KEYS_RUN = (pygame.K_LSHIFT, pygame.K_RSHIFT)
KEYS_SNEAK = (pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_c)
KEYS_JUMP = (pygame.K_SPACE,)
KEYS_USE = (pygame.K_e, pygame.K_RETURN)
KEYS_SNEEZE = (pygame.K_f, pygame.K_x)
KEYS_ATTACK = (pygame.K_j, pygame.K_z)          # level 2: tail whip (press again for the combo)
KEYS_ROLL = (pygame.K_k, pygame.K_l)            # level 2: dodge roll
KEYS_DEBUG = (pygame.K_F1,)
KEYS_RESTART = (pygame.K_r,)

HINT = "WASD move  Shift run  Ctrl/C sneak  Space jump (x2!)  F sneeze  E use  R retry  Shift+R restart"


def held(keys, group):
    return any(keys[k] for k in group)
