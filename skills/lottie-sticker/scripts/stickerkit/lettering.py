"""Hand lettering: short sticker words ("Hug Hug", "Miss you", "Congrats!") as vector shapes.

Telegram forbids Lottie text layers, so every letter here is drawn with paths:
a built-in single-stroke rounded marker font (round caps, round joins, true
circular / elliptical arcs) or, optionally, the outlines of any .ttf / .otf
font (needs fontTools).

    from stickerkit import lettering
    txt = lettering.text(s, "Hug Hug", center=(256, 120), size=72, style="bubble",
                         color="#FF8FB1")
    lettering.pop_letters(txt, t0=0, stagger=4)            # letters pop in one by one
    lettering.wave_letters(txt, 0, s.end, amp=6, period=60)  # loop-safe bob

Styles
  bubble   colour letter, dark outline, thick white border (the classic pack look)
  marker   one dark ink stroke + white border
  outline  ink stroke only (no border)
  plain    colour stroke only

Layering: for bubble / marker the white borders of ALL letters are drawn
first, then all dark outlines, then all fills, so a neighbour's border never
paints over a letter's outline. Each letter therefore lives in 2-3 "pass"
groups; a `Letter` handle keys every one of them at once, and it works with
any motion preset: `motion.pop_in(txt.letters[0], 10)`, `motion.jump(...)`.
The returned `Lettering` is itself a Group (pivot = `center`): move, scale or
pop the whole word with the normal Node helpers.
"""
from __future__ import annotations

import math
import random
import unicodedata
import zlib
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import motion
from .color import tint as _tint
from .core import Group, Stroke
from .geometry import Matrix, Path, cubic_point

Pt = Tuple[float, float]
Seg = Tuple[Pt, Pt, Pt, Pt]

# --------------------------------------------------------------------------- #
#  Em grid of the built-in font (font units, y UP, baseline 0)
# --------------------------------------------------------------------------- #
CAP = 70.0      # cap height
XH = 50.0       # x-height
ASC = 74.0      # ascender (b d h k l)
DESC = -22.0    # descender (g j p q y)
OV = 1.2        # overshoot of round shapes above / below the guide lines

# side-bearing gaps, in units of size / CAP (they scale with the text size)
_S = 7.0        # straight stem
_R = 5.0        # round bowl
_D = 2.0        # diagonal / open side (A V W X Y v w x y)
_N = 2.5        # bar end / overhang (E F L T r)
_P = 4.0        # punctuation

STYLES = {
    #          default stroke weight (fraction of size), passes back -> front
    "bubble":  (0.17, ("border", "outline", "fill")),
    "marker":  (0.15, ("border", "ink")),
    "outline": (0.12, ("ink",)),
    "plain":   (0.16, ("fill",)),
}
DEFAULT_COLOR = "#FF8FB1"
DEFAULT_INK = "#4A3426"

_TYPO = {
    "‘": "'", "’": "'", "‚": ",", "‛": "'", "′": "'",
    "“": '"', "”": '"', "„": '"', "″": '"',
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
    " ": " ", "\t": " ", " ": " ", " ": " ",
    "❤": "♥", "♡": "♥", "❣": "♥", "\U0001f496": "♥",
    "\U0001f495": "♥", "\U0001f497": "♥", "☆": "★", "⭐": "★",
    "♫": "♪", "♩": "♪", "\U0001f3b5": "♪",
    "×": "x", "ʼ": "'",
}


def _unit(dx, dy) -> Pt:
    L = math.hypot(dx, dy) or 1.0
    return (dx / L, dy / L)


def _ell(cx, cy, rx, ry, deg) -> Pt:
    a = math.radians(deg)
    return (cx + rx * math.cos(a), cy + ry * math.sin(a))


def _ell_d(rx, ry, deg) -> Pt:
    a = math.radians(deg)
    return (-rx * math.sin(a), ry * math.cos(a))


