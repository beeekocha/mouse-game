"""
Mouse hero - FRONT view, 64x64 still sprite.
The drawing itself lives in mouse_rig.py (draw_front) so stills and animations never drift apart.
Run:  python art/gen_mouse_front.py   ->  art/out/mouse_front.png, mouse_front_x8.png, mouse_front.txt
"""
from pixkit import Canvas
from mouse_rig import draw_front

c = Canvas(64, 64)
draw_front(c)
c.save("mouse_front")
print("ok")
