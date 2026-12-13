"""
Mouse hero - BACK view, 64x64 still sprite.
The drawing itself lives in mouse_rig.py (draw_back) so stills and animations never drift apart.
Run:  python art/gen_mouse_back.py   ->  art/out/mouse_back.png, mouse_back_x8.png, mouse_back.txt
"""
from pixkit import Canvas
from mouse_rig import draw_back

c = Canvas(64, 64)
draw_back(c)
c.save("mouse_back")
print("ok")
