"""Colours: parsing, shading and ready-made sticker palettes.

Every colour in stickerkit can be written as '#RGB', '#RRGGBB', '#RRGGBBAA',
'rgb(…)', a CSS name from the small table below, or an (r, g, b[, a]) tuple
with 0-255 or 0-1 channels. Internally a colour is [r, g, b, a] in 0..1,
which is what Lottie stores.
"""
from __future__ import annotations

import colorsys
import re
from typing import List, Sequence, Union

ColorLike = Union[str, Sequence[float]]

NAMED = {
    "white": "#FFFFFF", "black": "#000000", "red": "#FF3B30", "orange": "#FF9500",
    "yellow": "#FFCC00", "green": "#34C759", "mint": "#00C7BE", "teal": "#30B0C7",
    "cyan": "#32ADE6", "blue": "#007AFF", "indigo": "#5856D6", "purple": "#AF52DE",
    "pink": "#FF2D55", "brown": "#A2845E", "gray": "#8E8E93", "grey": "#8E8E93",
    "transparent": "#00000000",
}


def rgba(c: ColorLike) -> List[float]:
    """Normalise any colour form to [r, g, b, a] floats in 0..1."""
    if isinstance(c, str):
        s = c.strip()
        if s.lower() in NAMED:
            s = NAMED[s.lower()]
        if s.startswith("#"):
            h = s[1:]
            if len(h) in (3, 4):
                h = "".join(ch * 2 for ch in h)
            if len(h) == 6:
                h += "FF"
            if len(h) != 8:
                raise ValueError(f"bad hex colour {c!r}")
            return [int(h[k:k + 2], 16) / 255.0 for k in (0, 2, 4, 6)]
        m = re.match(r"rgba?\(([^)]*)\)", s)
        if m:
            parts = [p.strip() for p in m.group(1).split(",")]
            r, g, b = (float(p.rstrip("%")) * (2.55 if p.endswith("%") else 1) for p in parts[:3])
            a = float(parts[3]) if len(parts) > 3 else 1.0
            return [r / 255, g / 255, b / 255, a]
        raise ValueError(f"unknown colour {c!r}")
    vals = list(c)
    if len(vals) == 3:
        vals.append(1.0 if max(vals) <= 1 else 255)
    if max(vals[:3]) > 1.0:
        vals = [v / 255.0 for v in vals[:3]] + [vals[3] / 255.0 if vals[3] > 1 else vals[3]]
    return [float(v) for v in vals]


def hex_of(c: ColorLike) -> str:
    r, g, b, a = rgba(c)
    out = "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))
    return out if a >= 0.999 else out + "%02X" % round(a * 255)


def mix(c1: ColorLike, c2: ColorLike, t: float) -> List[float]:
    a, b = rgba(c1), rgba(c2)
    return [a[k] + (b[k] - a[k]) * t for k in range(4)]


def shade(c: ColorLike, amount: float = 0.2) -> List[float]:
    """Darker version. Shifts hue a little toward purple by the SHORTEST way
    round the colour wheel, like a painter would (yellow/orange shadows go
    warmer, greens and blues go cooler) instead of mixing with grey."""
    r, g, b, a = rgba(c)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s > 0.05:
        d = ((0.78 - h + 0.5) % 1.0) - 0.5
        h = (h + d * 0.3 * amount) % 1.0
    l = max(0.0, l * (1 - amount))
    s = min(1.0, s * (1 + amount * 0.35))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return [r, g, b, a]


def multiply(c: ColorLike, m: ColorLike = "#E4DAF2") -> List[float]:
    """Multiply blend (how artists lay a shadow tone over flat colour). The
    default lavender gives soft cel shading that suits every fill colour."""
    a, b = rgba(c), rgba(m)
    return [a[0] * b[0], a[1] * b[1], a[2] * b[2], a[3]]


def tint(c: ColorLike, amount: float = 0.2) -> List[float]:
    """Lighter version (for highlights / rim light)."""
    r, g, b, a = rgba(c)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(1.0, l + (1 - l) * amount)
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return [r, g, b, a]


def with_alpha(c: ColorLike, alpha: float) -> List[float]:
    r, g, b, _ = rgba(c)
    return [r, g, b, alpha]


def outline_for(c: ColorLike, amount: float = 0.55) -> List[float]:
    """A coloured outline (darker, more saturated) instead of flat black.

    Coloured outlines are a hallmark of premium sticker art: they read as
    'ink' on light chat backgrounds yet never look harsh on dark ones.
    """
    return shade(c, amount)


# Palettes: base / shadow / highlight / outline per role. Pick one and stay in it.
PALETTES = {
    "sunny": {"skin": "#FFD45C", "shadow": "#F2A93B", "light": "#FFF1B8",
              "outline": "#7A4A12", "accent": "#FF6B6B", "blush": "#FF8FA3"},
    "bunny": {"skin": "#FFFFFF", "shadow": "#E3DDF5", "light": "#FFFFFF",
              "outline": "#4B3A78", "accent": "#8B5CF6", "blush": "#FFB3C7"},
    "mint": {"skin": "#7EE0C3", "shadow": "#3FBF9C", "light": "#C9F7E8",
             "outline": "#1D5E4E", "accent": "#FFB547", "blush": "#FF9AA8"},
    "berry": {"skin": "#FF7AA8", "shadow": "#E0457E", "light": "#FFC2D8",
              "outline": "#6E1638", "accent": "#FFD166", "blush": "#FF4F8B"},
    "sky": {"skin": "#7CC4FF", "shadow": "#3C8FE0", "light": "#CFE9FF",
            "outline": "#16406E", "accent": "#FFD166", "blush": "#FF9AB5"},
    "night": {"skin": "#5B5F97", "shadow": "#3C3F70", "light": "#8C90C9",
              "outline": "#1C1E3B", "accent": "#FFD166", "blush": "#FF8FA3"},
}

# Emoji-style face yellow, matching the familiar look of animated emoji.
EMOJI_YELLOW = {"top": "#FFE36E", "bottom": "#FFB830", "outline": "#B86A00",
                "mouth": "#7A3B00", "tongue": "#FF6F7D", "tear": "#5BC0FF"}
