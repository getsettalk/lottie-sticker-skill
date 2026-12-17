# 40 sticker recipes

Each line: the idea, then how to build it with stickerkit. Frames at 60 fps.
Rig names follow the template: `travel > squash > body > face > eye_l, eye_r,
mouth`, plus `arm`/`hand` groups pivoted at the shoulder/wrist. Combine freely;
keep one focal action per sticker. Swap expressions with `hold` opacity keys
(two mouth groups, one visible at a time), timed on a squash so the cut hides.

> Most rows have a one-call `chibi.Character` action (see characters.md): wave, hop, laugh, cry, angry,
> love, shy, shock, sleep, dance, nod, no, clap, think. Use the recipes below to go beyond them.

| # | Sticker | Build it |
|---|---|---|
| 1 | Hi / wave | `pop_in(char, 0)`, then `wave(arm, t, cycles=3, raise_angle=-120, lag_node=hand)`, head tilt 6-8 deg toward the wave, blink in the hold, smile -> grin swap |
| 2 | Love | `heartbeat` on a big heart or heart eyes (`eye(style="heart")` pulsing 100 -> 115), `sway(body, 0, L, 5, 60)`, `particles.rise` 3 small hearts, blush opacity 40 <-> 70 |
| 3 | LOL | `eye(style="happy")`, `mouth("grin")`, `laugh` x4-5 per beat, tilt back 7 deg, tears thrown on `rise`/`fall` arcs from the eye corners (`Character.laugh(tears=True)`, examples/panda_laugh.py) |
| 4 | Sob | mouth wail (`grin` scaled sy 120), two tear streams = 3-4 `parts.tear` per side looping down the cheeks every 20 f, shoulders `tremble(amp=2, period=6)` |
| 5 | Sad | slow 20 f droop (head -10 deg, squash sy 96), `eye(style="sad")`, one tear forms (scale 0 -> 100) and falls with `fall`, long blink 7/5/10 |
| 6 | Angry | squash + colour shift to red over 20 f (`shape.fill.key`), `eye(style="angry", side=)`, `brow` V-shape, `parts.puff` steam popping from the head (`pop_in` / `pop_out`), stomp: `squash` with 2 f snap |
| 7 | Shock | 6 f anticipation shrink (`back_in`), stretch to 120 % fast, `eye(style="wide")`, `parts.mark("!")` pops above with `pop_in`, `tremble` settle |
| 8 | Thinking | hand at chin, eyes shift up-left (position keys 8-10 px), three dots `pop_in` every 12 f, slow head tilt |
| 9 | Confused | head tilt 15 deg, `mark("?")` pops and wobbles (`sway` 8 deg, 30 f), one `eye(style="spiral")` |
| 10 | Thumbs up | arm rises with `back_out`, sparkle at the thumb (`pop_in` then `pop_out`), wink at the peak (one `blink`) |
| 11 | Clap | hands meet every 10-12 f (rotation keys), 2 f squash on contact, `impact_lines` flash (opacity hold keys), body bounces in sync |
| 12 | Party | `jump`, `particles.burst` 10-16 confetti with `gravity`, `particles.fall` background confetti, popper recoil with `spring_to` (`Character.hop` + burst, examples/chick_party.py) |
| 13 | Dance | body `sway` 10 deg on a 30 f beat, arms `sway` with phase 15 f (half cycle apart), head `follow` 5 f later |
| 14 | Good night | yawn stretch, closed eyes, `breathe` period 90 over 3 s, `particles.rise` Zzz, night-cap tip `chain_sway` (`Character.sleep` + `wear("nightcap")`, examples/dog_sleep.py) |
| 15 | Good morning | arms-up stretch to sy 120 with a hold, sun `float_idle` behind, `eye(style="star")` sparkle |
| 16 | Kiss | pucker anticipation (`mouth("o")` scale 80), heart shoots out on an arc (nested x/y groups with `rise`/`fall`), blush flash |
| 17 | Hug | arms wrap on an arc (rotation from the shoulders), body squeeze sx 92, hearts `pop_in`, `eye(style="happy")` |
| 18 | Shy | paws over the face, eyes peek (slide 10 px), blush pulse 30-50 % opacity |
| 19 | Wink | one eye `blink(close=4, hold=3, open_=6)`, head-tilt flick 6 deg with `back_out`, star twinkle |
| 20 | Cool | sunglasses drop in with `fall` and a 2 f squash bounce, smug `nod`, glint = white parallelogram sliding across the lens (keep it inside the lens shape - no masks) |
| 21 | Facepalm | hand slaps the face (3 f impact squash), slow drag down, sigh `parts.puff` |
| 22 | Shrug | shoulders up 12 f with overshoot, palms out, brows up, half-lidded eyes |
| 23 | Nervous | sweat drop (`parts.tear`, small) slides down the temple, stiff smile, `tremble(amp=1.5, period=6)` |
| 24 | Scared | body shrinks to 90 %, `tremble(axis="x", amp=3, period=4)`, tiny pupils (`eye(style="dot")`), `mouth("teeth")` |
| 25 | Bored | half-lids, cheek on hand, slow sigh (sy 97 -> 101), occasional fly-by particle |
| 26 | Yum | chew cycle 12 f (jaw +-6 deg), cheek bulge (scale), tongue lick at the end (`mouth("tongue")`), sparkles |
| 27 | Coffee | sip tilt 10 deg, steam = 2-3 `ribbon_path` wisps with `ripple` + fade, eyes open wider after the sip |
| 28 | Thank you | bow from the hip pivot 25 deg with a 12 f hold, sparkles, rise with `spring_to` |
| 29 | Please | clasped paws, big wet eyes (shine scale 130 %), plead bob 4 px on a 20 f cycle |
| 30 | No | `shake` 12 -> -10 -> 6 -> 0, arms cross into an X with a snap, red X `pop_in` |
| 31 | Yes | two deep `nod`s with overshoot, check mark draws on (`shape.add_trim()` + trim end 0 -> 100) |
| 32 | Mind blown | head-top pops off on an arc, smoke ring (`ellipse` stroke scaling up + fading), dizzy settle with `particles.orbit` stars |
| 33 | Hype / fire | flame = path morphs between 3 `smooth_path` flame shapes on a 6-8 f cycle (or `ripple` on a tapered `ribbon_path` pointing up), fist pump, body `tremble` |
| 34 | Sick | green tint (fill key), thermometer bob, droopy lids, slow wobble, sneeze burst (`particles.burst` puffs) |
| 35 | Peek | pops up from the bottom edge with `back_out` (stays inside the canvas), looks left/right with 3-4 f eye darts, ducks back |
| 36 | Hurry / late | 20 f run cycle (legs rotate +-30 deg, opposite phase), body lean 10 deg, sweat drops and dust `puff`s trail |
| 37 | Working | typing hands alternating on 6 f, screen glow pulse (opacity), head `nod` every 60 f |
| 38 | Rich | coins `particles.fall` with a bounce settle, `$` eyes pulse, smug shimmy (`sway` 4 deg, 20 f) |
| 39 | Gift | box shakes with anticipation, lid pops off on an arc, heart or star `pop_in` rises out |
| 40 | Fainted | X eyes (two crossed `line`s), sways and falls back with `fall`, squash bounce, stars `orbit` the head (linear) |