# --------------------------------------------------------------------------- #
#  Glyph pen (font units)
# --------------------------------------------------------------------------- #
class _Pen:
    """Builds one glyph skeleton from lines, true elliptical arcs and smooth
    Hermite curves. Open/closed stroked paths go to `strokes`, filled+stroked
    closed shapes (hearts, stars, note heads) to `solids`, round dots to `dots`."""

    def __init__(self, w: float):
        self.w = w
        self.strokes: List[Tuple[List[Seg], bool]] = []
        self.solids: List[List[Seg]] = []
        self.dots: List[Tuple[float, float, float]] = []
        self.counters: List[List[Seg]] = []   # enclosed holes (filled when a pass closes them)
        self._segs: Optional[List[Seg]] = None
        self._cur: Optional[Pt] = None
        self._start: Optional[Pt] = None
        self._dir: Optional[Pt] = None

    # ---- path state ------------------------------------------------------ #
    def _flush(self):
        if self._segs:
            self.strokes.append((self._segs, False))
        self._segs, self._cur, self._dir = None, None, None

    def M(self, x, y, dx=None, dy=None) -> "_Pen":
        """Start a new stroke at (x, y); (dx, dy) = start direction for H()."""
        self._flush()
        self._segs = []
        self._cur = self._start = (float(x), float(y))
        self._dir = _unit(dx, dy) if dx is not None else None
        return self

    def L(self, *xy) -> "_Pen":
        """Straight line(s) to one or more points: L(x1, y1, x2, y2, ...)."""
        for k in range(0, len(xy), 2):
            p = (float(xy[k]), float(xy[k + 1]))
            if self._cur is None:
                self.M(*p)
                continue
            c = self._cur
            if math.hypot(p[0] - c[0], p[1] - c[1]) < 1e-9:
                continue
            self._segs.append((c, c, p, p))
            self._dir = _unit(p[0] - c[0], p[1] - c[1])
            self._cur = p
        return self

    def C(self, x1, y1, x2, y2, x, y) -> "_Pen":
        c, p = self._cur, (float(x), float(y))
        self._segs.append((c, (x1, y1), (x2, y2), p))
        d = (x - x2, y - y2) if math.hypot(x - x2, y - y2) > 1e-9 else (x - x1, y - y1)
        self._dir = _unit(*d)
        self._cur = p
        return self

    def H(self, x, y, dx, dy, tension: float = 1.0) -> "_Pen":
        """Smooth curve to (x, y) arriving along (dx, dy), leaving along the
        current direction. Handle length follows a circular arc of the same
        turn (90 deg -> a true quarter circle)."""
        p0, p1 = self._cur, (float(x), float(y))
        t0 = self._dir or _unit(p1[0] - p0[0], p1[1] - p0[1])
        t1 = _unit(dx, dy)
        chord = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        phi = math.acos(max(-1.0, min(1.0, t0[0] * t1[0] + t0[1] * t1[1])))
        ratio = (2.0 / 3.0) * math.tan(phi / 4) / math.sin(phi / 2) if phi > 1e-3 else 1.0 / 3.0
        h = chord * ratio * tension
        c1 = (p0[0] + t0[0] * h, p0[1] + t0[1] * h)
        c2 = (p1[0] - t1[0] * h, p1[1] - t1[1] * h)
        self._segs.append((p0, c1, c2, p1))
        self._dir = t1
        self._cur = p1
        return self

    def A(self, cx, cy, rx, ry, a0, a1) -> "_Pen":
        """Elliptical arc from angle a0 to a1 (degrees, counter-clockwise, y up).
        Continues the current stroke (a line is added if it does not start at
        the current point) or starts a new one."""
        start = _ell(cx, cy, rx, ry, a0)
        if self._cur is None:
            self.M(*start)
        elif math.hypot(self._cur[0] - start[0], self._cur[1] - start[1]) > 1e-6:
            self.L(*start)
        n = max(1, int(math.ceil(abs(a1 - a0) / 90.0 - 1e-9)))
        step = (a1 - a0) / n
        h = 4.0 / 3.0 * math.tan(math.radians(step) / 4.0)
        for k in range(n):
            ta, tb = a0 + k * step, a0 + (k + 1) * step
            pa, pb = _ell(cx, cy, rx, ry, ta), _ell(cx, cy, rx, ry, tb)
            da, db = _ell_d(rx, ry, ta), _ell_d(rx, ry, tb)
            c1 = (pa[0] + h * da[0], pa[1] + h * da[1])
            c2 = (pb[0] - h * db[0], pb[1] - h * db[1])
            self._segs.append((pa, c1, c2, pb))
            self._cur = pb
        db = _ell_d(rx, ry, a1)
        sgn = 1.0 if step > 0 else -1.0
        self._dir = _unit(db[0] * sgn, db[1] * sgn)
        return self

    def AT(self, cx, cy, rx, ry, a0, a_lim, tx, ty) -> "_Pen":
        """Arc from a0 toward a_lim that leaves on the tangent line through
        (tx, ty), then the straight line to (tx, ty) (the neck of a 2, a 7...)."""
        sgn = 1.0 if a_lim > a0 else -1.0

        def f(a):
            px, py = _ell(cx, cy, rx, ry, a)
            dx, dy = _ell_d(rx, ry, a)
            dx, dy = dx * sgn, dy * sgn
            return dx * (ty - py) - dy * (tx - px), dx * (tx - px) + dy * (ty - py)

        steps = 400
        prev = None
        hit = a_lim
        for k in range(steps + 1):
            a = a0 + (a_lim - a0) * k / steps
            cr, dot = f(a)
            if prev is not None and (cr == 0 or (cr > 0) != (prev[1] > 0)) and dot > 0:
                lo, hi = prev[0], a
                for _ in range(50):
                    mid = (lo + hi) / 2
                    if (f(mid)[0] > 0) == (prev[1] > 0):
                        lo = mid
                    else:
                        hi = mid
                hit = (lo + hi) / 2
                break
            prev = (a, cr)
        self.A(cx, cy, rx, ry, a0, hit)
        return self.L(tx, ty)

    def Z(self) -> "_Pen":
        """Close the current stroke."""
        if self._segs is not None:
            if math.hypot(self._cur[0] - self._start[0], self._cur[1] - self._start[1]) > 1e-6:
                self.L(*self._start)
            self.strokes.append((self._segs, True))
            self.counters.append(self._segs)
        self._segs, self._cur, self._dir = None, None, None
        return self

    # ---- complete shapes -------------------------------------------------- #
    def ellipse(self, cx, cy, rx, ry, solid=False) -> "_Pen":
        self._flush()
        self.A(cx, cy, rx, ry, 90, 450)
        segs = self._segs
        self._segs, self._cur, self._dir = None, None, None
        if solid:
            self.solids.append(segs)
        else:
            self.strokes.append((segs, True))
            self.counters.append(segs)
        return self

    def poly(self, pts, solid=True) -> "_Pen":
        self._flush()
        self.M(*pts[0])
        for q in pts[1:]:
            self.L(*q)
        self.L(*pts[0])
        segs = self._segs
        self._segs, self._cur, self._dir = None, None, None
        if solid:
            self.solids.append(segs)
        else:
            self.strokes.append((segs, True))
        return self

    def solid(self) -> "_Pen":
        """Close the current path and turn it into a filled + stroked solid."""
        if self._segs:
            if math.hypot(self._cur[0] - self._start[0], self._cur[1] - self._start[1]) > 1e-6:
                self.L(*self._start)
            self.solids.append(self._segs)
        self._segs, self._cur, self._dir = None, None, None
        return self

    def counter(self, fn) -> "_Pen":
        """Declare an enclosed hole that is not a closed stroke (the bowl of
        a P, the triangle of an A): fn(pen) draws its outline."""
        self._flush()
        tmp = _Pen(self.w)
        fn(tmp)
        tmp.done()
        for segs, _closed in tmp.strokes:
            a, b = segs[-1][3], segs[0][0]
            if math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-6:
                segs = segs + [(a, a, b, b)]
            self.counters.append(segs)
        return self

    def dot(self, x, y, scale: float = 1.3) -> "_Pen":
        """Round dot whose diameter is `scale` x the stroke weight."""
        self._flush()
        self.dots.append((float(x), float(y), scale))
        return self

    def done(self):
        self._flush()
        return self

    def map(self, fn) -> "_Pen":
        """Apply a point function to everything drawn so far (mirror, rotate)."""
        self._flush()
        m = lambda s: tuple(fn(*q) for q in s)
        self.strokes = [([m(s) for s in segs], c) for segs, c in self.strokes]
        self.solids = [[m(s) for s in segs] for segs in self.solids]
        self.dots = [(*fn(x, y), sc) for x, y, sc in self.dots]
        self.counters = [[m(s) for s in segs] for segs in self.counters]
        return self

    # dot heights that keep a clear gap above x-height / the baseline
    def i_dot_y(self) -> float:
        return XH + self.w * 1.75

    def base_dot_y(self) -> float:
        return self.w * 0.15


# --------------------------------------------------------------------------- #
#  Glyph table
# --------------------------------------------------------------------------- #
_DEFS: Dict[str, Tuple[Callable[[_Pen, float], None], Tuple[float, float]]] = {}


def _g(chars: str, left: float, right: float):
    def deco(fn):
        for ch in chars:
            _DEFS[ch] = (fn, (left, right))
        return fn
    return deco


# ---- capitals ------------------------------------------------------------- #
@_g("A", _D, _D)
def _cap_a(p, w):
    p.M(0, 0).L(25, CAP).L(50, 0)
    y = 22.0
    x = 25 * y / CAP
    p.M(x, y).L(50 - x, y)
    p.counter(lambda q: q.M(x, y).L(25, CAP).L(50 - x, y))


@_g("B", _S, _R)
def _cap_b(p, w):
    p.M(0, 0).L(0, CAP).L(18, CAP).A(18, 53, 17, 17, 90, -90).L(0, 36)
    p.M(0, 36).L(21, 36).A(21, 18, 19, 18, 90, -90).L(0, 0)
    p.counter(lambda q: q.M(0, CAP).L(18, CAP).A(18, 53, 17, 17, 90, -90).L(0, 36))
    p.counter(lambda q: q.M(0, 36).L(21, 36).A(21, 18, 19, 18, 90, -90).L(0, 0))


@_g("C", _R, _N)
def _cap_c(p, w):
    p.A(34, 35, 34, 35 + OV, 44, 316)


@_g("D", _S, _R)
def _cap_d(p, w):
    p.M(0, 0).L(0, CAP).L(12, CAP).A(12, 35, 34, 35, 90, -90).Z()


@_g("E", _S, _N)
def _cap_e(p, w):
    p.M(36, CAP).L(0, CAP).L(0, 0).L(36, 0)
    p.M(0, 36).L(30, 36)


@_g("F", _S, _N)
def _cap_f(p, w):
    p.M(36, CAP).L(0, CAP).L(0, 0)
    p.M(0, 37).L(30, 37)


@_g("G", _R, _R)
def _cap_g(p, w):
    p.A(35, 35, 35, 35 + OV, 44, 357).L(42, 33.1)


@_g("H", _S, _S)
def _cap_h(p, w):
    p.M(0, 0).L(0, CAP)
    p.M(46, 0).L(46, CAP)
    p.M(0, 36).L(46, 36)


@_g("I", _S, _S)
def _cap_i(p, w):
    p.M(0, 0).L(0, CAP)


@_g("J", _N, _S)
def _cap_j(p, w):
    p.M(32, CAP).L(32, 21).A(16, 21, 16, 21 + OV, 0, -162)


@_g("K", _S, _D)
def _cap_k(p, w):
    p.M(0, 0).L(0, CAP)
    p.M(38, CAP).L(2, 26)
    x = 14.0
    y = 26 + (CAP - 26) * (x - 2) / 36
    p.M(x, y).L(41, 0)


