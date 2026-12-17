"""Bezier paths, primitive shapes, SVG path parsing and 2-D transforms.

Coordinates are canvas pixels (512 x 512 by default), y grows downwards,
angles are degrees clockwise (the Lottie / SVG convention).

A `Path` is a list of vertices with *relative* in/out tangents, exactly the
shape model Lottie uses (`v`, `i`, `o`, `c`). Everything that draws a curve in
stickerkit ends up as a Path or as a native Lottie primitive (ellipse, rect,
star), so morphing, transforming and exporting all work on one type.
"""
from __future__ import annotations

import math
import re
from typing import Iterable, List, Optional, Sequence, Tuple

Point = Tuple[float, float]
KAPPA = 0.5522847498307936  # control-point ratio for a quarter circle


# --------------------------------------------------------------------------- #
#  2-D affine matrix  (a, b, c, d, e, f)  ->  x' = a*x + c*y + e ; y' = b*x + d*y + f
# --------------------------------------------------------------------------- #
class Matrix:
    __slots__ = ("a", "b", "c", "d", "e", "f")

    def __init__(self, a=1.0, b=0.0, c=0.0, d=1.0, e=0.0, f=0.0):
        self.a, self.b, self.c, self.d, self.e, self.f = a, b, c, d, e, f

    def __matmul__(self, o: "Matrix") -> "Matrix":
        # self applied after o
        return Matrix(
            self.a * o.a + self.c * o.b,
            self.b * o.a + self.d * o.b,
            self.a * o.c + self.c * o.d,
            self.b * o.c + self.d * o.d,
            self.a * o.e + self.c * o.f + self.e,
            self.b * o.e + self.d * o.f + self.f,
        )

    def apply(self, p: Point) -> Point:
        x, y = p
        return (self.a * x + self.c * y + self.e, self.b * x + self.d * y + self.f)

    def apply_vec(self, v: Point) -> Point:
        x, y = v
        return (self.a * x + self.c * y, self.b * x + self.d * y)

    def is_identity(self) -> bool:
        return (self.a, self.b, self.c, self.d, self.e, self.f) == (1, 0, 0, 1, 0, 0)

    @staticmethod
    def translate(tx, ty=0.0):
        return Matrix(1, 0, 0, 1, tx, ty)

    @staticmethod
    def scale(sx, sy=None):
        return Matrix(sx, 0, 0, sx if sy is None else sy, 0, 0)

    @staticmethod
    def rotate(deg, cx=0.0, cy=0.0):
        r = math.radians(deg)
        m = Matrix(math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0)
        if cx or cy:
            return Matrix.translate(cx, cy) @ m @ Matrix.translate(-cx, -cy)
        return m

    @staticmethod
    def skew_x(deg):
        return Matrix(1, 0, math.tan(math.radians(deg)), 1, 0, 0)

    @staticmethod
    def skew_y(deg):
        return Matrix(1, math.tan(math.radians(deg)), 0, 1, 0, 0)


