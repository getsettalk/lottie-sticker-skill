"""Reusable sticker parts: faces, effects and small props.

Every function draws into `parent` (a Group), returns a NEW Group whose pivot
is the natural joint of the part, so you can animate it right away:

    eye = parts.eye(head, (220, 250), 46)      # pivot = eye centre
    motion.blink(eye, 40)

Sizes are in canvas px. Colours accept anything color.rgba() understands.
Shapes are kept chunky (min ~8 px lines) so they read at chat size.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence

from .color import rgba, shade, tint, with_alpha
from .core import Gradient, Group, Stroke
from .geometry import (polygon_path, Path, arc_path, curve_path, drop_path, ellipse_path, heart_path,
                       parse_svg_path, smooth_path, sparkle_path, star_path)

INK = "#2A1B3D"


def _ow(size: float, k: float = 0.07) -> float:
    """Outline width for a part of this size: proportional, but kept in the
    10-14 px 'sticker outline' band for big parts and >= 3 px for tiny ones."""
    return max(3.0, min(size * k, 13.0))


def _g(parent: Group, name: str, pivot) -> Group:
    return parent.group(name, pivot)


# --------------------------------------------------------------------------- #
#  Ground & light
# --------------------------------------------------------------------------- #
def shadow(parent: Group, center, width: float, height: Optional[float] = None,
           strength: float = 0.22, name="shadow") -> Group:
    """Soft contact shadow (radial gradient, no blur needed)."""
    cx, cy = center
    h = height or width * 0.16
    g = _g(parent, name, center)
    g.ellipse(center, (width, h), name="shadow", fill=Gradient.radial(
        center, (cx + width / 2, cy),
        [(0, with_alpha("#000", strength)), (0.6, with_alpha("#000", strength * 0.6)),
         (1, with_alpha("#000", 0))]))
    return g


def gloss(parent: Group, center, size, angle: float = -30, opacity: float = 85,
          name="gloss") -> Group:
    """Specular highlight blob (top-left by convention)."""
    w, h = size
    g = _g(parent, name, center)
    s = g.ellipse(center, (w, h), fill="#FFFFFF", name="gloss", opacity=opacity)
    s.rotation.set(angle)
    return g


def crescent(parent: Group, center, radius: float, thickness: float, angle: float = 135,
             color="#000", opacity: float = 25, name="crescent") -> Group:
    """Crescent inside a circle: shading or rim light without masks.
    angle points to where the crescent is thickest (135 = bottom-left)."""
    cx, cy = center
    r = radius
    a = math.radians(angle)
    ox, oy = math.cos(a) * thickness, math.sin(a) * thickness
    outer = arc_path(cx, cy, r, angle - 80, angle + 80)
    inner = arc_path(cx - ox * 0.0, cy - oy * 0.0, r - thickness * 0.15, angle + 80, angle - 80)
    # build: outer arc, then curve back through an inner point
    mid = (cx + math.cos(a) * (r - thickness), cy + math.sin(a) * (r - thickness))
    p_end = outer.v[-1]
    p_start = outer.v[0]
    back = curve_path(p_end, (mid[0] + (mid[0] - cx) * -0.15, mid[1] + (mid[1] - cy) * -0.15), p_start)
    v = outer.v + back.v[1:-1]
    i = outer.i + back.i[1:-1]
    o = outer.o[:-1] + [back.o[0]] + back.o[1:-1]
    # close with the back curve's incoming tangent
    i[0] = back.i[-1]
    path = Path(v, i, o, True)
    g = _g(parent, name, center)
    g.path(path, fill=color, opacity=opacity, name=name)
    return g


# --------------------------------------------------------------------------- #
#  Faces
# --------------------------------------------------------------------------- #
def eye(parent: Group, center, size: float = 44, style: str = "round", color=INK,
        highlight: bool = True, name="eye", side: str = "left") -> Group:
    """Eye group, pivot at the centre.

    style: round | oval | happy (^ arc) | closed (u arc) | heart | star | wide
           | sad (droopy) | angry (slanted cut top) | dot | spiral
    side: 'left' / 'right' (as seen on screen) - which way angry / sad eyes slant.
    """
    cx, cy = center
    s = size
    g = _g(parent, name, center)
    lw = max(8.0, s * 0.2)
    if style == "angry":
        # pupil with its top cut off by a slanted line, inner corner lower
        k = 0.5 if side == "left" else -0.5
        cut = lambda x: cy - s * 0.12 + k * (x - cx)
        pts, n = [], 48
        ring = [(cx + s / 2 * math.cos(2 * math.pi * j / n), cy + s / 2 * math.sin(2 * math.pi * j / n))
                for j in range(n)]
        for j in range(n):
            a, b = ring[j], ring[(j + 1) % n]
            ia, ib = a[1] >= cut(a[0]), b[1] >= cut(b[0])
            if ia:
                pts.append(a)
            if ia != ib:
                fa, fb = a[1] - cut(a[0]), b[1] - cut(b[0])
                f = fa / (fa - fb)
                pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
        g.path(polygon_path(pts), fill=color, name="pupil")
        if highlight:
            g.ellipse((cx - k * s * 0.18, cy + s * 0.12), (s * 0.2, s * 0.2), fill="#FFFFFF", name="shine")
        return g
    if style in ("round", "oval", "wide", "dot", "sad"):
        w = s * (0.78 if style == "oval" else 1.0) * (0.55 if style == "dot" else 1.0)
        h = s * (1.25 if style == "oval" else 1.0) * (0.55 if style == "dot" else 1.0)
        if style == "wide":
            g.ellipse(center, (s * 1.25, s * 1.35), fill="#FFFFFF", stroke=(color, lw * 0.5),
                      name="white")
            w, h = s * 0.42, s * 0.42
        g.ellipse(center, (w, h), fill=color, name="pupil")
        if highlight and style != "dot":
            g.ellipse((cx - w * 0.2, cy - h * 0.22), (w * 0.36, h * 0.36), fill="#FFFFFF",
                      name="shine")
            g.ellipse((cx + w * 0.18, cy + h * 0.2), (w * 0.14, h * 0.14), fill="#FFFFFF",
                      name="shine2")
        if style == "sad":
            m_ = 1 if side == "left" else -1
            g.path(curve_path((cx - m_ * w * 0.75, cy - h * 0.45), (cx + m_ * w * 0.1, cy - h * 1.05),
                              (cx + m_ * w * 0.7, cy - h * 0.75)),
                   stroke=Stroke(color, lw * 0.6), name="lid")
    elif style == "happy":
        g.path(curve_path((cx - s * 0.5, cy + s * 0.18), (cx, cy - s * 0.55),
                          (cx + s * 0.5, cy + s * 0.18)),
               stroke=Stroke(color, lw), name="arc")
    elif style == "closed":
        g.path(curve_path((cx - s * 0.5, cy - s * 0.1), (cx, cy + s * 0.45),
                          (cx + s * 0.5, cy - s * 0.1)),
               stroke=Stroke(color, lw), name="arc")
    elif style == "heart":
        g.path(heart_path(cx, cy, s * 1.25), fill="#FF3B5C", stroke=(shade("#FF3B5C", 0.45), lw * 0.45),
               name="heart")
        g.ellipse((cx - s * 0.22, cy - s * 0.2), (s * 0.22, s * 0.16), fill="#FFFFFF", opacity=80,
                  name="shine")
    elif style == "star":
        g.path(star_path(cx, cy, 5, s * 0.62, s * 0.3, roundness=0.35), fill="#FFD23F",
               stroke=(shade("#FFD23F", 0.5), lw * 0.4), name="star")
    elif style == "spiral":
        pts = []
        for k in range(40):
            a = k * 0.42
            r = s * 0.06 + k * s * 0.0135
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        g.path(smooth_path(pts, closed=False), stroke=Stroke(color, lw * 0.5), name="spiral")
    else:
        raise ValueError(f"unknown eye style {style}")
    return g


def brow(parent: Group, center, width: float = 50, angle: float = 0, color=INK,
         thickness: float = 10, curve: float = 0.25, name="brow") -> Group:
    """Eyebrow (rounded stroke). angle > 0 tilts the outer end down (angry
    when mirrored inward, worried when tilted the other way)."""
    cx, cy = center
    g = _g(parent, name, center)
    p = curve_path((cx - width / 2, cy), (cx, cy - width * curve), (cx + width / 2, cy))
    g.path(p, stroke=Stroke(color, thickness), name="brow")
    g.rotation.set(angle)
    return g


def mouth(parent: Group, center, width: float = 70, style: str = "smile", color=INK,
          inside="#7A2E3A", tongue="#FF6F7D", line: float = 9, name="mouth") -> Group:
    """Mouth group, pivot at its centre.

    style: smile | grin (open D) | open (round) | o | flat | frown | wobbly
           | cat (w) | tongue | teeth (gritted)
    """
    cx, cy = center
    w = width
    g = _g(parent, name, center)
    if style == "smile":
        g.path(curve_path((cx - w / 2, cy - w * 0.08), (cx, cy + w * 0.42), (cx + w / 2, cy - w * 0.08)),
               stroke=Stroke(color, line), name="line")
    elif style == "frown":
        g.path(curve_path((cx - w / 2, cy + w * 0.12), (cx, cy - w * 0.3), (cx + w / 2, cy + w * 0.12)),
               stroke=Stroke(color, line), name="line")
    elif style == "flat":
        g.path(Path([(cx - w / 2, cy), (cx + w / 2, cy)], closed=False), stroke=Stroke(color, line),
               name="line")
    elif style == "wobbly":
        pts = [(cx - w / 2 + w * k / 6, cy + (w * 0.06 if k % 2 else -w * 0.04)) for k in range(7)]
        g.path(smooth_path(pts, closed=False), stroke=Stroke(color, line * 0.9), name="line")
    elif style == "cat":
        g.path(parse_svg_path(
            f"M{cx - w/2},{cy - w*0.05} Q{cx - w/4},{cy + w*0.35} {cx},{cy} Q{cx + w/4},{cy + w*0.35} {cx + w/2},{cy - w*0.05}")[0],
            stroke=Stroke(color, line), name="line")
    elif style in ("grin", "tongue"):
        top = cy - w * 0.12
        d = (f"M{cx - w/2},{top} C{cx - w/2},{top + w*0.75} {cx + w/2},{top + w*0.75} {cx + w/2},{top} "
             f"C{cx + w*0.2},{top + w*0.06} {cx - w*0.2},{top + w*0.06} {cx - w/2},{top} Z")
        g.path(d, fill=inside, stroke=Stroke(color, line * 0.8), name="mouth")
        g.ellipse((cx, top + w * 0.42), (w * 0.52, w * 0.26), fill=tongue, name="tongue")
        if style == "tongue":
            g.ellipse((cx + w * 0.1, top + w * 0.6), (w * 0.34, w * 0.36), fill=tongue,
                      stroke=Stroke(shade(tongue, 0.35), line * 0.6), name="tongue_out")
    elif style == "open":
        g.ellipse(center, (w * 0.7, w * 0.6), fill=inside, stroke=Stroke(color, line * 0.8), name="mouth")
        g.ellipse((cx, cy + w * 0.14), (w * 0.4, w * 0.2), fill=tongue, name="tongue")
    elif style == "o":
        g.ellipse(center, (w * 0.42, w * 0.5), fill=inside, stroke=Stroke(color, line * 0.8), name="mouth")
    elif style == "teeth":
        g.rect(center, (w, w * 0.36), w * 0.14, fill="#FFFFFF", stroke=Stroke(color, line * 0.8),
               name="teeth")
        for k in (-1, 0, 1):
            g.line((cx + k * w * 0.2, cy - w * 0.16), (cx + k * w * 0.2, cy + w * 0.16),
                   Stroke(color, line * 0.45), name="gap")
    else:
        raise ValueError(f"unknown mouth style {style}")
    return g


def blush(parent: Group, center, width: float = 46, color="#FF8FA3", opacity: float = 55,
          name="blush") -> Group:
    cx, cy = center
    g = _g(parent, name, center)
    g.ellipse(center, (width, width * 0.55), fill=Gradient.radial(
        center, (cx + width / 2, cy),
        [(0, with_alpha(color, opacity / 100)), (1, with_alpha(color, 0))]), name="blush")
    return g


# --------------------------------------------------------------------------- #
#  Effects & props
# --------------------------------------------------------------------------- #
def heart(parent: Group, center, size: float = 60, color="#FF4D6D", outline=True,
          name="heart") -> Group:
    cx, cy = center
    g = _g(parent, name, center)
    g.path(heart_path(cx, cy, size),
           fill=Gradient.vertical(cx, cy - size * 0.4, cy + size * 0.45, tint(color, 0.25), shade(color, 0.12)),
           stroke=(shade(color, 0.5), _ow(size)) if outline else None, name="heart")
    g.ellipse((cx - size * 0.2, cy - size * 0.16), (size * 0.2, size * 0.13), fill="#FFFFFF",
              opacity=75, name="shine").rotation.set(-35)
    return g


def sparkle(parent: Group, center, size: float = 40, color="#FFD23F", name="sparkle") -> Group:
    g = _g(parent, name, center)
    g.path(sparkle_path(center[0], center[1], size), fill=color, name="sparkle")
    return g


def star(parent: Group, center, size: float = 60, color="#FFD23F", outline=True,
         name="star") -> Group:
    cx, cy = center
    g = _g(parent, name, center)
    g.path(star_path(cx, cy, 5, size / 2, size * 0.23, roundness=0.3),
           fill=Gradient.vertical(cx, cy - size / 2, cy + size / 2, tint(color, 0.3), shade(color, 0.1)),
           stroke=(shade(color, 0.5), _ow(size)) if outline else None, name="star")
    return g


def tear(parent: Group, center, size: float = 30, color="#5BC0FF", name="tear") -> Group:
    cx, cy = center
    g = _g(parent, name, center)
    g.path(drop_path(cx, cy, size), fill=Gradient.vertical(cx, cy - size, cy + size / 2,
                                                            tint(color, 0.35), color),
           stroke=(shade(color, 0.4), _ow(size, 0.1)), name="drop")
    g.ellipse((cx - size * 0.15, cy - size * 0.05), (size * 0.18, size * 0.28), fill="#FFFFFF",
              opacity=80, name="shine")
    return g


def zzz(parent: Group, center, size: float = 40, color="#7C83FD", name="z", outline=None) -> Group:
    """A single chunky 'Z' (use several, staggered, for sleeping). outline = ink colour
    for a dark rim (reads on any background)."""
    cx, cy = center
    s = size / 2
    g = _g(parent, name, center)
    zp = Path([(cx - s, cy - s), (cx + s, cy - s), (cx - s, cy + s), (cx + s, cy + s)], closed=False)
    w = max(6.0, size * 0.2)
    if outline:
        g.path(zp, stroke=Stroke(outline, w + max(4.0, size * 0.12), join="round"), name="z_line").silhouette = True
    g.path(zp, stroke=Stroke(color, w, join="round"), name="z")
    return g


def note(parent: Group, center, size: float = 50, color="#7C83FD", name="note") -> Group:
    """Music note (eighth note)."""
    cx, cy = center
    s = size
    g = _g(parent, name, center)
    g.ellipse((cx - s * 0.18, cy + s * 0.28), (s * 0.42, s * 0.32), fill=color, name="head").rotation.set(-20)
    g.line((cx + s * 0.01, cy + s * 0.25), (cx + s * 0.01, cy - s * 0.45), Stroke(color, s * 0.11), name="stem")
    g.path(curve_path((cx + s * 0.01, cy - s * 0.45), (cx + s * 0.4, cy - s * 0.3), (cx + s * 0.28, cy - s * 0.02)),
           stroke=Stroke(color, s * 0.11), name="flag")
    return g


def mark(parent: Group, center, size: float = 70, kind: str = "!", color="#FF4D4D",
         name="mark", outline=None) -> Group:
    """'!' or '?' built from shapes (no fonts needed). outline = ink colour for a
    dark rim around it (pro sticker look, reads on any background)."""
    cx, cy = center
    s = size
    g = _g(parent, name, center)
    lw = s * 0.2
    passes = ([(outline, lw * 0.32)] if outline else []) + [(color, 0.0)]
    for col, extra in passes:
        sfx = "_line" if extra else ""
        if kind == "!":
            a = g.line((cx, cy - s * 0.45), (cx, cy + s * 0.12), Stroke(col, lw + 2 * extra), name="bar" + sfx)
            b = g.circle((cx, cy + s * 0.42), lw * 0.6 + extra, fill=col, name="dot" + sfx)
        else:
            a = g.path(parse_svg_path(
                f"M{cx - s*0.28},{cy - s*0.22} C{cx - s*0.28},{cy - s*0.6} {cx + s*0.32},{cy - s*0.6} "
                f"{cx + s*0.3},{cy - s*0.2} C{cx + s*0.28},{cy + s*0.02} {cx},{cy - s*0.02} {cx},{cy + s*0.16}")[0],
                stroke=Stroke(col, lw + 2 * extra), name="hook" + sfx)
            b = g.circle((cx, cy + s * 0.42), lw * 0.6 + extra, fill=col, name="dot" + sfx)
        if extra:
            a.silhouette = b.silhouette = True
    return g


def tumbleweed(parent: Group, center, size: float = 80, color="#C9A26B", line="#5A4128",
               name="tumbleweed") -> Group:
    """A dry tumbleweed: an airy ball of tangled loops (no solid disc), each
    loop inked dark under a lighter twig colour, a faint body behind and a few
    twigs poking out. Pivot at the centre - roll it with motion.roll()."""
    cx, cy = center
    r = size / 2
    g = _g(parent, name, center)
    g.circle((cx, cy), r * 0.86, fill=color, opacity=28, name="body")
    w = max(2.5, size * 0.05)
    loops = []
    for k, (a0, rx, ry) in enumerate(((0.0, 0.92, 0.5), (1.05, 0.88, 0.42), (2.1, 0.95, 0.55),
                                      (0.5, 0.6, 0.86), (2.6, 0.5, 0.7), (1.6, 0.35, 0.92))):
        pts = []
        for j in range(13):
            t = math.pi * 2 * j / 12
            x, y = math.cos(t) * r * rx, math.sin(t) * r * ry
            pts.append((cx + x * math.cos(a0) - y * math.sin(a0), cy + x * math.sin(a0) + y * math.cos(a0)))
        loops.append(smooth_path(pts, True, 1.0))
    for a in (0.7, 2.5, 4.3, 5.5):
        x0, y0 = cx + math.cos(a) * r * 0.8, cy + math.sin(a) * r * 0.8
        x1, y1 = cx + math.cos(a + 0.25) * r * 1.12, cy + math.sin(a + 0.25) * r * 1.12
        loops.append(Path([(x0, y0), (x1, y1)], closed=False))
    for k, p in enumerate(loops):
        g.path(p, stroke=Stroke(line, w * 1.9, join="round"), name=f"ink{k}")
    for k, p in enumerate(loops):
        g.path(p, stroke=Stroke(color if k % 2 == 0 else shade(color, 0.18), w, join="round"), name=f"twig{k}")
    return g


def impact_lines(parent: Group, center, radius: float = 120, count: int = 8, length: float = 34,
                 color=INK, width: float = 9, start_deg: float = -90, spread: float = 360,
                 name="impact") -> Group:
    """Short radial strokes around a point (surprise, impact, shine)."""
    cx, cy = center
    g = _g(parent, name, center)
    for k in range(count):
        a = math.radians(start_deg + spread * (k + 0.5) / count) if spread < 360 else \
            math.radians(start_deg + 360 * k / count)
        p0 = (cx + math.cos(a) * radius, cy + math.sin(a) * radius)
        p1 = (cx + math.cos(a) * (radius + length), cy + math.sin(a) * (radius + length))
        g.line(p0, p1, Stroke(color, width), name=f"ray{k}")
    return g


def confetti_piece(parent: Group, center, size: float = 18, color="#FFD23F", shape: str = "rect",
                   name="confetti") -> Group:
    cx, cy = center
    g = _g(parent, name, center)
    if shape == "rect":
        g.rect(center, (size, size * 0.55), size * 0.12, fill=color, name="bit")
    elif shape == "circle":
        g.circle(center, size * 0.4, fill=color, name="bit")
    else:
        g.path(curve_path((cx - size / 2, cy), (cx, cy - size * 0.6), (cx + size / 2, cy)),
               stroke=Stroke(color, size * 0.3), name="bit")
    return g


def puff(parent: Group, center, size: float = 50, color="#FFFFFF", outline="#C9C3D9",
         name="puff") -> Group:
    """Cloud puff (steam, dust, smoke)."""
    cx, cy = center
    g = _g(parent, name, center)
    pts = []
    n = 7
    for k in range(n * 2):
        a = math.pi * 2 * k / (n * 2)
        r = size / 2 * (1.0 if k % 2 == 0 else 0.78)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8))
    g.path(smooth_path(pts, True, 1.1), fill=color, stroke=(outline, _ow(size, 0.08)), name="puff")
    return g