@_g("L", _S, _N)
def _cap_l(p, w):
    p.M(0, CAP).L(0, 0).L(34, 0)


@_g("M", _S, _S)
def _cap_m(p, w):
    p.M(0, 0).L(0, CAP).L(28, 20).L(56, CAP).L(56, 0)


@_g("N", _S, _S)
def _cap_n(p, w):
    p.M(0, 0).L(0, CAP).L(46, 0).L(46, CAP)


@_g("O", _R, _R)
def _cap_o(p, w):
    p.ellipse(36, 35, 36, 35 + OV)


@_g("P", _S, _R)
def _cap_p(p, w):
    p.M(0, 0).L(0, CAP).L(18, CAP).A(18, 52, 19, 18, 90, -90).L(0, 34)
    p.counter(lambda q: q.M(0, CAP).L(18, CAP).A(18, 52, 19, 18, 90, -90).L(0, 34))


@_g("Q", _R, _R)
def _cap_q(p, w):
    p.ellipse(36, 35, 36, 35 + OV)
    p.M(47, 17).L(70, -5)


@_g("R", _S, _D)
def _cap_r(p, w):
    p.M(0, 0).L(0, CAP).L(18, CAP).A(18, 52, 19, 18, 90, -90).L(0, 34)
    p.counter(lambda q: q.M(0, CAP).L(18, CAP).A(18, 52, 19, 18, 90, -90).L(0, 34))
    p.M(17, 34).L(40, 0)


@_g("S", _R, _R)
def _cap_s(p, w):
    p.M(39, 60, -0.45, 0.89)
    p.H(20.5, CAP + OV, -1, 0)
    p.H(2, 52.5, 0, -1)
    p.H(21, 35.5, 1, -0.32)
    p.H(41, 18, 0, -1)
    p.H(20.5, -OV, -1, 0)
    p.H(0, 10, -0.45, 0.89)


@_g("T", _N, _N)
def _cap_t(p, w):
    p.M(0, CAP).L(46, CAP)
    p.M(23, CAP).L(23, 0)


@_g("U", _S, _S)
def _cap_u(p, w):
    p.M(0, CAP).L(0, 23).A(23, 23, 23, 23 + OV, 180, 360).L(46, CAP)


@_g("V", _D, _D)
def _cap_v(p, w):
    p.M(0, CAP).L(24, 0).L(48, CAP)


@_g("W", _D, _D)
def _cap_w(p, w):
    p.M(0, CAP).L(17, 0).L(35, CAP).L(53, 0).L(70, CAP)


@_g("X", _D, _D)
def _cap_x(p, w):
    p.M(0, CAP).L(44, 0)
    p.M(44, CAP).L(0, 0)


@_g("Y", _D, _D)
def _cap_y(p, w):
    p.M(0, CAP).L(23, 33).L(46, CAP)
    p.M(23, 33).L(23, 0)


@_g("Z", _N, _N)
def _cap_z(p, w):
    p.M(2, CAP).L(42, CAP).L(0, 0).L(44, 0)


# ---- lowercase ------------------------------------------------------------ #
@_g("a", _R, _S)
def _low_a(p, w):
    p.ellipse(23, 25, 23, 25 + OV)
    p.M(46, XH).L(46, 0)


@_g("b", _S, _R)
def _low_b(p, w):
    p.M(0, ASC).L(0, 0)
    p.ellipse(23, 25, 23, 25 + OV)


@_g("c", _R, _N)
def _low_c(p, w):
    p.A(23, 25, 23, 25 + OV, 45, 315)


@_g("d", _R, _S)
def _low_d(p, w):
    p.ellipse(23, 25, 23, 25 + OV)
    p.M(46, ASC).L(46, 0)


@_g("e", _R, _N)
def _low_e(p, w):
    p.M(1, 25).L(46, 25).A(23, 25, 23, 25 + OV, 0, 318)
    p.counter(lambda q: q.M(1, 25).L(46, 25).A(23, 25, 23, 25 + OV, 0, 180))


@_g("f", _N, _N)
def _low_f(p, w):
    p.M(12, 0).L(12, 57).A(27, 57, 15, 16, 180, 48)
    p.M(0, XH - 1).L(29, XH - 1)


@_g("g", _R, _S)
def _low_g(p, w):
    p.ellipse(23, 25, 23, 25 + OV)
    p.M(46, XH).L(46, -4).A(23, -4, 23, 17.5, 0, -160)


@_g("h", _S, _S)
def _low_h(p, w):
    p.M(0, ASC).L(0, 0)
    p.M(0, 28).A(22, 28, 22, 22, 180, 0).L(44, 0)


@_g("i", _S, _S)
def _low_i(p, w):
    p.M(0, 0).L(0, XH)
    p.dot(0, p.i_dot_y())


@_g("j", 0.5, _S)
def _low_j(p, w):
    p.M(12, XH).L(12, -6).A(0, -6, 12, 15.5, 0, -150)
    p.dot(12, p.i_dot_y())


@_g("k", _S, _D)
def _low_k(p, w):
    p.M(0, ASC).L(0, 0)
    p.M(33, XH).L(1, 17)
    x = 12.0
    y = 17 + (XH - 17) * (x - 1) / 32
    p.M(x, y).L(35, 0)


@_g("l", _S, _N)
def _low_l(p, w):
    p.M(0, ASC).L(0, 11).A(11, 11, 11, 11, 180, 270).L(13, 0)


@_g("m", _S, _S)
def _low_m(p, w):
    p.M(0, 0).L(0, XH)
    p.M(0, 32).A(16, 32, 16, 18, 180, 0).L(32, 0)
    p.M(32, 32).A(48, 32, 16, 18, 180, 0).L(64, 0)


@_g("n", _S, _S)
def _low_n(p, w):
    p.M(0, 0).L(0, XH)
    p.M(0, 28).A(22, 28, 22, 22, 180, 0).L(44, 0)


@_g("o", _R, _R)
def _low_o(p, w):
    p.ellipse(24, 25, 24, 25 + OV)


@_g("p", _S, _R)
def _low_p(p, w):
    p.M(0, XH).L(0, DESC)
    p.ellipse(23, 25, 23, 25 + OV)


@_g("q", _R, _S)
def _low_q(p, w):
    p.ellipse(23, 25, 23, 25 + OV)
    p.M(46, XH).L(46, DESC)


@_g("r", _S, _N)
def _low_r(p, w):
    p.M(0, 0).L(0, XH)
    p.M(0, 27).A(20, 27, 20, 23, 180, 62)


@_g("s", _R, _R)
def _low_s(p, w):
    p.M(31, 42, -0.45, 0.89)
    p.H(17, XH + OV, -1, 0)
    p.H(2, 37.5, 0, -1)
    p.H(17.5, 25.5, 1, -0.3)
    p.H(34, 12.5, 0, -1)
    p.H(17, -OV, -1, 0)
    p.H(0, 8, -0.45, 0.89)


@_g("t", _N, _N)
def _low_t(p, w):
    p.M(12, 66).L(12, 12).A(24, 12, 12, 12 + OV, 180, 300)
    p.M(0, XH - 1).L(28, XH - 1)


@_g("u", _S, _S)
def _low_u(p, w):
    p.M(0, XH).L(0, 22).A(22, 22, 22, 22 + OV, 180, 360).L(44, XH)
    p.M(44, XH).L(44, 0)


@_g("v", _D, _D)
def _low_v(p, w):
    p.M(0, XH).L(21, 0).L(42, XH)


@_g("w", _D, _D)
def _low_w(p, w):
    p.M(0, XH).L(15, 0).L(31, XH).L(47, 0).L(62, XH)


@_g("x", _D, _D)
def _low_x(p, w):
    p.M(0, XH).L(38, 0)
    p.M(38, XH).L(0, 0)


