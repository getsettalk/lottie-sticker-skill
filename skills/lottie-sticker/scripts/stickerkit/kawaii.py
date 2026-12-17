"""Kawaii face kit + emotion marks, drawn the way pro sticker artists draw them.

    from stickerkit import kawaii
    face = kawaii.Face(head, center=(256, 250), size=300)     # size = head width
    face.add("happy")                    # preset expression (see EXPRESSIONS)
    face.add("laugh")
    face.set(0, "happy"); face.set(40, "laugh"); face.set(100, "happy")
    face.blink([20, 110])

Everything is brush-inked (filled shapes that taper), warm dark line colour,
eyes low on the face, small mouth, soft blush - the look of LINE / Telegram
character packs. Low-level functions (eyes, mouth, cheeks, brows, the emotion
marks) are public too, for custom faces.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

from .color import shade, tint, with_alpha
from .core import Gradient, Group, Stroke
from .geometry import (Path, drop_path, ellipse_path, heart_path, polygon_path, smooth_path,
                       star_path)
from .ink import brush, brush_path, rounded_polygon_path, sample, toon

Point = Tuple[float, float]

LINE = "#4A3426"        # warm dark brown line (never pure black)
EYE = "#2B1E1A"         # eye colour
INSIDE = "#8E3B46"      # mouth inside
TONGUE = "#FF8D8D"
BLUSH = "#FF9EB1"
TEAR = "#8CD3FF"
WHITE = "#FFFFFF"


# --------------------------------------------------------------------------- #
#  helpers
# --------------------------------------------------------------------------- #
def clip(points: Sequence[Point], keep, curve=None, step: float = 6.0) -> List[Point]:
    """Polygon clip: keep the part where keep(x, y) >= 0.

    Where the outline is cut, the gap is closed along `curve(x) -> y` when
    given (so a wavy water line or a V-shaped mask follows its curve), else
    with a straight edge. Lets eyelids, tongues, water lines and face masks
    sit exactly inside a shape without masks."""
    out: List[Point] = []
    n = len(points)
    pending = None                          # exit point waiting for the next entry
    for k in range(n):
        a, b = points[k], points[(k + 1) % n]
        fa, fb = keep(*a), keep(*b)
        if fa >= 0:
            out.append(a)
        if (fa >= 0) != (fb >= 0):
            f = fa / (fa - fb)
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            if fa >= 0:                     # leaving the kept region
                out.append(p)
                pending = len(out)
            else:                           # entering again: fill the cut along the curve
                if curve is not None and pending is not None and out:
                    out[pending:pending] = _along(out[pending - 1], p, curve, step)
                    pending = None
                elif curve is not None and not out:
                    pending = -1
                out.append(p)
    if curve is not None and pending is not None and out:
        # the cut wraps around the start of the list
        if pending == -1:
            out[len(out):] = []
        exit_i = pending - 1 if pending > 0 else None
        if exit_i is not None:
            entry = out[0]
            out[pending:pending] = _along(out[exit_i], entry, curve, step)
    return out


def _along(p0: Point, p1: Point, curve, step: float) -> List[Point]:
    n = max(1, int(abs(p1[0] - p0[0]) / step))
    return [(p0[0] + (p1[0] - p0[0]) * j / n, curve(p0[0] + (p1[0] - p0[0]) * j / n)) for j in range(1, n)]


def _clip_path(path: Path, keep, samples: int = 48, curve=None) -> Optional[Path]:
    pts = clip(sample(path, samples), keep, curve)
    if len(pts) < 3:
        return None
    return smooth_path(pts, closed=True, tension=0.55)


def clip_below(path, curve, samples: int = 64) -> Optional[Path]:
    """The part of a closed shape below the line y = curve(x) (screen y down)."""
    return _clip_path(path, lambda x, y: y - curve(x), samples, curve)


def clip_above(path, curve, samples: int = 64) -> Optional[Path]:
    """The part of a closed shape above the line y = curve(x)."""
    return _clip_path(path, lambda x, y: curve(x) - y, samples, curve)


def _mir(side: str) -> float:
    """+1 for the eye on the viewer's left (its inner corner points +x)."""
    return 1.0 if side == "left" else -1.0


# --------------------------------------------------------------------------- #
#  eyes
# --------------------------------------------------------------------------- #
EYE_STYLES = ("dot", "bead", "sparkle", "happy", "closed", "squeeze", "teary", "angry", "flat",
              "half", "heart", "star", "spiral", "shock", "x", "sleepy", "wide")