# --------------------------------------------------------------------------- #
#  Path
# --------------------------------------------------------------------------- #
class Path:
    """Cubic bezier path in Lottie form: vertices + relative tangents."""

    __slots__ = ("v", "i", "o", "closed")

    def __init__(self, v=None, i=None, o=None, closed=True):
        self.v: List[Point] = [tuple(map(float, p)) for p in (v or [])]
        n = len(self.v)
        self.i: List[Point] = [tuple(map(float, p)) for p in (i or [(0.0, 0.0)] * n)]
        self.o: List[Point] = [tuple(map(float, p)) for p in (o or [(0.0, 0.0)] * n)]
        self.closed = bool(closed)
        if not (len(self.i) == len(self.o) == n):
            raise ValueError("Path: v, i and o must have the same length")

    # ---- construction helpers ------------------------------------------- #
    def copy(self) -> "Path":
        return Path(list(self.v), list(self.i), list(self.o), self.closed)

    def __len__(self):
        return len(self.v)

    def __repr__(self):
        return f"Path({len(self.v)} pts, closed={self.closed})"

    # ---- transforms ------------------------------------------------------ #
    def transformed(self, m: Matrix) -> "Path":
        return Path(
            [m.apply(p) for p in self.v],
            [m.apply_vec(t) for t in self.i],
            [m.apply_vec(t) for t in self.o],
            self.closed,
        )

    def translated(self, dx, dy) -> "Path":
        return self.transformed(Matrix.translate(dx, dy))

    def scaled(self, sx, sy=None, cx=0.0, cy=0.0) -> "Path":
        m = Matrix.translate(cx, cy) @ Matrix.scale(sx, sy) @ Matrix.translate(-cx, -cy)
        return self.transformed(m)

    def rotated(self, deg, cx=0.0, cy=0.0) -> "Path":
        return self.transformed(Matrix.rotate(deg, cx, cy))

    def reversed(self) -> "Path":
        """Same outline, opposite direction (swaps in/out tangents)."""
        return Path(self.v[::-1], self.o[::-1], self.i[::-1], self.closed)

    # ---- measurements ---------------------------------------------------- #
    def segments(self):
        """Yield (p0, c1, c2, p3) absolute cubic segments."""
        n = len(self.v)
        last = n if self.closed else n - 1
        for k in range(last):
            a, b = k, (k + 1) % n
            p0 = self.v[a]
            p3 = self.v[b]
            c1 = (p0[0] + self.o[a][0], p0[1] + self.o[a][1])
            c2 = (p3[0] + self.i[b][0], p3[1] + self.i[b][1])
            yield p0, c1, c2, p3

    def bbox(self) -> Tuple[float, float, float, float]:
        xs, ys = [], []
        for p0, c1, c2, p3 in self.segments():
            for t in (0, 0.25, 0.5, 0.75, 1):
                x, y = cubic_point(p0, c1, c2, p3, t)
                xs.append(x)
                ys.append(y)
        if not xs:
            xs = [p[0] for p in self.v]
            ys = [p[1] for p in self.v]
        return min(xs), min(ys), max(xs), max(ys)

    def center(self) -> Point:
        x0, y0, x1, y1 = self.bbox()
        return ((x0 + x1) / 2, (y0 + y1) / 2)

    # ---- editing ---------------------------------------------------------- #
    def subdivided(self, seg_index: int, t: float = 0.5) -> "Path":
        """Split one segment at parameter t (adds a vertex, keeps the outline)."""
        segs = list(self.segments())
        p0, c1, c2, p3 = segs[seg_index]
        (a, b, c, d, e, f, g) = split_cubic(p0, c1, c2, p3, t)
        n = len(self.v)
        k, k1 = seg_index, (seg_index + 1) % n
        v, i, o = list(self.v), list(self.i), list(self.o)
        o[k] = (b[0] - a[0], b[1] - a[1])
        new_v = d
        new_i = (c[0] - d[0], c[1] - d[1])
        new_o = (e[0] - d[0], e[1] - d[1])
        i[k1] = (f[0] - g[0], f[1] - g[1])
        v.insert(k + 1, new_v)
        i.insert(k + 1, new_i)
        o.insert(k + 1, new_o)
        return Path(v, i, o, self.closed)

    def with_vertex_count(self, n: int) -> "Path":
        """Add vertices (splitting the longest segments) until len == n.

        Shape morphing in Lottie needs both keyframes to have the same vertex
        count; this keeps the outline identical while adding points.
        """
        p = self.copy()
        if len(p) > n:
            raise ValueError(f"path has {len(p)} vertices, cannot reduce to {n}")
        while len(p) < n:
            lengths = [approx_length(*s) for s in p.segments()]
            k = max(range(len(lengths)), key=lambda j: lengths[j])
            p = p.subdivided(k, 0.5)
        return p

    def to_lottie(self, precision: int = 2) -> dict:
        r = lambda pts: [[round(x, precision), round(y, precision)] for x, y in pts]
        return {"i": r(self.i), "o": r(self.o), "v": r(self.v), "c": self.closed}


