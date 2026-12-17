# lottie-sticker - an Agent Skill for animated stickers

Give your AI coding agent the skills of a professional sticker artist and
animator. Describe a sticker ("a shy bunny holding a heart", "a couple hugging
with Hug Hug text") or hand it a picture, and the agent plans the beats, draws
kawaii character art with hand-inked lines, rigs it, animates it with real
animation physics (anticipation, squash and stretch, springs, overlap, seamless
loops), renders it, looks at the result, and fixes it - then hands you files
that play everywhere:

- **`.tgs`** - Telegram animated stickers and custom emoji
- **`.json`** - Lottie for web, Android, iOS, Flutter, React Native
- **`.lottie`** - dotLottie
- **`.webp`** - WhatsApp animated stickers (fitted to 500 KB)
- **`.apng.png`** - Discord server stickers (320 px, fitted to 512 KB)
- **`.html`** - open-in-any-browser preview, plus `.gif` and a contact sheet

Stickers that feel alive, not clip art: characters **peek in from the edge of
the sticker**, wave with **bendy rubber-hose arms**, **dance all around the
frame, flop down and nap** before the text lands, and cry **tears that fall
one by one, then more and more**, splashing into a puddle. Making a pack for a
company, an app or a community (your mascot, your colours, readable on your
chat bubbles)? The skill walks the agent through it.

![gallery](docs/gallery.gif)

*Every sticker above is one short Python script (10-25 lines) in
[`skills/lottie-sticker/examples`](skills/lottie-sticker/examples), 10-31 KB as `.tgs`.*

It follows the open [Agent Skills](https://agentskills.io) format, so it works
in Claude Code, Claude.ai, OpenAI Codex, ChatGPT, GitHub Copilot, Cursor / Grok
Build, Gemini CLI / Antigravity, OpenCode and any agent that can read a
`SKILL.md` and run Python.

## What's inside

```
skills/lottie-sticker/
  SKILL.md                 the instructions the agent follows (workflow + rules)
  scripts/stickerkit/      zero-dependency Python library the agent writes stickers with
  references/              characters, brand packs, lettering, animation timing, design style, Telegram spec, renderer support, QA
  templates/               starting script for a new sticker
  examples/                16 complete stickers, incl. an 8-sticker pack, a peek, a story and drop-by-drop tears
```

**stickerkit** highlights
- **Chibi characters in one line**, already in the pro kawaii style: bear, polar
  bear, cat, bunny, dog, panda, fox, pig, mouse, chick, blob, frog, plus boy and
  girl (5 hair styles, any colours, outfits). Rigged (head, ears, arms, feet,
  tail) with bendy rubber-hose arms that lag and whip by themselves, poses and
  whole-loop actions: `wave hop laugh cry angry love shy shock sleep dance nod
  no clap think`, plus story / framing actions that chain into beats: `peek`
  (from a side edge or behind a wall), `enter` / `exit`, `dance_around`,
  `lie_down` / `nap` / `get_up`, and `cry(style="drops")`. Accessories (bow, crown, party hat,
  nightcap, sunglasses...) and props held in the paws (heart, gift, cup, sign,
  balloon...).
- **Kawaii faces**: 33 expressions (16 eye styles, 20 mouths, blush, brows) that
  switch over time, blinks, glances; manpu emotion marks - anger vein, sweat
  drop, tear fountains and rivers, gloom lines, shock lines, sparkles.
- **Pro line work**: weighted ink outlines (thin on the lit side), tapered brush
  strokes, cel shading with a multiply tone, mochi / squircle shapes - all as
  plain filled shapes, so Telegram and every player render them identically.
- **Lettering**: built-in rounded hand-lettering font drawn as shapes (Telegram
  forbids text layers) - bubble, marker, outline styles, per-letter pop / wave.
- **Readable in every chat**: one call adds a die-cut white sticker border
  (`s.diecut(8)`); contact sheets preview the sticker on your app's own bubble
  colours (`s.backgrounds`); intended crops (`s.crop`) are not flagged as clipping.
- A tiny scene graph (`Sticker > Group > Shape`) that exports clean, small Lottie.
- Motion presets with real numbers: `jump`, `bounce`, `squash`, `jelly`, `pop_in`,
  `wave`, `nod`, `shake`, `laugh`, `heartbeat`, `breathe`, `float_idle`, `sway`,
  `blink`, `spring_to`, `follow`, `chain_sway` (tails, hair), `ripple` (flags, cloth,
  flames), `oscillate` (exact sine with phase, seamless at the loop point).
- Parts: eyes (11 styles), mouths (10), brows, blush, gloss, shading crescents,
  soft shadows, hearts, stars, sparkles, tears, Zzz, notes, !/?, impact lines,
  confetti, puffs.
- Particles: bursts, rising streams, falling confetti, orbits - all loop-safe.
- SVG import: draw (or trace) a layered SVG, animate its parts by `id`.
- Reference-image tools: colour palette, coordinate grid, side-by-side compare.
- Validator for Telegram's rules and rlottie quirks, plus visual QA rendered with
  rlottie: loop seam, clipping at the edge, dead animation, sudden pops.

## Install

Copy (or symlink) the `skills/lottie-sticker` folder into your agent's skills
folder, or use an installer. Python 3.8+ is the only requirement; previews need
`pip install rlottie-python pillow` (strongly recommended - the agent uses them
to look at its own work).

| Agent | Project folder | User (global) folder | Installer |
|---|---|---|---|
| Claude Code | `.claude/skills/lottie-sticker/` | `~/.claude/skills/lottie-sticker/` | - |
| OpenAI Codex (CLI / IDE) | `.agents/skills/lottie-sticker/` | `~/.agents/skills/lottie-sticker/` | `$skill-installer https://github.com/getsettalk/lottie-sticker-skill/tree/main/skills/lottie-sticker` |
| GitHub Copilot (VS Code, CLI, cloud agent) | `.github/skills/`, `.agents/skills/` or `.claude/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` | `gh skill install getsettalk/lottie-sticker-skill lottie-sticker` |
| Cursor / Grok Build | `.agents/skills/` or `.cursor/skills/` | `~/.agents/skills/` or `~/.cursor/skills/` | - |
| Gemini CLI / Antigravity CLI | `.agents/skills/` or `.gemini/skills/` | `~/.gemini/skills/` or `~/.agents/skills/` | `gemini skills install https://github.com/getsettalk/lottie-sticker-skill.git --path skills/lottie-sticker` |
| OpenCode | `.opencode/skills/`, `.agents/skills/` or `.claude/skills/` | `~/.config/opencode/skills/` | - |
| Any of the above | | | `npx skills add getsettalk/lottie-sticker-skill` (add `-g` for global, `-a <agent>` to pick) |

```bash
# example: global install for Claude Code and every agent that reads ~/.agents/skills
git clone https://github.com/getsettalk/lottie-sticker-skill.git
cp -r lottie-sticker-skill/skills/lottie-sticker ~/.claude/skills/
cp -r lottie-sticker-skill/skills/lottie-sticker ~/.agents/skills/
pip install rlottie-python pillow
```

**Claude.ai / Claude desktop app:** zip the folder so `lottie-sticker/SKILL.md`
is at the top of the zip, then Customize -> Skills -> Add -> Upload skill.
Code execution ("Create and edit files") must be on.
```bash
cd skills && zip -r lottie-sticker.zip lottie-sticker -x '*/out/*' '*__pycache__*'
```

**ChatGPT:** on plans with Skills (Business, Enterprise, Edu): Skills -> Add ->
upload the same zip. Elsewhere, create a Project, paste `SKILL.md` into the
project instructions and upload `references/*.md` plus the `scripts/stickerkit`
files; ask it to run the scripts in its Python tool.

**Agents without skill support:** point them at the file, e.g. add to your
`AGENTS.md`: *"For animated stickers / Lottie / TGS work, read
`path/to/lottie-sticker/SKILL.md` and follow it."*

Install paths change quickly - check your agent's docs if a folder is not picked up.

## Use it

Just ask, in any words:

> make a telegram sticker of a polar bear with a pink bow waving, with "Hi!" text

> make a 10-sticker pack of a chibi fox: hi, love, cry, laugh, angry, shy, sleep, party, ok, thanks

> make a telegram sticker of a happy avocado doing a little jump and waving

> turn this photo of my dog into an animated sticker that wags its tail *(attach image)*

> I need 8 emoji-style reaction stickers for our app: love, LOL, wow, sad, angry, thumbs up, clap, party - same character, lottie json

The agent writes one script per sticker (kept so you can tweak it later),
renders, reviews, and delivers files like:

```
out/avocado_hi.tgs          Telegram
out/avocado_hi.json         Lottie (apps, web)
out/avocado_hi.html         preview in a browser
out/avocado_hi.sheet.png    frames + chat-size check on light and dark
out/avocado_hi.preview.gif
[PASS] avocado_hi  (telegram)  512x512 60fps 120f (2.0 s)  tgs 2.4 KB
```

### Without an agent

stickerkit is a normal Python library:

```bash
cd skills/lottie-sticker/scripts
python -m stickerkit new hello -o ../work      # template script
python ../work/hello.py                         # build + validate + previews
python -m stickerkit validate ../work/out/hello.tgs
```

```python
import sys; sys.path.insert(0, "skills/lottie-sticker/scripts")
from stickerkit import Sticker, chibi, lettering

s = Sticker("hello", seconds=2.5)
bear = chibi.Character(s, "polar", ground=(236, 482), size=290, body="sit")
bear.wear("bow", "#FF8FB1", side="l")
bear.wave(0, s.end)
hi = lettering.text(s, "Hi!", center=(392, 92), size=70, style="bubble", color="#FF8FB1")
lettering.pop_letters(hi, 8, stagger=5)
lettering.pop_out_letters(hi, until=s.end)
s.save("out/hello", formats=("json", "tgs", "html"))
```

See [`references/characters.md`](skills/lottie-sticker/references/characters.md),
[`references/lettering.md`](skills/lottie-sticker/references/lettering.md) and
[`references/api.md`](skills/lottie-sticker/references/api.md) for everything.

## Putting stickers on Telegram

1. Build the `.tgs` files (512 x 512, 60 fps, <= 3 s, <= 64 KB - the validator checks).
2. Open [@Stickers](https://t.me/stickers) -> `/newanimated` -> upload each `.tgs`
   and pick an emoji. For a set icon: `python -m stickerkit convert x.json --to thumb`.
3. Or with the Bot API: `createNewStickerSet` with `sticker_format: "animated"`.
4. Custom emoji use the same 512 x 512 `.tgs` (`/newemojipack`).

## Using the stickers in your own app

- Web: [lottie-web](https://github.com/airbnb/lottie-web) or
  [dotlottie-web](https://github.com/LottieFiles/dotlottie-web) with the `.json` / `.lottie`.
- Android / iOS: lottie-android, lottie-ios. Flutter: `lottie`. React Native: `lottie-react-native`.
- `.tgs` is just gzipped Lottie JSON - gunzip it if a player wants `.json`.

## How good is it?

The library bakes in the hard parts so the agent does not have to rediscover
them: volume-preserving squash with pivots at contact points, gravity-exact
easing for jumps, damped springs computed from a damping ratio, phase-shifted
sine motion that stays seamless, particles that wrap around the loop point,
Telegram-forbidden features never emitted, and rlottie bugs worked around (for
example a vertical gradient that renders nothing). The agent then reviews the
rendered frames against a checklist taken from animation practice. Results
depend on the model driving it - stronger models draw better characters - but
the motion quality floor is high for all of them.

Limits: vectors only (no photos inside stickers), no blur/glow effects (faked
with gradients), 3 s max for Telegram. Characters are drawn front-facing;
side views, lying poses and complex scenes need custom art with the same
`toon` / `brush` primitives. It is not a replacement for a character designer
on a big branded pack - it gets you a polished pack fast.

## Contributing

Bug reports and new motion presets / parts / examples are welcome. Run the
checks before a pull request:

```bash
pip install rlottie-python pillow
python -m unittest discover -s tests -v
python docs/make_gallery.py      # rebuilds every example and the gallery
```
Rules for new presets: loop-safe when given `t0`/`t1`, return the end frame,
never emit features on Telegram's forbidden list, document the timing numbers.

## Credits and sources

Telegram's sticker docs and exporter, the Lottie spec and lottie-docs, rlottie,
tlottie, easings.net, and classic animation principles - full source lists are
in [`references/`](skills/lottie-sticker/references). The rendered previews use
[rlottie-python](https://github.com/laggykiller/rlottie-python) (LGPL, optional,
not bundled).

## License

MIT - see [LICENSE](LICENSE). Stickers you make with it are yours.