def eye(parent: Group, center: Point, size: float, style: str = "dot", side: str = "left",
        color=EYE, line=LINE, iris="#7A4E3A", lw: Optional[float] = None, name: str = "eye") -> Group:
    """One eye, pivot at its centre (scale Y to blink). size = eye height.

    dot      solid oval + 2 shines (the classic)      bead   small dot eye
    sparkle  big glossy chibi eye with iris + lash    wide   bigger dot, 3 shines
    happy    ^ arc        closed  u arc (content)      squeeze  > < (laugh/cry/wink)
    teary    shiny eye with a water line               angry  top cut by a slant
    flat     - (unimpressed)   half  heavy lid (smug/bored)   sleepy  low u + lashes
    heart / star / spiral / shock (white + tiny pupil) / x
    """
    cx, cy = center
    s = size
    m = _mir(side)
    lw = lw or max(3.5, s * 0.2)
    g = parent.group(name, center)
    W = WHITE

    if style in ("dot", "bead", "wide"):
        k = {"dot": 1.0, "bead": 0.6, "wide": 1.25}[style]
        w, h = s * 0.8 * k, s * k
        g.ellipse(center, (w, h), fill=color, name="ball")
        g.ellipse((cx - w * 0.2, cy - h * 0.2), (w * 0.42, h * 0.36), fill=W, name="shine")
        if style != "bead":
            g.ellipse((cx + w * 0.2, cy + h * 0.22), (w * 0.17, h * 0.14), fill=W, name="shine2")
        if style == "wide":
            g.ellipse((cx - w * 0.05, cy + h * 0.32), (w * 0.1, h * 0.08), fill=W, opacity=80, name="shine3")
    elif style == "sparkle":
        w, h = s * 0.78, s
        g.ellipse(center, (w, h), name="ball",
                  fill=Gradient.linear((cx, cy - h / 2), (cx + 0.5, cy + h / 2),
                                       [(0, color), (0.45, color), (1, iris)]))
        g.ellipse((cx, cy + h * 0.06), (w * 0.44, h * 0.5), fill=shade(color, 0.35), opacity=90, name="pupil")
        g.ellipse((cx, cy + h * 0.31), (w * 0.56, h * 0.2), fill=tint(iris, 0.35), opacity=75, name="glow")
        g.ellipse((cx - w * 0.17, cy - h * 0.2), (w * 0.44, h * 0.34), fill=W, name="shine")
        g.ellipse((cx + w * 0.2, cy + h * 0.15), (w * 0.18, h * 0.15), fill=W, name="shine2")
        g.ellipse((cx - w * 0.12, cy + h * 0.3), (w * 0.1, h * 0.08), fill=W, opacity=85, name="shine3")
        brush(g, [(cx + m * w * 0.48, cy - h * 0.3), (cx, cy - h * 0.56), (cx - m * w * 0.5, cy - h * 0.36),
                  (cx - m * w * 0.74, cy - h * 0.5)], line, lw * 0.75, (0.15, 0.35), name="lash")
    elif style == "happy":
        brush(g, [(cx - s * 0.42, cy + s * 0.14), (cx, cy - s * 0.22), (cx + s * 0.42, cy + s * 0.14)],
              line, lw, (0.35, 0.35), name="arc")
    elif style == "closed":
        brush(g, [(cx - s * 0.42, cy - s * 0.06), (cx, cy + s * 0.2), (cx + s * 0.42, cy - s * 0.06)],
              line, lw, (0.35, 0.35), name="arc")
    elif style == "sleepy":
        brush(g, [(cx - s * 0.4, cy + s * 0.08), (cx, cy + s * 0.26), (cx + s * 0.4, cy + s * 0.08)],
              line, lw * 0.9, (0.3, 0.3), name="arc")
        brush(g, [(cx - m * s * 0.38, cy + s * 0.1), (cx - m * s * 0.55, cy + s * 0.02)], line, lw * 0.55,
              (0.0, 0.6), name="lash")
    elif style == "squeeze":
        brush(g, [(cx - m * s * 0.34, cy - s * 0.32), (cx + m * s * 0.3, cy), (cx - m * s * 0.34, cy + s * 0.32)],
              line, lw, (0.3, 0.3), smooth=False, name="arc")
    elif style == "teary":
        w, h = s * 0.86, s * 1.08
        ball = ellipse_path(cx, cy, w / 2, h / 2)
        g.ellipse(center, (w, h), fill=color, name="ball")
        water = clip_below(ball, lambda x: cy + h * 0.1 + h * 0.045 * math.sin((x - cx) / w * 11))
        if water is not None:
            g.path(water, fill=TEAR, opacity=88, name="water")
        g.ellipse((cx - w * 0.18, cy - h * 0.2), (w * 0.44, h * 0.34), fill=W, name="shine")
        g.ellipse((cx + w * 0.22, cy - h * 0.02), (w * 0.16, h * 0.13), fill=W, name="shine2")
        g.ellipse((cx, cy + h * 0.24), (w * 0.5, h * 0.06), fill=W, opacity=70, name="shine3")
    elif style == "angry":
        w, h = s * 0.82, s
        k = 0.55 * m
        ball = ellipse_path(cx, cy, w / 2, h / 2)
        cut = _clip_path(ball, lambda x, y: y - (cy - h * 0.12 + k * (x - cx)))
        g.path(cut, fill=color, name="ball")
        g.ellipse((cx - m * w * 0.12, cy + h * 0.14), (w * 0.24, h * 0.2), fill=W, name="shine")
    elif style == "flat":
        brush(g, [(cx - s * 0.4, cy), (cx, cy + s * 0.04), (cx + s * 0.4, cy)], line, lw, (0.3, 0.3),
              name="line")
    elif style == "half":
        w, h = s * 0.82, s
        ball = ellipse_path(cx, cy, w / 2, h / 2)
        g.path(_clip_path(ball, lambda x, y: y - (cy - h * 0.04)), fill=color, name="ball")
        g.ellipse((cx - w * 0.18, cy + h * 0.16), (w * 0.26, h * 0.18), fill=W, name="shine")
        brush(g, [(cx - w * 0.62, cy - h * 0.02), (cx, cy - h * 0.08), (cx + w * 0.62, cy - h * 0.02)],
              line, lw * 0.9, (0.2, 0.2), name="lid")
    elif style == "heart":
        toon(g, heart_path(cx, cy + s * 0.06, s * 1.35), "#FF5C7A", shade("#FF5C7A", 0.45),
             (lw * 0.35, lw * 0.6), name="heart")
        g.ellipse((cx - s * 0.27, cy - s * 0.18), (s * 0.24, s * 0.16), fill=W, opacity=85,
                  name="shine").rotation.set(-30)
    elif style == "star":
        toon(g, star_path(cx, cy, 5, s * 0.66, s * 0.32, roundness=0.35), "#FFD34D",
             shade("#FFD34D", 0.45), (lw * 0.35, lw * 0.6), name="star")
        g.ellipse((cx - s * 0.12, cy - s * 0.12), (s * 0.16, s * 0.12), fill=W, opacity=90, name="shine")
    elif style == "spiral":
        pts = []
        for k in range(26):
            a = k * 0.55 * m
            r = s * 0.05 + k * s * 0.019
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        brush(g, pts, line, lw * 0.6, (0.05, 0.15), samples=60, name="spiral")
    elif style == "shock":
        toon(g, ellipse_path(cx, cy, s * 0.42, s * 0.52), W, line, (lw * 0.35, lw * 0.6), name="white")
        g.ellipse(center, (s * 0.22, s * 0.24), fill=color, name="pupil")
    elif style == "x":
        brush(g, [(cx - s * 0.32, cy - s * 0.32), (cx + s * 0.32, cy + s * 0.32)], line, lw, (0.25, 0.25),
              name="x1")
        brush(g, [(cx + s * 0.32, cy - s * 0.32), (cx - s * 0.32, cy + s * 0.32)], line, lw, (0.25, 0.25),
              name="x2")
    else:
        raise ValueError(f"unknown eye style {style!r}; one of {EYE_STYLES}")
    return g


def eyes(parent: Group, left: Point, right: Point, size: float, style="dot", name="eyes", **kw) -> Group:
    """Both eyes. style may be one name or a (left, right) pair, e.g.
    ("dot", "squeeze") for a wink. Returns a Group with .left / .right."""
    ls, rs = (style, style) if isinstance(style, str) else style
    cx = (left[0] + right[0]) / 2
    cy = (left[1] + right[1]) / 2
    g = parent.group(name, (cx, cy))
    g.left = eye(g, left, size, ls, "left", name="eye_l", **kw)
    g.right = eye(g, right, size, rs, "right", name="eye_r", **kw)
    return g


