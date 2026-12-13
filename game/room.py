"""A room: background, wall decor, furniture (solid), overlays on furniture, collisions and draw order.
Everything comes from assets/rooms/<name>/<name>.json (made by art/rooms/gen_<name>.py)."""
import json

import pygame

from settings import ROOMS_DIR, VIEW_W, VIEW_H, FEET_HW, FEET_UP, FEET_DOWN, HINT
import ui

HINT_COL = (236, 220, 196)


def load(folder, file):
    return pygame.image.load(folder / file).convert_alpha()


class Layer:
    """an image (or animation) at a fixed spot: overlays on furniture, wall decor.
    Hidden until shown. cycle = which frames to loop through while playing."""

    def __init__(self, folder, d):
        self.frames = [load(folder, f) for f in d["frames"]]
        self.pos = tuple(d["pos"])
        self.attach = d.get("attach")
        self.ms = d.get("ms", 120)
        self.visible, self.playing = False, False
        self.frame, self.t = 0, 0.0
        self.cycle = list(range(len(self.frames)))
        self.offset = (0, 0)

    def show(self, frame=0, play=False, cycle=None, ms=None):
        self.visible, self.playing, self.frame, self.t = True, play, frame, 0.0
        if cycle is not None:
            self.cycle = cycle
            self.frame = cycle[0]
        if ms:
            self.ms = ms

    def hide(self):
        self.visible = self.playing = False

    def update(self, dt):
        if self.playing:
            self.t += dt * 1000
            while self.t >= self.ms:
                self.t -= self.ms
                i = self.cycle.index(self.frame) if self.frame in self.cycle else -1
                self.frame = self.cycle[(i + 1) % len(self.cycle)]

    def draw(self, surf):
        if self.visible:
            surf.blit(self.frames[self.frame], (self.pos[0] + self.offset[0], self.pos[1] + self.offset[1]))


class Prop:
    def __init__(self, folder, d):
        self.name = d["name"]
        self.image = load(folder, d["image"])
        self.x, self.y = d["pos"]
        self.solid = tuple(d["solid"])          # footprint on the floor: x0, y0, x1, y1
        self.base = d["base"]                   # front edge: things with a bigger base are drawn later
        self.layers = []                        # overlays drawn right on top of this prop

    def draw(self, surf):
        surf.blit(self.image, (self.x, self.y))
        for layer in self.layers:
            layer.draw(surf)