@_g("y", _D, _D)
def _low_y(p, w):
    x0 = 42 - 30 * (XH / (XH - DESC))
    p.M(0, XH).L(x0, 0)
    p.M(42, XH).L(12, DESC)


@_g("z", _N, _N)
def _low_z(p, w):
    p.M(2, XH).L(38, XH).L(0, 0).L(40, 0)


# ---- digits --------------------------------------------------------------- #
@_g("0", _R, _R)
def _d0(p, w):
    p.ellipse(23, 35, 23, 35 + OV)


@_g("1", _P, _S)
def _d1(p, w):
    p.M(2, 54).L(19, CAP).L(19, 0)


@_g("2", _N, _N)
def _d2(p, w):
    p.AT(21.5, 49.5, 20, 21 + OV, 160, -90, 1, 0)
    p.L(43, 0)


@_g("3", _N, _R)
def _d3(p, w):
    p.A(21, 53, 18, 18 + OV, 150, -90).L(12, 35)
    p.M(12, 35).L(21, 35).A(21, 17, 21, 18 + OV, 90, -152)


@_g("4", _N, _N)
def _d4(p, w):
    p.M(32, 0).L(32, CAP).L(0, 22).L(45, 22)
    p.counter(lambda q: q.M(0, 22).L(32, 22).L(32, CAP))


@_g("5", _N, _R)
def _d5(p, w):
    p.M(38, CAP).L(6, CAP).A(21, 22, 21, 22.5, 128, -148)


@_g("6", _R, _R)
def _d6(p, w):
    p.A(41, 22, 41, 48, 97, 180).A(22, 22, 22, 22.5, 180, 540)
    p.counter(lambda q: q.ellipse(22, 22, 22, 22.5))


@_g("7", _N, _N)
def _d7(p, w):
    p.M(0, CAP).L(42, CAP).L(14, 0)


@_g("8", _R, _R)
def _d8(p, w):
    p.ellipse(22, 53, 17.5, 17.5 + OV)
    p.ellipse(22, 18, 22, 18 + OV)


@_g("9", _R, _R)
def _d9(p, w):
    _d6(p, w)
    p.map(lambda x, y: (44 - x, CAP - y))


# ---- punctuation and symbols ---------------------------------------------- #
@_g(".", _P, _P)
def _period(p, w):
    p.dot(0, p.base_dot_y())


@_g(",", _P, _P)
def _comma(p, w):
    y = p.base_dot_y()
    p.dot(0, y)
    p.M(1, y).H(-5, -13, -0.55, -0.83)


@_g("!", _P, _P)
def _excl(p, w):
    p.M(0, CAP).L(0, 26)
    p.dot(0, p.base_dot_y())


@_g("?", _N, _P)
def _quest(p, w):
    p.M(0, 53, 0, 1).H(19, CAP + OV, 1, 0).H(37, 52, 0, -1).H(19.5, 33, 0, -1).L(19.5, 26)
    p.dot(19.5, p.base_dot_y())


@_g("'", _P, _P)
def _apos(p, w):
    p.M(0, CAP + 2).L(0, 52)


@_g('"', _P, _P)
def _quote(p, w):
    p.M(0, CAP + 2).L(0, 52)
    p.M(14, CAP + 2).L(14, 52)


@_g("-", _P, _P)
def _hyphen(p, w):
    p.M(0, 29).L(22, 29)


@_g(":", _P, _P)
def _colon(p, w):
    p.dot(0, p.base_dot_y())
    p.dot(0, 40)


@_g(";", _P, _P)
def _semi(p, w):
    _comma(p, w)
    p.dot(0, 40)


@_g("(", _P, _N)
def _lparen(p, w):
    p.A(30, 30, 30, 47, 117, 243)


@_g(")", _N, _P)
def _rparen(p, w):
    p.A(0, 30, 30, 47, 63, -63)


@_g("/", _N, _N)
def _slash(p, w):
    p.M(0, -8).L(30, ASC)


@_g("+", _P, _P)
def _plus(p, w):
    p.M(0, 30).L(38, 30)
    p.M(19, 11).L(19, 49)


@_g("=", _P, _P)
def _equal(p, w):
    p.M(0, 40).L(38, 40)
    p.M(0, 20).L(38, 20)


@_g("&", _R, _D)
def _amp(p, w):
    p.M(47, 0, -0.64, 0.77).L(14, 40)
    p.H(12, 59, 0.15, 1).H(23, CAP + OV, 1, 0).H(33, 58, 0, -1).H(9, 33, -0.78, -0.62)
    p.H(1, 17, 0, -1).H(19, -OV, 1, 0).H(43, 28, 0.55, 0.83)


@_g("~", _P, _P)
def _tilde(p, w):
    p.M(0, 25, 0.5, 0.87).H(11, 34, 1, 0).H(28, 25, 1, 0).H(39, 34, 0.5, 0.87)


@_g("#", _N, _N)
def _hash(p, w):
    p.M(12, 2).L(18, 66)
    p.M(30, 2).L(36, 66)
    p.M(2, 23).L(44, 23)
    p.M(4, 46).L(46, 46)
    x = lambda xb, y: xb + 6 * (y - 2) / 64
    p.counter(lambda q: q.M(x(12, 23), 23).L(x(30, 23), 23).L(x(30, 46), 46).L(x(12, 46), 46))


@_g("@", _R, _R)
def _at(p, w):
    cx, cy = 34, 31
    p.ellipse(cx - 1, cy, 11, 12.5)
    p.M(cx + 10, cy + 13).L(cx + 10, cy - 4).A(cx + 21.4, cy - 4, 11.4, 10, 180, 360)
    p.A(cx, cy, 33, 34, -7, 288)


@_g("%", _N, _N)
def _percent(p, w):
    p.ellipse(9, 58, 9, 11)
    p.ellipse(39, 12, 9, 11)
    p.M(42, CAP).L(6, 0)


@_g("*", _P, _P)
def _star_ast(p, w):
    cx, cy, r = 15, 52, 15
    for k in range(5):
        a = math.radians(90 + 72 * k)
        p.M(cx, cy).L(cx + r * math.cos(a), cy + r * math.sin(a))


@_g("…", _P, _P)
def _ellipsis(p, w):
    y = p.base_dot_y()
    gap = w * 1.75
    for k in range(3):
        p.dot(k * gap, y)


@_g("♥", _R, _R)
def _heart(p, w):
    # plump heart (y up, tip at the bottom), filled + stroked
    s = 0.56
    v = [(0, -20), (26, -44), (50, -14), (0, 46), (-50, -14), (-26, -44)]
    i = [(-6, -16), (-14, 0), (0, -17), (22, -20), (0, 20), (-14, 0)]
    o = [(6, -16), (14, 0), (0, 20), (-22, -20), (0, -17), (14, 0)]
    tx = lambda x, y: (28 + x * s, 29 - y * s)
    segs = []
    n = len(v)
    for k in range(n):
        a, b = v[k], v[(k + 1) % n]
        c1 = (a[0] + o[k][0], a[1] + o[k][1])
        c2 = (b[0] + i[(k + 1) % n][0], b[1] + i[(k + 1) % n][1])
        segs.append((tx(*a), tx(*c1), tx(*c2), tx(*b)))
    p.solids.append(segs)


@_g("★", _R, _R)
def _star(p, w):
    cx, cy, ro, ri = 31, 31, 31, 14
    pts = []
    for k in range(10):
        r = ro if k % 2 == 0 else ri
        a = math.radians(90 + 36 * k)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    p.poly(pts, solid=True)


