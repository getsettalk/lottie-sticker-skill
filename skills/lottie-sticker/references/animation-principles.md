# Animation principles for stickers (60 fps numbers)

`f` = frames at 60 fps. Numbers marked [S] come from a cited source; the rest
are standard animation practice - starting points, tune by eye on the contact
sheet. Sources are listed at the end.

## 1. Timing table

| Action | Frames | Amplitude on the 512 canvas | stickerkit |
|---|---|---|---|
| Blink | close 4-5, hold 2, open 6-8 (~14 f). Fast 3/0/5, sleepy 7/5/10 | eye scaleY 100 -> 8 %; 1-2 % body dip. 1-2 per 3 s (real blinks 100-400 ms, every ~2.8 s [S]) | `blink`, `blinks` |
| Hand wave | 10-14 per swing, 2-3 cycles | +-15-25 deg at the wrist/elbow; hand lags 3-5 f | `wave(lag_node=)` |
| Jump | anticipation 10-16 -> take-off 4-6 -> rise 14-18 -> apex 4-8 -> fall 10-14 -> land 4-6 -> settle 10-16 | height 40-90 px; crouch sy 80-86 %, stretch sy 114-120 %, land sy 75-85 % | `jump` |
| Bounce settle | 6 / 8 / 8 / 8 | scale 80 -> 108 -> 97 -> 101 -> 100 | `squash`, `spring_to` |
| Nod | down 8-10, up past rest 8-10, settle 6; two nods ~45 f | 8-12 deg at the neck; rebound -3 deg | `nod` |
| Head shake | 8-10 per swing, 3-4 swings | 12 -> -10 -> 6 -> 0 deg; ears/hair lag 3-5 f | `shake` |
| Laugh | 8-10 per beat, 4-6 beats | sy 100 <-> 106, hop 4-12 px, tilt back 5-8 deg | `laugh` |
| Heartbeat | lub up 6, down 6, dub up 5, down 8, rest ~35 (60 f per beat) | 100 -> 113-115 [S] -> 100 -> 105-108 | `heartbeat` |
| Pop-in | 8-10 grow, then 6-8, 6, 6 (~30 f) | 0 -> 115 -> 96 -> 101 -> 100; opacity in 3-4 f | `pop_in` |
| Tear | forms 10-15, falls 15-20, fades 4-6 | falls 60-120 px with gravity; sy 110-125 % while falling | `parts.tear` + keys |
| Float / hover | sine, period 90 or 180 | y +-6-12 px, tilt +-2-3 deg a quarter-cycle off; shadow 100 <-> 85 % | `float_idle` |
| Spin | 30-60 per turn | linear only for continuous spin | `spin` |
| Jelly wobble | 8-10 between extremes, 4-5 extremes | sx 100 -> 112 -> 95 -> 102 -> 100, sy = 10000/sx, pivot at the bottom | `jelly` |
| Breathing idle | period 90-180 | sy +2-3 %, sx -1.5 % | `breathe` |
| Tremble | 6 f period, never faster than ~12 Hz | +-1-2 deg or +-2-3 px | `tremble` |
| Flag / cloth ripple | 30-60 per wave cycle | 12-20 px amplitude at the free edge, 0 at the pole | `ripple` + `flag_path` |
| Tail / hair / antenna | same cycle as the body, 6-10 f later per link | 1.2-1.6x more swing per link toward the tip | `chain_sway`, `follow` |

Holds and lags:
- Hold a key pose 6-12 f, but as a moving hold (drift ~1 %) so it never freezes.
- Anticipation is 4-8 f at 24 fps [S] = 10-20 f at 60 fps.
- Hair, ears and tails keep moving 10-20 f after the head stops.

## 2. Easing (`stickerkit.easing.EASES`)

Lottie stores the ease of a segment on the key where it starts: `o` = (x1, y1),
`i` = (x2, y2) - the same four numbers as CSS `cubic-bezier()`. rlottie uses only
the first value of each array, so one ease per key (stickerkit always does this).

| Name | Bezier | Use |
|---|---|---|
| `smooth` | 0.333, 0, 0.667, 1 | AE "Easy Ease": pose to pose |
| `sine` | 0.37, 0, 0.63, 1 | between extremes of a swing / sway |
| `in_sine` / `out_sine` | 0.12, 0, 0.39, 0 / 0.61, 1, 0.88, 1 | exact quarter-waves (used by `oscillate`) |
| `in_out` | 0.65, 0, 0.35, 1 | deliberate moves |
| `strong` | 0.83, 0, 0.17, 1 | snappy pose changes |
| `out` | 0.25, 1, 0.5, 1 | arrive fast, settle softly |
| `soft_out` | 0.33, 1, 0.68, 1 | gentle arrival |
| `expo_out` | 0.16, 1, 0.3, 1 | pops, bursts, flung objects |
| `in` / `soft_in` | 0.5, 0, 0.75, 0 / 0.32, 0, 0.67, 0 | accelerating away |
| `rise` | 0.333, 0.667, 0.667, 1 | going up against gravity (exact parabola half) |
| `fall` | 0.333, 0, 0.667, 0.333 | falling (y = t^2) |
| `back_out` | 0.34, 1.56, 0.64, 1 | ~10 % overshoot in one segment |
| `back_in` | 0.36, 0, 0.66, -0.56 | ~10 % wind-up before going |
| `snap` | 0.5, 0, 0.1, 1 | hold-then-snap |
| `hold` | step | instant swaps (expressions, particles appearing) |
| `linear` | 0, 0, 1, 1 | constant spins and scrolls ONLY |