# --------------------------------------------------------------------------- #
#  mouths
# --------------------------------------------------------------------------- #
MOUTH_STYLES = ("w", "smile", "grin", "open", "laugh", "o", "scream", "wail", "frown", "wavy", "flat",
                "pout", "kiss", "smirk", "tongue", "teeth", "triangle", "cat_open", "drool", "nom")


def _open_mouth(g, pts, line, lw, inside, tongue, tongue_from=0.55, name="mouth"):
    path = smooth_path(pts, closed=True, tension=1.0)
    part = toon(g, path, inside, line, (lw * 0.55, lw * 0.85), name=name)
    if tongue:
        x0, y0, x1, y1 = path.bbox()
        cx, w, h = (x0 + x1) / 2, x1 - x0, y1 - y0
        ty = y0 + h * tongue_from
        t = clip_below(path, lambda x: ty - h * 0.18 * max(0.0, 1 - ((x - cx) / (w * 0.4)) ** 2), 64)
        if t is not None:
            part.path(t, fill=tongue, name="tongue")
    return part


def mouth(parent: Group, center: Point, width: float, style: str = "smile", line=LINE,
          lw: Optional[float] = None, inside=INSIDE, tongue=TONGUE, name: str = "mouth") -> Group:
    """Mouth group, pivot at its centre. width = mouth width in px.

    w (cat :3)  smile  grin (open smile)  open (round 'ah')  laugh (wide open)
    o  scream (tall O)  wail (crying, sad open)  frown  wavy (nervous/sad)  flat
    pout  kiss (3)  smirk  tongue (bleh)  teeth (grimace)  triangle (shock)
    cat_open (w + open)  drool  nom (chewing, closed puffy)
    """
    cx, cy = center
    w = width
    lw = lw or max(3.5, w * 0.13)
    g = parent.group(name, center)
    P = lambda dx, dy: (cx + dx * w, cy + dy * w)

    if style == "w":
        brush(g, [P(-0.5, -0.08), P(-0.25, 0.2), P(0, -0.02), P(0.25, 0.2), P(0.5, -0.08)], line, lw,
              (0.25, 0.25), name="line")
    elif style == "smile":
        brush(g, [P(-0.45, -0.06), P(0, 0.17), P(0.45, -0.06)], line, lw, (0.3, 0.3), name="line")
    elif style == "frown":
        brush(g, [P(-0.42, 0.12), P(0, -0.1), P(0.42, 0.12)], line, lw, (0.3, 0.3), name="line")
    elif style == "flat":
        brush(g, [P(-0.35, 0), P(0.35, 0)], line, lw, (0.3, 0.3), name="line")
    elif style == "wavy":
        brush(g, [P(-0.48, 0.04), P(-0.24, -0.07), P(0, 0.05), P(0.24, -0.07), P(0.48, 0.04)], line, lw * 0.9,
              (0.2, 0.2), name="line")
    elif style == "pout":
        brush(g, [P(-0.22, 0.06), P(0, -0.06), P(0.22, 0.06)], line, lw, (0.3, 0.3), name="line")
    elif style == "smirk":
        brush(g, [P(-0.38, 0.02), P(0.05, 0.12), P(0.42, -0.12)], line, lw, (0.3, 0.4), name="line")
    elif style == "kiss":
        brush(g, [P(-0.06, -0.3), P(0.14, -0.24), P(0.12, -0.08), P(-0.02, 0), P(0.12, 0.08), P(0.14, 0.24),
                  P(-0.06, 0.3)], line, lw * 0.9, (0.2, 0.2), samples=28, name="line")
    elif style == "nom":
        brush(g, [P(-0.4, 0.0), P(-0.2, 0.12), P(0, 0.02), P(0.2, 0.12), P(0.4, 0.0)], line, lw, (0.25, 0.25),
              name="line")
    elif style in ("grin", "open", "laugh"):
        if style == "grin":
            pts = [P(-0.5, -0.08), P(0, 0.0), P(0.5, -0.08), P(0.32, 0.26), P(0, 0.36), P(-0.32, 0.26)]
        elif style == "open":
            pts = [P(-0.36, -0.1), P(0, -0.16), P(0.36, -0.1), P(0.34, 0.2), P(0, 0.34), P(-0.34, 0.2)]
        else:
            pts = [P(-0.5, -0.14), P(0, -0.1), P(0.5, -0.14), P(0.38, 0.28), P(0, 0.44), P(-0.38, 0.28)]
        _open_mouth(g, pts, line, lw, inside, tongue)
    elif style in ("o", "scream"):
        rx, ry = (0.22, 0.26) if style == "o" else (0.32, 0.46)
        pts = [P(rx * math.cos(a), ry * math.sin(a)) for a in [math.pi * 2 * k / 8 - math.pi / 2 for k in range(8)]]
        _open_mouth(g, pts, line, lw, inside, tongue if style == "scream" else None, 0.62)
    elif style == "wail":
        pts = [P(-0.46, 0.22), P(-0.24, -0.06), P(0, -0.14), P(0.24, -0.06), P(0.46, 0.22), P(0.24, 0.3),
               P(0, 0.32), P(-0.24, 0.3)]
        _open_mouth(g, pts, line, lw, inside, tongue, 0.6)
    elif style == "triangle":
        tri = rounded_polygon_path([P(-0.3, 0.18), P(0, -0.22), P(0.3, 0.18)], w * 0.1)
        toon(g, tri, inside, line, (lw * 0.55, lw * 0.85), name="mouth")
    elif style == "teeth":
        part = toon(g, rounded_polygon_path([P(-0.45, -0.14), P(0.45, -0.14), P(0.45, 0.16), P(-0.45, 0.16)],
                                            w * 0.13), WHITE, line, (lw * 0.55, lw * 0.85), name="mouth")
        part.path(Path([P(-0.42, 0.01), P(0.42, 0.01)], closed=False), stroke=(line, lw * 0.45), name="bite")
        for k in (-0.2, 0, 0.2):
            part.path(Path([P(k, -0.12), P(k, 0.14)], closed=False), stroke=(line, lw * 0.4), name="gap")
    elif style == "tongue":
        tg = toon(g, smooth_path([P(-0.17, 0.0), P(0.17, 0.0), P(0.16, 0.24), P(0, 0.36), P(-0.16, 0.24)]),
                  tongue, line, (lw * 0.45, lw * 0.75), name="tongue")
        brush(tg, [P(0, 0.06), P(0, 0.2)], shade(tongue, 0.25), lw * 0.45, (0.2, 0.5), name="crease")
        brush(g, [P(-0.45, -0.06), P(0, 0.08), P(0.45, -0.06)], line, lw, (0.3, 0.3), name="line")
    elif style == "cat_open":
        _open_mouth(g, [P(-0.2, 0.05), P(0.2, 0.05), P(0.17, 0.25), P(0, 0.34), P(-0.17, 0.25)], line, lw,
                    inside, tongue, 0.5)
        brush(g, [P(-0.5, -0.1), P(-0.25, 0.14), P(0, -0.02), P(0.25, 0.14), P(0.5, -0.1)], line, lw,
              (0.25, 0.25), name="line")
    elif style == "drool":
        brush(g, [P(-0.45, -0.06), P(0, 0.17), P(0.45, -0.06)], line, lw, (0.3, 0.3), name="line")
        toon(g, drop_path(cx + w * 0.3, cy + w * 0.3, w * 0.2).rotated(180, cx + w * 0.3, cy + w * 0.3)
             .translated(0, w * 0.05), TEAR, shade(TEAR, 0.4), (lw * 0.3, lw * 0.45), name="drool")
    else:
        raise ValueError(f"unknown mouth style {style!r}; one of {MOUTH_STYLES}")
    return g


