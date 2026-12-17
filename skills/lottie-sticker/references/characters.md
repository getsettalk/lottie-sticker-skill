# Characters, faces and pro line work

Three layers, all Telegram-safe (filled shapes + gradients only):
- `ink` - hand-inked drawing primitives (weighted outlines, tapered brush lines, cel shade, soft shapes)
- `kawaii` - faces (16 eye styles, 20 mouths, cheeks, brows), 33 expressions, emotion marks
- `chibi` - complete rigged characters with poses, actions, accessories and props

## 1. Characters in one line

```python
from stickerkit import Sticker, chibi
s = Sticker("x", seconds=2)
ch = chibi.Character(s, "bunny", ground=(256, 476), size=270, body="sit", expression="happy")
ch.love(0, s.end)
```

`Character(parent, kind, ground, size, body="stand", expression="neutral", color=None,
inner=None, line=LINE, shade_color=None, gloss=False, name=None, arms="noodle",
weight=1.0, **spec)`

- `ground` - the point between the feet (x, y). Characters stand ON it.
- `size` - head width in px. One character: 250-300. Two side by side: 190-220.
  A standing adult is ~2.3 heads tall: 140-170.
  Tall ears (bunny, fox, cat, party hat) need a smaller size or a lower ground.
- `body` - `stand` (chibi body + feet), `sit` (wider, feet forward with paw pads),
  `head` (head-only sticker, size up to ~380).
- `color` / `inner` - main fill and inner-ear / snout / accent colour.
- `arms` - `"noodle"` (default): rubber-hose tube arms + round paws. The tube
  bends on its own from how fast the arm turns (the elbow lags, then whips
  through), hanging arms read shorter and reaching arms full length - baked at
  export, so every pose, wave and clap gets overlap for free. `"mitten"`: the
  older oval arms (wings for the chick are always mitten).
