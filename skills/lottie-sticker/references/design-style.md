# Sticker art direction

The look that reads as "premium sticker": chunky, soft, simple, high-contrast,
and readable when it is 100 px wide in a chat bubble.

**Default house style = pro kawaii (LINE / Telegram character packs):** warm
dark-brown weighted ink (`kawaii.LINE`, `ink.toon`), tapered brush details
(`ink.brush`), soft mochi shapes, big head + tiny body, eyes low and wide,
small mouth, soft blush, one multiply-lavender cel-shade tone, white shines.
`chibi.Character` and `kawaii.Face` already draw this way - use them, and use
`toon` / `brush` for anything custom. The rules below still apply; where they
differ (outline colour and width), the kawaii style wins: weighted 5-11 px
warm-brown lines instead of 10-14 px uniform strokes. Mascots / logos / emoji
-style stickers may use the chunky uniform outline described below.

## Shape language

- Circles, ellipses, rounded rectangles, soft blobs (`smooth_path`). No sharp
  corners unless the character needs them (then still round the stroke joins).
- Round caps and joins on every stroke (stickerkit's default).
- Head : body from 1:1 to 1.5:1. Big eyes set slightly below the face's midline,
  short limbs, a chunky silhouette that is recognisable as a solid black shape.
- At most ~3 essential details. Google's emoji team found that props and extra
  details hurt recognition at small sizes (Noto 3D).
- Puffy beats precise: slightly exaggerated proportions, slightly bulging outlines.

## Framing on the 512 canvas

- Character bounding box at rest: about 340-420 px.
- Keep 16-24 px clear at the most extreme pose (squash widens ~25 %, overshoot
  adds ~15 %, particles fly out). The validator flags < 12 px.
- Ground line around y = 430-450; shadow centred under the feet.
- Frame 0 is the poster: a clean, readable, centred key pose.

## Outline

- Either no outline (gradient/cel shading only) or a 10-14 px outer stroke
  (`stroke=(colour, 12)`), with 6-9 px inner detail lines (mouth, brows).
- Outline colour = a dark, saturated shade of the fill (deep brown for yellow,
  plum for pink, navy for blue) - `shade(fill, 0.55)` is a good start. Not #000.
- Stroke + fill on the same Shape draws the stroke centred on the edge; that is
  intended (it reads as a sticker cut line).
- Limbs drawn as strokes: draw the outline colour stroke first (wider), then the
  skin colour stroke on top (narrower) = an outlined noodle with one path each.

## Colour

- 3-5 hues per sticker; base saturation 60-85 %.
- Each colour in 2-3 tones of the same hue:
  shadow = -15-25 % lightness, shifted toward blue/purple (`shade`),
  highlight = +15-20 % lightness, shifted warm (`tint`).
- Light from the top-left everywhere: gradients light at the top
  (`Gradient.vertical(cx, top, bottom, tint(c), shade(c))`) or a radial gradient
  centred up-left; white gloss blob top-left at 55-90 % opacity (`parts.gloss`).
- Rim / core shadow: a crescent inside the silhouette on the lower-right at
  20-40 % opacity (`parts.crescent`). No masks - shading must be drawn inside.
- Blush: pink ellipses with a radial gradient fading out, 30-55 % (`parts.blush`).
- Must work on light AND dark chat backgrounds: the outline does this; without
  an outline make sure the edge colour contrasts with both white and #1C1F26.
  The contact sheet shows both - check them.
- Ready palettes: `color.PALETTES` (sunny, bunny, mint, berry, sky, night),
  each with skin / shadow / light / outline / accent / blush.

## Ground shadow

Ellipse ~60 % of the character's width and 10-12 % of that as height, radial
gradient black 20-25 % -> 0 (`parts.shadow`). During a jump scale it to 60-70 %
and fade a little; it never leaves the ground.

## Faces and expressions

Eyes carry most of the emotion; change only brows, eyes and mouth.

| Emotion | Eyes | Brows | Mouth | Extras |
|---|---|---|---|---|
| Joy | `happy` (^ ^) or big `round` with 2 shines | relaxed | `grin` / `tongue` | blush, sparkles |
| Love | `heart`, pulsing | relaxed | `smile` | blush, rising hearts |
| Sad | `sad` (droopy lid, set `side=`) with big wet shines | inner ends up | `frown` / `wobbly` | tear |
| Angry | `angry` (cut top, set `side=`), small pupils | V shape | `teeth` | red tint, steam `puff`s |
| Surprised | `wide` (white + small pupil) | high | `o` | `mark("!")` |
| Sleepy | `closed` | low | `o` small | Zzz, bubble |
| Smug | half-lids, one brow up | asymmetric | smirk (rotated `smile`) | sparkle |
| Dizzy | `spiral` | - | `wobbly` | `orbit` stars |

Minimum sizes at 512: features >= 16 px, pupils >= 24 px, gaps >= 10 px, lines
>= 8 px. Anything smaller vanishes at chat size (check the 100 px row).

## Text in stickers

Allowed only as drawn shapes. Write the word as SVG paths (outlined letters)
and `svg.load` it, or build letters from `rect`/`path`. Short words only (HI,
OK, LOL, 100), heavy rounded type, outlined like the character.
A text layer is forbidden by Telegram and unsupported by rlottie.

## Custom emoji (Telegram)

Animated custom emoji use the same 512 x 512 TGS format but are shown at
~20-24 px inside text. Design for that: one bold silhouette, 1-2 colours plus
outline, no particles that fly far, motion that reads tiny (a pulse, a wiggle,
a blink). Adaptive emoji (`needs_repainting`) are recoloured to the text colour:
draw them in pure white, single colour, and let Telegram tint them.

## Readable in every chat (light, dark, coloured bubbles)

- Die-cut border: `s.diecut(8)` - white band around the silhouettes; the
  classic sticker look and the fix for dark mode.
- Never use the host app's primary / bubble colour as a big sticker colour
  (text fill, large props). Pick accents from the complementary side of the
  wheel: warm yellow / orange / coral / teal on a violet or blue app.
- Lines deep and warm (or deep purple-black), never pure black, never mid-tone.
- Check with `s.backgrounds = [bubble_colour, app_background, ...]`.