OPEN_MOUTHS = {"grin", "open", "laugh", "o", "scream", "wail", "cat_open", "triangle", "tongue", "teeth",
               "drool"}


def beak_mouth(color="#FFB347"):
    """A mouth_fn for birds: closed beak for closed mouths, open beak for open ones."""
    def draw(parent, center, width, style, line=LINE, lw=None, name="mouth", **_):
        cx, cy = center
        w = width * 0.9
        lw = lw or max(3.5, w * 0.13)
        g = parent.group(name, center)
        dark = shade(color, 0.35)
        if style in OPEN_MOUTHS:
            toon(g, rounded_polygon_path([(cx - w * 0.42, cy + w * 0.04), (cx + w * 0.42, cy + w * 0.04),
                                          (cx, cy + w * 0.46)], w * 0.1), shade(color, 0.08), line,
                 (lw * 0.5, lw * 0.8), name="lower")
            g.ellipse((cx, cy + w * 0.12), (w * 0.4, w * 0.14), fill=INSIDE, name="inside")
            toon(g, rounded_polygon_path([(cx - w * 0.46, cy + w * 0.02), (cx, cy - w * 0.28),
                                          (cx + w * 0.46, cy + w * 0.02)], w * 0.12), color, line,
                 (lw * 0.5, lw * 0.8), name="upper")
        else:
            toon(g, rounded_polygon_path([(cx - w * 0.4, cy - w * 0.04), (cx, cy - w * 0.26),
                                          (cx + w * 0.4, cy - w * 0.04), (cx, cy + w * 0.24)], w * 0.12), color,
                 line, (lw * 0.5, lw * 0.8), name="beak")
            brush(g, [(cx - w * 0.3, cy - w * 0.03), (cx + w * 0.3, cy - w * 0.03)], dark, lw * 0.5, (0.3, 0.3),
                  name="seam")
        return g
    return draw


# --------------------------------------------------------------------------- #
#  cheeks & brows
# --------------------------------------------------------------------------- #
def cheek(parent: Group, center: Point, width: float, style: str = "soft", color=BLUSH,
          strength: float = 0.75, line=None, name="cheek") -> Group:
    """soft (gradient blush) | lines (///) | both | dot (flat oval)."""
    cx, cy = center
    g = parent.group(name, center)
    if style in ("soft", "both"):
        g.ellipse(center, (width, width * 0.6), name="blush",
                  fill=Gradient.radial(center, (cx + width / 2, cy),
                                       [(0, with_alpha(color, strength)), (0.55, with_alpha(color, strength * 0.7)),
                                        (1, with_alpha(color, 0))]))
    if style == "dot":
        g.ellipse(center, (width * 0.7, width * 0.42), fill=color, opacity=strength * 100, name="blush")
    if style in ("lines", "both"):
        c = line or shade(color, 0.22)
        for k in (-1, 0, 1):
            x = cx + k * width * 0.2
            brush(g, [(x + width * 0.07, cy - width * 0.14), (x - width * 0.07, cy + width * 0.14)], c,
                  max(2.5, width * 0.07), (0.3, 0.3), name="line")
    return g


def brow(parent: Group, center: Point, width: float, mood: str = "angry", side: str = "left",
         line=LINE, lw: Optional[float] = None, name="brow") -> Group:
    """angry (inner end down) | sad / worried (inner end up) | raised (arched) | flat."""
    cx, cy = center
    m = _mir(side)
    lw = lw or max(3.5, width * 0.18)
    g = parent.group(name, center)
    h = width * 0.22
    if mood == "angry":
        pts = [(cx - m * width / 2, cy - h), (cx + m * width / 2, cy + h)]
    elif mood in ("sad", "worried"):
        pts = [(cx - m * width / 2, cy + h), (cx, cy - h * 0.2), (cx + m * width / 2, cy - h)]
    elif mood == "raised":
        pts = [(cx - width / 2, cy + h * 0.4), (cx, cy - h * 0.6), (cx + width / 2, cy + h * 0.4)]
    else:
        pts = [(cx - width / 2, cy), (cx + width / 2, cy)]
    brush(g, pts, line, lw, (0.25, 0.45) if m > 0 else (0.45, 0.25), name="line")
    return g


# --------------------------------------------------------------------------- #
#  emotion marks (manpu)
# --------------------------------------------------------------------------- #
def anger_mark(parent: Group, center: Point, size: float = 50, color="#FF4F5E", name="anger") -> Group:
    """The anime 'vein' mark: four concave arcs with open tips. Pulse it with
    motion.heartbeat for a throbbing look."""
    cx, cy = center
    g = parent.group(name, center)
    R, r = size * 0.5, size * 0.14
    lw = max(3.0, size * 0.12)
    for k in range(4):
        a0 = math.radians(45 + 90 * k)
        a1 = math.radians(135 + 90 * k)
        am = (a0 + a1) / 2
        p0 = (cx + R * math.cos(a0), cy + R * math.sin(a0))
        p1 = (cx + R * math.cos(a1), cy + R * math.sin(a1))
        pm = (cx + r * 1.6 * math.cos(am), cy + r * 1.6 * math.sin(am))
        q0 = (p0[0] + (pm[0] - p0[0]) * 0.14, p0[1] + (pm[1] - p0[1]) * 0.14)
        q1 = (p1[0] + (pm[0] - p1[0]) * 0.14, p1[1] + (pm[1] - p1[1]) * 0.14)
        brush(g, [q0, pm, q1], color, lw, (0.3, 0.3), name="arc")
    return g