@_g("♪", _R, _R)
def _note(p, w):
    # head: tilted ellipse, stem, curly flag
    hp = _Pen(w)
    hp.ellipse(0, 0, 12, 8.5, solid=True)
    ca, sa = math.cos(math.radians(22)), math.sin(math.radians(22))
    hp.map(lambda x, y: (12 + x * ca - y * sa, 9 + x * sa + y * ca))
    p.solids.extend(hp.solids)
    p.M(22.5, 13).L(22.5, CAP)
    p.M(22.5, CAP, 0.35, -0.94).H(38, 46, 0.1, -1).H(33, 32, -0.6, -0.8)


# --------------------------------------------------------------------------- #
#  Built glyphs
# --------------------------------------------------------------------------- #
class _Glyph:
    """A glyph ready for layout. Units: font units (y up).
    kind 'stroke' (built-in skeleton font) or 'fill' (outline font)."""

    __slots__ = ("char", "kind", "strokes", "solids", "dots", "x0", "x1", "lsb", "rsb", "counters")

    def __init__(self, char, kind, strokes, solids, dots, x0, x1, lsb, rsb, counters=()):
        self.char, self.kind = char, kind
        self.strokes, self.solids, self.dots = strokes, solids, dots
        self.x0, self.x1, self.lsb, self.rsb = x0, x1, lsb, rsb
        self.counters = [(segs, _inradius(segs)) for segs in counters]

    @property
    def width(self) -> float:
        return self.x1 - self.x0


def _seg_xrange(segs):
    xs = []
    for s in segs:
        for t in (0, 0.25, 0.5, 0.75, 1.0):
            xs.append(cubic_point(*s, t)[0])
    return xs


def _inradius(segs) -> float:
    """Approximate radius of the largest circle inside a closed contour
    (distance from the area centroid to the nearest point of the outline)."""
    pts = [cubic_point(*s, t / 24) for s in segs for t in range(24)]
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    if abs(a) < 1e-9:
        return 0.0
    cx, cy = cx / (3 * a), cy / (3 * a)
    return min(math.hypot(x - cx, y - cy) for x, y in pts)


_CACHE: Dict[Tuple[str, float], _Glyph] = {}


def _builtin_glyph(ch: str, w_units: float) -> _Glyph:
    key = (ch, round(w_units, 2))
    if key in _CACHE:
        return _CACHE[key]
    fn, (l, r) = _DEFS[ch]
    p = _Pen(w_units)
    fn(p, w_units)
    p.done()
    xs = []
    for segs, _c in p.strokes:
        xs += _seg_xrange(segs)
    for segs in p.solids:
        xs += _seg_xrange(segs)
    for x, y, sc in p.dots:
        extra = (sc - 1) * w_units / 2
        xs += [x - extra, x + extra]
    x0, x1 = (min(xs), max(xs)) if xs else (0.0, 0.0)
    g = _Glyph(ch, "stroke", p.strokes, p.solids, p.dots, x0, x1, l, r, p.counters)
    _CACHE[key] = g
    return g


# simple kerning (units of size / CAP), applied between glyph pairs
_KERN = {}
for _a, _b, _v in [
    ("T", "aceosuvwxyz.,", -7), ("F", "aeo.,", -4), ("P", "aeo.,", -5), ("V", "aeou.,", -5),
    ("W", "aeou.,", -4), ("Y", "aeou.,", -6), ("L", "TVWY", -7), ("L", "y'\"", -5),
    ("A", "TVWY", -4), ("TVWY", "A", -4), ("r", ".,", -5), ("v", ".,", -4), ("y", ".,", -4),
    ("f", "f", -2), ("k", "eo", -2), ("x", "eo", -2), ("o", "vwxy", -1), ("vwy", "o", -1),
]:
    for _x in _a:
        for _y in _b:
            _KERN[(_x, _y)] = _v


def supported() -> str:
    """Every character the built-in font draws (plus space and newline)."""
    return "".join(sorted(_DEFS))


def _normalize(s: str, font_has=None) -> str:
    out = []
    for ch in s:
        ch = _TYPO.get(ch, ch)
        if ch in ("️", "‍", "︎"):
            continue
        if ch in (" ", "\n") or (font_has(ch) if font_has else ch in _DEFS):
            out.append(ch)
            continue
        base = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
        if base and all(c in _DEFS or (font_has and font_has(c)) for c in base):
            out.append(base)
            continue
        if ch == "…" or (ch == "." and False):
            out.append(ch)
            continue
        raise ValueError(f"lettering: no glyph for {ch!r} (U+{ord(ch):04X}). Built-in font has: "
                         f"{supported()!r}; or pass font='file.ttf'")
    return "".join(out)


# --------------------------------------------------------------------------- #
#  Optional: outlines from a real font file (fontTools)
# --------------------------------------------------------------------------- #
class _FontSource:
    def __init__(self, path: str):
        try:
            from fontTools.ttLib import TTFont  # type: ignore
            from fontTools.pens.basePen import BasePen  # type: ignore
        except ImportError as e:  # pragma: no cover
            raise ImportError("lettering.text(font=...) needs fontTools: `pip install fonttools` "
                              "(or leave font=None to use the built-in rounded font)") from e
        kw = {"fontNumber": 0} if path.lower().endswith((".ttc", ".otc")) else {}
        self.tt = TTFont(path, **kw)
        self.gs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap() or {}
        self.BasePen = BasePen
        cap = 0
        os2 = self.tt["OS/2"] if "OS/2" in self.tt else None
        if os2 is not None:
            cap = getattr(os2, "sCapHeight", 0) or 0
        if not cap and ord("H") in self.cmap:
            cap = self._bounds(self.cmap[ord("H")])[3]
        self.cap = float(cap or self.tt["head"].unitsPerEm * 0.7)
        self.cache: Dict[str, _Glyph] = {}

    def has(self, ch: str) -> bool:
        return ord(ch) in self.cmap

    def _contours(self, gname):
        contours: List[List[Seg]] = []
        cur: List[Seg] = []
        state = {"p": None, "start": None}

        class Rec(self.BasePen):  # type: ignore
            def _moveTo(s, pt):
                state["p"] = state["start"] = (float(pt[0]), float(pt[1]))

            def _lineTo(s, pt):
                a, b = state["p"], (float(pt[0]), float(pt[1]))
                cur.append((a, a, b, b))
                state["p"] = b

            def _curveToOne(s, p1, p2, p3):
                a = state["p"]
                b = (float(p3[0]), float(p3[1]))
                cur.append((a, (float(p1[0]), float(p1[1])), (float(p2[0]), float(p2[1])), b))
                state["p"] = b

            def _closePath(s):
                a, b = state["p"], state["start"]
                if a is not None and b is not None and math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-6:
                    cur.append((a, a, b, b))
                if cur:
                    contours.append(list(cur))
                cur.clear()

            _endPath = _closePath

        self.gs[gname].draw(Rec(self.gs))
        return contours

    def _bounds(self, gname):
        cs = self._contours(gname)
        xs, ys = [], []
        for segs in cs:
            for s in segs:
                for t in (0, 0.5, 1):
                    x, y = cubic_point(*s, t)
                    xs.append(x)
                    ys.append(y)
        return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)

    def glyph(self, ch: str) -> _Glyph:
        if ch in self.cache:
            return self.cache[ch]
        gname = self.cmap[ord(ch)]
        cs = self._contours(gname)
        adv = float(self.gs[gname].width)
        xs = [x for segs in cs for x in _seg_xrange(segs)]
        x0, x1 = (min(xs), max(xs)) if xs else (0.0, 0.0)
        g = _Glyph(ch, "fill", [], cs, [], x0, x1, x0, adv - x1)
        self.cache[ch] = g
        return g


_FONTS: Dict[str, _FontSource] = {}


