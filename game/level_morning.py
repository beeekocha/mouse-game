"""Chapter three. He gets ready. Lisa does everything else."""

import math

import pygame
import ui
from combat import strip
from fx import Charms, Sparkles, twinkle
from morning_mirror import PINK, STROKES, Mirror
from morning_rush import Rush
from mouse import Anim, Mouse, load_anims
from settings import HUSBAND_DIR, KEYS_RIGHT, KEYS_USE, MOUSE_DIR, held

ACTION = (pygame.K_a, pygame.K_SPACE)
PUSH = ACTION + KEYS_RIGHT
KISS_AT = 3.15
PECK = 0.095
KISSES = 12
CUT = KISS_AT + PECK * KISSES
# Floor route from the sink to the doorway, with a bend around the corner of the bed.
AISLE, TURN, DOOR = 252, 16, 55
ARC = TURN * math.pi / 2
DISTANCE = AISLE + ARC + DOOR


def groom(mouse):
    """Only his private animations acquire hair."""
    for name in ("idle", "walk", "run", "sneak", "jump", "fart"):
        anim = mouse.anims[name]
        n = len(anim["down"].frames)
        frames = strip(HUSBAND_DIR / f"slick_{name}.png", 3 * n, 96)
        anim["down"].frames = frames[:n]
        anim["left"].frames = frames[n : 2 * n]
        anim["up"].frames = frames[2 * n :]
        anim["right"].frames = [pygame.transform.flip(f, True, False) for f in anim["left"].frames]
    for name, durations in (
        ("pant", [245, 295]),
        ("bliss", [200, 230]),
        ("spent", [335, 410]),
        ("shuffle", [300, 320]),
    ):
        frames = strip(HUSBAND_DIR / f"slick_{name}.png", len(durations), 96)
        mouse.anims[name] = {"down": Anim(frames, durations, True, {})}
    kiss = strip(HUSBAND_DIR / "slick_kiss.png", 1, 96)[0]
    mouse.anims["kiss"] = {"right": Anim([pygame.transform.flip(kiss, True, False)], [800], False, {})}
    ball = strip(HUSBAND_DIR / "slick_ball.png", 1, 96)[0]
    return ball.subsurface(ball.get_bounding_rect())


def route(distance):
    if distance < AISLE:
        return 166 + distance, 164
    if distance < AISLE + ARC:
        a = (distance - AISLE) / TURN
        return 418 + TURN * math.sin(a), 148 + TURN * math.cos(a)
    return 434, 148 - (distance - AISLE - ARC)


def two_shot(surf):
    """Punch in on the two pixel sprites, keeping the controls strip outside the shot."""
    close = pygame.transform.scale2x(surf.subsurface((63, 49, 240, 152)))
    surf.blit(close, (0, 0))


