---
name: lottie-sticker
description: Create professional Telegram/LINE/Discord-quality animated stickers and animated emoji as Lottie JSON, Telegram .tgs, dotLottie, WhatsApp WebP and Discord APNG, from a text description or a reference image. Use when the user wants an animated sticker or a sticker pack for themselves or a company / app / community mascot, animated emoji, a Lottie or TGS file, a cute kawaii / chibi character (animals, kids, baby, adult man or woman, robot, couple) acting out an emotion (hi, love, cry, laugh, angry, shy, sleepy, party, hug), sticker lettering, or a mascot, logo or picture brought to life. Ships a zero-dependency Python kit - rigged chibi characters with rubber-hose arms and 30+ expressions, story actions (peek from the edge, dance around, lie down and nap, tears that fall drop by drop), pro ink line work, die-cut borders, bubble lettering, physics motion - plus a validator and previews on chat colours.
license: MIT
compatibility: Python 3.8+ with no required packages. Optional for previews and visual QA - pip install rlottie-python pillow.
metadata:
  version: "0.3.0"
---

# Lottie Sticker

Build stickers the way a pro sticker artist and animator would: plan beats, draw
kawaii character art with hand-inked lines, rig it with pivots, animate with
physical easing, then render, look, and fix until it reads well at chat size.
One sticker is one short Python script that uses the bundled `stickerkit`
library (pure Python, no dependencies). The bar is a sticker pack people would
pay for - not clip art.

Output plays everywhere Lottie plays: Telegram (.tgs), apps and websites
(lottie-web, Android / iOS / Flutter / React Native lottie libraries), dotLottie
players (ThorVG); plus rendered WebP for WhatsApp and 320 px APNG for Discord.
The default validator profile enforces the strictest target (Telegram +
rlottie), so a file that passes works on all of them. Making a pack for a
company, app or community (own mascot, own colours): read
`references/brand-packs.md` first.

## Setup (once)

```bash
python3 --version                                # 3.8+
pip install rlottie-python pillow                # optional but strongly recommended
```
`scripts/` holds the library. Scripts add it to `sys.path` (the template does this).
Without the optional packages you still get .json/.tgs/.lottie/.html and the
structural validator; you lose PNG/GIF previews and the visual checks, so tell
the user and open the `.html` preview instead.

CLI (run from `scripts/`, or with `PYTHONPATH=<skill>/scripts`):
```bash
python -m stickerkit new my_sticker -o work/        # start from the template
python -m stickerkit validate out/x.tgs             # Telegram rules + visual QA
python -m stickerkit render out/x.json --onion      # sheet + gif (+ onion skin)
python -m stickerkit convert out/x.json --to tgs    # json | tgs | lottie | thumb | html
python -m stickerkit palette ref.png                # colours of a reference image
python -m stickerkit grid ref.png                   # reference on a 512 grid
python -m stickerkit compare out/x.json ref.png     # reference | render | overlay
```

## Workflow - follow every step

1. **Brief -> plan.** Write a short plan at the top of the script before any code:
   idea in one line, the emotion it sells, beats with frame numbers, the cast
   (species / colours / accessories / props), any lettering. Default 2 s (120 f);
   2.5-3 s for calm loops or text; never more than 3 s.
   Use the hold -> anticipation -> action -> settle -> return-to-frame-0 shape.
2. **Art - pick the highest level that fits:**
   - **Characters: `chibi.Character`** - 12 animals (bear, polar, cat, bunny, dog,
     panda, fox, pig, mouse, chick, blob, frog) + `boy` / `girl` (hair short |
     spiky | long | bob | bun, any colours, outfit), body stand | sit | head,
     `wear()` accessories, `hold()` props. Already in the pro style. Read
     `references/characters.md`.
   - **Anything else** (new species, objects, props, scenes): draw it with the
     pro primitives - `ink.toon()` (weighted outline + fill + cel shade),
     `ink.brush()` (tapered ink lines), `mochi_path` / `squircle_path` /
     `rounded_polygon_path` shapes, `kawaii.Face` for faces, `kawaii` emotion
     marks. Never plain uniform strokes around plain ellipses.
   - **SVG** you write or get: `svg.load()` (one `<g id>` per moving part).
   - **From a user image:** follow `references/image-to-sticker.md`.
   - **Text:** `lettering.text()` (bubble / marker / outline / plain), as shapes.