# --------------------------------------------------------------------------- #
#  Handles
# --------------------------------------------------------------------------- #
class _FanProp:
    """One animatable channel that writes to several groups at once (the
    letter's border / outline / fill passes). Reads come from the first."""

    def __init__(self, props):
        self._props = list(props)

    def key(self, t, value, ease="smooth") -> "_FanProp":
        for p in self._props:
            p.key(t, value, ease)
        return self

    def set(self, value) -> "_FanProp":
        for p in self._props:
            p.set(value)
        return self

    def clear(self) -> "_FanProp":
        for p in self._props:
            p.clear()
        return self

    def keys_from(self, frames) -> "_FanProp":
        frames = list(frames)
        for p in self._props:
            p.keys_from(frames)
        return self

    def __getattr__(self, name):
        return getattr(self._props[0], name)


class Letter:
    """One drawn glyph. Animate it like a Node: `.position`, `.scale`,
    `.rotation`, `.opacity` (all passes at once), `.pivot` (baseline centre),
    `offset()`, `rotate()`, `scale_to()`, `fade()`, `show_between()`, or pass
    it to any motion preset. `.groups` = its pass groups (back -> front)."""

    def __init__(self, char, index, line, pivot, groups, bbox):
        self.char = char
        self.index = index
        self.line = line
        self._pivot = tuple(pivot)
        self.groups: List[Group] = groups
        self.bbox = bbox
        self.name = f"{char}{index}"

    def _fan(self, attr) -> _FanProp:
        return _FanProp(getattr(g, attr) for g in self.groups)

    position = property(lambda self: self._fan("position"))
    scale = property(lambda self: self._fan("scale"))
    rotation = property(lambda self: self._fan("rotation"))
    opacity = property(lambda self: self._fan("opacity"))

    @property
    def pivot(self):
        return self._pivot

    def each(self, fn) -> "Letter":
        """Call fn(group) on every pass group of this letter."""
        for g in self.groups:
            fn(g)
        return self

    def offset(self, t, dx, dy, ease="smooth"):
        return self.each(lambda g: g.offset(t, dx, dy, ease))

    def rotate(self, t, deg, ease="smooth"):
        return self.each(lambda g: g.rotate(t, deg, ease))

    def scale_to(self, t, sx, sy=None, ease="smooth"):
        return self.each(lambda g: g.scale_to(t, sx, sy, ease))

    def fade(self, t, opacity, ease="smooth"):
        return self.each(lambda g: g.fade(t, opacity, ease))

    def show_between(self, start, end, fade_frames=0):
        return self.each(lambda g: g.show_between(start, end, fade_frames))

    def __repr__(self):
        return f"Letter({self.char!r} #{self.index}, line {self.line}, pivot={self._pivot})"


class Lettering(Group):
    """The whole text block: a Group (pivot = the `center` you passed), so
    `txt.position / scale / rotation / opacity` move the entire word.

    .letters  [Letter]   every non-space glyph in reading order
    .lines    [[Letter]] the same, per line
    .bbox     (x0, y0, x1, y1) of the drawing incl. outline + border, at rest
    .width / .height
    .passes   {pass name: Group} ("border", "outline", "fill" / "ink")
    """

    def __init__(self, name, pivot):
        super().__init__(name, pivot)
        self.letters: List[Letter] = []
        self.lines: List[List[Letter]] = []
        self.passes: Dict[str, Group] = {}
        self.bbox = (0.0, 0.0, 0.0, 0.0)
        self.text = ""
        self.size = 0.0
        self.style = ""

    @property
    def width(self) -> float:
        return self.bbox[2] - self.bbox[0]

    @property
    def height(self) -> float:
        return self.bbox[3] - self.bbox[1]

    def __iter__(self):
        return iter(self.letters)

    def __getitem__(self, k) -> Letter:
        return self.letters[k]

    def each_letter(self, fn) -> "Lettering":
        for L in self.letters:
            fn(L)
        return self


# --------------------------------------------------------------------------- #
#  Building paths
# --------------------------------------------------------------------------- #
def _segs_to_path(segs: Sequence[Seg], closed: bool, m: Matrix) -> Path:
    v = [segs[0][0]]
    i = [(0.0, 0.0)]
    o = [(0.0, 0.0)]
    for p0, c1, c2, p3 in segs:
        o[-1] = (c1[0] - p0[0], c1[1] - p0[1])
        v.append(p3)
        i.append((c2[0] - p3[0], c2[1] - p3[1]))
        o.append((0.0, 0.0))
    if closed and math.hypot(v[-1][0] - v[0][0], v[-1][1] - v[0][1]) < 1e-6:
        i[0] = i[-1]
        v.pop()
        i.pop()
        o.pop()
    return Path(v, i, o, closed).transformed(m)


def _circle_path(c, r) -> Path:
    p = _Pen(0)
    p.ellipse(c[0], c[1], r, r, solid=True)
    return _segs_to_path(p.solids[0], True, Matrix())


def _bbox_union(boxes):
    boxes = [b for b in boxes if b is not None]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


# --------------------------------------------------------------------------- #
#  Public API
# --------------------------------------------------------------------------- #
def text(parent: Group, s: str, center=(256.0, 256.0), size: float = 64.0, style: str = "bubble",
         color=None, outline=DEFAULT_INK, border="#FFFFFF", weight: Optional[float] = None,
         tracking: float = 0.0, jitter: float = 0.6, arc: float = 0.0, align: str = "center",
         font: Optional[str] = None, name: str = "text", line_height: Optional[float] = None,
         outline_width: Optional[float] = None, border_width: Optional[float] = None,
         depth: float = 0.0, shine: float = 0.0, accent=None, max_width: Optional[float] = None,
         max_height: Optional[float] = None, seed: Optional[int] = None) -> Lettering:
    """Draw `s` as sticker lettering into `parent`; returns a Lettering (a Group).

    center      (x, y): the drawn block (incl. outline, border, descenders) is
                centred here; txt.bbox tells you exactly where it landed
    size        cap height of the letters in px (the colour body; outline and
                border add outline_width + border_width on every side)
    style       "bubble" | "marker" | "outline" | "plain"
    color       letter colour (bubble / plain; default pink). For marker /
                outline it is the ink colour (default: `outline`)
    outline     dark outline colour (None = no outline in bubble)
    border      white border colour (None = no border)
    weight      stroke thickness as a fraction of size (default per style:
                bubble .17, marker .15, outline .12, plain .16). Built-in font only.
    tracking    extra letter spacing, fraction of size (0.05 looser, -0.03 tighter)
    jitter      0..1+ hand-made wobble: per-letter tilt (+-3.5 deg * jitter) and
                baseline bounce (+-3 % of size * jitter). Same text -> same result.
    arc         bend each line along a circle; degrees of arc the line spans.
                +40 = smile curve (ends up), -40 = rainbow arch (over a head)
    align       "center" | "left" | "right" for multi-line text ("\\n")
    font        path to a .ttf / .otf / .ttc: draw that font's filled outlines
                instead of the built-in font (needs `pip install fonttools`)
    line_height baseline distance in units of size, plus the outline/border room
                (default 1.12 bubble / marker, 1.35 outline / plain; 1.0 = tight)
    outline_width / border_width   px (defaults 0.07 * size / 0.11 * size)
    depth       3-D drop under the letters (outline + border pushed down),
                fraction of size: 0.04 subtle, 0.07 chunky
    shine       0..1 light "candy" line along every stroke (bubble / plain)
    accent      colour for the symbols (heart, star, note); default = color
    max_width / max_height   shrink size until the drawn block fits (px)
    seed        jitter seed (default: derived from the text)
    """
    if style not in STYLES:
        raise ValueError(f"style must be one of {sorted(STYLES)}, got {style!r}")
    if align not in ("center", "left", "right"):
        raise ValueError(f"align must be center, left or right, got {align!r}")
    src = None
    if font:
        src = _FONTS.get(font) or _FONTS.setdefault(font, _FontSource(font))
    s = _normalize(s, src.has if src else None)
    if not s.strip():
        raise ValueError("lettering.text: nothing to draw (empty text)")
    ow, bw = outline_width, border_width
    for _ in range(5):
        lay = _layout(s, size, style, weight, tracking, outline, border, ow, bw, line_height, src,
                      depth)
        placed, box = _place(s, lay, size, jitter, arc, align, seed, depth)
        f = 1.0
        if max_width and box[2] - box[0] > max_width:
            f = min(f, max_width / (box[2] - box[0]))
        if max_height and box[3] - box[1] > max_height:
            f = min(f, max_height / (box[3] - box[1]))
        if f > 0.999:
            break
        f *= 0.998
        size *= f
        ow = ow * f if ow is not None else None
        bw = bw * f if bw is not None else None
    return _emit(parent, s, lay, placed, box, center, size, style, color, outline, border, name,
                 depth, shine, accent)


