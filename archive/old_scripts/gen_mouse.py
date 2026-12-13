"""
Mouse hero - SIDE view (faces left), 64x64 still sprite.
The drawing itself lives in mouse_rig.py (draw_side) so stills and animations never drift apart.
Run:  python art/gen_mouse.py   ->  art/out/mouse.png, mouse_x8.png, mouse.txt
"""
from pixkit import Canvas
from mouse_rig import draw_side

c = Canvas(64, 64)
draw_side(c)
c.save("mouse")
print("ok")