class MorningLevel:
    retry_point = None
    next_level = None
    control = False  # Chapter 3 uses its own gestures and assisted movement.

    def __init__(self, room, mouse, sfx, checkpoint=None):
        self.room, self.mouse, self.sfx = room, mouse, sfx
        self.lisa = Mouse(dict(mouse.anims), mouse.origin, 267, 190)
        cheer = strip(MOUSE_DIR / "morning_cheer.png", 6, 80)
        self.lisa.anims["cheer"] = {"down": Anim(cheer[:4], [88] * 4, True, {})}
        self.lisa.anims["kiss"] = {"left": Anim(cheer[4:], [45, 50], True, {})}
        self.lisa.facing = "left"
        mouse.anims, mouse.origin = load_anims(HUSBAND_DIR, "husband_anims.json")
        mouse.x, mouse.y, mouse.facing = 151, 164, "right"
        self.mirror = Mirror(sfx)
        self.rush = Rush(room, self.lisa, sfx)
        self.state, self.t = "intro", 0.0
        self.stars = Sparkles(rate=15)
        self.hearts = Charms(heart_share=1)
        self.distance, self.speed = 0.0, 0.0
        self.pressing = False
        self.hint("R  restart       Esc  menu")
        self.sfx.play("squeak", volume=0.6)

    def actors(self):
        return [self.lisa]

    def pointer(self, e):
        if self.state == "mirror":
            self.mirror.pointer(e)
        elif e.type == pygame.WINDOWFOCUSLOST or (e.type == pygame.MOUSEBUTTONUP and e.button == 1):
            self.pressing = False
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.state == "push":
                self.pressing = True
            elif self.state in ("kiss", "step"):
                self.key(pygame.K_a)
            elif self.state == "door":
                self.key(pygame.K_e)

    def key(self, key):
        if self.state == "mirror":
            self.mirror.key(key)
        elif self.state == "kiss" and key in ACTION:
            self.state, self.t = "return_kiss", 0.0
            self.mouse.pin("kiss", "right")
            self.lisa.set_state("kiss")
            self.hint("R  restart       Esc  menu")
        elif self.state == "step" and key in PUSH:
            self.state, self.t = "shuffle", 0.0
            self.mouse.pin("shuffle", "down")
            self.sfx.play("grunt")
            self.hint("R  restart       Esc  menu")
        elif self.state == "door" and key in KEYS_USE:
            self.state, self.t = "leave", 0.0
            self.room.decor["open"].show()
            self.sfx.play("creak")
            self.hint("To the cab!       Esc  menu")
            self.lisa.hop_to(438, 70, height=10, facing="up")
            self.mouse.release()
            self.mouse.hop_to(438, 70, height=7, facing="up")
        elif self.state == "won" and key in KEYS_USE:
            self.next_level = "morning"

    def hint(self, text):
        self.room.hint = ui.render(text, (236, 220, 196))

    def update(self, dt, keys=None):
        prev, self.t = self.t, self.t + dt
        m, lisa = self.mouse, self.lisa
        self.hearts.update(dt)
        self.stars.update(dt, (28, 42, 420, 172) if self.state == "rest" else None)
        if self.state == "intro":
            lisa.update(dt, keys, self.room, control=False)
            if prev < 1.4 <= self.t:
                self.sfx.play("mumble", volume=0.6)
            if self.t >= 2.8:
                self.state, self.t = "mirror", 0.0
                m.facing = "up"
                self.sfx.play("mirror_scream")
        elif self.state == "mirror":
            self.mirror.update(dt, keys)
            step = self.mirror.step
            if not self.mirror.close_up:
                self.rush.update(dt, step == "tired")
            if step in STROKES:
                self.hint("Drag on the mirror or hold A to brush       R  restart       Esc  menu")
            elif step == "tired":
                self.hint("R  restart       Esc  menu")
            else:
                self.hint("Tap A, Space or the mirror when prompted       R  restart       Esc  menu")
            if self.mirror.done and self.rush.done:
                self.ball = groom(m)
                m.pin("pant", "down")
                self.state, self.t = "rest", 0.0
                self.sfx.play("whoosh", volume=0.6)
        elif self.state == "rest":
            self.reunion(prev, dt)
        elif self.state in ("kiss", "return_kiss", "step", "shuffle"):
            self.first_step(prev, dt)
        elif self.state == "push":
            self.roll(dt, self.pressing or (keys is not None and held(keys, PUSH)))
        elif self.state == "door":
            lisa._advance(dt)
            k = min(1, self.t / 0.42)
            m.z = 14 * math.sin(k * math.pi)
            if prev < 0.42 <= self.t:
                self.sfx.play("land")
        elif self.state == "leave":
            lisa.update(dt, keys, self.room, control=False)
            if self.t > 0.37:
                lisa.hidden = True
            if self.t > 0.53:
                m.hidden = True
            if self.t > 0.75:
                self.state, self.t = "cab", 0.0
                self.hint("Dubai    7:00 AM")
                self.sfx.play("cab")
        elif self.state == "cab":
            if prev < 1.85 <= self.t:
                self.sfx.play("snore_in", volume=0.7)
            if prev < 3.1 <= self.t:
                self.sfx.play("boing", volume=0.75)
            if self.t >= 4.1:
                self.state = "won"
                self.hint("Enter  play again       Esc  menu")
                self.sfx.play("win")

    def reunion(self, prev, dt):
        m, lisa, t = self.mouse, self.lisa, self.t
        if t < 0.45:
            k = t / 0.45
            lisa.x, lisa.y = 427 - 211 * k, 113 + 57 * k
            lisa.z = 19 * math.sin(math.pi * k)
            lisa.facing = "left"
            lisa.set_state("run")
        elif t < KISS_AT:
            if prev < 0.45:
                self.sfx.play("skid")
                self.sfx.play("giggle")
                self.hearts.burst(214, 126, n=9, start=20)
            lisa.x, lisa.y = 216, 170
            lisa.facing = "down"
            lisa.set_state("cheer")
            lisa.z = 12 * abs(math.sin((t - 0.45) * 8))
        elif t < CUT:
            # Twelve little impacts with alternating heights, one per peck.
            cycle = (t - KISS_AT) / PECK
            index = int(cycle)
            reach = math.sin(math.pi * (cycle - index))
            lisa.facing = "left"
            lisa.set_state("kiss")
            lisa.x, lisa.y = 211 - 18 * reach, 170
            lisa.z = (index % 3) * 5 + 3 * reach
            m.x = 151 - 3 * reach
            if prev < KISS_AT + index * PECK + 0.45 * PECK <= t:
                self.sfx.play("smooch", pan=0.38, volume=0.84)
                self.hearts.burst(166, 136 - lisa.z, n=3, speed=(65, 155), start=22)
                if index == 0:
                    m.pin("spent")
        else:
            m.x = 151
            lisa.x, lisa.y, lisa.z = 206, 170, 0
            lisa.facing = "left"
            lisa.set_state("idle")
            if prev < CUT + 0.52 <= t:
                self.sfx.play("pop")
                for x in (76, 405):
                    self.hearts.burst(x, 175, n=19, start=16)
            if prev < CUT + 1.14 <= t:
                self.sfx.play("sparkle")
                m.pin("bliss")
            if t >= CUT + 2.38:
                self.state, self.t = "kiss", 0.0
                self.hint("A  kiss back       R  restart       Esc  menu")
        lisa._advance(dt)

    def first_step(self, prev, dt):
        t, m, lisa = self.t, self.mouse, self.lisa
        if self.state == "return_kiss":
            k = min(1, t / 0.8)
            reach = math.sin(math.pi * k)
            m.x, m.z = 151 + 5 * reach, 3 * reach
            lisa.x = 219 - 7 * reach
            lisa.z = 8 * reach
            if prev < 0.38 <= t:
                self.sfx.play("smooch")
                self.sfx.play("giggle", volume=0.55)
                self.hearts.burst(183, 129, n=15, start=11)
            if t >= 0.9:
                self.state, self.t = "step", 0.0
                self.hint("Right or A  walk       R  restart       Esc  menu")
                m.pin("spent", "down")
                lisa.x, lisa.z = 206, 0
                lisa.set_state("idle")
        elif self.state == "shuffle":
            k = min(1, t / 1.35)
            m.x = 151 + 15 * k * k
            m.z = 5 * math.sin(math.pi * k)
            if prev < 1.35 <= t:
                self.sfx.play("splat")
                self.sfx.play("mumble")
                m.pin("spent")
            if t > 2.9:
                # Lisa dashes around him and takes the wheel.
                k = min(1, (t - 2.9) / 0.68)
                if prev <= 2.9:
                    self.sfx.play("whoosh")
                lisa.x, lisa.y = 206 - 94 * k, 170 - 4 * k + 33 * math.sin(math.pi * k)
                lisa.facing = "left" if k < 1 else "right"
                lisa.set_state("run" if k < 1 else "idle")
            if t >= 4.65:
                self.state, self.t = "push", 0.0
                self.sfx.play("boing")
                self.hint("Hold Right or A to roll       R  restart       Esc  menu")
                m.hidden = True
        lisa._advance(dt)

    def roll(self, dt, pushing):
        m, lisa = self.mouse, self.lisa
        self.speed = max(0, min(91, self.speed + dt * (156 if pushing else -224)))
        old = self.distance
        self.distance = min(DISTANCE, old + self.speed * dt)
        m.x, m.y = route(self.distance)
        dx, dy = route(self.distance - 51)
        lisa.x, lisa.y = dx, dy + 2
        lisa.facing = "up" if m.y < dy - 30 else "right"
        lisa.set_state("run" if self.speed > 0 else "idle")
        lisa._advance(dt)
        if int(old / 25) != int(self.distance / 25):
            self.sfx.play("step_wood", volume=0.75, pan=m.x / 480)
            self.stars.burst(m.x, m.y - 3, n=4)
        if int(old / 82) != int(self.distance / 82):
            self.sfx.play("roll", volume=0.8, pan=m.x / 480)
        if self.distance >= DISTANCE:
            m.hidden = False
            self.state, self.t = "door", 0.0
            self.hint("E  leave       R  restart       Esc  menu")
            lisa.x, lisa.y, lisa.facing = 385, 120, "right"
            lisa.set_state("idle")
            self.sfx.play("cab", volume=0.6)
            self.sfx.play("pop")
            self.stars.burst(m.x, m.y - 25, n=18)

    def shake_offset(self):
        if self.state == "mirror" and self.mirror.t < 0.12:
            return (round(2 * math.sin(96 * self.mirror.t)), 1)
        if self.state == "shuffle" and 1.35 < self.t < 1.53:
            return (0, round(2 * math.sin(83 * self.t)))
        return (0, 0)

    def draw(self, surf):
        if self.state == "intro":
            ui.text(surf, "CHAPTER 3", (240, 241), color=PINK, center=True)
            ui.text(surf, "GETTING READY", (240, 258), color=ui.GOLD, size=40, center=True)
            if self.t < 1.4:
                ui.bubble(surf, "Babe, just get yourself ready.", (267, 130))
            else:
                ui.bubble(surf, "All by myself?!", (151, 98))
        elif self.state == "mirror":
            if not self.mirror.close_up:
                self.rush.draw(surf)
            self.mirror.draw(surf, self.rush.label, self.rush.count)
        elif self.state in ("rest", "kiss", "return_kiss"):
            self.draw_kisses(surf)
        elif self.state in ("step", "shuffle"):
            self.draw_step(surf)
        elif self.state == "push":
            self.draw_roll(surf)
        elif self.state == "door":
            self.stars.draw(surf)
            ui.message(surf, "E  Leave", 438, 117, color=ui.GOLD)
            ui.bubble(surf, "How's my hair?", (431, 25))
            if self.t > 0.9:
                ui.bubble(surf, "Hasn't moved.", (365, 57))
        elif self.state in ("cab", "won"):
            self.draw_cab(surf)

    def draw_kisses(self, surf):
        t = self.t
        if self.state == "rest" and t >= CUT:
            frame = "t6" if t < CUT + 0.52 else "t7" if t < CUT + 1.14 else "t8"
            self.mirror.draw_portrait(surf, frame, 300, cut_time=t)
            self.hearts.draw(surf)
            return
        self.stars.draw(surf)
        self.hearts.draw(surf)
        if self.state != "rest" or t >= 0.45:
            two_shot(surf)
        if self.state == "kiss":
            ui.bubble(surf, "I love you too.", (176, 101), size=26)
            ui.message(surf, "A   One little kiss back", 240, 267, color=PINK)
        elif self.state == "rest":
            if 0.45 <= t < KISS_AT:
                ui.bubble(surf, "You did it, babe! Look at you!", (303, 85), size=26)
            elif t >= KISS_AT:
                for i in range(3):
                    if t > KISS_AT + i * 0.31:
                        ui.bubble(surf, "I LOVE YOU!", (162 + 88 * i, 104 - i * 31), size=26)
            ui.message(surf, f"Lisa   {self.rush.count} jobs done       You   1 hair done", 240, 273, color=ui.GOLD)

    def draw_step(self, surf):
        t = self.t if self.state == "shuffle" else 0
        self.hearts.draw(surf)
        if t < 2.9:
            two_shot(surf)
        if not t:
            ui.bubble(surf, "I'll get my steps in.", (176, 102), size=26)
            ui.message(surf, "Right  or  A     Walk to the door", 240, 267, color=ui.GOLD)
        elif t < 1.35:
            ui.message(surf, "LEFT FOOT", 240, 252)
            ui.bar(surf, 181, 271, 118, 1 - t / 1.35, PINK, h=6)
        else:
            ui.message(surf, "Daily step goal     1 / 10,000", 240, 264, color=ui.GOLD)
            if t < 2.9:
                ui.bubble(surf, "Go on without me.", (206, 102), size=26)
            else:
                ui.bubble(surf, "It's okay. I'll drive.", (round(self.lisa.x), round(self.lisa.y) - 64))

    def draw_roll(self, surf):
        m = self.mouse
        radius = 27
        angle = math.degrees(self.distance / radius)
        img = pygame.transform.rotate(self.ball, -angle)
        bounce = abs(math.sin(self.distance * math.pi / 25))
        cx, cy = round(m.x), round(m.y)
        pygame.draw.ellipse(surf, "#643b46", (cx - 23, cy - 5, 46, 9))
        surf.blit(img, img.get_rect(center=(cx, cy - radius - round(4 * bounce))))
        self.stars.draw(surf)
        if self.speed > 20:
            for i in range(3):
                x = round(self.lisa.x) - 32 - int((self.distance + i * 7) % 13)
                y = round(self.lisa.y) - 9 - 8 * i
                pygame.draw.line(surf, "#fff8db", (x - 10, y), (x, y))
        if 68 < self.distance < 193:
            ui.bubble(surf, "I'm getting carsick.", (cx, cy - 66))
        ui.message(surf, "Hold Right or A    Roll him to the cab!", 240, 264, color=ui.GOLD)
        ui.bar(surf, 171, 281, 138, self.distance / DISTANCE, PINK)

    def draw_cab(self, surf):
        # The skyline from their window. Palms and road markings slide past at different speeds.
        t, fx = self.t, self.room.fx
        surf.blit(fx["skyline"], (0, 0))
        for x in range(-100, 650, 265):
            surf.blit(fx["palm"], (x - int(t * 113) % 265, 49))
        for x in range(0, 590, 80):
            surf.fill((255, 225, 163), (x - int(t * 260) % 80, 271, 43, 3))
        x = 111 - round(390 * max(0, 1 - t / 1.32) ** 2)
        y = 143 + round(1.25 * math.sin(t * 16))
        pygame.draw.ellipse(surf, (64, 49, 74), (x + 3, 248, 251, 15))
        surf.blit(fx["taxi"], (x, y))
        if t > 1.7:
            # The title-screen snore bubble is back already.
            r = 2 + round(4 * (1 - math.cos((t - 1.7) * 4)))
            bubble = pygame.Surface((2 * r + 2, 2 * r + 2), pygame.SRCALPHA)
            pygame.draw.circle(bubble, (184, 224, 248, 168), (r, r), r)
            pygame.draw.circle(bubble, "#4d709e", (r, r), r, 1)
            pygame.draw.circle(bubble, "white", (r // 2, r // 2), max(1, r // 4))
            surf.blit(bubble, (x + 131 - 2 * r, y + 51 - 2 * r))
            for i in range(3):
                a = (t + i * 0.38) % 1.14
                ui.text(surf, "Z" if i == 0 else "z", (x + 133 + int(14 * a), y + 15 - round(38 * a)))
        twinkle(surf, x + 127, y + 29, max(1, round(3 * math.sin(t * 5))))
        if t >= 3.1:
            # The one stubborn curl springs back up through the roof.
            k = min(1, (t - 3.1) / 0.28)
            spring = [
                (x + 130 + round(4 * math.sin(i * 0.55)), y + 27 - round(k * (i * 0.95 + 4 * math.sin(i * 0.55))))
                for i in range(46)
            ]
            pygame.draw.lines(surf, ui.INK, False, spring, 3)
            pygame.draw.lines(surf, "#78779c", False, spring)
            if k < 1:
                twinkle(surf, *spring[-1], 5)
        if self.state == "won":
            ui.text(surf, "OFF TO WORK!", (240, 32), color=ui.GOLD, size=40, center=True)
            ui.message(surf, "He's asleep. That one hair is wide awake.", 240, 72)
