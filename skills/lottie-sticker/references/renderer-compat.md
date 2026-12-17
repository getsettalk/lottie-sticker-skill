# Will it play everywhere? Lottie feature support by renderer

stickerkit only emits the column marked "safe everywhere", so its output plays
the same in Telegram, browsers, Android, iOS, Flutter, React Native, Skottie and
dotLottie players. This page matters when you hand-edit JSON or import files.

## Safe everywhere (lottie-web svg/canvas, lottie-android, lottie-ios both engines, Skottie, rlottie / tlottie, ThorVG)

- shape layers, null layers, precomp layers, parenting, groups
- rectangles (with roundness), ellipses, bezier paths
- solid fills, linear + radial gradient fills
- strokes with cap / join / miter / dashes
- transforms: anchor, position, scale, rotation, opacity
- linear, bezier and hold keyframes
- trim paths
- (masks add/subtract and alpha mattes are supported by all, but Telegram forbids masks)

## Caveats

| Feature | Problem |
|---|---|
| star / polygon shape (`sr`) | forbidden by Telegram; draw `star_path()` instead |
| repeater (`rp`) | forbidden by Telegram; iOS main-thread engine unsupported |
| gradient stroke (`gs`) | forbidden by Telegram |
| merge paths (`mm`) | forbidden by Telegram; web, iOS, rlottie, tlottie, ThorVG ignore it; use one path with `fill_rule="evenodd"` for holes |
| luma mattes | Android and iOS unsupported |
| intersect masks | lottie-web unsupported |
| round corners (`rd`) | supported by players but outside spec 1.0.1; bake roundness into paths |
| offset path / zig-zag / pucker-bloat / twist (`op`, `zz`, `pb`, `tw`) | not in rlottie / tlottie / Android / iOS |
| skew (`sk`) | ignored by rlottie / tlottie - use rotation + scale or a path morph |
| expressions | lottie-web full build and ThorVG only |
| layer effects (blur, glow, shadow) | mostly web only; fake with radial gradients |
| text layers | do not render in rlottie / tlottie; draw letters as paths |
| blend modes | partial on Android, none in rlottie / tlottie |
| split position (`p.s = true`) | uneven; nest two groups for x / y instead |
| per-axis easing | rlottie uses the first axis only |
| 3-D, images, auto-orient, time remap | risky or forbidden |

## Version string

Write `"v": "5.7.4"` (stickerkit does). lottie-web applies legacy fixes to old
files (below 4.1.9 it divides colours by 255; below 4.4.18 it changes how
shapes close), so never write a low version.

## Players to test in

- Telegram: send the .tgs to yourself in Saved Messages (desktop or phone).
- Browser: the generated `.html` uses lottie-web (same engine as most web apps).
- rlottie: the `.sheet.png` / `.preview.gif` / validator visuals are rendered by it.
- Android / iOS / Flutter / React Native: lottie-android, lottie-ios, `lottie`
  (Flutter, a Dart port of lottie-android), `lottie-react-native`.
- dotLottie (`.lottie`): https://lottiefiles.com/preview or dotlottie-web (ThorVG).

## Sources

- https://github.com/airbnb/lottie/blob/master/supported-features.md
- https://lottie.github.io/lottie-spec/1.0.1/
- https://github.com/Samsung/rlottie, https://github.com/dkaraush/tlottie
- https://github.com/thorvg/thorvg/wiki/Lottie-Support
- https://github.com/airbnb/lottie-web/blob/master/player/js/utils/DataManager.js
- https://github.com/airbnb/lottie-android/blob/master/lottie/src/main/java/com/airbnb/lottie/LottieFeatureFlag.java
