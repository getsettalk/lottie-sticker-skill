# stickerkit API reference

`import sys; sys.path.insert(0, "<skill>/scripts"); from stickerkit import *`
All coordinates are canvas pixels (0-512, y down). Angles in degrees, clockwise.
Scale in percent `[sx, sy]`. Opacity 0-100. Times in frames (60 per second).

## Characters, faces, ink, lettering

Falling tears for any art: `kawaii.tear_schedule(t0, t1, first_gap=46, last_gap=11,
accel=0.8)` -> spawn frames that get closer and closer; `kawaii.tear_drops(parent,
[eye_corner, cheek, drip_point], ground_y, spawns, size=26, color=TEAR,
puddle_parent=None, puddle_width=None, end=None, puddle=True)` - well up, roll, fall with
gravity + stretch, splash, growing puddle that soaks away before `end` (`puddle=False`
for sweat beads).

Weather over a head: `kawaii.rain_cloud(parent, center, width, t0, t1, rain_to, color,
line, drop_color, drops=9)` - a puffy grey cloud bobbing, short drops falling to
`rain_to` and splatting (loop-safe). `kawaii.cloud_path(cx, cy, w, h)` is the
cloud shape (union of round bumps on a flat bottom) for your own clouds.

The high-level kit has its own references:
- `references/characters.md` - `chibi` (Character, SPECIES, POSES, actions,
  `wear`, `hold`, `draw_prop`), `kawaii` (Face, EXPRESSIONS, eye / mouth / cheek /
  brow, emotion marks, `clip_below` / `clip_above`, `beak_mouth`), `ink` (`toon`,
  `brush`, `brush_path`, `outline_path`, `shade_path`, `mochi_path`,
  `squircle_path`, `rounded_polygon_path`, `sample`).
- `references/lettering.md` - `lettering.text`, `pop_letters`,
  `pop_out_letters`, `wave_letters`, `bounce_letters`, fonts.
- `color.multiply(c, m="#E4DAF2")` - multiply blend for cel-shade tones.

## Core (`stickerkit.core`)

### Sticker(name, seconds=2.0, fps=60, size=512, frames=None)
A Group that is the whole canvas. `s.end` = last frame (= loop point),
`s.sec(1.5)` -> frames, `s.center` -> (256, 256).
- `s.save(out_base, formats=("json","tgs"), check=True, preview=True, quiet=False)`
  formats: `json`, `tgs`, `lottie` (dotLottie), `thumb` (100 px set thumbnail),
  `html` (lottie-web preview), `gif`, `webp` (WhatsApp: 512 px, stepped down to
  <= 500 KB), `apng` (Discord: 320 px, <= 512 KB), `sheet`, `onion`. With the
  renderer installed `sheet` and `gif` are always added. Returns
  {format: path, "_report": report}.
- `s.diecut(width=10, color="#FFFFFF")` - die-cut sticker border: a band around
  every inked silhouette (toon outlines + noodle arms), behind everything,
  sharing the art's transforms so it moves with it. Built at export.
- `s.crop` - set of edges the art is MEANT to be cut by (`"left" "right" "top"
  "bottom"`); the validator then measures margins on the other edges only.
  `peek` / `enter` / `exit` add theirs automatically.
