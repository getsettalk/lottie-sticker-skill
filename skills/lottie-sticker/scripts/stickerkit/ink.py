"""Hand-drawn ink: the difference between 'clip-art' and a pro sticker.

Professional sticker art is not uniform-width strokes around perfect ellipses.
It has:
  - brush lines that swell in the middle and taper to points (mouths, brows,
    closed eyes, hair strands, motion lines)       -> brush_path / Group via brush()
  - outlines that are thin on the lit side and heavier on the shadow side
                                                    -> toon()
  - soft organic silhouettes (mochi heads, squircles, rounded polygons)
                                                    -> mochi_path, squircle_path, rounded_polygon_path
  - one tone of cel shading hugging the shadow side, inside the silhouette
                                                    -> shade_path / toon(shade=...)
Lottie strokes are constant width, so all of this is done with FILLED shapes,
which every player (and Telegram) renders identically.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence, Tuple

from .color import rgba, shade as _shade_color, tint as _tint
from .core import Gradient, Group
from .geometry import Path, cubic_point, smooth_path

Point = Tuple[float, float]
LIGHT = -135.0          # degrees: light comes from the top-left (screen coords, y down)


# --------------------------------------------------------------------------- #
#  sampling
# --------------------------------------------------------------------------- #
def sample(path: Path, n: int) -> list:
    """n points evenly spaced by arc length along a path (closed or open)."""
    pts = []
    for seg in path.segments():
        for k in range(24):
            pts.append(cubic_point(*seg, k / 24))
    if not path.closed:
        pts.append(path.v[-1])
    else:
        pts.append(pts[0])
    d = [0.0]
    for a, b in zip(pts, pts[1:]):
        d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = d[-1] or 1.0
    out, j = [], 0
    count = n if path.closed else n - 1
    for k in range(n):
        target = total * k / count
        while j < len(d) - 2 and d[j + 1] < target:
            j += 1
        seg = d[j + 1] - d[j] or 1.0
        f = (target - d[j]) / seg
        a, b = pts[j], pts[j + 1]
        out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


def _area(pts) -> float:
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))


def _normals(pts, closed=True):
    """Unit outward normals (for a closed loop) / left normals (open line)."""
    n = len(pts)
    sign = 1.0
    if closed and _area(pts) < 0:
        sign = -1.0
    out = []
    for k in range(n):
        if closed:
            a, b = pts[k - 1], pts[(k + 1) % n]
        else:
            a, b = pts[max(k - 1, 0)], pts[min(k + 1, n - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        # screen coords (y down): for a clockwise-on-screen loop (area > 0) the outward normal is (ty, -tx)
        out.append((sign * ty / L, -sign * tx / L))
    return out


def _as_path(p) -> Path:
    if isinstance(p, Path):
        return p
    from .geometry import parse_svg_path
    return parse_svg_path(p)[0]


# --------------------------------------------------------------------------- #
#  organic shapes
# --------------------------------------------------------------------------- #
def squircle_path(cx, cy, w, h, n: float = 3.2, points: int = 16) -> Path:
    """Superellipse |x/a|^n + |y/b|^n = 1: rounder than a rect, fuller than an
    ellipse (n=2 ellipse, n=3-4 'squircle'). Great for heads, bodies, buttons."""
    a, b = w / 2, h / 2
    pts = []
    for k in range(points):
        t = 2 * math.pi * k / points - math.pi / 2
        c, s = math.cos(t), math.sin(t)
        x = a * math.copysign(abs(c) ** (2 / n), c)
        y = b * math.copysign(abs(s) ** (2 / n), s)
        pts.append((cx + x, cy + y))
    return smooth_path(pts, closed=True, tension=1.0)


def mochi_path(cx, cy, w, h, bottom: float = 0.12, flat: float = 0.15, n: float = 2.5,
               points: int = 20) -> Path:
    """Soft 'mochi' blob: a squircle whose lower half bulges out (bottom) and
    whose base is a little flatter (flat) - the classic kawaii head / body /
    loaf shape. (cx, cy) is the centre of the w x h box."""
    a, b = w / 2, h / 2
    pts = []
    for k in range(points):
        t = 2 * math.pi * k / points - math.pi / 2
        c, s = math.cos(t), math.sin(t)
        nn = n if s <= 0 else n * (1 + flat * 4)
        x = a * math.copysign(abs(c) ** (2 / nn), c)
        y = b * math.copysign(abs(s) ** (2 / nn), s)
        if y > 0:
            x *= 1 + bottom * (y / b)
        else:
            x *= 1 - bottom * 0.5 * (-y / b)
        pts.append((cx + x, cy + y))
    return smooth_path(pts, closed=True, tension=1.0)


def rounded_polygon_path(points: Sequence[Point], radius: float = 12.0) -> Path:
    """Polygon with every corner rounded (cat ears, paws, hats, bows, signs)."""
    pts = [tuple(map(float, p)) for p in points]
    n = len(pts)
    v, i, o = [], [], []
    k_ = 0.5523
    for k in range(n):
        p_prev, p, p_next = pts[k - 1], pts[k], pts[(k + 1) % n]
        d1 = (p_prev[0] - p[0], p_prev[1] - p[1])
        d2 = (p_next[0] - p[0], p_next[1] - p[1])
        l1, l2 = math.hypot(*d1) or 1.0, math.hypot(*d2) or 1.0
        r = min(radius, l1 * 0.45, l2 * 0.45)
        a = (p[0] + d1[0] / l1 * r, p[1] + d1[1] / l1 * r)
        b = (p[0] + d2[0] / l2 * r, p[1] + d2[1] / l2 * r)
        v.append(a)
        i.append((0.0, 0.0))
        o.append(((p[0] - a[0]) * k_, (p[1] - a[1]) * k_))
        v.append(b)
        i.append(((p[0] - b[0]) * k_, (p[1] - b[1]) * k_))
        o.append((0.0, 0.0))
    return Path(v, i, o, True)


# --------------------------------------------------------------------------- #
#  brush lines
# --------------------------------------------------------------------------- #
def brush_path(points: Sequence[Point], width: float = 10.0, taper: Tuple[float, float] = (0.3, 0.3),
               tip: float = 0.18, samples: int = 0, tension: float = 1.0, smooth: bool = True) -> Path:
    """A hand-inked line through `points` as a FILLED shape: full `width` in the
    middle, tapering to `tip`*width at the ends over the `taper` fraction of
    the length (0 = blunt round end). Same `samples` -> same vertex count,
    so brush lines morph cleanly (mouth shapes, eyelids). For outlines of
    closed shapes use toon() / outline_path() instead."""
    if smooth and len(points) > 2:
        centre_path = smooth_path(points, closed=False, tension=tension)
    else:                                   # polyline centre: keeps sharp corners (> < eyes, zigzags)
        centre_path = Path(list(points), closed=False)
    n = samples or max(8, min(24, 4 * len(points) + 4))
    c = sample(centre_path, n)
    nm = _normals(c, closed=False)
    t0, t1 = taper
    half = []
    for k in range(n):
        u = k / (n - 1)
        f = 1.0
        if t0 > 0 and u < t0:
            f = tip + (1 - tip) * math.sin(math.pi / 2 * u / t0)
        if t1 > 0 and u > 1 - t1:
            f = min(f, tip + (1 - tip) * math.sin(math.pi / 2 * (1 - u) / t1))
        half.append(width / 2 * f)
    left = [(p[0] + q[0] * h, p[1] + q[1] * h) for p, q, h in zip(c, nm, half)]
    right = [(p[0] - q[0] * h, p[1] - q[1] * h) for p, q, h in zip(c, nm, half)]
    # round caps: one extra point beyond each end
    def cap(p, q, h, dirn):
        return (p[0] + dirn[0] * h * 0.9, p[1] + dirn[1] * h * 0.9)
    d0 = (c[0][0] - c[1][0], c[0][1] - c[1][1]); L0 = math.hypot(*d0) or 1
    d1 = (c[-1][0] - c[-2][0], c[-1][1] - c[-2][1]); L1 = math.hypot(*d1) or 1
    end_cap = cap(c[-1], None, half[-1], (d1[0] / L1, d1[1] / L1))
    start_cap = cap(c[0], None, half[0], (d0[0] / L0, d0[1] / L0))
    ring = left + [end_cap] + right[::-1] + [start_cap]
    return smooth_path(ring, closed=True, tension=0.9 if smooth else 0.5)


def brush(parent: Group, points: Sequence[Point], color="#3B2A20", width: float = 10.0,
          taper=(0.3, 0.3), name: str = "ink", opacity: float = 100, **kw):
    """Draw a brush line (filled) into parent. Returns the Shape."""
    return parent.path(brush_path(points, width, taper, **kw), fill=color, name=name, opacity=opacity)


# --------------------------------------------------------------------------- #
#  variable-width outline + cel shade
# --------------------------------------------------------------------------- #
def _away(light: float):
    a = math.radians(light + 180.0)
    return math.cos(a), math.sin(a)


def outline_path(path, weight: Tuple[float, float] = (6.0, 13.0), light: float = LIGHT,
                 samples: int = 48) -> Path:
    """The shape grown outward by a width that is weight[0] on the side facing
    the light and weight[1] on the far side. Fill it with the line colour and
    draw the real fill on top -> a hand-inked, weighted outline."""
    p = _as_path(path)
    pts = sample(p, samples)
    nm = _normals(pts, True)
    ax, ay = _away(light)
    lo, hi = weight
    out = []
    for q, n_ in zip(pts, nm):
        f = 0.5 + 0.5 * (n_[0] * ax + n_[1] * ay)          # 0 = lit side, 1 = shadow side
        w = lo + (hi - lo) * (f ** 1.3)
        out.append((q[0] + n_[0] * w, q[1] + n_[1] * w))
    return smooth_path(out, closed=True, tension=1.0)


def shade_path(path, depth: float = 28.0, light: float = LIGHT, power: float = 1.6,
               samples: int = 48, inset: float = 0.0) -> Optional[Path]:
    """Cel-shading crescent inside the silhouette, thickest on the side away
    from the light (no masks needed). depth = max thickness in px."""
    p = _as_path(path)
    pts = sample(p, samples)
    nm = _normals(pts, True)
    ax, ay = _away(light)
    f = [max(0.0, n_[0] * ax + n_[1] * ay) ** power for n_ in nm]
    n = len(pts)
    on = [x > 0.04 for x in f]
    if not any(on):
        return None
    # rotate so that the lit run starts at index 0 (shaded arc is contiguous)
    start = next((k for k in range(n) if on[k] and not on[k - 1]), 0)
    idx = [(start + k) % n for k in range(n)]
    arc = [k for k in idx if on[k]]
    if len(arc) < 3:
        return None
    # extend one sample each side so the crescent tips close on the edge
    first, last = (arc[0] - 1) % n, (arc[-1] + 1) % n
    arc = [first] + arc + [last]
    outer = [(pts[k][0] - nm[k][0] * inset, pts[k][1] - nm[k][1] * inset) for k in arc]
    inner = [(pts[k][0] - nm[k][0] * (inset + depth * f[k]), pts[k][1] - nm[k][1] * (inset + depth * f[k]))
             for k in arc]
    return smooth_path(outer + inner[::-1][1:-1], closed=True, tension=0.85)


def toon(parent: Group, path, fill, line="#3B2A20", weight: Tuple[float, float] = (6.0, 12.0),
         shade: Optional[float] = None, shade_color=None, shade_opacity: float = 100,
         gloss: bool = False, light: float = LIGHT, name: str = "part", pivot=None,
         samples: Optional[int] = None) -> Group:
    """One inked part: weighted outline + fill (+ cel shade + gloss) in a Group.

    fill: colour or Gradient. shade: crescent depth in px (None = no shade);
    shade_color defaults to a slightly darker, cooler fill. Returns the Group
    (pivot at the part's centre unless given) so the part animates as one.
    """
    p = _as_path(path)
    x0, y0, x1, y1 = p.bbox()
    if samples is None:                 # ~1 vertex per 20 px of outline: smooth yet light
        from .geometry import approx_length
        per = sum(approx_length(*sg) for sg in p.segments())
        samples = int(max(16, min(44, per / 20)))
    g = parent.group(name, pivot or ((x0 + x1) / 2, (y0 + y1) / 2))
    if line is not None and weight and max(weight) > 0:
        g.path(outline_path(p, weight, light, samples), fill=line, name="line").silhouette = True
    g.path(p, fill=fill, name="fill")
    base = fill if not isinstance(fill, Gradient) else fill.stops[-1][1]
    if shade:
        sp = shade_path(p, shade, light, samples=samples)
        if sp is not None:
            g.path(sp, fill=shade_color or _shade_color(base, 0.14), opacity=shade_opacity, name="shade")
    if gloss:
        w, h = x1 - x0, y1 - y0
        la = math.radians(light)
        gx = (x0 + x1) / 2 + math.cos(la) * w * 0.26
        gy = (y0 + y1) / 2 + math.sin(la) * h * 0.30
        g.ellipse((gx, gy), (w * 0.16, h * 0.09), fill="#FFFFFF", opacity=70, name="gloss").rotation.set(-35)
    return g