def sweat_drop(parent: Group, center: Point, size: float = 36, color=TEAR, line=None, name="sweat") -> Group:
    """Big anime sweat drop (point up), outlined, with a shine."""
    cx, cy = center
    g = parent.group(name, center)
    toon(g, drop_path(cx, cy, size), color, line or shade(color, 0.45), (size * 0.05, size * 0.09), name="drop")
    g.ellipse((cx - size * 0.16, cy - size * 0.05), (size * 0.16, size * 0.28), fill=WHITE, opacity=85,
              name="shine").rotation.set(20)
    return g


def tear_stream_path(start: Point, length: float, width: float, side: str = "left", phase: float = 0.0,
                     wobble: float = 0.12) -> Path:
    """A river of tears running down the cheek from under an eye (filled,
    widening downward, edges wobbling with `phase` for animation)."""
    sx, sy = start
    m = _mir(side)
    n = 9
    left, right = [], []
    for k in range(n):
        u = k / (n - 1)
        y = sy + u * length
        x = sx - m * width * 0.25 * u
        half = width * (0.28 + 0.5 * u ** 0.8) / 2
        wv = width * wobble * math.sin(phase + u * 7.0) * (0.3 + u)
        left.append((x - half + wv, y))
        right.append((x + half + wv, y))
    bottom = (sx - m * width * 0.25, sy + length + width * 0.22)
    pts = left + [bottom] + right[::-1]
    return smooth_path(pts, closed=True, tension=0.8)


def tear_stream(parent: Group, start: Point, length: float = 110, width: float = 34, side="left",
                color=TEAR, t0: Optional[float] = None, t1: Optional[float] = None, period: float = 20,
                name="tears") -> Group:
    """Crying-river tears. With t0/t1 the edges ripple (loop-safe)."""
    from . import motion
    g = parent.group(name, start)
    shp = g.path(tear_stream_path(start, length, width, side), fill=color, opacity=92, name="stream")
    hl = g.path(tear_stream_path((start[0], start[1] + 6), length * 0.85, width * 0.28, side),
                fill=WHITE, opacity=55, name="shine")
    if t0 is not None and t1 is not None:
        motion.ripple(shp, t0, t1, lambda ph: tear_stream_path(start, length, width, side, ph), period, 6)
        motion.ripple(hl, t0, t1, lambda ph: tear_stream_path((start[0], start[1] + 6), length * 0.85,
                                                              width * 0.28, side, ph), period, 6)
    return g


def tear_schedule(t0: float, t1: float, first_gap: float = 46, last_gap: float = 11, accel: float = 0.8,
                  offset: float = 0.0, life: float = 40, tail: float = 22) -> List[float]:
    """Spawn times for drop-by-drop crying: gaps shrink from first_gap to
    last_gap ("one ... then another ... then more and more"). The last tear
    lands `tail` frames before t1 so a puddle can soak away for the loop."""
    out, t, gap = [], t0 + offset, first_gap
    while t + life <= t1 - tail:
        out.append(t)
        t += gap
        gap = max(last_gap, gap * accel)
    return out


def tear_drops(parent: Group, path: Sequence[Point], ground_y: float, spawns: Sequence[float],
               size: float = 26, color=TEAR, line=None, puddle_parent: Optional[Group] = None,
               puddle_width: Optional[float] = None, end: Optional[float] = None, splash: bool = True,
               gravity: float = 1.6, puddle: bool = True, name="drops") -> Group:
    """Real falling tears. Each drop wells up at path[0] (the eye's outer
    corner), rolls down the cheek through path[1:] , drips off the last point,
    falls with gravity (stretching as it speeds up), squashes on the ground
    with a splash (two droplets + a ring) and feeds a puddle that grows with
    every tear. Drops are pooled, so many tears cost only a few shapes.

    path        [eye_corner, cheek, drip_point] - canvas px, drawn in `parent`
    ground_y    where the drops land (the puddle centre line)
    spawns      start frames - see tear_schedule() for the accelerating rhythm
    end         loop end: the puddle soaks away during the last ~18 frames
    puddle_parent  draw the puddle here (behind the character); default parent
    """
    line = line or shade(color, 0.42)
    lw = size * 0.085
    g = parent.group(name, path[0])
    start, drip = path[0], path[-1]
    G = (drip[0], ground_y)
    h = max(10.0, ground_y - drip[1])
    F = max(8.0, math.sqrt(2 * h / gravity))          # free-fall frames
    WELL, ROLL = 9.0, 11.0
    pool: List[dict] = []
    pp = puddle_parent if puddle_parent is not None else g
    pw = puddle_width or size * 4.2
    pud = pp.group(name + "_puddle", G) if puddle else Group(name + "_puddle", G)
    pud.ellipse(G, (pw, pw * 0.27), fill=tint(color, 0.18), stroke=Stroke(line, lw), name="water")
    pud.ellipse((G[0] - pw * 0.14, G[1] - pw * 0.035), (pw * 0.34, pw * 0.07), fill=WHITE, opacity=65,
                name="shine")
    pud.scale.set([0, 0])

    def slot(ts):
        for sl in pool:
            if sl["free"] <= ts:
                return sl
        k = len(pool)
        d = g.group(f"tear{k}", start)
        d.path(drop_path(start[0], start[1], size), fill=color, stroke=Stroke(line, lw), name="drop")
        d.ellipse((start[0] - size * 0.14, start[1] - size * 0.08), (size * 0.2, size * 0.28), fill=WHITE,
                  opacity=85, name="shine")
        d.scale.set([0, 0])
        sl = dict(drop=d, free=-1e9, bits=[], ring=None)
        if splash:
            for side in (-1, 1):
                b = g.group(f"splash{k}{'lr'[side > 0]}", G)
                b.ellipse(G, (size * 0.32, size * 0.32), fill=color, name="bit")
                b.scale.set([0, 0])
                sl["bits"].append((side, b))
            r = g.group(f"ring{k}", G)
            r.ellipse(G, (size * 2.6, size * 0.7), stroke=Stroke(line, lw * 0.9), name="ring")
            r.opacity.set(0)
            sl["ring"] = r
        pool.append(sl)
        return sl

    impacts = []
    for ts in sorted(spawns):
        sl = slot(ts)
        d = sl["drop"]
        t_roll = ts + WELL + 3
        t_drip = t_roll + ROLL
        t_imp = t_drip + F
        pos, sc = d.position, d.scale
        pos.key(ts, list(start), "hold")
        pos.key(t_roll, list(start), "soft_in")
        mids = path[1:-1]
        for j, m in enumerate(mids):
            pos.key(t_roll + ROLL * (j + 1) / (len(mids) + 1), list(m), "linear")
        pos.key(t_drip, list(drip), "fall")
        pos.key(t_imp, list(G), "hold")
        sc.key(ts, [0, 0], "back_out")
        sc.key(ts + WELL, [100, 100], "linear")
        sc.key(t_drip, [96, 104], "soft_in")
        sc.key(t_drip + F * 0.7, [80, 128], "linear")
        sc.key(t_imp - 0.5, [76, 136], "out")
        sc.key(t_imp + 1.5, [150, 42], "in")
        sc.key(t_imp + 4, [0, 0], "hold")
        sl["free"] = t_imp + (13 if splash else 5)
        if splash:
            for side, b in sl["bits"]:
                bp, bs = b.position, b.scale
                bp.key(t_imp, list(G), "rise")
                bp.key(t_imp + 5, [G[0] + side * size * 0.75, G[1] - size * 1.05], "fall")
                bp.key(t_imp + 11, [G[0] + side * size * 1.35, G[1] - size * 0.1], "hold")
                bs.key(t_imp, [0, 0], "expo_out")
                bs.key(t_imp + 2, [100, 100], "linear")
                bs.key(t_imp + 8, [85, 85], "in")
                bs.key(t_imp + 11, [0, 0], "hold")
            r = sl["ring"]
            r.opacity.key(t_imp - 0.5, 0, "hold")
            r.opacity.key(t_imp, 95, "linear")
            r.opacity.key(t_imp + 12, 0, "hold")
            r.scale.key(t_imp, [15, 15], "out")
            r.scale.key(t_imp + 12, [100, 100], "hold")
        impacts.append(t_imp)
    # puddle grows with every tear, soaks away before the loop end
    if impacts and puddle:
        ps = pud.scale
        n = len(impacts)
        cur = [0, 0]
        ps.key(impacts[0] - 1, [0, 0], "back_out")
        for k, ti in enumerate(impacts):
            v = 34 + 66 * ((k + 1) / n) ** 0.8
            new = [v, v * (0.85 + 0.15 * (k + 1) / n)]
            if k:
                ps.key(ti, cur, "back_out")
            ps.key(ti + 7, new, "linear")
            cur = new
        if end is not None:
            ps.key(max(impacts[-1] + 8, end - 18), cur, "in_out")
            ps.key(end - 1, [0, 0], "hold")
    return g