Elastic and bounce are not one bezier - use several keys. Bounces: each rebound
height = e^2 x previous and duration = e x previous, e ~ 0.5-0.6 (`bounce`).

## 3. Springs (overshoot that settles)

Damped spring: extremes come every half period; each extreme is the previous one
times -r, with r = exp(-zeta*pi/sqrt(1-zeta^2)) [S].

| damping zeta | r | feel |
|---|---|---|
| 0.2 | 0.53 | very wobbly, jelly |
| 0.3 | 0.37 | bouncy, cartoony |
| 0.4 | 0.25 | lively default |
| 0.5 | 0.16 | clean pop |

`spring_to(prop, t0, start, target, frames_per_half, damping)` writes exactly
these keys (sine between extremes, `out` on the first). Half period = 30/f
frames for f Hz (3 Hz -> 10 f). Stop under 0.5 % / 0.5 px.
Pop-in with zeta 0.5: 0 -> 116 -> 97.4 -> 100.4 -> 100 at frames 0, 10, 18, 25, 32.

## 4. Squash and stretch

- Volume stays constant: sx * sy ~ 1 (in Lottie percent sx = 10000 / sy) [S].
  sy 80 -> sx 125; sy 120 -> sx 83. `_vp(s)` in motion.py returns the pair.
- The pivot (anchor) sits at the contact point - feet / bottom centre - or the
  character sinks and floats [S]. That is why rigs have a separate `squash` group
  pivoted at the feet under the `travel` group.
- Stretch along the direction of travel; squash on impact and hold it 2-4 f.
- 15-30 % for soft/jelly characters, 5-10 % for solid ones.

## 5. Overlap, follow-through, drag

- Delay each hierarchy level by 3-6 f; tips end 6-12 f behind the root.
  At 24 fps [S]: torso -> shoulder 1-2 f, joint -> joint 2-3 f, head -> hair tip 2-4 f.
- Loose tips swing 1.2-1.5x the parent and settle with 1-2 damped swings.
- Never one delay for everything - vary by mass, or it looks robotic [S].
- Drag: when the head moves, ears/hair bend 10-20 deg against the motion, then
  overshoot past rest when it stops.

## 6. Arcs

- Rotation around a pivot gives arcs for free: waves, nods, tail swishes.
- Split-axis travel (straight x, gravity y): nest two groups - outer animates x
  with `smooth`, inner animates y with `rise` / `fall`. (Lottie's split position
  `"s": true` is avoided because renderer support is uneven.)

## 7. Seamless loops

- L = 120 or 180 f. Every cyclic sub-motion's period divides L.
- Every channel has the same value at frame 0 and frame L. Key the closing pose
  at L itself (`s.end`), not L-1 - `op` is the loop frame, so a duplicate at L-1
  shows a hitch.
- Put the seam on a hold or an extreme (zero velocity), or keep the velocity
  continuous across it (`oscillate`/`sway`/`chain_sway` do: they write keys past
  both ends when phase-shifted).
- Particles alive across the seam are duplicated at -L (`particles.rise/fall` do).
- Structure: 0-15 f calm -> 15-30 anticipation -> action -> last 20-40 f return
  to the frame-0 pose. Frame 0 must be a clean readable pose (thumbnails use it).
- Play it 3 times in the HTML preview; the validator's `loop-seam` must be ~0.

## 8. Secondary motion

Blink during a held pose, blush pulse, sparkle twinkle, sweat drop slide, tail
swish, cheek jiggle on landing, a shadow that reacts to height. Keep each at
<= 1/3 of the main amplitude. Change facial expressions at the start or end of a
big move (hidden by the anticipation squash), not in the middle [S].

## 9. What makes AI animation look cheap - avoid

1. Linear easing everywhere.
2. The same ease on every key (floaty) - use asymmetric easing.
3. Everything starts and stops on the same frame (no overlap).
4. No anticipation, no settle - motion dies dead.
5. Frozen frames (no moving hold).
6. Squashing one axis only, or wrong pivots (centre squash, arm rotating around its middle, rotation around 0,0).
7. Seam hitch (duplicate end frame, velocity jump).
8. Jitter: tiny noisy keys, shakes faster than ~12 Hz.
9. Over-busy: several focal points, particles everywhere.
10. Motion too small to read (2-3 px is invisible at chat size) or so big it hits the edge.
11. Perfect left/right symmetry in pose and timing ("twinning") [S] - offset one side by 1-3 f.
12. Hairline details; morphs between paths with different structure that twist.
13. Too many keys / vertices -> file over 64 KB.

## Sources

- Telegram: https://core.telegram.org/stickers, https://telegram.org/blog/animated-stickers
- Lottie format: https://lottiefiles.github.io/lottie-docs/properties, https://lottie.github.io/lottie-spec/1.0.1/
- Easing: https://github.com/ai/easings.net (src/easings.yml), https://api.flutter.dev/flutter/animation/Curves/easeOutBack-constant.html
- Springs: https://blog.maximeheckel.com/posts/the-physics-behind-spring-animations/
- Blinks: https://www.bloopanimation.com/blinking-animation/, https://bionumbers.hms.harvard.edu/bionumber.aspx?id=100706
- Principles: https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation, https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games
- Squash/stretch anchors: https://schoolofmotion.com/blog/squash-stretch-after-effects
- Overlap: https://rebusfarm.net/blog/follow-through-and-overlapping-action-the-animation-principle-that-prevents-stiff-motion
- Idle: https://blog.animschool.edu/2024/06/14/breathing-life-into-idle-animations
- Sticker making (heartbeat 100 -> 113, puffy shapes): https://skillbox.ru/media/design/animated-stickers-tg/