def match_paths(a: Path, b: Path) -> Tuple[Path, Path]:
    """Return copies of a and b with equal vertex counts (for morphing)."""
    n = max(len(a), len(b))
    return a.with_vertex_count(n), b.with_vertex_count(n)


# --------------------------------------------------------------------------- #
#  Bezier math
# --------------------------------------------------------------------------- #
def lerp(a: Point, b: Point, t: float) -> Point:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def cubic_point(p0, c1, c2, p3, t) -> Point:
    mt = 1 - t
    x = mt ** 3 * p0[0] + 3 * mt * mt * t * c1[0] + 3 * mt * t * t * c2[0] + t ** 3 * p3[0]
    y = mt ** 3 * p0[1] + 3 * mt * mt * t * c1[1] + 3 * mt * t * t * c2[1] + t ** 3 * p3[1]
    return (x, y)


def split_cubic(p0, c1, c2, p3, t):
    """de Casteljau split. Returns p0, q1, q2, mid, r1, r2, p3."""
    a = lerp(p0, c1, t)
    b = lerp(c1, c2, t)
    c = lerp(c2, p3, t)
    d = lerp(a, b, t)
    e = lerp(b, c, t)
    m = lerp(d, e, t)
    return p0, a, d, m, e, c, p3


def approx_length(p0, c1, c2, p3, steps=12) -> float:
    total, prev = 0.0, p0
    for s in range(1, steps + 1):
        q = cubic_point(p0, c1, c2, p3, s / steps)
        total += math.hypot(q[0] - prev[0], q[1] - prev[1])
        prev = q
    return total


# --------------------------------------------------------------------------- #
#  Primitive shapes as Paths (use these when you need to morph or bend them)
# --------------------------------------------------------------------------- #
def ellipse_path(cx, cy, rx, ry=None) -> Path:
    """4-point ellipse, starting at the top, clockwise (same as Lottie 'el')."""
    ry = rx if ry is None else ry
    kx, ky = rx * KAPPA, ry * KAPPA
    v = [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]
    i = [(-kx, 0), (0, -ky), (kx, 0), (0, ky)]
    o = [(kx, 0), (0, ky), (-kx, 0), (0, -ky)]
    return Path(v, i, o, True)


def circle_path(cx, cy, r) -> Path:
    return ellipse_path(cx, cy, r, r)


