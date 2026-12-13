# Mouse Game — Progress Log

## Goal
A very simple top-down game in the spirit of *The Binding of Isaac* (pixel-art look, small rooms, cute-gross characters).
**Story / level 1:** you're the wife mouse. Your grumpy husband mouse hates waking up early. You wake him up anyway (it takes several tries, he gets grumpier each time) until he bursts out of bed as a hulking MONSTER mouse who smashes everything and tries to tickle you to death - escape through the door.
**Level 2 / the kitchen:** she runs into the kitchen to make him COFFEE, he smashes through the door after her. A boss fight in the spirit of *Cult of the Lamb* (tail-whip combo, dodge roll, a "curse" sneeze, telegraphed boss attacks, half hearts) while she grinds, fills, brews and pours. Wear him out, give him the cup: he slurps it and shrinks back into his normal self.
**Current phase:** levels 1 and 2 are playable start to finish (Enter after the level 1 win goes to the kitchen; `python game/main.py kitchen` starts there). Next: playtest / tune difficulty, polish.

## Reference drawings
Located in `C:\Users\Beekocha\Desktop\memes\`:
- `stonk-up.png` → **face** reference (long sloping snout, big round pink nose, two buck teeth, small dot eye, far eye sitting on the snout outline, whiskers)
- `work-mouse.png` → **body** reference (leaning bean/pear body, round ear with pink dot, thin ringed tail, little feet, hairy rump)

## Character: the mouse (done so far)
All sprites are **64×64 px**, transparent background, 1px black ink outline, flat grey fill, Isaac-style shading (light from top-left, darker grey on bottom/right edges).

### Side view — `previews/mouse/mouse.png` (faces left)
- Face from *stonk-up*: long sloping snout, big pink nose, two buck teeth hanging under the snout (no open mouth), small oval near eye, **far eye as a bump on the top outline of the snout**, whiskers poking up off the snout + cheek whiskers.
- Body from *work-mouse*: leaning bean shape, upper chest tucked in so the **round belly visibly bulges** out, broad bottom, light belly patch with a belly button.
- Two ears: near ear with **pink dot**, far ear (behind, slightly darker, **no pink**).
- Hairy rump (strands sticking out + hatching), ringed tail curling up behind, two little feet.
- No arms (thumbs-up hand was removed).

### Front view — `previews/mouse/mouse_front.png`
- Head and body are **one shape — no neck**; chubby pear with a big round tummy and light belly patch + belly button.
- Small ears with pink dots, two dot eyes, big pink nose (set a bit low), buck teeth under it, short `\ /` snout lines just above the nose, short whiskers crossing the cheek outline (3 per side).
- Tail peeking out from behind on the right, two feet.

### Back view — `previews/mouse/mouse_back.png`
- Same chunky width as the front, no neck, small plain-grey ears (no pink), whisker tips poking out of the sides.
- **Big round butt cheeks** with a soft `( )( )` top edge, short crease on the lower part only (doesn't reach the tail).
- **Hairy butt**: strands sticking out of the cheek sides and underneath, a tuft at the bottom, fuzzy strokes on the cheeks.
- Tail comes out above the crease and curls up past the right side.

## Animations (done) — `assets/mouse/` (gifs in `previews/mouse/anim/`)
Built from a posable **rig** (`art/mouse/mouse_rig.py`): the same drawing code as the stills, but the body can squash/stretch, lean, bob, and feet / tail / nose / whiskers / eyes / teeth / butt cheeks move on their own. Shapes are re-drawn per pose, so outlines stay crisp 1px pixel art.
Frames are **80×80** (the 64×64 mouse centred with an 8px margin so stretching/leaning never gets cut off). Side view faces left — flip it for right.

| Anim | Frames | Views | What happens |
|---|---|---|---|
| idle | 10 (loop) | front / side / back | belly breathing, nose sniff + whisker flick, blink |
| walk | 4 (loop, 130ms) | front / side / back | waddle: rocks over the planted foot, squash on landing, stretch while passing, tail lags behind, butt cheeks bounce in turn (back) |
| run | 4 (loop, 85ms) | front / side / back | bigger, faster waddle: hard forward lean (side), big squash/stretch, feet lift high, bounce, tail streams behind, whiskers swept back |
| sneak | 4 (loop, 200ms) | front / side / back | low and squashed, **sly half-closed eyes** (new `eyes="sly"`), tail held low, slow tiptoe; frame 1 = crouched pose used when sneaking on the spot |
| jump | 6 | front / side / back | crouch, launch (stretch, wide eyes), airborne with feet tucked, falling with feet reaching down, landing squash, recover. JSON `airborne_frames: [1, 3]`; the height arc is done in the engine |
| hit | 4 | front / side / back | pancake squash with `> <` eyes + teeth popping out, wobble back |
| attack | 5 | front / side / back | **sneeze**: wind-up (nose swells), ACHOO (squash + green spray), recover. Spawn projectile on frame index 2 |
| death | 7 | side only | surprise jump, squash, tips over, lies belly-up with legs in the air, X eyes, legs twitch |
| booger (projectile) | 2 fly + 3 splat | — | 16×16 wobbling green ball, splat on impact |
| laugh | 4 (loop, 90ms) | front / side / back | being tickled: > < and ^ ^ eyes, blushing, teeth out, wriggling side to side, sweat drop |
| whip | 3 (70/70/130ms) | front / side / back | level 2 tail whip: cock the tail back, STRIKE (tail lashes up over the head like a scorpion - new rig key `tail_lift`), recover. JSON `strike_frame: 1` |
| spin | 1 | front / side / back | combo finisher: tail flung straight out; the engine turns her through the views |
| roll | 4 (loop, 80ms) | front / side / back | dodge roll: curled up (eyes squeezed, feet tucked), the ball turned a quarter each frame |

Each anim has a sprite strip per view (`mouse_<anim>_<view>.png`), a preview GIF (`mouse_<anim>.gif`, front|side|back), plus `anim_sheet.png` (everything) and `mouse_anims.json` (frame size, origin point, frame times, loop flags) for the engine.
Hit flash (e.g. red tint) is meant to be done in the engine, not baked into the frames.

### Her eyelash + pink butt shadow
- **Two tiny eyelashes** per eye (build key `lash`, on for her, off for him): two 1px ticks over the eye's outer top corner with a gap between,
  Only on open / closed / wide / sly eyes (with > <, x x and ^ ^ it muddled the shape).
  (Tried: one diagonal 2px lash = angry eyebrow; one 2px wing = ok but asked for two shorter; two touching 1px = blob.)
- **Tiny soft pink shadow** (palette `m`) low on each butt cheek toward the crease (back view) and low on the
  rump (side view) - **both of them**. Only paints over plain grey, so outline / shading / highlights stay.

### Tried and rejected
- Thumbs-up hand (side view) — removed.
- Open dark mouth — removed, only teeth kept.
- Neck between head and body (front/back) — removed.
- Tiny man boobs (front) — added, then removed.

## Character: the HUSBAND, normal form — `art/husband/gen_husband.py` → `assets/husband/`, `previews/husband/`
Looks **exactly like her** (same rig, same face, colours, outline), just:
- **~10% taller** and a touch broader (`tall=.1`, `wide=.03`)
- **a bit bigger belly** (`belly=1.6` px: tummy bulges further in all views, bigger belly patch)
- **hairy butt** (`hair=1`): a few more butt strands than hers from behind + extra fuzz on the cheeks and a slightly bigger tuft,
  strands out of the rump in the side view (his tail swings 3 px wider there so they show), a small chest-hair tuft
  and one wisp of hip fuzz in front. (First pass was much hairier → toned down on request.)
- These are **build keys** in `mouse_rig.py` (`tall`, `wide`, `belly`, `hair`, all 0 = her - her sprites are byte-identical).
  Tweak him via `BUILD` in `gen_husband.py`.
- Has **all her animations** (idle, walk, run, sneak, jump, hit, attack, fart, laugh, death) via the shared `gen_anims.main()`.
  Frames **96×96** (hers 80×80), `husband_anims.json` has the origin. Stills 72×72. `with_her.png` = him next to her.
  (His whip / spin / roll strips appear the next time `gen_husband.py` is run - the game doesn't need them.)
- In level 1 he's only a lump under the quilt, then the monster. In level 2 he's what the monster shrinks back into after the coffee.

## Character: MONSTER husband (v3: "him, woken up too early") — `art/monster/gen_monster.py` → `assets/monster/`
The old hulk designs (v1 buff six-pack, v2 dad-bod hulk with arms + pea head) were **removed** on request (2026-12-13):
they didn't look like him any more. v3 starts from the **original husband mouse** and keeps him recognisable.
- **Same rig as her and him** (`art/mouse/mouse_rig.py`), with new build keys (all 0 for the normal mice, whose sprites
  are byte-identical): `monster=1`, `bags` (eyebag pouches per eye), `sag` (belly hangs lower), and the pose key
  `flop=(dx, dy)` (belly lags behind the body, its bottom swings most: +dy flops down and spreads, -dy bounces up).
- **Kept from him:** head-and-body bean (no neck), round ears with pink, big pink nose, two buck teeth, whiskers,
  `\ /` snout lines, ringed tail, hairy butt with pink shadow, his height / chest tuft.
- **Monster parts:** bloodshot **red eyes** (red iris, veins, sore red rims) under heavy half-shut lids + **angry brows**,
  a bit cross-eyed glaring at his nose; soft **eyebags** (one faint pouch per eye); a big **hanging belly** with a
  fat-fold crease, shine and overhang shadow (side view: rests on the floor; back view: just his normal back); messy
  **bed-head** tufts; a **bite out of one ear**; scraggly fur; longer scraggly whiskers; his normal white buck
  teeth (just bigger); little claws; feet planted wide. No arms (yet), no clothes.
- Round 2 feedback ("ugly"): yellow chipped teeth -> his normal teeth; 3 big purple eyebags -> one faint pouch;
  love handles in the back view removed. Keep him BIG (bigger than the normal husband).
- **Size:** drawn `S = 1.9` times bigger (about 2.1x her height) by `BigCanvas` in `art/monster/gen_monster.py`: it scales
  every rig shape about the ground point, so outlines stay 1px. (frame size below).
  Monster details are drawn as shapes / lines (not fixed pixel sets) so they scale.
- Frames **200x182**, origin (100, 152). `monster_anims.json` also has `points` (px from the origin): `eye` per view
  (where the booger splat goes) and `head_top` (speech bubble height) - `monster.py` reads them, so nothing needs
  re-measuring by hand when he changes. Tickle hold height `HOLD_Z` in `monster.py`.
- **No arms** (the mouse never had any): the ground pound is a **belly flop**, and the tickle is him squashing you
  against his belly and jiggling it, whiskers going wild.

| Anim | Frames | What happens |
|---|---|---|
| idle | 6 loop | heavy breathing (belly heaves), a long tired blink, an angry snort (eyes pop wide) |
| walk | 4 loop, 150–170ms | heavy waddle, the belly swings out the other way and flops on every step |
| charge | 4 loop, 95ms | head down, whiskers swept back, belly bouncing wildly (side: leaning forward) |
| windup | 2 loop | crouched, snorting, scraping the floor with a foot like a bull |
| roar | 5 | draws himself up: eyes bulging, nose flared, teeth out, whiskers bristling |
| smash | 5 | BELLY FLOP: crouch, hop up, SLAM (`hit_frame` 2), belly bounces back. The leap off the bed uses frames 1-2-3 |
| dazed | 4 loop | spiral eyes (`eyes="dazed"`), 3 stars circling his head, wobbling |
| grab | 2 loop | squeezed-shut gleeful eyes, blush, belly jiggling side to side (tickling) |
| sneeze | 4 | level 2: "hah... HAAH..." nose swells, head back, then ACHOO with spray (`hit_frame` 2 = boogers fly) |
| tired | 4 loop | level 2, worn out: slumped, panting, sweat drop, droopy sly / closed eyes |
| drink | 2 loop | level 2: head down to the mug, eyes shut, happy blush (slurping) |

All in front / side / back. Previews: `previews/monster/monster_<anim>.gif`, `monster_sheet.png`, `with_them.png`,
`anim_sheet.png`. Tested headless in the real level: transformation, chase, belly flop, tickle, game over, booger
in the eye (all facings), every anim in every facing.

## Folder layout
```
Game/
  PROGRESS.md            this file
  game/                  the playable game (Python + pygame-ce)  ->  python game/main.py   (python game/main.py kitchen = level 2)
    main.py              game loop, levels by name, level switch, hitstop, F1 / R / Esc
    settings.py          screen size, speeds, controls, asset folders
    mouse.py             the player mouse (anims, movement, jump, scripted hop; level 2: whip combo, spin, roll)
    room.py              room loading, furniture collisions, draw order, overlays / decor layers
    lighting.py          night darkness with round light holes, additive glow
    sfx.py               sound effects synthesized in code (alarm, click, swish, squeaks, footsteps)
                         python game/sfx.py  ->  previews/sounds/*.wav to listen to them
    mouse_sounds.py      plays her footsteps / squeaks / farts / whips / rolls in sync with the animation
    ui.py                outlined text, toast messages, checklist HUD, hearts / half hearts, boss bar, meters
    fx.py                one-shot effects (fart clouds), particles (debris / drops / dust), shockwave, booger;
                         level 2: slash arcs, red floor telegraphs, his giant boogers, hit sparks, pickups
    husband.py           him asleep: grumpiness 0-4, reactions, snoring, sleep talk
    monster.py           him awake: the hulk mouse AI (hears you, charges, pounds, smashes, tickles)
    level_bedroom.py     level 1 script: morning -> wake him -> transformation -> escape
    boss.py              level 2: him as a boss (Monster + grumpiness bar, telegraphed attacks, phase 2, worn out,
                         drinking, shrinking back to the normal husband)
    level_kitchen.py     level 2 script: intro -> fight + make coffee -> serve it -> he's himself again
  art/                   art generators = the source of truth for every picture
    pixkit.py            shared drawing helpers, palette, pose transform, ASSETS / PREVIEWS paths
    build_all.py         rebuild everything:  python art/build_all.py
    mouse/  mouse_rig.py (the mouse drawing, all views + poses), gen_stills.py, gen_anims.py, compare.py
    rooms/  gen_bedroom.py, gen_kitchen.py (imports the bedroom's drawing helpers + palette)
    fx/     gen_fx.py (fart cloud + trail puffs)
    monster/ gen_monster.py (the monster = the mouse rig with monster build keys, drawn 1.9x bigger)
    husband/ gen_husband.py (him in normal form = the mouse rig with his build keys; stills + all her anims)
  assets/                GENERATED - what the game loads (never edit by hand, re-run the art scripts)
    mouse/               animation strips + mouse_anims.json
    rooms/bedroom/       background, props, overlays, window, lights, fx, bedroom.json
    rooms/kitchen/       background, props, overlays (grinder, tap, pot, flame), door, mug, crumb, kitchen.json
    fx/                  fart_puff.png, fart_trail.png + fx.json
    monster/             monster animation strips + monster_anims.json
    husband/             his normal-form strips + husband_anims.json
  previews/              GENERATED - pictures for looking at only
    mouse/               stills (+ x8, .txt pixel maps), mouse_sheet.png, compare.png, anim/ gifs + sheet
    rooms/               bedroom_start.png, bedroom_morning.png, kitchen.png (+ x2)
    sounds/              every sound effect as a .wav
  archive/               old stuff kept just in case (pre-rig backup, the old one-file still scripts)
```
Change the mouse's look in `art/mouse/mouse_rig.py` and **both** the stills and every animation update.

## Known loose ends
- Side view still has slightly different proportions from the latest front/back tweaks (ear size, whisker length, chubbier body) — a look-consistency pass, now easy since all views live in `mouse_rig.py`.
- Death lying frames are the side view rotated, so their shading light comes from the top-right instead of top-left (barely noticeable).

## Level 1: the bedroom — `art/rooms/gen_bedroom.py` → `assets/rooms/bedroom/`
Cozy wooden mouse bedroom, top-down 3/4 view, 480×320 (one screen), same style as the mouse (1px ink, light from top-left).
- **Walls:** top wall shows its face (ceiling beam, sage wallpaper with tiny flowers, chair rail, wood wainscot); thin dark-wood side/bottom walls. Floor is honey-coloured planks (seeded random lengths, grain, knots, nails). Walkable floor = x 16..464, y 64..304.
- **Background (never in front of the mouse):** door with a "Zzz" sign + doormat (top right — the future escape exit), cheese painting, braided oval rug, your pink slippers (right side of the bed).
- **Props (solid, separate sprites):** big double **bed** top centre (arched headboard with a heart, two pillows, patchwork quilt, footboard), his nightstand with an unlit candle + book (left), your nightstand with a glass of water (right), dresser with mirror + button jar, potted plant, spool of thread + thimble, cheese-wheel stool, stack of books with a cookie.
- **His wake-up stages** (bed overlays): `husband` (asleep), `husband_rolled` (rolled over, one ear squashed), `husband_hiding` (quilt over his head), `husband_peek` (one glowing red eye in a gap), `husband_bulge` (3 frames: swelling, knotted, seams popping, red eye), `husband_torn` (ragged hole, stuffing).
- **Carryable things:** glass of water is its own overlay now (`glass`), `clock_left` = the clock on HIS nightstand, item icons `item_thread`, `item_cheese`, `item_key`. Door is a decor layer with `door_closed` / `door_open`.
- **Overlays on the bed:** husband (LEFT side — his side): body-shaped mound under the quilt with a head bump, ear tips peeking out, two feet bumps, tail hanging over the footboard, 4 breathing frames. You (right side): head on the pillow (asleep / awake), a soft body shape + two feet bumps under the quilt. After you get up: quilt corner thrown back + dented pillow.
- **Alarm clock** (on your nightstand): quiet + 2 ringing frames (shakes, bells jump, vibration marks).
- **Window** (wall decor): curtains closed (a slit of dawn light) / half / open. Sunbeam floor light + the thin ray through the curtain gap are separate light layers.
- **FX:** two Z sizes for snoring, an "E" key icon.
- `bedroom.json`: props (`pos`, `solid` floor footprint, `base` front edge), overlays (+ which prop they're attached to), decor, light, fx, and `spots` the level script uses (where you lie, where you land, where you can use the alarm / curtains from).
- Layout lives in the `PROPS` table + `CLOCK_POS` / `WINDOW_POS` in `gen_bedroom.py`.

## Game — `game/` (Python + pygame-ce)
Run: `python game/main.py` (needs `pip install pygame-ce`).
- **Movement:** WASD / arrows (diagonals normalised); **Shift** run 165 px/s, **Ctrl/C** sneak 42 px/s, walk 90 px/s; **Space** jump (22 px, 0.4 s, steerable, keeps run speed).
- **Fart double jump:** Space again while in the air (once per jump) → she farts and shoots up another 36 px (~62 px total if done at the top). Jumping is real physics (up-speed + gravity in `mouse.py`, heights in `settings.py`); the jump frames follow it: crouch, launch, rising, falling, landing squash, recover.
  - **Face** (`fart` anim, 4 frames, all 3 views, plays over the jump frames): strain (> < eyes, blush, sweat drop, nose swells, butt clenched) → POP (stretched, wide eyes, teeth out, tail shoots up) → "aaah" (^ ^ bliss eyes) → smug (sly eyes + blush). Back view: pink butt cheeks. New rig options: `eyes="bliss"`, `blush`, `sweat`.
  - **Cloud:** big lumpy yellow-green cloud with murky specks that billows, breaks into little clouds with wavy stink lines, fades to wisps (7 frames, 40×34) + 4 small trail puffs left behind while she rockets up.
  - **Sound:** modelled like the real thing — an irregular train of air "flaps" (flap rate = pitch) ringing body-cavity resonances, raspy soft-clip, high-passed so it's audible on laptop speakers. 5 personalities picked at random: *pfrrrt*, short *BRAP!*, rising squeaker, long wobbly trumpet, *pt-pt-prrrt* sputter.
- 480×320 logical resolution, window scales it up pixel-sharp (resizable).
- **Collisions:** the mouse's feet box (26×8 around the ground point) collides with furniture footprints and walls, one axis at a time, so it slides along edges. Jumping doesn't get you over anything yet.
- **Draw order:** sorted by front edge — except an actor standing *beside* a piece of furniture (feet not overlapping it left-right, but within its depth) is drawn after it, so the bed no longer covers you when you stand next to it.
- **F1** collision boxes, **R** restart the level, **Esc** quit.
- **Her sounds** (`mouse_sounds.py`, synced to the frames where a foot lands, panned left/right by where she is):
  - walk: soft tip-tap footsteps — knocks on the floorboards, muffled pats on the rug (`surfaces` in the room json)
  - run: the same steps faster + louder, "ee-ee!" when she starts running (1.5 s cooldown), a random squeak every 2.5–5 s while running
  - sneak: barely-there tiptoes, silent when crouching still
  - jump: rising "wheee!" squeak on take-off, little thump on landing (also when hopping out of bed)
  - double jump: fart
  - every sound has 2–4 variants picked at random so repeats don't sound robotic; volumes in `SOUNDS` in `sfx.py`

### Level 1 flow — `level_bedroom.py`
1. Night, dark room. You're asleep in bed next to the husband lump (snoring Zzz — faster while the alarm rings). Alarm rings.
2. Eyes open → arrow key to get up → hop out of bed.
3. Checklist "Morning": **turn off the alarm**, **open the curtains** (E). Sunlight fades in. "...and he is STILL snoring. Time to WAKE HIM UP!"
4. **Wake him up** (`husband.py`) — five ways, each works once, each makes him one step grumpier:
   - **sneeze** a booger at him (F / X — new key; the booger flies the way you face and splats)
   - **fart-bounce**: on his side of the bed, jump + double jump → you land on his belly, BOING, fart cloud, bounce off
   - **alarm clock** next to his ear: E at your nightstand picks it up, E at his side puts it on his nightstand, it rings until he slaps it
   - **water**: pick up your glass, E at his side → SPLASH
   - **thread** from the spool: tickle his nose → "hah... HAAH... CHOOO!"
   - (**cheese** chunk from the stool: he sniffs and EATS it in his sleep. Doesn't count.)
   - Reactions: 1 *SNORT* → 2 mumbles "five more minutes...", rolls over → 3 "GO. AWAY.", quilt over head, tail swat knocks you back if you're next to him → 4 silence, a red eye peeks out, room tints red.
   - Hints every ~22 s if you're stuck. He sleep-talks now and then ("mmh... cheese...").
5. The 5th → **transformation**: bed shakes, quilt bulges (3 frames), BURST (quilt shatters into flying bits), you jump back in fright, he leaps off the bed (BOOM), ROARS (double-bicep flex). Red rage tint pulses for the rest of the level.
6. **Escape**: 3 hearts (in the ESCAPE box). The door is locked — the **key is in the button jar on the dresser** (E). Then E at the door → door opens, YOU ESCAPED! ("He'll calm down after his coffee... probably.") → **Enter** goes on to level 2.
   - He **hears** you: run 300 px, walk 115, jump 150, sneeze 260, fart 400; sneak / standing still = silent (but he notices you within 62 px). Quiet → he goes to where he last heard you, then **searches**, sniffing.
   - **Charge**: 95–270 px away → paws the floor (0.8 s) → charges in a straight line (255 px/s). Jump over him or step aside; furniture he hits is **smashed to bits** (stays on the floor as debris), he's dazed.
   - **Ground pound** when close: shockwave ring rolls out — **jump** to dodge (-1 heart).
   - Walks into furniture → smashes it. If he smashes the dresser before you have the key, it falls out on the floor.
   - **Booger in the eye** dazes him 1.7 s ("EWW!! MY EYES!"), then 4.5 s immune.
   - **Caught** → he holds you up and **tickles** you (giggling, -1 heart), then drops you (2.4 s blinking).
   - 0 hearts → **TICKLED TO DEATH**.
- **R** = retry from the monster (once you've reached him), **Shift+R** = start the level over.
- Screen shake on stomps / booms / smashes (the room is drawn to an offscreen surface, then blitted with an offset).
- **Snore** (redone): two parts on alternating Zs - big Z = breath in *"HHRRRNK"* (throaty voice at an audible ~100 Hz, chopped by a ~28 Hz soft-palate rattle, snaps shut with a nasal 'nk'), small Z = breath out (3 kinds: *pshhh-weeee~* nose whistle, *puh-puh-pbbb* lip flap, airy sigh). 3 variants each. Sounds `snore_in` / `snore_out`; `previews/sounds/snore.wav` plays the whole cycle. (The old one was a 50 Hz buzz laptop speakers couldn't play.)
- New sounds (`sfx.py`, all synthesized): snort, mumble, growl, ROAR, grunt, his sleep sneeze, stomp, boom, crash, rumble, slap, whoosh, boing, splash, her achoo, splat, giggle, hurt, pickup, door creak, win jingle.

## Level 2: the kitchen - COFFEE TIME — `art/rooms/gen_kitchen.py` → `assets/rooms/kitchen/`, `game/level_kitchen.py`, `game/boss.py`
Run straight into it: `python game/main.py kitchen` (or win level 1 and press Enter).
### The room
Same style as the bedroom (re-uses its helpers / palette), cream + sage **checkered tile floor**, butter-yellow wall,
tiled backsplash, window over the sink, wall clock at ten past six, spice shelf.
- Along the wall (**unsmashable**, json `unsmashable`): retro mint **fridge** (magnets, a kid's drawing of two mice),
  **counter** with a coffee-bean bag + the **grinder** (overlay, crank turns), white **stove** (dials, burners, oven
  with a cheese tart; overlays: moka **pot** cold / brewing / ready with steam, blue **flame**), **sink** (tap overlay
  with running water, towel, mug tree), tall pantry **shelf**.
- Out in the room (**breakable**, json `breakable` says what's inside): table with a checked cloth (a crumb), two chairs,
  flour sack (poof of flour), bin (a crumb), crate of cheese (3 crumbs).
- Door (top-left, decor frames: open / shut / smashed in), mug items (carried + on the floor full / half / empty),
  cheese crumb, a mat in front of the sink (soft floor for footsteps).
### Her moves (Cult of the Lamb, mouse edition - no arms, so the TAIL is the weapon)
- **J / Z tail whip**, press again to chain: whip, whip, **SPIN** (hits twice all round). Small lunge on each strike
  (stops short of him), presses during a swing are buffered, aim assist turns her to him if he's close.
  White-gold slash arc / ring (`fx.Slash`), hit spark, white flash on him, **hitstop** (the world freezes ~50 ms).
  Whips also break the crate / bin / flour / chairs / table.
- **K / L dodge roll**: curled-up ball, invulnerable for most of it (`Mouse.dodge`), cancels a whip.
- **F / X MEGA SNEEZE** = the "curse": 3 boogers in a fan, costs half the **SNIFFLES** meter (= fervour), which fills
  when whips land. A booger in his eye dazes him.
- Space jump still works (over shockwave rings). **Half hearts** (3 hearts = 6 halves); cheese crumbs heal half.
### Him (boss.py) - every attack is shown first with RED marks on the floor (`fx.Telegraph`)
- GRUMPINESS bar (160) across the top, damage trail. Whip 3, spin 3+3, booger 3.
- **Charge**: red lane (tracks her, then locks), ploughs through breakable furniture, **crashes into counters /
  walls → dazed** 1.8 s. **Belly flop** (close): red circle, slam + shockwave. **Leap**: red circle under HER,
  jumps and belly-flops down there. **Snot barrage**: "hah... HAAH..." a fan of 5 giant boogers (phase 2: a ring
  of 12). **Tickle grab** (close): red circle in front of him, a short lunge; caught = tickled (-1 heart).
  He no longer catches you just by bumping into you - he stops at arm's length and attacks.
- **Phase 2** at half: roars "I'M! NOT! A MORNING! MOUSE!!", faster, attacks more often, chains charges / sneezes.
- At 0: **WORN OUT** for 9 s (panting). Not served in time → back up at 40%.
- She's drawn in front of him unless she's clearly behind him (`depth_bias`), so his big belly never hides her.
### The coffee (checklist "Coffee for him")
Grind the beans (**hold E** at the grinder, 2 s) → fill the pot (**hold E** at the sink, 1.5 s) → brew on the
stove (E, 14 s, gurgling, progress bar) → pour a cup (E at the stove; getting hit spills it - pour again) →
wear him out → **E next to him**: the mug goes on the floor, "*sniff sniff* ...is that... COFFEE?!", *SLUUURP* x4,
"*gulp* ...aaaah", then he **shrinks** (flickering between the monster and his normal self, sparkles, the red tint
fades), white flash, poof: the normal husband. "...Good morning, honey." / "Wait. Did I... do all THIS?" /
her: "Love you too. Now CLEAN IT UP." → GOOD MORNING!
### Also new
- Sounds: whip, thwack, roll, grind, pour, gurgle, ding, slurp, gulp, shrink, sparkle, heal, his big achoo, door bash.
- `main.py`: levels by name (`LEVELS`), level switch via `level.next_level`, hitstop, R = retry from the fight,
  Shift+R = start the level over. Room json can carry its own controls `hint`.
- Tested headless: intro, every attack in both phases, a bot playing the whole level to the win, coffee scene, level
  switch + retries, level 1 escape still fine.

## Possible next steps
1. Playtest + tune: monster speeds / ranges (`monster.py` constants), hint timing, hearts.
2. Jumping onto low furniture (cheese stool, books) instead of only bumping into it.
3. Monster getting stuck: he only side-steps around the bed; a smarter path would help in tight corners.
4. Monster: his head pokes off the top of the screen for a moment during the leap off the bed (as the old one did).
5. Level 2 playtest: boss HP / damage (`boss.py` MAX_HP, `level_kitchen.py` DAMAGE), attack timings (FLOP_PREP,
   WINDUP, LEAP_PREP...), brew time. Maybe minions (dust bunnies?) in phase 2, a heart drop when he's worn out.