def cloud_path(cx: float, cy: float, w: float, h: float) -> Path:
    """Puffy cartoon cloud of width w: round bumps on top (a union of circles,
    deep valleys between them) on a flat, rounded bottom. h is ignored beyond
    the bottom (kept for the old signature); the shape is ~0.62 w tall."""
    circles = [(-0.31, 0.05, 0.19), (-0.1, -0.08, 0.24), (0.15, -0.1, 0.25), (0.33, 0.06, 0.17)]
    bottom = 0.2

    def inside(x, y):                       # x, y in units of w around (cx, cy)
        if -0.33 <= x <= 0.35 and 0.0 <= y <= bottom:
            return True
        return any((x - a) ** 2 + (y - b) ** 2 <= r * r for a, b, r in circles)

    pts = []
    n = 72
    for k in range(n):
        a = math.pi * 2 * k / n
        dx, dy = math.cos(a), math.sin(a)
        t = 0.7
        while t > 0 and not inside(dx * t, dy * t):
            t -= 0.004
        pts.append((cx + dx * t * w, cy + dy * t * w))
    return smooth_path(pts, True, 0.9)


def rain_cloud(parent: Group, center: Point, width: float, t0: float, t1: float, rain_to: float,
               color="#A9B3C9", line=LINE, drop_color=TEAR, drops: int = 9, life: float = 26, seed: int = 4,
               name="rain_cloud") -> Group:
    """A little grey rain cloud hanging over someone (sad / gloomy): bobs
    gently, short rain drops fall from its belly to `rain_to` (e.g. the top of
    the head) and splat there. Loop-safe across [t0, t1]."""
    import random
    from . import motion
    cx, cy = center
    h = width * 0.5
    g = parent.group(name, center)
    toon(g, cloud_path(cx, cy, width, h), color, line, (width * 0.018, width * 0.034), shade=width * 0.07,
         name="cloud")
    g.ellipse((cx - width * 0.13, cy - width * 0.17), (width * 0.1, width * 0.05), fill=WHITE, opacity=60,
              name="shine").rotation.set(-20)
    motion.oscillate(g.position, t0, t1, [0, width * 0.03], (t1 - t0) / 2, base=[cx, cy])
    rnd = random.Random(seed)
    L = t1 - t0
    top = cy + width * 0.16
    rain = parent.group(name + "_rain", center)
    for k in range(drops):
        x = cx + rnd.uniform(-0.32, 0.32) * width
        start = t0 + L * k / drops + rnd.uniform(0, L / drops * 0.4)
        for shift in (0, -L):
            st = start + shift
            if st + life <= t0 or st >= t1:
                continue
            d = rain.group(f"drop{k}", (x, top))
            d.path(drop_path(x, top, width * 0.075), fill=drop_color, stroke=Stroke(shade(drop_color, 0.42),
                   width * 0.012), name="d")
            d.position.key(st, [x, top], "fall")
            d.position.key(st + life, [x, rain_to], "hold")
            d.scale.key(st, [60, 60], "out").key(st + 6, [90, 125], "linear")
            d.scale.key(st + life - 1, [85, 130], "out").key(st + life + 1, [170, 35], "in")
            d.scale.key(st + life + 4, [0, 0], "hold")
            d.opacity.key(st - 0.5, 0, "hold").key(st, 100, "hold")
            if st > t0:
                d.opacity.key(t0, 0, "hold")
    return g


def tear_fountain(parent: Group, eye_center: Point, size: float = 80, side="left", color=TEAR,
                  name="fountain") -> Group:
    """Comic 'waterfall' tears spraying out sideways from a squeezed eye and
    falling past the cheek. size ~ 0.3 x head width. Pivot at the eye corner;
    pulse its scale (motion.oscillate) while crying."""
    ex, ey = eye_center
    m = -_mir(side)                     # outward = away from the nose
    sx, sy = ex + m * size * 0.22, ey + size * 0.06
    g = parent.group(name, (sx, sy))
    pts = [(sx, sy), (sx + m * size * 0.45, sy - size * 0.22), (sx + m * size * 0.9, sy - size * 0.05),
           (sx + m * size * 1.12, sy + size * 0.45)]
    toon(g, brush_path(pts, size * 0.2, (0.3, 0.12), tip=0.35, samples=20), color, shade(color, 0.35),
         (size * 0.025, size * 0.045), name="arc")
    brush(g, [(sx + m * size * 0.25, sy - size * 0.1), (sx + m * size * 0.6, sy - size * 0.17)], WHITE,
          size * 0.04, (0.3, 0.3), opacity=80, name="shine")
    for dx, dy, r in [(1.0, 0.72, 0.07), (1.24, 0.62, 0.055), (1.12, 0.92, 0.05)]:
        g.ellipse((sx + m * size * dx, sy + size * dy), (size * r * 2, size * r * 2.4), fill=color, name="drop")
    return g