def rect_path(cx, cy, w, h, radius=0.0) -> Path:
    """Rounded rectangle centred on (cx, cy). radius is clamped to half side."""
    hw, hh = w / 2, h / 2
    r = max(0.0, min(radius, hw, hh))
    if r <= 0:
        v = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)]
        return Path(v, closed=True)
    k = r * KAPPA
    x0, x1, y0, y1 = cx - hw, cx + hw, cy - hh, cy + hh
    v = [
        (x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
        (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r),
    ]
    i = [(-k, 0), (0, 0), (0, -k), (0, 0), (k, 0), (0, 0), (0, k), (0, 0)]
    o = [(0, 0), (k, 0), (0, 0), (0, k), (0, 0), (-k, 0), (0, 0), (0, -k)]
    return Path(v, i, o, True)


def polygon_path(points: Sequence[Point], closed=True) -> Path:
    """Straight-edged polygon / polyline."""
    return Path(list(points), closed=closed)


def smooth_path(points: Sequence[Point], closed=True, tension=1.0) -> Path:
    """Smooth curve through every point (Catmull-Rom -> cubic bezier).

    tension 1.0 = classic Catmull-Rom; lower = tighter corners, higher = rounder.
    Great for blobs, hair tufts, flames, clouds and organic outlines.
    """
    pts = [tuple(map(float, p)) for p in points]
    n = len(pts)
    if n < 2:
        raise ValueError("smooth_path needs at least 2 points")
    v, i, o = [], [], []
    for k in range(n):
        if closed:
            prev, nxt = pts[(k - 1) % n], pts[(k + 1) % n]
        else:
            prev = pts[k - 1] if k > 0 else pts[k]
            nxt = pts[k + 1] if k < n - 1 else pts[k]
        tx = (nxt[0] - prev[0]) / 6 * tension
        ty = (nxt[1] - prev[1]) / 6 * tension
        v.append(pts[k])
        i.append((-tx, -ty))
        o.append((tx, ty))
    if not closed:
        i[0] = (0.0, 0.0)
        o[-1] = (0.0, 0.0)
    return Path(v, i, o, closed)


def star_path(cx, cy, points=5, outer=100.0, inner=45.0, rotation=0.0, roundness=0.0) -> Path:
    """Star as a Path. roundness 0..1 softens the tips (cute 'puffy' stars)."""
    verts = []
    for k in range(points * 2):
        r = outer if k % 2 == 0 else inner
        a = math.radians(rotation - 90 + k * 180.0 / points)
        verts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    if roundness <= 0:
        return Path(verts, closed=True)
    return smooth_path(verts, True, tension=roundness * 1.2)


def heart_path(cx, cy, size=100.0) -> Path:
    """A plump, symmetric heart. size = full width in px."""
    s = size / 100.0
    # notch, right lobe top, right side, bottom tip, left side, left lobe top
    v = [(0, -20), (26, -44), (50, -14), (0, 46), (-50, -14), (-26, -44)]
    i = [(-6, -16), (-14, 0), (0, -17), (22, -20), (0, 20), (-14, 0)]
    o = [(6, -16), (14, 0), (0, 20), (-22, -20), (0, -17), (14, 0)]
    return Path(
        [(cx + x * s, cy + y * s) for x, y in v],
        [(x * s, y * s) for x, y in i],
        [(x * s, y * s) for x, y in o],
        True,
    )


def drop_path(cx, cy, size=40.0) -> Path:
    """Tear / sweat drop pointing up; (cx, cy) = centre of the round part."""
    r = size / 2
    k = r * KAPPA
    v = [(cx, cy - r * 2.1), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    i = [(0, 0), (r * 0.15, -r * 0.9), (k, 0), (0, k)]
    o = [(0, 0), (0, k), (-k, 0), (-r * 0.15, -r * 0.9)]
    return Path(v, i, o, True)


def sparkle_path(cx, cy, size=40.0, thinness=0.22) -> Path:
    """4-point 'twinkle' star with concave sides (the classic sticker sparkle)."""
    r = size / 2
    w = r * thinness
    v = [(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w),
         (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)]
    pull = 0.55
    out = []
    for k, p in enumerate(v):
        out.append(p)
    i = [(0, 0)] * 8
    o = [(0, 0)] * 8
    # pull the inner corners toward the centre with curved edges
    for k in range(0, 8, 2):
        tip = v[k]
        nxt_inner = v[(k + 1) % 8]
        prv_inner = v[(k - 1) % 8]
        o[k] = ((nxt_inner[0] - tip[0]) * pull, (nxt_inner[1] - tip[1]) * pull)
        i[k] = ((prv_inner[0] - tip[0]) * pull, (prv_inner[1] - tip[1]) * pull)
    return Path(out, i, o, True)


def arc_path(cx, cy, r, start_deg, end_deg, ry=None) -> Path:
    """Open circular/elliptical arc (degrees, 0 = 3 o'clock, clockwise)."""
    ry = r if ry is None else ry
    sweep = end_deg - start_deg
    nseg = max(1, int(math.ceil(abs(sweep) / 90.0)))
    step = sweep / nseg
    v, i, o = [], [], []
    for k in range(nseg + 1):
        a = math.radians(start_deg + step * k)
        v.append((cx + r * math.cos(a), cy + ry * math.sin(a)))
    h = 4.0 / 3.0 * math.tan(math.radians(step) / 4.0)
    for k in range(nseg + 1):
        a = math.radians(start_deg + step * k)
        tx, ty = -r * math.sin(a) * h, ry * math.cos(a) * h
        i.append((-tx, -ty) if k > 0 else (0.0, 0.0))
        o.append((tx, ty) if k < nseg else (0.0, 0.0))
    return Path(v, i, o, False)


def line_path(p0: Point, p1: Point) -> Path:
    return Path([p0, p1], closed=False)


def curve_path(p0: Point, ctrl: Point, p1: Point) -> Path:
    """Open quadratic-looking curve from p0 to p1 bending toward ctrl.

    Handy for smiles, eyebrows, closed eyes (^ ^), whiskers and arms.
    """
    c1 = (p0[0] + (ctrl[0] - p0[0]) * 2 / 3, p0[1] + (ctrl[1] - p0[1]) * 2 / 3)
    c2 = (p1[0] + (ctrl[0] - p1[0]) * 2 / 3, p1[1] + (ctrl[1] - p1[1]) * 2 / 3)
    return Path([p0, p1], [(0, 0), (c2[0] - p1[0], c2[1] - p1[1])],
                [(c1[0] - p0[0], c1[1] - p0[1]), (0, 0)], closed=False)


# --------------------------------------------------------------------------- #
#  SVG path data  ->  list of Paths
# --------------------------------------------------------------------------- #
_TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


def parse_svg_path(d: str) -> List[Path]:
    """Parse an SVG `d` attribute into Paths (one per subpath).

    Supports M L H V C S Q T A Z (absolute + relative). Quadratics and arcs are
    converted to cubics, so the result is always Lottie-ready.
    """
    toks = _TOKEN.findall(d)
    paths: List[Path] = []
    cur: Optional[dict] = None
    x = y = 0.0
    sx = sy = 0.0
    last_c2 = None  # for S
    last_q = None   # for T
    cmd = None
    k = 0

    def start(px, py):
        return {"v": [(px, py)], "i": [(0.0, 0.0)], "o": [(0.0, 0.0)], "closed": False}

    def add_cubic(c1, c2, p):
        nonlocal x, y
        cur["o"][-1] = (c1[0] - x, c1[1] - y)
        cur["v"].append(p)
        cur["i"].append((c2[0] - p[0], c2[1] - p[1]))
        cur["o"].append((0.0, 0.0))
        x, y = p

    def finish(closed):
        nonlocal cur
        if cur and len(cur["v"]) > 1:
            v, i, o = cur["v"], cur["i"], cur["o"]
            if closed:
                # merge closing duplicate vertex
                if math.hypot(v[-1][0] - v[0][0], v[-1][1] - v[0][1]) < 1e-6:
                    i[0] = i[-1]
                    v.pop(); i.pop(); o.pop()
            paths.append(Path(v, i, o, closed))
        cur = None

    def num():
        nonlocal k
        val = float(toks[k])
        k += 1
        return val

    while k < len(toks):
        t = toks[k]
        if re.match(r"[A-Za-z]", t):
            cmd = t
            k += 1
            if cmd in "Zz":
                finish(True)
                x, y = sx, sy
                last_c2 = last_q = None
                continue
        if cmd is None:
            raise ValueError("SVG path must start with a command")
        rel = cmd.islower()
        C = cmd.upper()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if C == "M":
            finish(False)
            x, y = num() + ox, num() + oy
            sx, sy = x, y
            cur = start(x, y)
            cmd = "l" if rel else "L"
            last_c2 = last_q = None
            continue
        if cur is None:
            cur = start(x, y)
        if C == "L":
            p = (num() + ox, num() + oy)
            add_cubic((x, y), p, p)
            last_c2 = last_q = None
        elif C == "H":
            p = (num() + ox, y)
            add_cubic((x, y), p, p)
            last_c2 = last_q = None
        elif C == "V":
            p = (x, num() + oy)
            add_cubic((x, y), p, p)
            last_c2 = last_q = None
        elif C == "C":
            c1 = (num() + ox, num() + oy)
            c2 = (num() + ox, num() + oy)
            p = (num() + ox, num() + oy)
            add_cubic(c1, c2, p)
            last_c2, last_q = c2, None
        elif C == "S":
            c1 = (2 * x - last_c2[0], 2 * y - last_c2[1]) if last_c2 else (x, y)
            c2 = (num() + ox, num() + oy)
            p = (num() + ox, num() + oy)
            add_cubic(c1, c2, p)
            last_c2, last_q = c2, None
        elif C == "Q":
            q = (num() + ox, num() + oy)
            p = (num() + ox, num() + oy)
            c1 = (x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y))
            c2 = (p[0] + 2 / 3 * (q[0] - p[0]), p[1] + 2 / 3 * (q[1] - p[1]))
            add_cubic(c1, c2, p)
            last_q, last_c2 = q, None
        elif C == "T":
            q = (2 * x - last_q[0], 2 * y - last_q[1]) if last_q else (x, y)
            p = (num() + ox, num() + oy)
            c1 = (x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y))
            c2 = (p[0] + 2 / 3 * (q[0] - p[0]), p[1] + 2 / 3 * (q[1] - p[1]))
            add_cubic(c1, c2, p)
            last_q, last_c2 = q, None
        elif C == "A":
            rx, ry, rot = num(), num(), num()
            large, sweep = int(num()), int(num())
            p = (num() + ox, num() + oy)
            for c1, c2, q in arc_to_cubics((x, y), rx, ry, rot, large, sweep, p):
                add_cubic(c1, c2, q)
            last_c2 = last_q = None
        else:
            raise ValueError(f"unsupported SVG path command {cmd}")
    finish(False)
    return paths


