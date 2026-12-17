# AGENTS.md

This repository is an Agent Skill for making animated Lottie / Telegram stickers.

## If you were asked to make a sticker
Read `skills/lottie-sticker/SKILL.md` and follow its workflow exactly. Do not
write Lottie JSON by hand; use the `stickerkit` library in
`skills/lottie-sticker/scripts/`.

## If you are changing this repository
- Layout: `skills/lottie-sticker/` is the skill (SKILL.md, scripts/stickerkit,
  references, templates, examples). `docs/` builds the README gallery. `tests/`
  holds the unit tests.
- stickerkit must stay dependency-free (standard library only). rlottie-python
  and Pillow are optional and imported lazily (render.py, refimage.py).
- Never emit anything on Telegram's forbidden list (masks, mattes, effects,
  images, text, solids, expressions, 3D, merge paths, star shapes `sr`,
  gradient strokes `gs`, repeaters, time remap/stretch, auto-orient, skew).
- Motion presets: write keys only, return the end frame, be loop-safe when given
  t0/t1, and put the timing numbers in the docstring.
- Keep `SKILL.md` under 500 lines and its frontmatter valid: `name` must equal
  the folder name (`lottie-sticker`), `description` <= 1024 characters.
- When you change the API, update `references/api.md` and the examples.
- Checks: `python -m unittest discover -s tests -v`, then
  `python docs/make_gallery.py` and look at the contact sheets in
  `skills/lottie-sticker/examples/out/`.
