"""Run with python -m unittest discover -s tests. No display or speakers required."""

import os
import sys
import unittest
from collections import defaultdict
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game"))

import main
import pygame
from level_morning import DISTANCE, KISSES
from morning_mirror import BEATS, STROKES
from morning_portraits import AFTER, BEFORE
from morning_rush import EXTRAS, JOBS
from settings import HUSBAND_DIR
from sfx import SOUNDS


class Audio:
    def __init__(self):
        self.played = []

    def play(self, name, **kwargs):
        assert name in SOUNDS, name
        self.played.append(name)


class MorningTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.view = pygame.display.set_mode((480, 320))
        cls.assets = (*main.load_anims(), Audio(), main.load_fx())

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def start(self, name="morning", checkpoint=None):
        self.assets[2].played.clear()
        self.room, self.m, self.level = main.new_level(name, *self.assets, checkpoint)

    def tick(self, *held, dt=0.05):
        room, m, level = self.room, self.m, self.level
        keys = defaultdict(int, {key: 1 for key in held})
        level.update(dt, keys)
        room.update(dt)
        if not m.hidden:
            m.update(dt, keys, room, control=level.control)
        m.sounds.update(dt)
        room.draw(self.view, [m] + m.puffs + level.actors())
        level.draw(self.view)
        room.draw_hint(self.view)

    def test_chapter_links(self):
        title = main.TitleScreen(self.assets[0], self.assets[2])
        title.key(pygame.K_DOWN)
        title.key(pygame.K_DOWN)
        title.key(pygame.K_RETURN)
        self.assertEqual(title.choice, "morning")
        self.start("kitchen", "fight")
        self.level.key(pygame.K_RETURN)
        self.assertIsNone(self.level.next_level)
        self.level.serve()
        for _ in range(400):
            self.tick()
        self.assertEqual(self.level.state, "won")
        self.level.key(pygame.K_RETURN)
        self.assertEqual(self.level.next_level, "morning")

    def until(self, condition, *held, seconds=12):
        for _ in range(20 * seconds):
            if condition():
                return
            self.tick(*held)
        self.fail((self.level.state, self.level.mirror.step, self.level.t))

    def test_whole_morning(self):
        self.start()
        l = self.level
        mirror = l.mirror
        seen = set()
        # Earliest possible prompts, including a held brush.
        for _ in range(900):
            if l.state == "rest":
                break
            if l.state == "mirror":
                seen.add(mirror.step)
                if mirror.ready:
                    l.key(pygame.K_a)
            self.tick(pygame.K_a)
        self.assertEqual(seen, set(BEATS))
        self.assertEqual(l.state, "rest")
        self.assertTrue(l.rush.done)
        self.assertGreaterEqual(l.rush.count, len(JOBS) + 6)
        self.assertEqual(mirror.shakes, 4)
        self.assertEqual(mirror.face, "t5")
        for name in ("duvet", "prints", "laundry", "shirt", "pan"):
            self.assertFalse(l.rush.layers[name].visible)
        for name in ("packed", "flowers", "folded"):
            self.assertTrue(l.rush.layers[name].visible)
        self.assertEqual(self.m.state, "pant")
        self.assets[2].played.clear()
        self.until(lambda: l.state == "kiss")
        self.assertEqual(self.assets[2].played.count("smooch"), KISSES)
        self.assertEqual(self.m.state, "bliss")
        l.key(pygame.K_a)
        self.until(lambda: l.state == "step")
        self.assertEqual(self.m.state, "spent")
        start = self.m.x
        l.key(pygame.K_RIGHT)
        self.until(lambda: l.state == "push")
        self.assertEqual(self.m.x - start, 15)
        l.key(pygame.K_e)
        self.tick()
        self.assertEqual(l.distance, 0)
        for _ in range(20):
            self.tick(pygame.K_RIGHT)
        self.assertGreater(l.distance, 0)
        self.until(lambda: l.speed == 0)
        self.assertLess(l.distance, DISTANCE)
        self.until(lambda: l.state == "door", pygame.K_a)
        self.assertFalse(self.m.hidden)
        self.assertTrue(self.room.in_zone(self.m, self.room.spots["exit"]))
        l.key(pygame.K_e)
        self.until(lambda: l.state == "won")
        l.key(pygame.K_RETURN)
        self.assertEqual(l.next_level, "morning")
        self.start()
        self.assertIs(self.level.lisa.anims["idle"], self.assets[0]["idle"])
        for name in ("cheer", "pant", "kiss", "spent"):
            self.assertNotIn(name, self.assets[0])
        self.assertEqual(self.level.mirror.step, "look")
        self.assertTrue(self.room.overlays["duvet"].visible)

    def test_before_portrait_only_moves_the_eyes(self):
        self.start()
        mirror = self.level.mirror
        source = pygame.image.load(HUSBAND_DIR / "mirror_before.png").convert()
        self.assertEqual(mirror.face, "c0")
        self.assertEqual(set(BEFORE), {"c0", "c1"} | {f"w{i}" for i in range(8)})
        for size, frames in mirror.faces.items():
            original = pygame.transform.smoothscale(source.subsurface((0, 60, 1752, 1752)), (size, size))
            pixels = pygame.image.tobytes(original, "RGB")
            self.assertEqual(pygame.image.tobytes(frames["c0"], "RGB"), pixels)
            self.assertEqual(pygame.image.tobytes(frames["w5"], "RGB"), pixels)
            for name in BEFORE:
                with self.subTest(size=size, frame=name):
                    frame = frames[name].copy()
                    if name not in ("c0", "w5"):
                        self.assertNotEqual(pygame.image.tobytes(frame, "RGB"), pixels)
                    # Ignore only the two small eye sockets. Everything else must match the upload.
                    for x in (0.34, 0.66):
                        box = pygame.Rect(0, 0, round(0.15 * size), round(0.11 * size))
                        box.center = round(x * size), round(0.404 * size)
                        frame.blit(original, box, box)
                    self.assertEqual(pygame.image.tobytes(frame, "RGB"), pixels)

    def test_mirror_screamer_only_at_first_reveal(self):
        self.start()
        level = self.level
        sounds = self.assets[2].played
        self.assertNotIn("mirror_scream", sounds)
        self.until(lambda: level.state == "mirror")
        self.assertEqual(sounds.count("mirror_scream"), 1)
        for i in (0, 1):
            level.draw(self.view)
            self.assertEqual(
                pygame.image.tobytes(self.view.subsurface((0, 0, 480, 304)), "RGB"),
                pygame.image.tobytes(level.mirror.scare[i], "RGB"),
            )
            for _ in range(4):
                self.tick()
        self.until(lambda: level.mirror.ready)
        level.key(pygame.K_a)
        self.until(lambda: level.mirror.ready)
        self.assertEqual(sounds.count("mirror_scream"), 1)

    def test_makeover_preserves_supplied_portraits(self):
        self.start()
        sheet = pygame.image.load(HUSBAND_DIR / "mirror_maker.png").convert()
        for size, frames in self.level.mirror.faces.items():
            bases = {}
            for name, x in (("c2", 0), ("c3", 1024)):
                src = sheet.subsurface((x, 1024, 1024, 1024))
                bases[name] = pygame.transform.smoothscale(src, (size, size))
                self.assertEqual(
                    pygame.image.tobytes(frames[name], "RGB"), pygame.image.tobytes(bases[name], "RGB")
                )
            for key, (base, look, mouth) in AFTER.items():
                with self.subTest(size=size, frame=key):
                    # Check the underlying art before the wax, brush and lipstick overlays.
                    actual = frames[key].copy()
                    original = bases[base]
                    if look is not None or mouth is not None:
                        self.assertNotEqual(
                            pygame.image.tobytes(actual, "RGB"), pygame.image.tobytes(original, "RGB")
                        )
                    for area in ((385, 416, 212, 136), (644, 420, 141, 126), (476, 688, 249, 194)):
                        rect = pygame.Rect(*(round(z * size / 1024) for z in area))
                        actual.blit(original, rect, rect)
                    self.assertEqual(pygame.image.tobytes(actual, "RGB"), pygame.image.tobytes(original, "RGB"))

    def test_wait_and_shuffle(self):
        self.start()
        l = self.level
        m = l.mirror
        self.until(lambda: m.ready)
        l.key(pygame.K_a)
        labels = []
        for _ in range(720):
            self.tick(pygame.K_a)
            if l.rush.side_job and (not labels or l.rush.label != labels[-1]):
                labels.append(l.rush.label)
        self.assertEqual(m.step, "splash")
        self.assertEqual(l.rush.main, len(JOBS) - 1)
        self.assertEqual(set(labels[: len(EXTRAS)]), {job[0] for job in EXTRAS})
        l.key(pygame.K_SPACE)
        self.until(lambda: m.ready)
        l.key(pygame.K_LEFT)
        self.assertEqual(m.shakes, 0)
        for _ in range(2):
            l.key(pygame.K_RIGHT)
            self.tick()
            l.key(pygame.K_LEFT)
            self.tick()
        self.assertEqual(m.step, "clean")

    def test_brush_and_pointer(self):
        self.start()
        m = self.level.mirror

        # Walk through tap and swipe controls using real events in logical space.
        def send(kind, pos):
            self.level.pointer(pygame.event.Event(kind, pos=pos, button=1))

        down, move, up = pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP
        self.until(lambda: m.ready)
        send(down, (305, 100))
        self.assertEqual(m.step, "look")
        for _ in range(7):
            self.until(lambda: m.ready)
            send(down, (100, 150))
            send(up, (100, 150))
            self.tick()
        self.until(lambda: m.ready)
        self.assertEqual(m.step, "wax")
        send(down, (103, 30))
        send(move, (103, 72))
        self.assertAlmostEqual(m.stroke, 0.5)
        self.assertEqual(m.face, "h3")
        self.level.pointer(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        send(move, (103, 120))
        self.assertAlmostEqual(m.stroke, 0.5)
        send(down, (103, 72))
        send(up, (103, 114))
        self.assertEqual(m.step, "fringe")
        for step in ("fringe", "curl"):
            self.until(lambda: m.ready)
            (x, y), (dx, dy), _, target, _ = STROKES[step]
            send(down, (x, y))
            send(move, (x - dx // 4, y - dy // 4))
            self.assertEqual(m.stroke, 0)
            send(up, (x + dx, y + dy))
            self.assertEqual(m.step, target)
            self.assertIsNone(m.drag)
        self.assertEqual(m.step, "pose")
        self.assertEqual(len(m.faces[216]), 31)
        self.assertEqual(m.faces[216].keys(), m.faces[300].keys())
