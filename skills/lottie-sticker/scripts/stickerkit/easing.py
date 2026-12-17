"""Easing curves (cubic-bezier) and a tiny evaluator.

In Lottie each keyframe stores the easing of the segment that *starts* at it:
'o' = first control point (x1, y1), 'i' = second control point (x2, y2), both
in 0..1 time / value space - the same numbers as CSS cubic-bezier().

Rule of thumb for stickers: never use 'linear' for anything that has weight.
"""
from __future__ import annotations

from typing import Tuple, Union

Bezier = Tuple[float, float, float, float]
EaseLike = Union[str, Bezier, None]

EASES = {
    # --- general -----------------------------------------------------------
    "linear":      (0.0, 0.0, 1.0, 1.0),      # constant spins / scrolls ONLY
    "smooth":      (0.333, 0.0, 0.667, 1.0),  # After Effects "Easy Ease": pose to pose
    "sine":        (0.37, 0.0, 0.63, 1.0),    # between extremes of a swing / sway / float
    "in_sine":     (0.12, 0.0, 0.39, 0.0),    # extreme -> centre of a sine wave (speeds up)
    "out_sine":    (0.61, 1.0, 0.88, 1.0),    # centre -> extreme of a sine wave (slows down)
    "in_out":      (0.65, 0.0, 0.35, 1.0),    # cubic in-out: deliberate moves
    "strong":      (0.83, 0.0, 0.17, 1.0),    # quint in-out: snappy pose changes
    # --- leaving / arriving -------------------------------------------------
    "out":         (0.25, 1.0, 0.5, 1.0),     # quart out: arrive fast, settle softly
    "soft_out":    (0.33, 1.0, 0.68, 1.0),    # cubic out: gentle arrive
    "expo_out":    (0.16, 1.0, 0.30, 1.0),    # pops, bursts, things flung outward
    "in":          (0.5, 0.0, 0.75, 0.0),     # quart in: accelerating away
    "soft_in":     (0.32, 0.0, 0.67, 0.0),    # cubic in
    # --- gravity (exact parabola halves: y = t^2) ----------------------------
    "rise":        (0.333, 0.667, 0.667, 1.0),  # going up: decelerates to the apex
    "fall":        (0.333, 0.0, 0.667, 0.333),  # coming down: accelerates to the ground
    # --- character ------------------------------------------------------------
    "back_out":    (0.34, 1.56, 0.64, 1.0),   # ~10 % overshoot then settle, one segment
    "back_in":     (0.36, 0.0, 0.66, -0.56),  # ~10 % wind-up before going
    "back_in_out": (0.68, -0.6, 0.32, 1.6),
    "snap":        (0.5, 0.0, 0.1, 1.0),      # hold-then-snap (blinks, pops)
    "hold":        None,                      # step: jump to the next key's value
}


def resolve(ease: EaseLike) -> Union[Bezier, None]:
    """Name or tuple -> bezier tuple (None means hold/step)."""
    if ease is None or ease == "hold":
        return None
    if isinstance(ease, str):
        if ease not in EASES:
            raise KeyError(f"unknown ease {ease!r}; choose from {sorted(EASES)}")
        return EASES[ease]
    if len(ease) != 4:
        raise ValueError("custom ease must be (x1, y1, x2, y2)")
    x1, y1, x2, y2 = (float(v) for v in ease)
    if not (0 <= x1 <= 1 and 0 <= x2 <= 1):
        raise ValueError("ease x values must be within 0..1")
    return (x1, y1, x2, y2)


def bezier_y(b: Bezier, x: float) -> float:
    """Evaluate a CSS-style cubic-bezier easing at progress x (0..1)."""
    x1, y1, x2, y2 = b
    if (x1, y1, x2, y2) == (0.0, 0.0, 1.0, 1.0):
        return x

    def coord(t, a, c):
        mt = 1 - t
        return 3 * mt * mt * t * a + 3 * mt * t * t * c + t ** 3

    lo, hi = 0.0, 1.0
    t = x
    for _ in range(40):
        cx = coord(t, x1, x2)
        if abs(cx - x) < 1e-6:
            break
        if cx < x:
            lo = t
        else:
            hi = t
        t = (lo + hi) / 2
    return coord(t, y1, y2)
