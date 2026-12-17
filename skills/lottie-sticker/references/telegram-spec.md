# Telegram animated sticker rules (checked December 2026)

## Animated stickers (.tgs)

| Rule | Value | Source |
|---|---|---|
| Format | gzipped Lottie (bodymovin) JSON, "playable using the rlottie library", MIME `application/x-tgsticker` | core.telegram.org/animated_stickers |
| Canvas | 512 x 512 px | core.telegram.org/stickers |
| Frame rate | 60 fps (the exporter also accepts 30; the import page says 30-60) | stickers, import-stickers, Bodymovin-TG |
| Duration | at most 3 s (180 frames at 60 fps) | stickers |
| Looping | must loop | stickers |
| File size | at most 64 KB after gzip (exporter tests 65,536 bytes) | stickers, Bodymovin-TG |
| Canvas edge | "objects must not leave the canvas" | stickers |
| `"tgs": 1` key | written by Telegram's exporter and python-lottie; not documented; stickerkit always writes it in .tgs | Bodymovin-TG renderManager.jsx |

Forbidden After Effects features (official list): auto-bezier keys,
expressions, masks, layer effects, images, solids, texts, 3D layers, merge
paths, star shapes, gradient strokes, repeaters, time stretching, time
remapping, auto-oriented layers.
Not on the list (allowed): gradient fills, trim paths, parenting, precomps,
track mattes (but avoid: costly, luma mattes fail on Android/iOS).

Telegram's own exporter (Bodymovin-TG dataManager.jsx) additionally checks:
`fr` exactly 30 or 60; `(op-ip)/fr <= 3`; size 512 x 512 (or 100 x 100 for a set
thumbnail; one side 512 and the other 512-832 in steps of 16 is also accepted
but undocumented); `ddd` 0; every layer `sr` 1, no `tm`, no image/solid/text
layers, no masks, `ao` != 1; no `rp`, `sr` or `gs` shapes.

Client limits (source code): Telegram Desktop rejects JSON > 2 MiB, > 60 fps,
> 210 frames; Android rejects fps <= 0 or > 60, or > 600 frames.

## Sticker sets and emoji

- Bot API `createNewStickerSet` / `addStickerToSet` with `sticker_format`
  "animated" for .tgs; animated stickers cannot be sent by URL (upload the file).
- 1-20 emoji per sticker; up to 20 keywords (64 chars total).
- A set holds up to 120 stickers (200 for custom emoji sets).
- Animated set thumbnail: 100 x 100 TGS, at most 32 KB -
  `python -m stickerkit convert x.json --to thumb`.
- Animated custom emoji: the same 512 x 512 TGS format as stickers (shown at
  text size). `needs_repainting` / adaptive emoji are recoloured to the text
  colour - draw them white, single colour. Static and video emoji must be
  exactly 100 x 100. Using custom emoji needs Telegram Premium.
- The @Stickers bot accepts the same files; its server-side checks are not
  documented.

## Other sticker formats (not produced by this skill, for reference)

- Video stickers: WEBM VP9, no audio, one side 512, <= 3 s, <= 30 fps, <= 256 KB.
- Static stickers: PNG/WEBP, one side 512, <= 512 KB.

## Renderer

Telegram's apps now render with **tlottie** (Rust, MIT, by dkaraush), which is
written to match rlottie behaviour; rlottie (Samsung) is the reference and is
what `rlottie-python` (used by stickerkit's previews) bundles. Known rlottie
behaviour that matters for stickers:
- a layer without `ks` is dropped; layer `ip`/`op` are rounded to integers;
- a keyframe without `i`/`o` that is not a hold is treated as the last key;
- only the first value of easing arrays is used (no per-axis easing);
- skew is ignored; text layers do not render; merge paths unsupported;
- a perfectly vertical linear gradient (start.x == end.x) renders nothing in
  rlottie-python builds - stickerkit nudges end.x by 0.5 px automatically.

## Sources

- https://core.telegram.org/stickers#animation-requirements
- https://core.telegram.org/animated_stickers
- https://core.telegram.org/import-stickers
- https://core.telegram.org/api/stickers
- https://core.telegram.org/bots/api#stickers
- https://core.telegram.org/stickers/webm-vp9-encoding
- https://github.com/TelegramMessenger/bodymovin-extension (bundle/jsx/dataManager.jsx, renderManager.jsx)
- https://github.com/desktop-app/lib_lottie
- https://github.com/TelegramMessenger/Telegram-Android (TMessagesProj/jni/lottie.cpp)
- https://github.com/dkaraush/tlottie
- https://github.com/Samsung/rlottie (src/lottie/lottieparser.cpp)