class Room:
    """Furniture is solid (for now - jumping onto it comes later)."""

    def __init__(self, name):
        folder = ROOMS_DIR / name
        data = json.loads((folder / f"{name}.json").read_text())
        self.bg = pygame.image.load(folder / data["background"]).convert()
        self.floor = tuple(data["floor"])
        self.spots = data.get("spots", {})
        self.props = [Prop(folder, p) for p in data["props"]]
        self.solids = [p.solid for p in self.props]
        by_name = {p.name: p for p in self.props}
        self.overlays = {k: Layer(folder, d) for k, d in data.get("overlays", {}).items()}
        for layer in self.overlays.values():
            by_name[layer.attach].layers.append(layer)
        self.decor = {k: Layer(folder, d) for k, d in data.get("decor", {}).items()}
        self.light = {k: load(folder, f) for k, f in data.get("light", {}).items()}
        self.fx = {k: load(folder, f) for k, f in data.get("fx", {}).items()}
        self.floor_light = []                   # [surface, alpha] drawn on the floor, under furniture
        self.decals = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)   # stuff lying on the floor (debris)
        self.floor_fx = []                      # things drawn flat on the floor this frame (shockwaves): .draw(surf)
        self.surfaces = data.get("surfaces", {})  # floor types other than wood: name -> ellipse cx, cy, rx, ry

        self.unsmashable = set(data.get("unsmashable", []))   # furniture the monster can't break
        self.breakable = data.get("breakable", {})              # name -> what's inside when it breaks
        self.hint = ui.render(data.get("hint", HINT), HINT_COL, 15)

    # ------------------------------------------------------------ collisions
    FEET = (FEET_HW, FEET_UP, FEET_DOWN)

    @staticmethod
    def _hits(x, y, s, box=FEET):
        hw, up, down = box
        return x - hw < s[2] and x + hw > s[0] and y - up < s[3] and y + down > s[1]

    def move(self, x, y, vx, vy, box=FEET):
        """move the feet by (vx, vy), one axis at a time, stopping flush against furniture and walls.
        Doing the axes separately lets the mouse slide along an edge when pushing into it diagonally.
        box = (half width, up, down) of the feet box (the monster's is much bigger)"""
        hw, up, down = box
        fx0, fy0, fx1, fy1 = self.floor
        x = min(max(x + vx, fx0 + hw), fx1 - hw)
        for s in self.solids:
            if self._hits(x, y, s, box):
                x = s[0] - hw if vx > 0 else s[2] + hw
        y = min(max(y + vy, fy0 + up), fy1 - down)
        for s in self.solids:
            if self._hits(x, y, s, box):
                y = s[1] - down if vy > 0 else s[3] + up
        return x, y

    def props_at(self, x, y, box=FEET, grow=0):
        """furniture whose footprint overlaps the feet box (grown by `grow` px all round)"""
        hw, up, down = box
        b = (hw + grow, up + grow, down + grow)
        return [p for p in self.props if self._hits(x, y, p.solid, b)]

    def remove_prop(self, prop):
        """furniture smashed to bits: gone (with whatever stood on it)"""
        self.props.remove(prop)
        self.solids = [p.solid for p in self.props]

    def prop(self, name):
        return next((p for p in self.props if p.name == name), None)

    def surface_at(self, x, y):
        """what the floor is made of under (x, y): 'rug' or 'wood'"""
        for name, (cx, cy, rx, ry) in self.surfaces.items():
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                return name
        return "wood"

    def in_zone(self, actor, zone):
        x0, y0, x1, y1 = zone
        return x0 <= actor.x <= x1 and y0 <= actor.y <= y1

    # ------------------------------------------------------------ drawing
    def _depth(self, actor):
        """Draw order key. Normally the feet y. But when the actor stands BESIDE a piece of furniture
        (feet not overlapping it left-right) it must be drawn after it - otherwise e.g. the bed's
        front edge, which is further down the screen, would cover a mouse standing next to the bed."""
        if actor.on_top:
            return 1e9
        key = actor.y + getattr(actor, "depth_bias", 0)
        hw = getattr(actor, "hw", FEET_HW)
        for p in self.props:
            x0, y0, x1, _ = p.solid
            if y0 <= actor.y < p.base and (actor.x + hw <= x0 or actor.x - hw >= x1):
                key = max(key, p.base + 0.5)
        return key

    def update(self, dt):
        for layer in list(self.overlays.values()) + list(self.decor.values()):
            layer.update(dt)

    def draw_hint(self, surf):
        """controls line on the bottom wall (drawn last, so the night doesn't hide it)"""
        y1 = self.floor[3]
        x = (VIEW_W - self.hint.get_width()) // 2
        y = y1 + (VIEW_H - y1 - self.hint.get_height()) // 2 + 1
        strip = pygame.Surface((self.hint.get_width() + 12, 11), pygame.SRCALPHA)
        strip.fill((14, 10, 8, 190))
        surf.blit(strip, (x - 6, y - 2))
        surf.blit(self.hint, (x, y))

    def draw(self, surf, actors, debug=False):
        surf.blit(self.bg, (0, 0))
        for layer in self.decor.values():
            layer.draw(surf)
        for img, alpha in self.floor_light:
            if alpha > 0:
                img.set_alpha(round(alpha))
                surf.blit(img, (0, 0))
        surf.blit(self.decals, (0, 0))
        for f in self.floor_fx:
            f.draw(surf)
        things = [(p.base, 0, i, p) for i, p in enumerate(self.props)]
        things += [(self._depth(a), 1, i, a) for i, a in enumerate(actors)]
        for *_, t in sorted(things, key=lambda t: t[:3]):
            t.draw(surf)
        if debug:
            for x0, y0, x1, y1 in self.solids:
                pygame.draw.rect(surf, (255, 60, 60), (x0, y0, x1 - x0, y1 - y0), 1)
            for a in actors:
                hw, up, down = getattr(a, "box", self.FEET)
                pygame.draw.rect(surf, (80, 255, 120), (round(a.x - hw), round(a.y - up), 2 * hw, up + down), 1)