3. **Rig.** Characters come rigged (root > squash > body / head > face, arms at
   shoulders, ears, tail). For custom art nest groups by what moves together,
   pivots at the joints; one kind of motion per group channel.
4. **Animate - stage it, don't just pose it.** Character actions fill a whole
   loop in one call: `idle wave hop laugh cry angry love shy shock sleep dance
   nod no clap think`. Story / framing actions chain into beats: `peek` (from a
   side edge or behind a wall), `enter` / `exit` (hop in / off the canvas),
   `dance_around` (hop all over the frame), `lie_down` + `nap` + `get_up`,
   `cry(style="drops")` (tears one by one, then more and more, splash +
   puddle), `doze` (nod off, snot bubble, pop), `nervous` (sweat runs faster),
   `flush` (face fills red / pink / pale like a thermometer). Give every
   feeling a gag: a rain cloud over the sad one, a tumbleweed past the bored
   one. Arms are bendy rubber hoses that lag and whip on their own.
   Combine with `expression()`, `pose()`, `motion` presets, particles,
   lettering on a beat. Numbers: `references/animation-principles.md`.
   Ideas per emotion: `references/motion-recipes.md`.
5. **Save and review - minimum two passes.** `s.save(...)` writes the files,
   prints the QA report, a contact sheet (`.sheet.png`, includes the 100 px
   chat-size row on light + dark + any `s.backgrounds` colours) and a GIF.
   LOOK at the sheet. Fix every ERROR
   and WARNING; then judge it with `references/qa-checklist.md` and the quality
   bar below. Iterate until a stranger would believe it is from a paid pack.
6. **Deliver.** Give the paths (.tgs for Telegram, .json for apps/web, .lottie
   for dotLottie, .html to preview in any browser), the duration/size from the
   report, and one line on what happens. Offer variations.

## The quality bar (pro vs beginner)