def gloom(parent: Group, center: Point, width: float = 120, height: float = 70, color="#8B7FC0",
          name="gloom") -> Group:
    """Vertical gloom lines over the forehead (shock, disappointment)."""
    cx, cy = center
    g = parent.group(name, center)
    xs = [-0.42, -0.14, 0.14, 0.42]
    for k, fx in enumerate(xs):
        h = height * (0.75 + 0.25 * ((k + 1) % 2))
        brush(g, [(cx + fx * width, cy - height / 2), (cx + fx * width, cy - height / 2 + h)], color,
              max(3.0, width * 0.05), (0.05, 0.6), name="line")
    return g


def shock_lines(parent: Group, center: Point, radius: float = 150, count: int = 6, length: float = 34,
                spread: float = 70, angle: float = -90, color=LINE, name="shock") -> Group:
    """Short radiating strokes around a head (surprise, realisation)."""
    cx, cy = center
    g = parent.group(name, center)
    for k in range(count):
        a = math.radians(angle - spread + 2 * spread * k / max(1, count - 1))
        p0 = (cx + radius * math.cos(a), cy + radius * math.sin(a))
        p1 = (cx + (radius + length) * math.cos(a), cy + (radius + length) * math.sin(a))
        brush(g, [p0, p1], color, max(3.0, length * 0.18), (0.2, 0.5), name="line")
    return g


def motion_lines(parent: Group, center: Point, side: str = "left", count: int = 3, length: float = 60,
                 gap: float = 22, color=LINE, name="speed") -> Group:
    """Speed / swoosh lines trailing an object (side = where they trail)."""
    cx, cy = center
    m = -1 if side == "left" else 1
    g = parent.group(name, center)
    for k in range(count):
        y = cy + (k - (count - 1) / 2) * gap
        L = length * (1 - 0.25 * abs(k - (count - 1) / 2))
        brush(g, [(cx, y), (cx + m * L, y)], color, max(3.0, gap * 0.22), (0.1, 0.7) if m > 0 else (0.7, 0.1),
              name="line")
    return g


def sparkle4(parent: Group, center: Point, size: float = 30, color="#FFE07A", line=None, name="sparkle") -> Group:
    """Soft 4-point twinkle (pivot at centre; pop / twinkle it)."""
    from .geometry import sparkle_path
    g = parent.group(name, center)
    if line:
        toon(g, sparkle_path(center[0], center[1], size, 0.3), color, line, (size * 0.03, size * 0.05), name="s")
    else:
        g.path(sparkle_path(center[0], center[1], size, 0.3), fill=color, name="s")
    return g


# --------------------------------------------------------------------------- #
#  expressions + Face
# --------------------------------------------------------------------------- #
EXPRESSIONS: Dict[str, dict] = {
    #  name        eyes                    mouth        brows       cheeks   extra mouth scale
    "neutral":  dict(eyes="dot",          mouth="smile",    brows=None,      cheeks="soft"),
    "calm":     dict(eyes="dot",          mouth="w",        brows=None,      cheeks="soft"),
    "happy":    dict(eyes="dot",          mouth="grin",     brows=None,      cheeks="soft"),
    "content":  dict(eyes="closed",       mouth="w",        brows=None,      cheeks="soft"),
    "joy":      dict(eyes="happy",        mouth="open",     brows=None,      cheeks="soft"),
    "laugh":    dict(eyes="squeeze",      mouth="laugh",    brows=None,      cheeks="soft", mscale=1.25),
    "excited":  dict(eyes="sparkle",      mouth="open",     brows=None,      cheeks="soft", escale=1.35),
    "starstruck": dict(eyes="star",       mouth="open",     brows=None,      cheeks="soft", escale=1.3),
    "love":     dict(eyes="heart",        mouth="grin",     brows=None,      cheeks="both", escale=1.3),
    "kiss":     dict(eyes="closed",       mouth="kiss",     brows=None,      cheeks="both"),
    "shy":      dict(eyes="closed",       mouth="wavy",     brows="worried", cheeks="both", mscale=0.7),
    "wink":     dict(eyes=("dot", "squeeze"), mouth="tongue", brows=None,    cheeks="soft"),
    "smug":     dict(eyes="half",         mouth="smirk",    brows=None,      cheeks="soft"),
    "cool":     dict(eyes="flat",         mouth="smirk",    brows=None,      cheeks=None),
    "sad":      dict(eyes="teary",        mouth="frown",    brows="sad",     cheeks="soft", escale=1.15),
    "cry":      dict(eyes="squeeze",      mouth="wail",     brows="sad",     cheeks="lines", mscale=1.2),
    "sob":      dict(eyes="teary",        mouth="wail",     brows="sad",     cheeks="lines", escale=1.25),
    "worried":  dict(eyes="dot",          mouth="wavy",     brows="worried", cheeks=None),
    "angry":    dict(eyes="angry",        mouth="frown",    brows="angry",   cheeks=None),
    "furious":  dict(eyes="angry",        mouth="teeth",    brows="angry",   cheeks=None, mscale=1.1),
    "pout":     dict(eyes="dot",          mouth="pout",     brows="angry",   cheeks="dot"),
    "shock":    dict(eyes="shock",        mouth="scream",   brows="raised",  cheeks=None, escale=1.25),
    "surprised": dict(eyes="wide",        mouth="o",        brows="raised",  cheeks="soft"),
    "scared":   dict(eyes="shock",        mouth="wavy",     brows="worried", cheeks=None, escale=1.2),
    "sleepy":   dict(eyes="sleepy",       mouth="o",        brows=None,      cheeks="soft", mscale=0.6),
    "bored":    dict(eyes="half",         mouth="flat",     brows=None,      cheeks=None),
    "dizzy":    dict(eyes="spiral",       mouth="wavy",     brows=None,      cheeks="soft", escale=1.2),
    "dead":     dict(eyes="x",            mouth="flat",     brows=None,      cheeks=None),
    "bleh":     dict(eyes="squeeze",      mouth="tongue",   brows=None,      cheeks="soft"),
    "yummy":    dict(eyes="happy",        mouth="drool",    brows=None,      cheeks="soft"),
    "eating":   dict(eyes="closed",       mouth="nom",      brows=None,      cheeks="soft"),
    "cat":      dict(eyes="dot",          mouth="w",        brows=None,      cheeks="soft"),
    "meow":     dict(eyes="happy",        mouth="cat_open", brows=None,      cheeks="soft"),
}


