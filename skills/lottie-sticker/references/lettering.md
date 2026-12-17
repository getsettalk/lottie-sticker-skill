# Sticker lettering

Telegram forbids Lottie text layers, so text in a sticker is drawn as shapes.
`stickerkit.lettering` ships a built-in rounded marker font (A-Z, a-z, 0-9,
punctuation, ♥ ★ ♪, `lettering.supported()` lists every glyph) and can also
draw the outlines of any .ttf / .otf font (`font=path`, needs `pip install fonttools`).

## One call

```python
from stickerkit import lettering
txt = lettering.text(s, "Hug Hug", center=(256, 90), size=64, style="bubble", color="#FF8FB1")
lettering.pop_letters(txt, 6, stagger=4)               # letters pop in one by one
lettering.wave_letters(txt, 30, s.end - 20, amp=5, period=40)
lettering.pop_out_letters(txt, until=s.end)            # gone exactly at the loop point
```

## Styles

| style | look | use for |
|---|---|---|
| `bubble` | colour letters, dark outline, thick white border | the classic pack look: Hi!, Hug Hug, Thanks!, OMG |
| `marker` | dark ink stroke + white border | HAHA, ZZZ, small captions over busy art |
| `outline` | ink stroke only | captions on a plain area, sound effects |
| `plain` | colour stroke only | soft, quiet text |

## `text()` parameters

- `center` - the whole drawn block (outline, border, descenders included) is
  centred here; `txt.bbox` is where it landed.
- `size` - cap height in px. Readable at 100 px chat size: >= 48 for one short
  word, 56-80 for a headline, 120-160 for a text-only sticker.
- `color`, `outline` (None = no outline), `border` (None = no white border),
  `accent` (colour of ♥ ★ ♪).
- `weight` - stroke thickness as a fraction of size (bubble .17, marker .15).
- `tracking` - letter spacing (+0.05 looser, -0.03 tighter).
- `jitter` - hand-made wobble 0..1+ (tilt and baseline bounce); deterministic.
- `arc` - bend lines along a circle in degrees: +40 smile, -40 rainbow arch over a head.
- `align`, `line_height` - multi-line text with `"\n"`.
- `depth` - 3-D drop under the letters (0.04 subtle, 0.07 chunky).
- `shine` - candy highlight line along the strokes (0..1).
- `max_width`, `max_height` - shrink until the block fits. Leave ~20 % for
  pop overshoot and wave travel: on the 512 canvas `max_width <= 400`.
- `font` - path to a font file to use instead of the built-in font.

The result is a `Lettering` (a Group, pivot = `center`): animate the whole word
with `txt.position / scale / rotation / opacity` or any motion preset.
`txt.letters` are `Letter` handles (position, scale, rotation, opacity, pivot
at the baseline centre) that work with every motion preset too
(`motion.pop_in(txt.letters[0], 10)`). `txt.lines` groups them per line.

## Letter animation (all return their end frame)

| call | effect |
|---|---|
| `pop_letters(txt, t0, stagger=3, frames=12, overshoot=1.25, spin=0, order="forward")` | each letter pops in from its baseline; order forward / reverse / center / random |
| `pop_out_letters(txt, t=None, stagger=2, frames=8, until=None)` | each letter shrinks away; `until=s.end` finishes exactly at the loop point |
| `wave_letters(txt, t0, t1, amp=6, period=60, phase_step=None, rock=0)` | a wave runs through the word; loop-safe over [t0, t1] |
| `bounce_letters(txt, t, stagger=3, height=0.25, frames=16, squash=0.12)` | one hop per letter with squash on landing |

Seamless loops with text: either the text is visible on frame 0 and its
channels return to rest at `s.end`, or it pops in at the start and pops out with
`until=s.end`, so both ends are an empty canvas.

## Placement with characters

- Put the word in the empty space above or beside the head
  (`ch.at("above")`, `ch.headroom()`), never over the face or hands.
- A character plus text: character size 250-290 and ground ~480, text size 56-72.
- Text only (`examples/hug_text.py`): two lines, `max_width=360`, small hearts
  or sparkles around it, a slow wave.
- Keep the text colour in the character's palette (pink accent + the same warm
  dark outline as the line art, `kawaii.LINE`).
