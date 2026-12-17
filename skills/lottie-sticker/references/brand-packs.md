# Sticker packs for a company, app or community

The workflow any team (a chat app, a game, a brand, a Discord server, a
Telegram channel, your own product) follows to get its own animated pack -
consistent mascot, its own colours, readable in every chat, delivered in the
format each platform wants.

## 1. Define the mascot once (the "model sheet")

Write a cast module the whole pack imports (`examples/pack_fox.py` shows the
pattern). One function per character, every look parameter in it:

```python
CAST = {"mimi": dict(kind="bunny", body="sit", fill="#FFFFFF", inner="#F9B4D0",
                     eye_color="#1F1235", blush="#F472B6", button_nose="#F472B6",
                     bow=("bow", "#FFB020", "c"))}
```
- Start from the nearest `chibi.Character` species and match ears, colours,
  nose, accessories. A brand mascot must look the same in every sticker:
  same size range (size 230-290 for one character, 180-210 for two),
  same line colour and weight, same accessory side.
- Name each character and give it a personality in one line ("Mimi: warm,
  shy, hugs a lot"). Acting choices follow from it.

## 2. Put every colour in a theme JSON

```json
{"line": "#2A1E3D",
 "text": {"fill": "#FFB020", "outline": "#2A1E3D", "border": "#FFFFFF"},
 "colors": {"heart": "#FF4D6D", "sparkle": "#FFD84D", "tear": "#7CC8FF"},
 "mimi": {"fill": "#FFFFFF", "inner": "#F9B4D0", "bow": "#FFB020"}}
```
Stickers read colours only through the theme (`C("heart")`), never a hex
literal, so a rebrand is a rebuild of the pack, not a redraw. Keep two
themes in the repo (the real one + a demo) and build both: if the demo looks
wrong, some colour is still hard-coded.

## 3. Chat legibility rules (the part brands get wrong)

A sticker is shown on top of the chat, often inside or next to the app's
coloured bubble and in light AND dark mode.
- **Do not reuse the app's primary / bubble colour as a big sticker colour.**
  A violet app gets violet bubbles; violet lettering on them disappears.
  Pick the sticker accents (text fill, props, accessories) from a
  *complementary* hue: warm yellow / orange / coral / teal against a violet
  or blue app, magenta / yellow against green, etc. The brand colour can
  stay as a small accent (a bow, a badge), never the text fill.
- **Die-cut border:** `s.diecut(8)` puts a white sticker border around every
  inked silhouette (moves with the art). It is the single biggest win for
  dark mode and coloured bubbles. Lettering already has its own `border`.
- **Dark line, never pure black:** a deep warm or deep purple-black line
  (`#2A1E3D`, `#3B2A20`) reads on light and dark.
- **Check on the real colours:** `s.backgrounds = ["#7C3AED", "#0F0C17", ...]`
  adds the app's bubble / background colours to the chat-size row of the
  contact sheet. Look at that row before you ship.
- At 100 px every important feature is >= 12 px; lettering is 1 word, 2 at most.

## 4. Plan the pack (emotion coverage, then fun)

A pack people actually use covers the daily emotions first, then the
brand's own moments:

| Must-have (any pack) | Brand / community moments |
|---|---|
| hi / hello, bye, thanks, ok / yes, no | your feature names ("Spark!", "GG", "Level up") |
| love, hug, miss you, kiss | your events (launch, festivals, streak) |
| laugh, happy, party / yay | in-jokes of the community |
| sad / cry, sorry, please | your slogan, lettering in the community's language |
| angry, shock, shy, sleepy / good night | the mascot doing the product's core action |

Telegram sets hold up to 120; 20-30 is a strong first pack; WhatsApp packs
are 3-30 stickers. One emoji per sticker (Telegram / WhatsApp search by it).

## 5. Stage every sticker like a tiny film (what makes it feel alive)

Static-pose stickers feel cheap. Give each one a beat or a joke:
- **Use the frame:** peek in from the side (`peek(side="l", wall=...)`),
  hop in / out (`enter`, `exit`), a bust cut at the bottom edge (head only,
  bottom cropped: put the ground below the canvas and `s.crop.add("bottom")`).
- **Bendy rubber-hose arms** (default): waves and claps overlap and whip.
- **Physics you can feel:** tears that fall one by one then faster with a
  puddle (`cry(style="drops")`), hearts that rise and fade, confetti that falls.
- **A three-beat story in 3 s:** e.g. dance all around -> flop down -> nap ->
  big "SUP?" pops (`examples/bear_sup.py`). Beats at roughly 0-45 %, 45-60 %,
  60-95 %, and the last 5-10 % returns to frame 0.
- **Lettering lands on a beat** (after the action peaks), pops per letter,
  and leaves before the loop end (`pop_out_letters(until=s.end)`).

## 6. Build, review, deliver per platform

Build the whole pack with one script (a `PACK` list + `build()`, see
`examples/pack_fox.py`), validate each sticker, and make an overview
(`pack.png` grid). Then export what each platform takes:

| Platform | What to ship | stickerkit |
|---|---|---|
| Telegram stickers | `.tgs`, 512 x 512, <= 3 s, <= 64 KB | `formats=("tgs",)` (default profile enforces it) |
| Telegram custom emoji | `.tgs` 100 x 100 scale - same file works | design for 100 px: bold shapes, no text |
| WhatsApp animated | WebP 512 x 512, <= 500 KB, <= 10 s, 3-30 per pack, 96 px tray icon | `formats=("webp",)` (steps quality / fps down to fit 500 KB) |
| Discord server stickers | APNG (or PNG) exactly 320 x 320, <= 512 KB | `formats=("apng",)` (quantises, steps fps down to fit) |
| Your own app / website | Lottie `.json` (lottie-web, lottie-android/ios, lottie-react-native) or `.lottie` | `formats=("json", "lottie")` - smallest, sharpest, recolourable |
| Slack / generic | GIF (no smooth alpha) or WebP | `formats=("gif",)` / `("webp",)` |

Platform rules change; check the platform's current docs before a launch.
For an in-app sticker feature, ship the `.json` files plus `manifest.json`
(id, emoji, title per sticker) and render them with the platform's Lottie
player; keep `.tgs` for Telegram export.

## 7. Ownership

Make an original mascot or one the team owns. For a well-known character
the team has no rights to, make an original in a similar spirit instead.