- `weight` - line weight multiplier: 1.3-1.5 for a bold Discord-like line.
- `**spec` overrides any species field, e.g. `hair="bob"`, `hair_color="#2E2A33"`,
  `outfit="#B9A2F5"`, `shoes="#5B4A44"`, `iris="#3A6EA5"`, `fill="#F2C9A5"` (skin),
  `button_nose="#F472B6"` (small coloured nose without a muzzle - bunny, cat, mouse),
  `eye_color="#1F1235"`, `blush="#F472B6"` (brand colours for a mascot's face).
- Brand mascot: start from the nearest kind and pass its exact colours, e.g. a
  white bunny with a purple bow on top:
  `Character(s, "bunny", color="#FFFFFF", inner="#F9B4D0", shade_color="#E4DDF4",
  line="#3B2A58", button_nose="#F472B6", eye_color="#1F1235").wear("bow", "#A855F7", side="c")`.

| kind | look | extras |
|---|---|---|
| bear, polar | round ears with pink inner | nub tail |
| cat | pointed ears, forehead stripes | long tail that ripples (`tail_wag`) |
| bunny | long ears (pivot at base) | puff tail |
| dog | floppy ears in front, muzzle + nose | wagging tail |
| panda | black ears, eye patches, limbs | |
| fox | tall ears, white face mask + belly | bushy tail with white tip |
| pig | small ears, snout (mouth moves down) | curly tail |
| mouse | big round ears | thin tail |
| chick | feather tuft, wings for arms, beak mouth (opens on open expressions) | |
| blob | plain mochi | |
| frog | eye bumps | |
| boy, girl | skin, hair, sparkle eyes, shirt, sleeves + hands, shoes | anime hair shine |
| baby | big head, tiny onesie body, bigger eyes, one curl of hair (`hair="tuft"`) | best with `body="sit"` |
| man, woman | adult: taller torso, long arms, legs + shoes when standing (`pants`), woman wears a kurti / dress (`dress=True`) | size 140-170 for one standing adult |
| robot | squircle metal head, face screen (`screen`), bolt ears, antenna (`ch.antenna`, swings on hops), chest light (`led`) | no hair, no tail |

Humans take `age="kid" | "baby" | "adult"` (set by the kind; pass it to mix, e.g. a "girl" with
`age="adult"`), skin from `chibi.SKIN` (`fair light wheat tan brown deep`), `hair=` one of
`short spiky long bob bun ponytail braid curly side tuft none`, `hair_color`, `tie` (ponytail /
braid band), and extras: `beard="mustache" | "stubble" | "both"`, `bindi="#E2384F"`,
`earrings="#FFC93C"`. Example: `Character(s, "woman", size=150, fill=chibi.SKIN["tan"],
hair="braid", bindi="#E2384F", earrings="#FFC93C", outfit="#2EC4B6")`.

### The rig (every part is a Group, pivot at its joint)

| attribute | pivot | use for |
|---|---|---|
| `root` | ground point | travel, jumps, whole-body tremble |
| `squash` | ground point | squash & stretch, lean (rotation), bob |
| `body` | bottom of body | breathing |
| `head` (+ `head_back`, same transform) | neck | tilt, nod, shake |
| `ear_l`, `ear_r` | ear base | flop, wiggle |
| `arm_l`, `arm_r` | shoulder | poses (rotation), stretch (scale y) |
| `foot_l`, `foot_r` | hip | steps |
| `tail` | tail base | wag (`tail_wag`) |
| `face` | face centre | `kawaii.Face`: expressions, blink, look |
| `head_fx` | head centre | effects riding the head (tears, marks, blush) |
| `fx` | head centre | effects following the body (hearts, Zzz, steam, falling tears) |

Anchors (rest positions, canvas px): `ch.at(name)` for `eye_l eye_r mouth cheek_l
cheek_r head_top forehead head_side_l head_side_r corner_l corner_r beside_l
beside_r above chest ground head hand_l hand_r shoulder_l shoulder_r`.
`ch.top` = highest point, `ch.headroom()` = how far it can rise.

### Actions (fill [t0, t1], return to rest at t1 - loop-safe)

| call | what happens |
|---|---|
| `idle(t0, t1)` | breathing, slow head sway, tail, blinks |
| `wave(t0, t1, side="r")` | paw up (back_out), sine wave, head tilts toward it, lowers |
| `hop(t0, t1, hops=1, height=None, arms="yay")` | crouch, stretch, airtime arms, land squash, ear flop, shadow; height auto-limited to the headroom |
| `laugh(t0, t1, tears=False)` | laugh beats with squash, head back, paws on belly |
| `cry(t0, t1, style="fountain" or "stream", cover=False)` | squeezed eyes + wail, tear fountains / rivers, sobbing |
| `angry(t0, t1, expression="angry" or "furious", mark=True, steam=True, mark_color, steam_color)` | vein mark pops in and throbs, tremble, fists, inked steam puffs (mark and steam only inside [t0, t1]) |
| `flush(t_in, t_full, t_out, t_gone, color, amount=80, direction="up", reach=0.7)` | colour fills the face like a thermometer (soft gradient edge): red rising from the chin with anger, pink up to the cheeks when shy (`reach=0.42`), pale blue draining from the top in shock (`direction="down"`). Under the outline and face, so it never hides the expression. Pair with `angry` / `peek` / `shock` |
| `love(t0, t1, hearts=3, pose="cheeks")` | heart eyes, hearts rising, sway (`pose=None` keeps the arms free) |
| `shy(t0, t1)` | paws to cheeks, sway, blush lines |
| `nervous(t0, t1, expression="worried", sweat_color, first_gap=40, last_gap=14)` | the 😅: wobbly smile, eyes darting left / right, fidgeting paws, tremble, a big anime sweat drop that grows and slides, sweat beads running down both sides faster and faster |
| `shock(t0, t1)` | jolt up, arms out, shock lines, gloom, frozen tremble |
| `sleep(t0, t1, color)` | deep slow breaths, drooping head, inked Zzz |
| `doze(t0, t1, bubble=True, zzz_color, bubble_color)` | nodding off, anime style: head droops... snaps awake (ears flop)... droops again, falls asleep with a snot bubble that swells with each breath, POP - startled awake = frame 0 (loops). Fill the whole loop with it |
| `dance(t0, t1, beat=30)` | sway on the beat, alternating arms, bobs |
| `nod(t0, t1)` / `no(t0, t1)` | yes / no head |
| `clap(t0, t1, every=10)` | paws meet in front |
| `think(t0, t1, mark="?", mark_color)` | paw to chin, head tilt, bobbing inked ? (add more `parts.mark(..., outline=line)` popping in later for "very confused") |
| `shed_tears(times, side="r", color, puddle=True)` | a few single tears at those frames (sad, touched): well up, roll down the cheek, drip, splash, small puddle. The crescendo version is `cry(style="drops")` |
| `set_pose(name)` | hold one arm pose for the WHOLE sticker (no transition, loop-safe) - chin-on-paw, arms crossed. `pose(0, ...)` would pop from rest at the loop seam |
| `cry(t0, t1, style="drops", first_gap=46, last_gap=11, puddle=True)` | the story cry: eyes well up (sad), ONE tear rolls down the cheek, drips off and falls with gravity (stretches), splashes (droplets + ring), puddle grows; gaps shrink so tears come faster and faster while the sobbing builds (sob -> wail), then a sniff and the puddle soaks away for the loop |

### Framing and story actions (use the canvas edges, chain into beats)

| call | what it does |
|---|---|
| `peek(t0, t1, side="l", wall=None, tilt=14, expression="joy", shy="neutral", wave=True, hiding=0.4, shown=0.78, paws=None)` | hides behind the side edge with one eye showing, leans out (rotation about the feet), waves with the inner paw (or holds `paws="cheeks"` for a shy peek), ducks back. `wall="#FFD24D"` draws a wall / door-frame slab in front at that edge. Put `ground` near that edge (x ~ 150 on the left). Marks the cut edges in `s.crop` |
| `enter(t0, t1, frm="l", hops=2)` / `exit(t0, t1, to="r", hops=2)` | hop in from / off the canvas edge (`l`, `r`, `b`) to / from the ground spot |
| `dance_around(t0, t1, spots=None, height=None, spin=True)` | hops from spot to spot (ground points) - lean into each hop, arms swap up, one twirl, shadow shrinks in the air. Default spots: centre -> left -> back -> right -> centre (+-0.48 x size); pass your own to fit the frame |
| `lie_down(t, frames=20, side="r")` | flops onto one side (head to the right for `r`) with a bounce, stays down |
| `nap(t0, t1)` | after `lie_down`: slow breaths, Zzz rising straight up from the head |
| `get_up(t, frames=16, expression="happy")` | back to the standing pose - end a story loop with it |

Feelings with a beat (each is one line or two): sad = ears flopped down + `kawaii.rain_cloud` over the head +
`shed_tears([30, 104])`; angry = pout, `flush(..., "#FF5A5A")` rising, `angry(expression="furious")`;
shy = `peek(..., shy="shy", wave=False, paws="cheeks")` + pink `flush(reach=0.42)`;
shocked = `shock()` + pale `flush(direction="down")` + two inked "!"; bored = `set_pose("think")`,
a sigh `puff`, `parts.tumbleweed` rolled past BEHIND her with `motion.roll`; sleepy = nightcap +
`doze()`; lol = `laugh(tears=True)` -> `lie_down` -> laugh on the floor kicking -> `get_up`.

A story in one loop (`examples/bear_sup.py`):
```python
s.diecut(8)
bear.dance_around(0, 84)                      # beat 1: dance all around
t = bear.lie_down(84, 20)                     # beat 2: flop down
bear.nap(t, 168)                              # beat 3: sleep while "SUP?" pops in
bear.get_up(166, 14, expression="joy")        # back to frame 0
```
Peek (`examples/hamster_peek.py`): `ch = Character(s, "mouse", ground=(150, 474), ...)`
then `ch.peek(0, s.end, side="l", wall="#FFD24D")`.

A bust shot cut by the bottom edge: put the ground below the canvas (e.g.
`ground=(256, 600)`, `body="sit"`) and `s.crop.add("bottom")`.

Sequence several in one loop: `ch.hop(0, 50); ch.wave(50, 120)`. Every action
writes keys only inside its range and ends at rest, so they chain.

### Expressions and poses

`ch.expression(t, name)` switches instantly (cartoon cut, hold keys). Presets
(`kawaii.EXPRESSIONS`): neutral calm happy content joy laugh excited starstruck
love kiss shy wink smug cool sad cry sob worried angry furious pout shock
surprised scared sleepy bored dizzy dead bleh yummy eating cat meow.
Custom: `ch.face.add("mine", eyes="teary", mouth="w", brows="worried", cheeks="both")`.
Blink: `ch.blink([30, 95])` or `ch.auto_blink(t0, t1)` (heart / star / closed eyes skip it).
Glance: `ch.face.look(t, dx, dy)`.

`ch.pose(t, name, frames=10)` moves both arms (back_out arrival);
`ch.arm(t, "l"|"r", outward_deg, length=1.0)` one arm; `ch.hold_pose(t0, t1, name)`
goes in and comes back. Outward angle: 0 down, 90 out to the side, 180 straight
up, >180 up and across to the face, <0 across the body. Named (`chibi.POSES`):
rest down wave hi yay up cheeks cover mouth hug hold clap think point shrug fists open heart.

### Accessories and props

`ch.wear(kind, color=None, side="r")`: bow, flower, crown, party_hat, nightcap,
sunglasses, glasses, headband - all move with the head. Bow and flower take
`side="l"`, `"r"` or `"c"` (top centre, between the ears).
`ch.hold(kind, size=None, color=None, label=None)`: heart, gift, cup, star, phone
are held in front with the paws over them; sign, balloon, flower are held up
beside the body in the right paw. `label` writes text on a sign.
Props alone: `chibi.draw_prop(parent, kind, center, size, color, line, label)`.

### Two or more characters

- Build order is z-order: the later one is in front. To hug, build the hugged
  one first and rotate the hugger's near arm over them (`boy.arm_l.rotation.set(74)`).
- Lean with `squash.rotation` (pivot at the feet), tilt heads toward each other.
- Size 190-220 each; keep 140-170 px between grounds so both faces show.
- Desynchronise: different blink times, phase-shifted sways (`phase=`).

## 2. Faces on anything (`kawaii`)

```python
face = kawaii.Face(head_group, center=(256, 280), size=300)   # size = head width
face.add("happy"); face.add("cry")
face.set(0, "happy").set(60, "cry").set(110, "happy")
face.blink([20, 90])
```
Layout options: `spacing`, `eye_size`, `mouth_dy`, `mouth_w`, `cheek_dx`, `cheek_dy`,
`eye_map` (e.g. dot->sparkle for anime eyes), `mouth_fn` (e.g. `kawaii.beak_mouth()`).

Parts: `kawaii.eye(parent, c, size, style, side)` - dot bead wide sparkle happy
closed squeeze teary angry flat half heart star spiral shock x sleepy;
`kawaii.eyes(parent, left, right, size, style or (l, r))`;
`kawaii.mouth(parent, c, width, style)` - w smile grin open laugh o scream wail
frown wavy flat pout kiss smirk tongue teeth triangle cat_open drool nom;
`kawaii.cheek(parent, c, width, "soft"|"lines"|"both"|"dot")`;
`kawaii.brow(parent, c, width, "angry"|"sad"|"worried"|"raised"|"flat", side)`.

Emotion marks (manpu): `anger_mark`, `sweat_drop`, `tear_stream` (ripples with
t0/t1), `tear_fountain`, `gloom`, `shock_lines`, `motion_lines`, `sparkle4`.
Pulse marks with `motion.heartbeat`, pop them with `motion.pop_in`.

Shapes inside shapes without masks: `kawaii.clip_below(path, curve)` /
`clip_above(path, curve)` keep the part of a closed shape below / above
`y = curve(x)` and follow the curve (water lines, eyelids, tongues, hair bangs,
face masks).

## 3. Pro line work for custom art (`ink`)

- `toon(parent, path, fill, line=LINE, weight=(thin, thick), shade=depth, shade_color=None,
  gloss=False, light=-135, name, pivot)` -> Group: weighted outline (thin on the
  lit top-left, thick on the shadow side), fill (colour or Gradient), cel-shade
  crescent inside the shadow side. Weight for a part of size S: `(S*0.017, S*0.034)`;
  small parts `(2.5, 5)`. Shade depth ~ 7 % of the size.
- `brush(parent, points, color, width, taper=(0.3, 0.3), smooth=True)` - tapered
  ink stroke through points (mouths, brows, hair strands, marks, motion lines).
  `smooth=False` keeps sharp corners (> <, zigzags). `brush_path(...)` returns the
  Path (same `samples` -> same vertex count, so it morphs).
- Shapes: `mochi_path(cx, cy, w, h, bottom, flat, n)` (kawaii heads / bodies / buns),
  `squircle_path(cx, cy, w, h, n)`, `rounded_polygon_path(points, radius)` (ears,
  hats, signs, bows), plus `geometry` (ellipse, heart, star, drop, smooth_path).
- `outline_path`, `shade_path`, `sample` are the pieces `toon` is made of.
- `color.multiply(c, "#E4DAF2")` - the shade tone that suits every fill (white:
  use `#EDE6F2`); `color.tint(c, a)` for highlights.

Style checklist for custom parts: warm dark line (`kawaii.LINE`), rounded
corners everywhere, the same light direction for every part, inner details
(paw pads, inner ears, stripes) without outline in a slightly darker/pinker tone,
highlights as white ellipses at 70-85 % opacity, never a black fill larger than
an eye.

## 4. Budget

Each character is ~40-70 shapes, 10-20 KB as .tgs. Two characters + text ~27 KB.
Tear drops are pooled (a few shapes however many tears): crying ~23 KB.
Keep under 64 KB; if the report warns about vertices, lower `samples` on big
`toon` parts, use fewer particles, or ripple with `steps=6`.
