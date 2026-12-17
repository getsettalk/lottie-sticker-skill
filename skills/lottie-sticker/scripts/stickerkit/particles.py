"""Particle helpers: bursts, rising streams, falling confetti - seeded and loop-safe.

Each particle is a normal Group made by a `make(parent, center, k)` factory
(any parts.* function works), animated with keyframes only (Telegram-safe).

    from stickerkit import particles, parts
    particles.rise(s, lambda g, c, k: parts.heart(g, c, 44), origin=(256, 180),
                   count=3, t0=0, t1=s.end)
"""
from __future__ import annotations

import math
import random
from typing import Callable, List, Optional, Sequence

from .core import Group

Factory = Callable[[Group, tuple, int], Group]


def burst(parent: Group, make: Factory, origin, t: float, count: int = 8, distance: float = 150,
          frames: float = 34, spread: float = 360, start_deg: float = -90, gravity: float = 40,
          spin: float = 180, seed: int = 7, scale_peak: float = 1.1, name="burst") -> List[Group]:
    """Pieces fly outward from origin (fast out, slow end), arc down a bit,
    rotate and shrink away. Classic celebration / impact burst."""
    rnd = random.Random(seed)
    ox, oy = origin
    out = []
    holder = parent.group(name, origin)
    for k in range(count):
        if spread >= 360:
            a = start_deg + 360.0 * k / count + rnd.uniform(-12, 12)
        else:
            a = start_deg - spread / 2 + spread * (k + 0.5) / count + rnd.uniform(-6, 6)
        d = distance * rnd.uniform(0.75, 1.1)
        dx, dy = math.cos(math.radians(a)) * d, math.sin(math.radians(a)) * d
        p = make(holder, origin, k)
        life = frames * rnd.uniform(0.85, 1.1)
        p.scale.key(t, [0, 0], "expo_out")
        p.scale.key(t + 6, [100 * scale_peak] * 2, "smooth")
        p.scale.key(t + life * 0.65, [90, 90], "soft_in")
        p.scale.key(t + life, [0, 0], "hold")
        p.position.key(t, [ox, oy], "expo_out")
        p.position.key(t + life * 0.6, [ox + dx * 0.9, oy + dy * 0.9], "fall")
        p.position.key(t + life, [ox + dx, oy + dy + gravity], "hold")
        if spin:
            p.rotation.key(t, 0, "out").key(t + life, rnd.uniform(0.5, 1) * spin * rnd.choice((-1, 1)), "hold")
        p.opacity.key(0, 0, "hold").key(t, 100, "hold").key(t + life, 0, "hold")
        out.append(p)
    return out


def rise(parent: Group, make: Factory, origin, count: int = 3, t0: float = 0, t1: float = 120,
         life: Optional[float] = None, height: float = 160, drift: float = 40, sway_px: float = 14,
         seed: int = 3, start_scale: float = 0.4, end_scale: float = 1.0, name="rise",
         wrap: bool = True) -> List[Group]:
    """Continuous stream drifting up and fading (hearts, Zzz, bubbles, notes).
    Loop-safe across [t0, t1]: particles crossing the loop seam are wrapped.
    wrap=False: a stream that STARTS at t0 (nothing in the air before it) - use it
    when [t0, t1] is only part of the sticker, or the wrapped copies show before t0."""
    rnd = random.Random(seed)
    L = t1 - t0
    life = life or L * 0.7
    ox, oy = origin
    holder = parent.group(name, origin)
    out = []
    for k in range(count):
        start = t0 + L * k / count
        dx = rnd.uniform(-drift, drift)
        for shift in ((0, -L) if wrap else (0,)):  # second copy covers the part that wraps
            s = start + shift
            if s + life <= t0 or s >= t1:
                continue
            p = make(holder, origin, k)
            p.scale.key(s, [100 * start_scale] * 2, "back_out")
            p.scale.key(s + life * 0.25, [100 * end_scale] * 2, "smooth")
            p.scale.key(s + life, [100 * end_scale * 0.85] * 2, "hold")
            steps = 4
            for j in range(steps + 1):
                f = j / steps
                x = ox + dx * f + (sway_px * math.sin(f * math.pi * 2) if sway_px else 0)
                p.position.key(s + life * f, [x, oy - height * f], "sine" if 0 < j < steps else "soft_out")
            p.opacity.key(s, 0, "soft_out").key(s + life * 0.15, 100, "smooth")
            p.opacity.key(s + life * 0.7, 100, "soft_in").key(s + life, 0, "hold")
            if s > t0:
                p.opacity.key(t0, 0, "hold")
            out.append(p)
    return out


def fall(parent: Group, make: Factory, top: float, xs: Sequence[float], t0: float = 0,
         t1: float = 120, life: float = 70, distance: float = 420, seed: int = 11,
         spin: float = 360, wobble: float = 26, name="fall") -> List[Group]:
    """Confetti / coins / snow falling from `top` by `distance`, loop-safe.
    Pieces pop in at the top and fade out near the bottom, so keep
    top >= ~30 and top + distance <= ~480 to stay inside the canvas."""
    rnd = random.Random(seed)
    L = t1 - t0
    holder = parent.group(name, (0, top))
    out = []
    n = len(xs)
    for k, x in enumerate(xs):
        start = t0 + L * k / n + rnd.uniform(0, L / n * 0.5)
        for shift in (0, -L):
            s = start + shift
            if s + life <= t0 or s >= t1:
                continue
            p = make(holder, (x, top), k)
            steps = 4
            for j in range(steps + 1):
                f = j / steps
                xx = x + wobble * math.sin(f * math.pi * 2 + k)
                p.position.key(s + life * f, [xx, top + distance * f], "linear")
            p.rotation.key(s, 0, "linear").key(s + life, spin * rnd.choice((-1, 1)), "hold")
            # appear and vanish INSIDE the canvas (Telegram: nothing may leave it)
            if s > t0:
                p.opacity.key(t0, 0, "hold")
            p.opacity.key(s, 0, "soft_out").key(s + 8, 100, "hold")
            p.opacity.key(s + life * 0.72, 100, "soft_in").key(s + life, 0, "hold")
            p.scale.key(s, [30, 30], "back_out").key(s + 10, [100, 100], "hold")
            out.append(p)
    return out


def orbit(parent: Group, make: Factory, center, radius: float = 90, count: int = 3,
          t0: float = 0, t1: float = 120, turns: float = 1.0, squash_y: float = 0.35,
          name="orbit") -> List[Group]:
    """Things circling a point on a tilted ellipse (dizzy stars, sparkles).
    Loop-safe when `turns` is a whole number."""
    cx, cy = center
    holder = parent.group(name, center)
    out = []
    steps = 16
    for k in range(count):
        p = make(holder, center, k)
        ph = 2 * math.pi * k / count
        for j in range(steps + 1):
            f = j / steps
            a = ph + f * 2 * math.pi * turns
            p.position.key(t0 + (t1 - t0) * f, [cx + radius * math.cos(a), cy + radius * squash_y * math.sin(a)],
                           "linear")
            depth = 0.75 + 0.25 * math.sin(a)
            p.scale.key(t0 + (t1 - t0) * f, [100 * depth] * 2, "linear")
        out.append(p)
    return out