def _layout(s, size, style, weight, tracking, outline, border, ow, bw, line_height, src, depth):
    wdef, passes = STYLES[style]
    if src is not None:
        weight = 0.0
    w_px = (weight if weight is not None else wdef) * size
    has_outline = style == "bubble" and outline is not None
    has_border = style in ("bubble", "marker") and border is not None
    o_px = (ow if ow is not None else max(1.5, 0.07 * size)) if has_outline else 0.0
    if src is not None and style == "outline":
        o_px = ow if ow is not None else max(1.5, 0.06 * size)
    b_px = (bw if bw is not None else max(2.0, 0.11 * size)) if has_border else 0.0
    u = size / CAP                       # 1 font unit of spacing, in px
    if src is not None:
        k = size / src.cap
        u = k
    else:
        k = (size - w_px) / CAP          # skeleton scale: cap ink height == size
    w_units = w_px / k if k else 0.0
    extra = 2 * o_px                     # outlines need room between letters
    lines = []
    for raw in s.split("\n"):
        items = []
        pen = 0.0
        prev = None
        for ch in raw:
            if ch == " ":
                adv = (0.42 * (src.cap if src else CAP)) * u if src else 21 * u + 0.5 * w_px
                pen += adv + extra * 0.5 + tracking * size
                prev = None
                continue
            g = src.glyph(ch) if src else _builtin_glyph(ch, w_units)
            if prev is not None and not src:
                pen += _KERN.get((prev, ch), 0.0) * u
            left = pen + g.lsb * (k if src else u) + extra / 2
            ink_w = g.width * k + (0 if src else w_px)
            cx = left + ink_w / 2
            items.append((ch, g, cx))
            pen = left + ink_w + g.rsb * (k if src else u) + extra / 2 + tracking * size
            prev = ch
        half = (0 if src else w_px / 2) + o_px + b_px
        if items:
            x0 = min(cx - (g.width * k) / 2 for ch, g, cx in items) - half
            x1 = max(cx + (g.width * k) / 2 for ch, g, cx in items) + half
        else:
            x0 = x1 = 0.0
        lines.append({"items": items, "x0": x0, "x1": x1, "w": x1 - x0})
    block_w = max((L["w"] for L in lines), default=0.0)
    if line_height is None:
        line_height = 1.12 if style in ("bubble", "marker") else 1.35
    lead = line_height * size + 2 * (o_px + b_px) + depth * size
    return {"lines": lines, "k": k, "u": u, "w_px": w_px, "o_px": o_px, "b_px": b_px,
            "passes": passes, "lead": lead, "block_w": block_w, "src": src, "w_units": w_units,
            "has_outline": has_outline, "has_border": has_border}


def _place(s, lay, size, jitter, arc, align, seed, depth):
    """Glyph geometry in a local frame (block centre ~ (0, 0)). Returns
    ([letter dict], bbox incl. outline + border + depth)."""
    k, w_px, o_px, b_px = lay["k"], lay["w_px"], lay["o_px"], lay["b_px"]
    lines, lead, src = lay["lines"], lay["lead"], lay["src"]
    dep = depth * size
    rng = random.Random(seed if seed is not None else zlib.crc32(s.encode("utf-8")))
    n_lines = len(lines)
    first_base = -((n_lines - 1) * lead + size) / 2 + size
    block_w = lay["block_w"]
    half_ink = (w_px / 2 if not src else 0.0) + o_px + b_px
    sign = rng.choice((-1, 1))
    placed, boxes = [], []
    for ln, L in enumerate(lines):
        base_y = first_base + ln * lead
        if align == "left":
            shift = -block_w / 2 - L["x0"]
        elif align == "right":
            shift = block_w / 2 - L["x1"]
        else:
            shift = -(L["x0"] + L["x1"]) / 2
        line_cx = (L["x0"] + L["x1"]) / 2 + shift
        R = sag = 0.0
        if arc and L["w"] > 0:
            ref_w = max(block_w, 1e-6)
            R = ref_w / math.radians(abs(arc))
            sag = R * (1 - math.cos((L["w"] / 2) / R))
        for ch, g, gx in L["items"]:
            bx = gx + shift
            # hand-made jitter: alternating tilt / bounce with random magnitude
            sign = -sign
            rot = sign * rng.uniform(0.35, 1.0) * 3.5 * jitter
            dy = -sign * rng.uniform(0.2, 1.0) * 0.03 * size * jitter
            px, py, prot = bx, base_y, 0.0
            if R:
                th = (bx - line_cx) / R
                if arc > 0:      # smile: circle centre above the line
                    px, py = line_cx + R * math.sin(th), base_y - R + R * math.cos(th) + sag / 2
                    prot = -math.degrees(th)
                else:            # rainbow: circle centre below
                    px, py = line_cx + R * math.sin(th), base_y + R - R * math.cos(th) - sag / 2
                    prot = math.degrees(th)
            gcx = (g.x0 + g.x1) / 2
            m = (Matrix.translate(px, py) @ Matrix.rotate(prot + rot) @ Matrix.translate(0, dy)
                 @ Matrix(k, 0, 0, -k, 0, 0) @ Matrix.translate(-gcx, 0))
            strokes = [_segs_to_path(segs, closed, m) for segs, closed in g.strokes]
            solids = [_segs_to_path(segs, True, m) for segs in g.solids]
            # dots are fill-only discs (a stroke much wider than a tiny circle
            # makes rlottie punch a hole in it); their radius grows per pass
            dots = [(m.apply((x, y)), sc * w_px / 2) for x, y, sc in g.dots]
            holes = [(_segs_to_path(segs, True, m), rr * k) for segs, rr in g.counters]
            pbox = _bbox_union([q.bbox() for q in strokes + solids] +
                               [(c[0] - r + w_px / 2, c[1] - r + w_px / 2, c[0] + r - w_px / 2,
                                 c[1] + r - w_px / 2) for c, r in dots])
            if pbox is not None:
                pad = half_ink if g.kind == "stroke" else o_px + b_px
                pbox = (pbox[0] - pad, pbox[1] - pad, pbox[2] + pad, pbox[3] + pad + dep)
                boxes.append(pbox)
            placed.append({"ch": ch, "g": g, "line": ln, "pivot": m.apply((gcx, 0.0)),
                           "strokes": strokes, "solids": solids, "dots": dots, "holes": holes,
                           "box": pbox})
    return placed, (_bbox_union(boxes) or (0.0, 0.0, 0.0, 0.0))


