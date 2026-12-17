# From a reference image to an animated sticker

Stickers are vectors: a photo or PNG is never embedded (images are forbidden on
Telegram and blur when scaled). The job is to *redraw* the subject as clean,
layered vector art in sticker style, then animate it. You (the agent) do the
seeing and drawing; stickerkit gives you measuring and comparison tools.

Rights: recreate only what the user owns or may use (their own drawing, mascot,
photo, pet, logo). For famous characters or brands, explain the issue and offer
an original character "in the spirit of" it instead.

## 1. Look and describe (write this into the plan)

- Subject, pose, viewpoint, proportions (head : body, eye spacing).
- Parts that will move: head, ears, eyes, mouth, arms, hands, tail, hair, props.
- Shapes: break every part into circles / ellipses / rounded rects / blobs /
  simple paths. Note which overlap which (paint order, back to front).
- Colours: run `python -m stickerkit palette ref.png` and keep 3-5 hues; add a
  darker outline colour per hue (`shade`).
- Expression and personality - this decides the motion.
- What to simplify: textures, fur strands, small text, fine patterns become
  2-3 tone shading and one or two signature details.

## 2. Measure

`python -m stickerkit grid ref.png -o ref.grid.png` puts the image on the 512
canvas (aspect kept, centred) with gridlines every 32 px. Open it and read the
centres, sizes and key points of each shape in canvas units. Leave a 24 px
margin; if the subject fills the image, plan to scale it to ~400 px.

## 3. Draw - pick one route

**A. Layered SVG (best for complex outlines).** Write an SVG in a 512 x 512
viewBox, one `<g id="...">` per moving part, nested the way parts move:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs><radialGradient id="fur" cx="40%" cy="35%" r="70%">
    <stop offset="0" stop-color="#FFE0B8"/><stop offset="1" stop-color="#F2A65A"/></radialGradient></defs>
  <g id="tail">...</g>
  <g id="body">...</g>
  <g id="head">
    <g id="ear_l">...</g><g id="ear_r">...</g>
    <circle cx="256" cy="200" r="120" fill="url(#fur)" stroke="#8A4B12" stroke-width="12"/>
    <g id="eyes">...</g><g id="mouth">...</g>
  </g>
</svg>
```
Rules: paths/circles/ellipses/rects/polygons/lines only; solid or gradient
fills; round-cap strokes; no text, images, filters, masks, clip paths, patterns
(they are skipped with a warning). Then:
```python
art = svg.load(s, "cat.svg", fit="none")   # 'none': SVG units = canvas px; default 'content' auto-fits with a margin
head = art["head"]; head.set_pivot(*art.point(256, 320))    # pivot = neck, in SVG units
```
`art.ids` lists every id; `art.warnings` lists what was skipped.

**B. Shapes + parts (best for round, cute characters).** Build with
`ellipse/circle/rect/path` and `parts.eye/mouth/blush/...` straight from the
measurements. Faster to iterate and smaller files.

Mixing is fine: SVG for the body outline, `parts` for eyes and mouth.

## 4. Compare and iterate (do at least 2 rounds)

```bash
python -m stickerkit compare out/cat.json ref.png --frame 0
```
writes `reference | sticker | 50 % overlay`, both cropped to their subject and
fitted to the same box. Look at the overlay:
- double edges -> fix positions / sizes;
- colour mismatch -> adjust fills; contrast too low at 100 px -> thicken outline;
- missing signature detail -> add it; extra fuss -> remove it.
Stop when the overlay looks like one picture and the 100 px row in the contact
sheet is still recognisable.

## 5. Rig and animate

Set pivots at joints (neck, shoulders, tail base, feet). Pick motion that fits
the character's personality (bouncy blob vs calm cat vs energetic dog) from
`motion-recipes.md`, then the usual review loop (sheet + onion + QA report).

## Tips

- Photos of real pets/people: go for a caricature - bigger head, bigger eyes,
  simplified fur, 2-tone shading. Keep the 2-3 traits that make them *them*
  (ear shape, fur colour patch, glasses, hairstyle).
- Logos: keep exact colours and proportions; animate gently (pop-in, bounce,
  shine sweep inside the shape, wiggle). Don't distort brand marks unless asked.
- Line drawings / sketches: trace the main contour with `smooth_path` through
  8-20 points read from the grid; let the curve do the smoothing.
- If the reference has text, redraw it as shapes or drop it.
