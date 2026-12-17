# Review checklist - run before delivering any sticker

## Automatic (the QA report printed by `save()` / `stickerkit validate`)

- [ ] `[PASS]`, no ERROR, every WARNING fixed or explained.
- [ ] `loop-seam` ~0 (under 1.0). Anything above 2.5 is a visible hitch.
- [ ] `margin` >= 16 px; no `clipping`.
- [ ] `tgs` size well under 64 KB (aim < 30 KB; one character ~10-20 KB, two + text ~27 KB).
- [ ] `motion` > 0.05 (it actually moves); `pop` only where you meant a cut.

## By eye (open `.sheet.png`, `.onion.png`, and the `.html` in a browser)

- [ ] Frame 0 is a clean, centred, readable pose.
- [ ] At 100 px (bottom row of the sheet) on light AND dark: silhouette and
      expression read in under a second; no detail disappears or turns to mush.
- [ ] One clear primary action. It has anticipation (>= 10 f), a held key pose
      (>= 6 f, moving hold), and a settle (>= 10 f).
- [ ] Nothing is linear except constant spins / scrolls.
- [ ] At least 3 parts are offset 3-10 f from each other, with different delays.
- [ ] Squash and stretch keep volume (sx * sy within 0.95-1.05); pivots sit at
      contacts and joints (onion skin: arcs, not straight wobbles).
- [ ] Left and right are not perfectly in sync (offset one side by 1-3 f).
- [ ] Secondary motion is smaller than the main action (<= 1/3).
- [ ] Watch 3 loops in the HTML preview: no hitch, no frozen stretch, not frantic.
- [ ] Play it backwards in your head: missing anticipation becomes obvious.
- [ ] Style: 3-5 hues, consistent top-left light, outlines 10-14 px in a dark
      shade of the fill, features >= 16 px.

## Delivery

- [ ] `.tgs` for Telegram, `.json` for apps / web, `.lottie` for dotLottie
      players, `.html` preview; tell the user which file is for what.
- [ ] Report duration, frame count and file size from the QA report.
- [ ] Mention anything you simplified from the user's description or image.

## Pro look (compare with a paid LINE / Telegram pack)

- [ ] Lines are warm dark ink with weight variation, not uniform black strokes.
- [ ] Mouths, brows, closed eyes and marks are tapered brush strokes.
- [ ] Shapes are soft and squashy; big head, small body; eyes low and wide apart.
- [ ] Every main part has one cel-shade tone on the side away from the top-left light.
- [ ] Blush, white eye shines and at least one emotion mark sell the feeling.
- [ ] The pose sells the emotion too (paws, lean, head tilt) - not only the face.
- [ ] Text (if any) is lettering shapes with a white border, never covering the face.
- [ ] In a pack: same character size, colours, line weight and framing everywhere.

## Staging and chat legibility
- [ ] The sticker has a beat or a joke (peek, entrance, travel, story, physics) - not just a centred pose
- [ ] Every edge cut is intended and listed in `s.crop`; all other edges keep >= 16 px
- [ ] Readable on the app's own colours: `s.backgrounds` row checked; die-cut border on (`s.diecut`)
- [ ] Lettering / accents are not the app's primary or bubble colour
- [ ] Exports fit the platform: .tgs <= 64 KB, WhatsApp WebP <= 500 KB, Discord APNG 320 px <= 512 KB