def arc_to_cubics(p0, rx, ry, phi_deg, large, sweep, p1):
    """SVG elliptical arc -> list of (c1, c2, end) cubic segments."""
    if rx == 0 or ry == 0:
        return [(p0, p1, p1)]
    phi = math.radians(phi_deg)
    cphi, sphi = math.cos(phi), math.sin(phi)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1p = cphi * dx + sphi * dy
    y1p = -sphi * dx + cphi * dy
    rx, ry = abs(rx), abs(ry)
    lam = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num_ = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(max(0.0, num_ / den)) if den else 0.0
    if large == sweep:
        coef = -coef
    cxp = coef * rx * y1p / ry
    cyp = -coef * ry * x1p / rx
    cx = cphi * cxp - sphi * cyp + (p0[0] + p1[0]) / 2
    cy = sphi * cxp + cphi * cyp + (p0[1] + p1[1]) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    nseg = max(1, int(math.ceil(abs(dt) / (math.pi / 2))))
    step = dt / nseg
    h = 4.0 / 3.0 * math.tan(step / 4)
    out = []

    def pt(t):
        x = cx + rx * math.cos(t) * cphi - ry * math.sin(t) * sphi
        y = cy + rx * math.cos(t) * sphi + ry * math.sin(t) * cphi
        return (x, y)

    def deriv(t):
        x = -rx * math.sin(t) * cphi - ry * math.cos(t) * sphi
        y = -rx * math.sin(t) * sphi + ry * math.cos(t) * cphi
        return (x, y)

    t = t1
    for _ in range(nseg):
        a, b = t, t + step
        pa, pb = pt(a), pt(b)
        da, db = deriv(a), deriv(b)
        c1 = (pa[0] + h * da[0], pa[1] + h * da[1])
        c2 = (pb[0] - h * db[0], pb[1] - h * db[1])
        out.append((c1, c2, pb))
        t = b
    return out