BLINKABLE = {"dot", "bead", "wide", "sparkle", "teary", "angry", "half", "shock"}


class Face:
    """A face laid out on a head, holding any number of expressions that can be
    switched over time (hold keys - instant, like a cartoon cut).

    center: middle of the face (between the eyes, roughly).
    size:   head width in px - all proportions derive from it.
    spacing / eye_size / mouth_dy / cheek_dx / cheek_dy: override the layout.
    """

    def __init__(self, parent: Group, center: Point, size: float, line=LINE, eye_color=EYE,
                 spacing: Optional[float] = None, eye_size: Optional[float] = None,
                 mouth_dy: Optional[float] = None, mouth_w: Optional[float] = None,
                 cheek_dx: Optional[float] = None, cheek_dy: Optional[float] = None,
                 blush=BLUSH, iris="#7A4E3A", mouth_fn=None, eye_map=None, name="face"):
        self.cx, self.cy = center
        S = size
        self.size = S
        self.line, self.eye_color, self.blush, self.iris = line, eye_color, blush, iris
        self.dx = (spacing if spacing is not None else S * 0.44) / 2
        self.eye_size = eye_size or S * 0.105
        self.mouth_dy = mouth_dy if mouth_dy is not None else S * 0.1
        self.mouth_w = mouth_w or S * 0.13
        self.cheek_dx = cheek_dx if cheek_dx is not None else self.dx + S * 0.07
        self.cheek_dy = cheek_dy if cheek_dy is not None else S * 0.085
        self.lw = max(3.5, S * 0.022)
        self.mouth_fn = mouth_fn
        self.eye_map = eye_map or {}
        self.group = parent.group(name, center)
        self.exprs: Dict[str, Group] = {}
        self.eyes: Dict[str, Group] = {}
        self.eye_styles: Dict[str, Tuple[str, str]] = {}
        self.switches: List[Tuple[float, str]] = []

    # ---- building --------------------------------------------------------- #
    def add(self, name: str, eyes=None, mouth=None, brows=None, cheeks="default", escale=None,
            mscale=None) -> Group:
        """Add an expression (preset name or custom parts). Returns its Group."""
        spec = dict(EXPRESSIONS.get(name, {}))
        if eyes is not None:
            spec["eyes"] = eyes
        if mouth is not None:
            spec["mouth"] = mouth
        if brows is not None:
            spec["brows"] = brows or None
        if cheeks != "default":
            spec["cheeks"] = cheeks
        if escale:
            spec["escale"] = escale
        if mscale:
            spec["mscale"] = mscale
        if "eyes" in spec and self.eye_map:
            e_ = spec["eyes"]
            spec["eyes"] = (self.eye_map.get(e_, e_) if isinstance(e_, str) else
                            tuple(self.eye_map.get(x, x) for x in e_))
        if "eyes" not in spec:
            raise ValueError(f"unknown expression {name!r}; give eyes=/mouth= or use one of {list(EXPRESSIONS)}")
        cx, cy, dx = self.cx, self.cy, self.dx
        g = self.group.group(name, (cx, cy))
        es = self.eye_size * spec.get("escale", 1.0)
        if spec.get("cheeks"):
            for side, sx in (("left", -1), ("right", 1)):
                cheek(g, (cx + sx * self.cheek_dx, cy + self.cheek_dy), self.size * 0.15, spec["cheeks"],
                      self.blush, name="cheek_" + side[0])
        eyes_ = globals()["eyes"](g, (cx - dx, cy), (cx + dx, cy), es, spec["eyes"], color=self.eye_color,
                                      line=self.line, iris=self.iris, lw=self.lw * 1.05)
        self.eyes[name] = eyes_
        st = spec["eyes"]
        self.eye_styles[name] = (st, st) if isinstance(st, str) else tuple(st)
        if spec.get("brows"):
            bw = self.size * 0.12
            by = cy - es * 0.95 - self.size * 0.02
            brow(g, (cx - dx, by), bw, spec["brows"], "left", self.line, self.lw, name="brow_l")
            brow(g, (cx + dx, by), bw, spec["brows"], "right", self.line, self.lw, name="brow_r")
        mw = self.mouth_w * spec.get("mscale", 1.0)
        (self.mouth_fn or globals()["mouth"])(g, (cx, cy + self.mouth_dy), mw, spec["mouth"], self.line, self.lw,
                                              name="mouth")
        self.exprs[name] = g
        if len(self.exprs) == 1:
            self.switches = [(0, name)]
        self._apply()
        return g

    def mouth_group(self, name: str) -> Group:
        return self.exprs[name].find("mouth")

    # ---- timeline ----------------------------------------------------------- #
    def set(self, t: float, name: str) -> "Face":
        """From frame t on, show expression `name` (adds it if needed)."""
        if name not in self.exprs:
            self.add(name)
        self.switches = sorted([s for s in self.switches if s[0] != t] + [(t, name)])
        self._apply()
        return self

    def _apply(self):
        sw = self.switches or [(0, next(iter(self.exprs)))]
        if sw[0][0] > 0:
            sw = [(0, sw[0][1])] + sw
        for name, g in self.exprs.items():
            op = g.opacity
            op.clear()
            vals = [(t, 100 if n == name else 0) for t, n in sw]
            if all(v == vals[0][1] for _, v in vals):
                op.set(vals[0][1])
                continue
            last = None
            for t, v in vals:
                if v != last:
                    op.key(t, v, "hold")
                    last = v

    def blink(self, times: Sequence[float], close: float = 3, hold: float = 2, open_: float = 5):
        """Blink every expression's eyes at these frames (hidden ones too, so a
        blink is never lost across a switch)."""
        from . import motion
        for name, e in self.eyes.items():
            ls, rs = self.eye_styles.get(name, ("dot", "dot"))
            for t in times:
                if ls in BLINKABLE:
                    motion.blink(e.left, t, close, hold, open_)
                if rs in BLINKABLE:
                    motion.blink(e.right, t, close, hold, open_)

    def look(self, t: float, dx: float, dy: float = 0.0, ease="smooth"):
        """Shift every expression's eyes (glance)."""
        for e in self.eyes.values():
            p = e.position
            if not p.animated:
                p.key(0, list(e.pivot))
            p.key(t, [e.pivot[0] + dx, e.pivot[1] + dy], ease)
