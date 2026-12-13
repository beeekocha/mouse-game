"""
Rebuild every generated picture in one go.

Run:  python art/build_all.py
  assets/    what the game loads  (never edit by hand - change the art scripts and re-run)
  previews/  pictures for looking at only
"""
import subprocess
import sys
from pathlib import Path

ART = Path(__file__).resolve().parent
STEPS = [
    "mouse/gen_stills.py",     # previews/mouse   stills + sheet
    "mouse/gen_anims.py",      # assets/mouse     animation strips + json
    "mouse/gen_title.py",      # assets/mouse + husband   title poses: her squished magical-girl pose (+ level 1 secret move), him asleep
    "rooms/gen_bedroom.py",    # assets/rooms/bedroom
    "rooms/gen_kitchen.py",    # assets/rooms/kitchen   (level 2)
    "rooms/gen_morning.py",    # assets/rooms/morning   (level 3)
    "husband/gen_mirror.py",   # pixel quiff, cheering, kisses and the roll to the cab
    "fx/gen_fx.py",            # assets/fx         effects (fart cloud)
    "monster/gen_monster.py",  # assets/monster    the monster husband: animation strips + json
    "husband/gen_husband.py",  # assets/husband    the husband in his normal form: stills + same anims as hers
]

for step in STEPS:
    print(f"--- {step}")
    subprocess.run([sys.executable, str(ART / step)], check=True)
print("all done")