- `s.backgrounds = ["#7C3AED", ...]` - extra colours for the contact sheet's
  chat-size row (check the sticker on the app's own bubbles).
- `s.prepare()` - runs export-time hooks (noodle arm bending, die-cut); called by
  `to_lottie()`, so normally automatic. A Shape with `.silhouette = True` gets
  the die-cut band (set on `ink.toon` outlines).
- `s.to_lottie(precision=3, tgs=False)` -> dict, `s.to_json()` -> str.
- Each top-level child of the Sticker becomes one shape layer.

### Group(name, pivot)
- `g.group(name, pivot=None)` child group; pivot = joint / contact point.
- Drawing (each returns a Shape, painted back -> front in call order):
  `g.ellipse(center, size, fill, stroke, name, opacity, pivot)`,
  `g.circle(center, radius, ...)`, `g.rect(center, size, radius, ...)`,
  `g.path(Path | "svg path d" | [Path, ...], fill, stroke, name, opacity, pivot, fill_rule)`,
  `g.line(p0, p1, stroke)`.
  `fill`: colour (`"#RRGGBB"`, `"#RRGGBBAA"`, `"rgb()"`, name, tuple) or `Gradient`.
  `stroke`: `Stroke(...)`, `(colour, width)` or a colour (width 8).
  `opacity` here is the fill opacity. `fill_rule="evenodd"` makes holes.
- `g.add(node)`, `g.find(name)`, `g.walk()`, `g.children`.

### Node (Groups and Shapes)
Channels (`Prop`): `position`, `scale`, `rotation`, `opacity`, `skew` (avoid: rlottie ignores it).
- `set_pivot(x, y)` - anchor + position at a point (do this before animating).
- `offset(t, dx, dy, ease)`, `rotate(t, deg, ease)`, `scale_to(t, sx, sy=None, ease)`,
  `fade(t, opacity, ease)` - chainable key helpers.
- `show_between(start, end, fade_frames=0)` - visible only in [start, end).

### Shape
Handles to animate geometry: `.center`, `.size` (ellipse/rect), `.radius` (rect),
`.path` (path; keyframe other Paths to morph - vertex counts are matched),
`.fill` (solid colour Prop), `.fill_opacity`, `.stroke.width/.color/.opacity`,
`add_trim(start, end, offset)` -> Trim with `.start/.end/.offset` Props (0-100).
`bbox()` -> (x0, y0, x1, y1).

### Prop
`p.key(t, value, ease="smooth")` add/replace a key (the ease shapes the segment
that STARTS at this key), chainable. `p.set(v)` static value (drops keys).
`p.keys_from([(t, v), (t, v, ease)])`, `p.clear()`, `p.value_at(t)`, `p.first()`, `p.last()`.

### Gradient
`Gradient.vertical(cx, top, bottom, c_top, c_bottom)`,
`Gradient.linear(start, end, [(offset, colour), ...])`,
`Gradient.radial(center, edge_point, stops, highlight=0, angle=0)`.
Colours with alpha make soft fades (glows, shadows, blush).

### Stroke(color, width=8, cap="round", join="round", opacity=100)
cap: round | butt | square. join: round | miter | bevel.

## Motion presets (`stickerkit.motion`)
All return the frame where they end. Keep that <= `s.end`.

| Function | What |
|---|---|
| `pop_in(node, t=0, frames=10, overshoot=1.15, damping=0.45, spin=0, fade_frames=4)` | scale 0 -> overshoot -> settle |
| `pop_out(node, t, frames=8, anticipation=1.12)` | small grow then vanish |
| `squash(node, t, amount=0.2, frames=6, settle_frames=8, damping=0.4)` | impact squash + spring |
| `jump(travel, t, height=70, body=None, shadow=None, crouch=0.14, stretch=0.14, anticipation_frames=12, air_frames=30, land_frames=5, settle_frames=9, distance=0)` | full jump: crouch, stretch, gravity arc, land squash, settle; shadow shrinks |
| `bounce(node, t, height=60, bounces=3, elasticity=0.55, first_fall=18, body=None, squash_amount=0.2)` | drop and bounce to rest |
| `laugh(node, t, times=5, half=5, amount=0.07, lift=10)` | ha-ha hops with squash |
| `jelly(node, t, amount=0.14, frames_per_half=8, damping=0.3)` | volume-preserving wobble |
| `breathe(node, t0, t1, amount=0.025, period=90)` | idle breathing (loop-safe) |
| `float_idle(node, t0, t1, amp=10, period=90, tilt=2.5, shadow=None)` | hover (loop-safe) |
| `sway(node, t0, t1, angle=6, period=60, phase=0)` | pendulum (loop-safe) |
| `oscillate(prop, t0, t1, amp, period=60, phase=0, base=None, wrap=True)` | exact sine on any channel; phase in frames |
| `chain_sway(nodes, t0, t1, angle=8, period=60, lag=6, grow=1.25)` | wave travelling down nested groups (tail, hair) |
| `ripple(shape, t0, t1, make_path, period=40, steps=8)` | path morph through a wave cycle (flag, cloth, flame) |
| `wave(node, t, cycles=3, angle=22, half=11, raise_angle=0, lag_node=None, lag=4)` | hand wave; lag_node = hand |
| `nod(node, t, times=2, angle=10, half=9)` | yes-nod |
| `shake(node, t, angle=12, swings=4, half=8, decay=0.7, axis="rotation", px=18)` | no-shake / jiggle |
| `tremble(node, t0, t1, amp=1.5, period=6, seed=1, axis="rotation")` | nervous tremble |
| `heartbeat(node, t0, t1, beat=60, big=1.14, small=1.07)` | lub-dub (loop-safe) |
| `spin(node, t0, t1, turns=1)` | constant spin (linear) |
| `roll(node, t0, t1, start, end, bounces=3, height=40, size=80, squash=0.12)` | roll + bounce a ball from start to end (turns match the distance, gravity arcs, landing squash); start / end off-canvas = a pass-by that loops (mark the edges in `s.crop`) |
| `blink(eye, t, close=4, hold=2, open_=6, closed_scale=8)` | one blink (scaleY) |
| `blinks(eyes, times, **kw)` | several eyes / times |
| `follow(child, parent_prop, delay=5, gain=0.8, settle=True, channel="rotation")` | overlap: copy a parent's keys later and scaled |
| `hold_pose(node, t0, t1, drift=1)` | moving hold |
| `stagger(nodes, fn, t, gap=4, **kw)` | same preset on many nodes, offset |
| `spring_to(prop, t0, start, target, frames_per_half=10, damping=0.4, first_ease="out")` | damped spring keys |
| `spring_values(start, target, ...)` | the (t, value) list without writing keys |

## Parts (`stickerkit.parts`) - each returns a Group pivoted at its centre
`shadow(parent, center, width, height=None, strength=0.22)` ·
`gloss(parent, center, (w, h), angle=-30, opacity=85)` ·
`crescent(parent, center, radius, thickness, angle=135, color, opacity=25)` ·
`eye(parent, center, size=44, style, color, highlight=True, side="left")` styles: round oval happy closed heart star wide sad angry dot spiral ·
`brow(parent, center, width=50, angle=0, color, thickness=10, curve=0.25)` ·
`mouth(parent, center, width=70, style, color, inside, tongue, line=9)` styles: smile grin open o flat frown wobbly cat tongue teeth ·
`blush(parent, center, width=46, color, opacity=55)` ·
`heart / star(parent, center, size=60, color, outline=True)` ·
`sparkle(parent, center, size=40, color)` · `tear(parent, center, size=30, color)` ·
`zzz(parent, center, size=40, color, outline=None)` · `note(...)` (music note) ·
`mark(parent, center, size=70, kind="!" | "?", color, outline=None)` (pass `outline=line`: an
inked rim that reads on any chat background and gets the die-cut) ·
`tumbleweed(parent, center, size=80, color, line)` (airy tangle of inked loops; roll it with `motion.roll`) ·
`impact_lines(parent, center, radius=120, count=8, length=34, color, width=9, start_deg=-90, spread=360)` ·
`confetti_piece(parent, center, size=18, color, shape="rect" | "circle" | "curl")` ·
`puff(parent, center, size=50, color, outline)` (cloud / steam / dust).

## Particles (`stickerkit.particles`)
`make(parent, center, k)` is any function that draws one particle (usually a
`parts.*` call). All are seeded (repeatable) and keep particles inside the loop.
- `burst(parent, make, origin, t, count=8, distance=150, frames=34, spread=360, start_deg=-90, gravity=40, spin=180, seed=7, scale_peak=1.1)`
- `rise(parent, make, origin, count=3, t0=0, t1=120, life=None, height=160, drift=40, sway_px=14, seed=3, start_scale=0.4, end_scale=1.0, wrap=True)` -
  `wrap=False` when [t0, t1] is only part of the sticker (otherwise the wrapped copies show before t0)
- `fall(parent, make, top, xs, t0=0, t1=120, life=70, distance=420, seed=11, spin=360, wobble=26)`
- `orbit(parent, make, center, radius=90, count=3, t0=0, t1=120, turns=1, squash_y=0.35)`

## Geometry (`stickerkit.geometry`)
`Path(v, i=None, o=None, closed=True)` with `.transformed(Matrix)`, `.translated`,
`.scaled`, `.rotated`, `.reversed()`, `.bbox()`, `.with_vertex_count(n)`.
Builders: `ellipse_path(cx, cy, rx, ry)`, `circle_path`, `rect_path(cx, cy, w, h, radius)`,
`polygon_path(points)`, `smooth_path(points, closed=True, tension=1)` (blobs, flames,
hair), `star_path(cx, cy, points=5, outer, inner, rotation, roundness)`,
`heart_path(cx, cy, size)`, `drop_path(cx, cy, size)`, `sparkle_path(cx, cy, size)`,
`arc_path(cx, cy, r, start_deg, end_deg)`, `line_path(p0, p1)`, `curve_path(p0, ctrl, p1)`,
`ribbon_path(origin, angle, length, width, phase, amp, wavelength, taper, segments, pinned, square_ends)`,
`flag_path(pole_top, width, height, phase, amp, waves)`, `points_on_circle(cx, cy, r, n)`.
`parse_svg_path(d)` -> [Path], `parse_svg_transform(s)` -> Matrix, `Matrix.translate/scale/rotate`.

## SVG import (`stickerkit.svg`)
`art = svg.load(parent, "file.svg" | "<svg ...>", box=None, margin=32, name="art", fit="content" | "viewbox" | "none")`
-> `SvgArt`: `art["id"]` (Group or Shape), `art.ids`, `art.point(x, y)` (SVG units -> canvas),
`art.length(v)`, `art.warnings`, `art.root`. Supports path, circle, ellipse, rect, line,
polyline, polygon, g (transforms, opacity, ids), fill / stroke / opacity / style
attributes, linear + radial gradients (objectBoundingBox or userSpaceOnUse, href).
Skips text, image, use, filter, mask, clipPath, pattern (with a warning).

## Colour (`stickerkit.color`)
`rgba(c)` -> [r, g, b, a] 0-1 · `hex_of(c)` · `mix(c1, c2, t)` · `shade(c, amount)`
(darker, hue toward blue) · `tint(c, amount)` (lighter, warmer) · `with_alpha(c, a)` ·
`PALETTES[name][role]` · `EMOJI_YELLOW`.

## Easing (`stickerkit.easing`)
Names: linear smooth sine in_sine out_sine in_out strong out soft_out expo_out in
soft_in rise fall back_out back_in back_in_out snap hold - or any `(x1, y1, x2, y2)`.

## Export / render / validate
- `export.write_json / write_tgs / write_dotlottie / write_thumb_tgs / write_html(sticker_or_doc, path)`
- `render.load(doc | path)`, `render.render(anim, frame, size)` -> PIL image,
  `contact_sheet(doc, path, backgrounds=None)`, `onion_skin`, `gif`, `webp(doc, path, size=512, max_kb=None)`,
  `apng(doc, path, size=320, fps=20, max_kb=512)`, `png_frames`, `analyze(doc)` (needs rlottie-python + Pillow)
- `validate.validate(doc, profile="telegram" | "universal", visual=False, allow_edges=())` -> report dict
  (`ok`, `issues`, `stats`, `visual`), `validate.format_report(report, name)`
- `refimage.palette(img, n=6)`, `refimage.trace_grid(img, out)`, `refimage.compare(doc, img, out, frame=0)`
- `optimize.optimize(doc)` - drops redundant keys (run automatically on export)