## Patterns used above

**Swap an expression instantly** (no cross-fade - it looks like a ghost):
```python
smile.opacity.key(0, 100, "hold").key(60, 0, "hold").key(150, 100, "hold")
grin.opacity.key(0, 0, "hold").key(60, 100, "hold").key(150, 0, "hold")
```

**Something appears and disappears inside the loop** (always invisible at 0 and L):
```python
sp.scale.key(0, [0, 0], "hold").key(t, [0, 0], "back_out").key(t + 10, [100, 100], "smooth")
sp.scale.key(t + 18, [100, 100], "soft_in").key(t + 24, [0, 0], "hold")
```

**Throw on a gravity arc** (straight x, parabolic y, one group):
```python
p.position.key(t, [x0, y0], "rise").key(t + 12, [x0 + dx/2, y0 - h], "fall").key(t + 28, [x0 + dx, y0 + 60], "hold")
```

**Draw-on line** (check marks, motion lines, signatures):
```python
shape = g.path("M180,260 L240,320 L340,200", stroke=Stroke("#2BB673", 22))
tr = shape.add_trim(0, 0)
tr.end.key(10, 0, "out").key(30, 100)
```

**Colour change** (angry red, sick green): `body_shape.fill.key(0, "#FFD45C").key(20, "#FF6B5C")`
(only solid fills animate colour; keep gradient bodies static and fade a red
copy on top with `opacity` instead).

**Look around** (eye darts): move the pupils group 8-12 px in 3-4 f with `out`,
hold 10-20 f, dart back.

**Wave travelling down a soft part** (tail, hair, scarf, tentacle):
nest 3-5 groups, each pivoted at its base, then `chain_sway(links, 0, L, angle, period, lag=6)`.

**Cloth / flag / flame / water** ("lahrana"): `motion.ripple(shape, 0, L, make_path)`
with `flag_path` or `ribbon_path`; any function of phase that keeps the same
vertex count works.

## Staging recipes (feel, not just pose)

| idea | calls |
|---|---|
| Peek from the side, wave, hide | `ch.peek(0, s.end, side="l", wall="#FFD24D")` (ground x ~150) |
| Hop in to say hi | `ch.enter(0, 50, frm="l"); ch.wave(50, s.end - 10)` (+ exit or a fade at the end) |
| Dance all around, flop, nap, "SUP?" | `dance_around(0, 84)`, `lie_down(84, 20)`, `nap(104, 168)`, `get_up(166, 14)` + lettering at 112 |
| Tears one by one, then more and more | `ch.cry(0, s.end, style="drops")` |
| Bust shot from the bottom edge | `ground=(256, 600)`, `s.crop.add("bottom")`, then `wave` / `laugh` |
| Run in to hug a friend | friend idles; `ch.enter(0, 40, frm="r")`, then `hold_pose(40, end-12, "hug")` + hearts |
