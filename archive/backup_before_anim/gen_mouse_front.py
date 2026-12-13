"""
Mouse hero - FRONT view (64x64), same design as gen_mouse.py (side view).
Run:  python art/gen_mouse_front.py   ->  art/out/mouse_front.png
"""
from pixkit import Canvas

c = Canvas(64, 64)
MID = 31.5   # vertical symmetry axis

# ---------------------------------------------------------- TAIL peeking out behind the body (right side)
tail, pts = c.tube((46, 58), (59, 61.5), (61, 46), (57, 34))
c.paint(c.outline_of(tail), "K"); c.paint(tail, "G")
for i in range(40, len(pts) - 20, 14):
    x, y = pts[i]; c.paint({(int(x) - 1, int(y)), (int(x), int(y))}, "g")

# ---------------------------------------------------------- FEET
feet = c.ellipse(25, 61.3, 4.2, 2) | c.ellipse(39, 61.3, 4.2, 2)
c.blob(feet, depth=1)
c.paint({(23, 62), (26, 62), (37, 62), (40, 62)}, "g")      # toe lines

# ---------------------------------------------------------- EARS (both show the pink dot from the front) - behind the head
ears = c.ellipse(21.5, 9.5, 3.7, 3.6) | c.ellipse(42.5, 9.5, 3.7, 3.6)   # small ears
c.blob(ears, depth=1)
dot = {(20, 9), (21, 9), (22, 9), (21, 10)}
c.paint(dot | c.mirror(dot, MID), "P")
c.paint({(20, 9), (41, 9)}, "p")

# ---------------------------------------------------------- HEAD + BODY as ONE shape (no neck)
head = c.ellipse(31.5, 18.5, 12.8, 10.2)
body = c.poly([
    (20, 19), (43, 19),                 # starts at the widest part of the head
    (46, 30), (50, 41), (51.5, 51),     # sides flow straight down into a chubby tummy
    (48, 59.5), (39, 61.7), (24, 61.7),
    (15, 59.5), (11.5, 51), (13, 41), (17, 30),
])
body = head | body
body_ol = c.blob(body)
c.paint({(24, 11), (25, 10), (26, 10), (27, 10), (23, 12)}, "L")   # highlight on the skull

# cute belly patch + belly button
belly = c.ellipse(31.5, 47.5, 11, 11) & body
belly -= {p for p in body if any((p[0]+dx, p[1]+dy) in body_ol for dx in (-2, -1, 0, 1, 2) for dy in (0, 1, 2))}
c.paint(belly, "B")
c.paint((c.outline_of(belly) & body) - body_ol, "L")
c.paint({(31, 50), (32, 50)}, "g")

# ---------------------------------------------------------- EYES (small black dots)
c.paint({(24, 18), (25, 18), (24, 19), (25, 19),
         (38, 18), (39, 18), (38, 19), (39, 19)}, "K")

# ---------------------------------------------------------- NOSE (big pink ball in the middle)
nose = c.ellipse(31.5, 27.5, 4.6, 4.4)
c.paint(c.outline_of(nose), "K"); c.paint(nose, "P")
c.paint(c.shade(nose, c.outline_of(nose), 1), "q")
c.paint({(29, 25), (30, 25), (29, 26)}, "p")

# ---------------------------------------------------------- TEETH (two buck teeth under the nose)
c.stamp(28, 32, [
    "KKKKKKK",
    "KWWKWWK",
    "KWWKWWK",
    "KwWKwWK",
    "KKKKKKK",
])

# ---------------------------------------------------------- WHISKERS (both sides, poking out of the head)
def edge_x(y):
    return min(x for (x, yy) in body_ol if yy == y)

left = set()
for y, slope in ((26, -.5), (29, 0), (32, .5)):     # 3 whiskers per side
    e = edge_x(y)
    for k in range(-3, 3):                         # 3px on the cheek, 2px sticking out
        left.add((e + 1 - k - 1, y + round(slope * k)))
c.paint(left | c.mirror(left, MID), "K")

# ---------------------------------------------------------- SNOUT LINES  \   /  running from the eyes to the nose
snout_l = {(28, 21), (29, 22)}   # short, just above the nose, away from the eyes
c.paint(snout_l | c.mirror(snout_l, MID), "K")

c.save("mouse_front")
print("ok")