Pro sticker art (LINE / Telegram / WhatsApp packs) looks like this - match it:
- **Line:** warm dark brown ink (`kawaii.LINE` #4A3426), never pure black;
  weighted - thin on the lit top-left, heavier on the shadow side (`toon`);
  tapered brush ends on mouths, brows, closed eyes, marks (`brush`).
- **Shapes:** soft, squashy, organic (mochi heads, squircles, rounded corners).
  Big head (55-65 % of the height), tiny body and limbs (chibi).
- **Face:** eyes LOW and wide apart, dark with 2 white shines; small mouth;
  soft gradient blush. Emotion through eye shape (^ ^, > <, teary, hearts...)
  plus manpu marks (vein, sweat drop, tear fountains, gloom lines, sparkles).
- **Colour:** soft pastel fills, one cel-shade tone (multiply-lavender, never
  grey), white highlights, 3-5 hues, accents in pink / red.
- **Acting:** one clear emotion, a pose that sells it (paws on cheeks for shy,
  fists for angry), squash & stretch, overlap, a moving hold, a seamless loop.
- **Staging:** the best stickers have a beat or a joke - they use the frame
  (peek in from the edge, hop in, bust cut at the bottom), travel (dance
  around), and tell a tiny story (dance -> flop -> nap -> "SUP?"). Physics you
  can feel: tears that drip and splash, hearts that rise, confetti that falls.
- **Readable on any chat:** die-cut white border (`s.diecut(8)`), dark line,
  and accents in a hue that contrasts with the app's own bubble colour (never
  the app's primary colour as the text fill).
- **Beginner tells to avoid:** uniform thick black outlines, perfect circles
  for everything, eyes centred high, huge plain mouth, flat fills with no shade,
  grey shadows, rainbow palettes, stiff linear motion, nothing on the face moving,
  a character standing dead centre doing one gesture with no beat.

## Sticker packs

Same character parameters (kind, size, colours, accessories) in every sticker -
keep them in one `CAST` dict / helper (see `examples/pack_fox.py`). For a brand
pack, put every colour in one theme dict or JSON (line, text, accents, each
character) and read it everywhere - never hex values inside a sticker - so a
rebrand is a rebuild, not a redraw. Vary the action, expression, prop, text and
staging. Full company / app workflow, legibility rules and per-platform export
(Telegram, WhatsApp, Discord, in-app Lottie): `references/brand-packs.md`.
One emoji per sticker (😊 hi, 😍 love, 😭 cry, 😂 laugh, 😡 angry, 😳 shy, 😴 sleep,
🎉 party, 🤗 hug, 👍 ok, 🙏 please, 😱 shock). Build and review each one; keep the
pack's line weight, palette and framing consistent. Telegram: 120 per set.

## Hard rules (the validator enforces these)

- Canvas 512 x 512, 60 fps, at most 180 frames (3 s), `.tgs` at most 64 KB
  (gzipped). The animation must loop: the value at the last frame equals frame 0.
- Nothing may leave the canvas by accident: keep a 16-24 px margin at the
  widest pose (squash widens by ~25 %, overshoot ~15 %). Particles appear and
  vanish inside it. A deliberate cut (peek from the side, bust at the bottom)
  is fine: name those edges in `s.crop` (`peek` / `enter` / `exit` do it) and
  keep the margin on the other edges.
- Vectors only. Never use: images, text layers, solids, masks, mattes, effects
  (blur, glow, drop shadow), expressions, 3-D, merge paths, star shapes, gradient
  strokes, repeaters, time stretch/remap, auto-orient, skew. `stickerkit` never
  emits these; the validator rejects files that contain them.
- Gradient fills (linear / radial) are fine. Fake blur and glow with radial
  gradients that fade to transparent (see `parts.shadow`).
- Text in a sticker = drawn shapes (outlined letters as paths), never a text layer.

## Craft rules (what separates premium from cheap)

- Never linear except constant spins. Pose-to-pose `smooth`, swings `sine`,
  arrivals `out`/`back_out`, gravity `rise`/`fall`, wind-ups `back_in`.
- Anticipation before every big move (10-16 f), overshoot + damped settle after
  it (springs: `spring_to`, damping 0.3-0.5), moving holds (never freeze).
- Squash and stretch preserve volume (sx*sy ~ 1) with the pivot at the contact.
- Overlap: parts lag their parent by 3-6 f per level, loose tips swing 1.2-1.5x
  more and keep moving 10-20 f after the body stops. Vary the delays.
- One focal action. Secondary motion at <= 1/3 of the main amplitude.
- Readable at 100 px: no feature under 12 px, outlines ~5-11 px (weighted),
  warm dark ink, 3-5 hues, light from the top-left.
- Every cyclic motion's period divides the loop length (120 f: 10, 12, 15, 20,
  24, 30, 40, 60; 180 f: 10, 12, 15, 18, 20, 30, 36, 45, 60, 90).

## stickerkit in 30 lines