def _emit(parent, s, lay, placed, box, center, size, style, color, outline, border, name, depth,
          shine, accent) -> Lettering:
    w_px, o_px, b_px, src = lay["w_px"], lay["o_px"], lay["b_px"], lay["src"]
    dep = depth * size
    fill_color = color if color is not None else DEFAULT_COLOR
    ink_color = color if color is not None else (outline or DEFAULT_INK)
    # passes back -> front: (name, colour, stroke width px, filled-font stroke width, gets depth)
    passes = []
    for p in lay["passes"]:
        if p == "border" and lay["has_border"]:
            passes.append(("border", border, w_px + 2 * (o_px + b_px), 2 * (o_px + b_px), True))
        elif p == "outline" and lay["has_outline"]:
            passes.append(("outline", outline, w_px + 2 * o_px, 2 * o_px, True))
        elif p == "fill":
            passes.append(("fill", fill_color, w_px, 0.0, False))
        elif p == "ink":
            if src is not None and style == "outline":
                passes.append(("ink", ink_color, o_px, o_px, False))
            else:
                passes.append(("ink", ink_color, w_px, 0.0, False))

    cx, cy = center
    dx, dy = cx - (box[0] + box[2]) / 2, cy - (box[1] + box[3]) / 2
    mv = lambda q: q.translated(dx, dy)
    txt = Lettering(name, (cx, cy))
    parent.add(txt)
    txt.text, txt.size, txt.style = s, size, style
    txt.bbox = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
    for pname, *_ in passes:
        txt.passes[pname] = txt.group(f"{name}_{pname}", (cx, cy))
    for idx, it in enumerate(placed):
        ch, g = it["ch"], it["g"]
        pivot = (it["pivot"][0] + dx, it["pivot"][1] + dy)
        strokes = [mv(q) for q in it["strokes"]]
        solids = [mv(q) for q in it["solids"]]
        dots = [((c[0] + dx, c[1] + dy), r) for c, r in it["dots"]]
        holes = [(mv(q), rr) for q, rr in it["holes"]]
        is_symbol = ch in "\u2665\u2605\u266a"
        groups = []
        for pname, col, width, fwidth, deep in passes:
            if pname in ("fill", "ink") and is_symbol and accent is not None:
                col = accent
            lg = txt.passes[pname].group(f"{ch}{idx}", pivot)
            down = (lambda qs: qs + [q.translated(0, dep) for q in qs]) if deep and dep else (lambda qs: qs)
            if g.kind == "fill":
                so = down(list(solids))
                if pname == "ink" and style == "outline":
                    lg.path(so, stroke=Stroke(col, fwidth), name="glyph")
                else:
                    lg.path(so, fill=col, stroke=Stroke(col, fwidth) if fwidth > 0 else None,
                            name="glyph")
            else:
                # a hole this pass (nearly) closes anyway is filled: no stroker slivers
                hh = down([q for q, rr in holes if rr < width / 2 * 1.25])
                if hh:
                    lg.path(hh, fill=col, name="holes")
                sp = down(list(strokes))
                if sp:
                    lg.path(sp, stroke=Stroke(col, width), name="strokes")
                so = down(list(solids))
                if so:
                    lg.path(so, fill=col, stroke=Stroke(col, width), name="solids")
                grow = (width - w_px) / 2
                dd = down([_circle_path(c, r + grow) for c, r in dots])
                if dd:
                    lg.path(dd, fill=col, name="dots")
                if shine and pname == "fill" and strokes:
                    # a light line riding on the upper-left of every stroke
                    off = w_px * 0.17
                    hl = [q.translated(-off * 0.6, -off) for q in strokes]
                    sh = lg.path(hl, stroke=Stroke(_tint(col, 0.55), w_px * 0.26), name="shine")
                    sh.stroke.opacity.set(100 * min(1.0, shine))
            groups.append(lg)
        b = it["box"]
        lbox = (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy) if b else None
        letter = Letter(ch, idx, it["line"], pivot, groups, lbox)
        txt.letters.append(letter)
        while len(txt.lines) <= it["line"]:
            txt.lines.append([])
        txt.lines[it["line"]].append(letter)
    return txt


# --------------------------------------------------------------------------- #
#  Animation helpers (all keys go to every pass of a letter)
# --------------------------------------------------------------------------- #
def _ordered(txt: Lettering, order: str, seed: int = 5) -> List[Letter]:
    ls = list(txt.letters)
    if order == "reverse":
        return ls[::-1]
    if order == "center":
        if not ls:
            return ls
        mid = (min(L.pivot[0] for L in ls) + max(L.pivot[0] for L in ls)) / 2
        return sorted(ls, key=lambda L: (abs(L.pivot[0] - mid), L.line))
    if order == "random":
        random.Random(seed).shuffle(ls)
        return ls
    return ls


def pop_letters(txt: Lettering, t0: float = 0, stagger: float = 3, frames: float = 12,
                overshoot: float = 1.25, damping: float = 0.4, spin: float = 0.0,
                order: str = "forward") -> float:
    """Letters pop in one by one (scale 0 -> overshoot -> settle, from the
    baseline). order: forward | reverse | center | random. Uses scale (and
    rotation if spin), so it combines with wave_letters (position).
    Returns the frame where the last letter has settled."""
    end = t0
    for n, L in enumerate(_ordered(txt, order)):
        t = t0 + n * stagger
        end = max(end, motion.pop_in(L, t, frames, overshoot, damping, spin=spin, fade_frames=0))
    return end


def pop_out_letters(txt: Lettering, t: Optional[float] = None, stagger: float = 2,
                    frames: float = 8, anticipation: float = 1.15, order: str = "forward",
                    until: Optional[float] = None) -> float:
    """Letters shrink away one by one: grow to `anticipation` over 40 % of
    `frames`, then scale to 0 (scale only: fading 2-3 stacked passes would
    let the outline show through the fill). Give `until` (e.g. s.end)
    instead of `t` to finish exactly there: the loop then restarts from an
    empty canvas, so a pop-in intro stays seamless. Returns the end frame."""
    ls = _ordered(txt, order)
    if t is None:
        if until is None:
            raise ValueError("pop_out_letters needs t or until")
        t = until - frames - stagger * (len(ls) - 1)
    end = t
    for n, L in enumerate(ls):
        a = t + n * stagger
        L.scale.key(a, [100, 100], "soft_out")
        L.scale.key(a + frames * 0.4, [100 * anticipation] * 2, "in")
        L.scale.key(a + frames, [0, 0], "hold")
        end = max(end, a + frames)
    return end


def wave_letters(txt: Lettering, t0: float, t1: float, amp: float = 6, period: float = 60,
                 phase_step: Optional[float] = None, rock: float = 0.0, wrap: bool = True) -> float:
    """Each letter bobs up and down on a sine wave, the next one a little
    later, so a wave runs through the word. Loop-safe over [t0, t1] (the
    period is rounded so whole cycles fit). amp px, period frames,
    phase_step frames between letters (default period / 8), rock = extra
    +-degrees of tilt a quarter cycle later (livelier). Uses position (and
    rotation if rock)."""
    step = period / 8.0 if phase_step is None else phase_step
    for n, L in enumerate(txt.letters):
        motion.oscillate(L.position, t0, t1, [0.0, -amp], period, phase=n * step,
                         base=list(L.pivot), wrap=wrap)
        if rock:
            motion.oscillate(L.rotation, t0, t1, rock, period, phase=n * step + period / 4,
                             base=0.0, wrap=wrap)
    return t1


def bounce_letters(txt: Lettering, t: float, stagger: float = 3, height: float = 0.25,
                   frames: float = 16, squash: float = 0.12, order: str = "forward") -> float:
    """One hop per letter (a 'Mexican wave' jump) with squash on landing.
    height is a fraction of the text size. Uses position + scale."""
    end = t
    h = height * txt.size
    for n, L in enumerate(_ordered(txt, order)):
        a = t + n * stagger
        px, py = L.pivot
        L.position.key(a, [px, py], "rise").key(a + frames / 2, [px, py - h], "fall")
        L.position.key(a + frames, [px, py], "hold")
        L.scale.key(a, [100, 100], "smooth").key(a + 3, [96, 106], "smooth")
        L.scale.key(a + frames - 2, [98, 103], "out").key(a + frames, [100 + squash * 100, 100 - squash * 100], "out")
        end = max(end, motion.spring_to(L.scale, a + frames, [100 + squash * 100, 100 - squash * 100],
                                        [100, 100], 5, 0.45, first_ease="out"))
    return end
