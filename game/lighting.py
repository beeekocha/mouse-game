"""Night-time darkness over the whole room, with soft round holes where there is light.
Lights are drawn in a few hard steps (not a smooth gradient) so it stays pixel-art looking."""
import pygame

NIGHT = (8, 10, 30)


class Darkness:
    def __init__(self, size, color=NIGHT, alpha=232, steps=5):
        self.surf = pygame.Surface(size, pygame.SRCALPHA)
        self.color, self.alpha, self.steps = color, alpha, steps
        self.amount = 1.0                   # 1 = full night, 0 = gone
        self.target = 1.0
        self.fade_speed = 0.7               # amount per second
        self._tex = {}

    def _light(self, r, strength):
        key = (r, strength)
        if key not in self._tex:
            tex = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
            tex.fill(self.color + (255,))
            for i in range(self.steps):               # outer ring first, brighter rings inside
                rr = round(r * (1 - i / self.steps))
                a = round(self.alpha * (1 - strength * (i + 1) / self.steps))
                pygame.draw.circle(tex, self.color + (max(a, 0),), (r, r), rr)
            self._tex[key] = tex
        return self._tex[key]

    def update(self, dt):
        if self.amount < self.target:
            self.amount = min(self.target, self.amount + self.fade_speed * dt)
        elif self.amount > self.target:
            self.amount = max(self.target, self.amount - self.fade_speed * dt)

    def draw(self, screen, lights):
        """lights: list of (x, y, radius, strength 0..1)"""
        if self.amount <= 0:
            return
        self.surf.fill(self.color + (self.alpha,))
        for x, y, r, s in lights:
            self.surf.blit(self._light(r, s), (round(x) - r, round(y) - r), special_flags=pygame.BLEND_RGBA_MIN)
        self.surf.set_alpha(round(255 * self.amount))
        screen.blit(self.surf, (0, 0))


def glow(screen, img, pos, k=1.0):
    """add light on top (e.g. the ray through the curtains); k fades it"""
    if k <= 0:
        return
    if k < 1:
        img = img.copy()
        img.fill((round(255 * k),) * 3, special_flags=pygame.BLEND_RGB_MULT)
    screen.blit(img, pos, special_flags=pygame.BLEND_RGB_ADD)