```python
import sys; sys.path.insert(0, "<skill>/scripts")
from stickerkit import Sticker, chibi, kawaii, lettering, motion, particles, parts

s = Sticker("hi", seconds=2.5)                    # 512 x 512, 60 fps; s.end == 150 frames
s.diecut(8)                                       # white sticker border: reads on dark mode + bubbles
bear = chibi.Character(s, "polar", ground=(236, 482), size=290, body="sit", expression="happy")
bear.wear("bow", "#FF8FB1", side="l")
bear.wave(0, s.end)                               # raise paw, wave, head tilt, blinks, lower - loop-safe

hi = lettering.text(s, "Hi!", center=(392, 92), size=70, style="bubble", color="#FF8FB1")
lettering.pop_letters(hi, 8, stagger=5)
lettering.pop_out_letters(hi, until=s.end)       # gone again at the loop point -> seamless

spark = kawaii.sparkle4(s, (120, 120), 36, "#FFE07A", line=kawaii.LINE)
motion.pop_in(spark, 20); spark.opacity.key(60, 100, "smooth").key(70, 0, "hold")
s.save("out/hi", formats=("json", "tgs", "html", "sheet", "gif"))   # + QA report
```
Custom art in the same style:
```python
from stickerkit import ink, Gradient
from stickerkit.ink import toon, brush, mochi_path, rounded_polygon_path
g = s.group("cookie", pivot=(256, 300))
toon(g, mochi_path(256, 300, 220, 190), "#E9B572", kawaii.LINE, (5, 11), shade=18)   # line + fill + cel shade
face = kawaii.Face(g, (256, 305), 220); face.add("joy")                             # any of 33 expressions
brush(g, [(200, 250), (215, 240), (230, 252)], "#7A4A2A", 9)                       # tapered ink stroke
```
Keys by hand: `node.position/scale/rotation/opacity.key(frame, value, ease)`,
chainable; `shape.path.key(t, other_path)` morphs; `shape.fill.key(t, "#F00")`
animates colour. Full API: `references/api.md` and `references/characters.md`.

## When the user gives an image

Look at it closely first and describe what you see (shapes, colours, parts,
expression, style). If it is a cute animal or person, start from the nearest
`chibi.Character` and match colours / ears / hair / accessories; otherwise
rebuild it as layered vector art with `toon` / `brush` or an SVG - never embed
the bitmap (images are forbidden in stickers). Use `palette` for exact colours,
`grid` to read coordinates, and loop with `compare` until the overlay matches.
Then animate. Details: `references/image-to-sticker.md`.
Only recreate characters the user owns or has rights to; for well-known
brands/characters, offer an original character in a similar spirit instead.

## Common fixes

| Report says | Fix |
|---|---|
| `loop-seam` | something's value at the last frame differs from frame 0 - end every channel at its start value (presets that take t0/t1 already do) |
| `clipping` / `margin` | scale the art down or move it in; reduce jump height, burst distance, particle travel. If the cut is intended (peek, bust shot), add the edge to `s.crop` |
| text vanishes on the app's bubble | the text fill is the app's primary colour - pick a contrasting accent; add `s.backgrounds` to check |
| `pop` | a sudden jump between two frames; fine for a deliberate expression swap, otherwise add an in-between key |
| `static` | nothing moves - every sticker needs motion |
| `filesize` / `vertices` | fewer path keys (ripple `steps=6`), fewer particles, smaller `samples` in `toon`, shorter loop |
| `vertical-gradient` | already auto-fixed by `Gradient`; hand-written JSON needs end.x += 0.5 |

## References (read when needed)

- `references/characters.md` - chibi characters, poses, actions (incl. peek / dance_around / lie_down / tear drops), rubber-hose arms, expressions, accessories, props (START HERE)
- `references/brand-packs.md` - a pack for a company / app / community: mascot sheet, theme JSON, chat legibility, staging, export for Telegram / WhatsApp / Discord / in-app
- `references/lettering.md` - sticker text: styles, per-letter animation, fonts
- `references/animation-principles.md` - timing table, easing values, springs, squash, overlap, loops
- `references/motion-recipes.md` - 40 sticker ideas mapped to stickerkit calls
- `references/design-style.md` - shape language, outline, colour, expressions, readability
- `references/image-to-sticker.md` - reference image -> layered vector -> animation
- `references/api.md` - every stickerkit function and parameter
- `references/qa-checklist.md` - the review list to run before delivering
- `references/telegram-spec.md` - Telegram sticker / emoji / thumbnail rules with sources
- `references/renderer-compat.md` - what each Lottie player supports, rlottie quirks
- `examples/` - complete stickers: bear_hi, bunny_love, bear_cry, cat_cool, chick_party, dog_sleep,
  panda_laugh, fox_angry, couple_hug (two characters), hug_text (lettering), pack_fox (an 8-sticker
  pack sharing one CAST), hamster_peek (peek from behind a wall), bunny_tears (tears drop by drop),
  bear_sup (dance around -> nap -> "SUP?" story), flag_wave (ripple), cat_svg (SVG)
