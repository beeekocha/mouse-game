"""
Mouse hero - BACK view (64x64): round head with ears, cute butt cheeks, hairy butt, tail.
Run:  python art/gen_mouse_back.py   ->  art/out/mouse_back.png
"""
from pixkit import Canvas

c = Canvas(64, 64)
MID = 31.5

# ---------------------------------------------------------- FEET (heels peeking out under the butt)
feet = c.ellipse(17.5, 62.2, 3.6, 1.6) | c.ellipse(45.5, 62.2, 3.6, 1.6)
c.blob(feet, depth=1)

# ---------------------------------------------------------- EARS (back side: plain grey, no pink)
ears = c.ellipse(21.5, 9.5, 3.7, 3.6) | c.ellipse(42.5, 9.5, 3.7, 3.6)
c.blob(ears, depth=1)

# ---------------------------------------------------------- HEAD + BODY + BUTT CHEEKS (one shape)
head = c.ellipse(31.5, 18.5, 12.8, 10.2)
body = head | c.poly([
    (20, 19), (43, 19),                 # head flows straight into the body (no neck)
    (46, 30), (50, 41), (51, 50),       # same chubby flare as the front view
    (12, 50), (13, 41), (17, 30),
])
CL, CR, CY, RX, RY = 22.5, 40.5, 52.6, 11.8, 9.4   # bigger, rounder cheeks
cheek_l = c.ellipse(CL, CY, RX, RY)
cheek_r = c.ellipse(CR, CY, RX, RY)
butt = body | cheek_l | cheek_r
butt_ol = c.blob(butt)

# round "( )( )" top edge of each cheek, drawn softly inside the body
for cx, cheek in ((CL, cheek_l), (CR, cheek_r)):
    arc = {p for p in c.outline_of(cheek) if p in butt and p[1] < CY - 2}
    c.paint(arc, "g")
    # squishy highlight top-left of each cheek
    c.paint({(cx - 5, CY - 5), (cx - 4, CY - 6), (cx - 3, CY - 6), (cx - 6, CY - 4), (cx - 6, CY - 3)}, "L")

# crease between the cheeks
# short crease: only on the lower part of the butt, it no longer runs up to the tail
c.paint({(31, y) for y in range(54, 63)} | {(32, y) for y in range(54, 63)}, "K")
c.paint({(31, 52), (32, 52), (31, 53), (32, 53)}, "g")      # fades out softly at the top

# ---------------------------------------------------------- HAIRY BUTT ("whiskers" growing out of the butt)
def edge_x(y, side):
    xs = [x for (x, yy) in butt_ol if yy == y and (x < MID if side < 0 else x > MID)]
    return (min(xs) if side < 0 else max(xs)) if xs else None

for y, dy in ((47, -1), (51, 0), (55, 1), (58, 1)):          # strands sticking out sideways
    for side in (-1, 1):
        x0 = edge_x(y, side)
        if x0 is None:
            continue
        c.paint({(x0 + side * k, y + (dy * k) // 2) for k in range(1, 4)}, "K")
for x, side in ((25, -1), (21, -1), (38, 1), (42, 1)):        # little strands under the cheeks
    ys = [yy for (xx, yy) in butt_ol if xx == x]
    if ys:
        y0 = max(ys)
        c.paint({(x + side, y0 + 1), (x + side * 2, y0 + 2)}, "K")
c.paint({(30, 63), (33, 63)}, "K")         # tuft at the bottom of the crease
hatch_l = {(19, 55), (20, 56), (23, 58), (24, 59), (16, 58), (17, 59)}
c.paint(hatch_l | c.mirror(hatch_l, MID), "g")                 # fuzzy strokes on the cheeks

# ---------------------------------------------------------- TAIL (from above the crease, up across the back and out)
tail, pts = c.tube((31.5, 46), (38, 41), (47, 41), (52, 33), r_start=1.2, r_end=1.0, split=.5)
tip, _ = c.tube((52, 33), (55, 28), (55, 24), (52, 22), r_start=1.0, r_end=0.8)
tail |= tip
c.paint(c.outline_of(tail), "K"); c.paint(tail, "G")
for i in range(35, len(pts) - 10, 30):                         # ring marks
    x, y = pts[i]; c.paint({(int(x), int(y))}, "g")
c.paint({(31, 46), (32, 46)}, "g")                              # tail root

c.paint({(24, 11), (25, 10), (26, 10), (27, 10), (23, 12)}, "L")   # skull highlight

# whisker tips sticking out from the sides of the face
for y, dy in ((26, -1), (29, 0), (32, 1)):
    xs = [x for (x, yy) in butt_ol if yy == y]
    for x0, side in ((min(xs), -1), (max(xs), 1)):
        c.paint({(x0 + side * k, y + (dy * k) // 2) for k in range(1, 3)}, "K")

c.save("mouse_back")
print("ok")