def parse_svg_transform(s: str) -> Matrix:
    """Parse an SVG transform attribute (translate/scale/rotate/skew/matrix)."""
    m = Matrix()
    if not s:
        return m
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s):
        a = [float(v) for v in re.split(r"[\s,]+", args.strip()) if v]
        if name == "translate":
            t = Matrix.translate(a[0], a[1] if len(a) > 1 else 0)
        elif name == "scale":
            t = Matrix.scale(a[0], a[1] if len(a) > 1 else a[0])
        elif name == "rotate":
            t = Matrix.rotate(a[0], a[1], a[2]) if len(a) == 3 else Matrix.rotate(a[0])
        elif name == "skewX":
            t = Matrix.skew_x(a[0])
        elif name == "skewY":
            t = Matrix.skew_y(a[0])
        elif name == "matrix":
            t = Matrix(*a[:6])
        else:
            continue
        m = m @ t
    return m


def ribbon_path(origin, angle: float = 0.0, length: float = 200.0, width: float = 40.0,
                phase: float = 0.0, amp: float = 18.0, wavelength: Optional[float] = None,
                taper: float = 0.0, segments: int = 8, pinned: bool = True,
                square_ends: bool = False) -> Path:
    """A soft strip whose centre line is a travelling sine wave.

    origin: where the strip is attached; angle: direction it points (deg, 0 = right,
    90 = down). amp grows from 0 at the origin to full at the free end when
    pinned=True (a flag on a pole, a tail on a body). taper 0..1 narrows the free
    end (tails, flames, ribbons). square_ends=True keeps crisp corners (flags,
    banners); otherwise the ends are rounded. Vertex count depends only on
    `segments`, so every phase morphs cleanly - feed it to motion.ripple().
    """
    wl = wavelength or length
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)          # along the strip
    nx, ny = -uy, ux                           # normal
    ox, oy = origin
    centre, normals, halfw = [], [], []
    for k in range(segments + 1):
        s_ = length * k / segments
        w = (s_ / length) if pinned else 1.0
        d = amp * w * math.sin(2 * math.pi * s_ / wl - phase)
        # slope of the displacement -> local normal, so the width stays even
        ds = 1e-3 * length
        w2 = ((s_ + ds) / length) if pinned else 1.0
        d2 = amp * w2 * math.sin(2 * math.pi * (s_ + ds) / wl - phase)
        slope = (d2 - d) / ds
        tx, ty = ux + nx * slope, uy + ny * slope
        tl = math.hypot(tx, ty) or 1.0
        centre.append((ox + ux * s_ + nx * d, oy + uy * s_ + ny * d))
        normals.append((-ty / tl, tx / tl))
        halfw.append(width / 2 * (1 - taper * s_ / length))
    left = [(c[0] + n_[0] * h, c[1] + n_[1] * h) for c, n_, h in zip(centre, normals, halfw)]
    right = [(c[0] - n_[0] * h, c[1] - n_[1] * h) for c, n_, h in zip(centre, normals, halfw)]
    if not square_ends:
        return smooth_path(left + right[::-1], closed=True, tension=1.0)

    def edge(points):
        p = smooth_path(points, closed=False)
        return p.v, p.i, p.o

    lv, li, lo = edge(left)
    rv, ri, ro = edge(right[::-1])
    return Path(lv + rv, li + ri, lo + ro, closed=True)


def flag_path(pole_top, width: float = 180.0, height: float = 120.0, phase: float = 0.0,
              amp: float = 14.0, waves: float = 1.0, segments: int = 8) -> Path:
    """A cloth flag hanging from a vertical pole at pole_top, waving to the right."""
    x, y = pole_top
    return ribbon_path((x, y + height / 2), 0.0, width, height, phase, amp,
                       width / max(waves, 0.25), 0.0, segments, True, True)


def points_on_circle(cx, cy, r, n, start_deg=-90.0) -> List[Point]:
    """n evenly spaced points (useful for bursts and radial particle layouts)."""
    return [
        (cx + r * math.cos(math.radians(start_deg + 360.0 * k / n)),
         cy + r * math.sin(math.radians(start_deg + 360.0 * k / n)))
        for k in range(n)
    ]
