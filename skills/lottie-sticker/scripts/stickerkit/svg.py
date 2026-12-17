"""SVG -> stickerkit groups.

The fastest way to get a good-looking character into a sticker is often to
draw it as a clean, layered SVG (by hand, by an agent, or exported from
Figma / Illustrator / Inkscape) and then animate its parts by id:

    from stickerkit import Sticker, motion, svg

    s = Sticker("cat_wave", seconds=2)
    art = svg.load(s, "cat.svg")                  # fits the art into 512 with a margin
    arm = art["arm"]                              # <g id="arm"> becomes a Group
    arm.set_pivot(*art.point(212, 160))          # joint in SVG units -> canvas
    motion.wave(arm, 10, raise_angle=-100)

Rules that make an SVG animatable (tell the artist / write it this way):
  - one <g id="..."> per moving part (body, head, eye_l, arm_r, tail ...)
  - parts that move together nest together (head > eyes, mouth)
  - document order = paint order (first element is at the back)
  - plain paths, circles, ellipses, rects, polygons, lines; solid or gradient
    fills; strokes with round caps. No text (convert to outlines), no images,
    no filters / blur / masks / clip paths / patterns (they are skipped).
Coordinates are baked: every shape is transformed into canvas space, so
group transforms in the SVG never fight the animation transforms.
"""
from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple

from .color import rgba
from .core import Gradient, Group, Shape, Stroke
from .geometry import (Matrix, Path, ellipse_path, parse_svg_path, parse_svg_transform,
                       polygon_path, rect_path)

CSS_COLORS = {
    "black": "#000000", "white": "#FFFFFF", "red": "#FF0000", "green": "#008000",
    "lime": "#00FF00", "blue": "#0000FF", "yellow": "#FFFF00", "cyan": "#00FFFF",
    "aqua": "#00FFFF", "magenta": "#FF00FF", "fuchsia": "#FF00FF", "gray": "#808080",
    "grey": "#808080", "silver": "#C0C0C0", "maroon": "#800000", "olive": "#808000",
    "purple": "#800080", "teal": "#008080", "navy": "#000080", "orange": "#FFA500",
    "pink": "#FFC0CB", "hotpink": "#FF69B4", "deeppink": "#FF1493", "gold": "#FFD700",
    "brown": "#A52A2A", "chocolate": "#D2691E", "tomato": "#FF6347", "coral": "#FF7F50",
    "salmon": "#FA8072", "crimson": "#DC143C", "orchid": "#DA70D6", "violet": "#EE82EE",
    "indigo": "#4B0082", "skyblue": "#87CEEB", "lightblue": "#ADD8E6", "turquoise": "#40E0D0",
    "khaki": "#F0E68C", "beige": "#F5F5DC", "ivory": "#FFFFF0", "tan": "#D2B48C",
    "peru": "#CD853F", "sienna": "#A0522D", "plum": "#DDA0DD", "lavender": "#E6E6FA",
    "darkgray": "#A9A9A9", "darkgrey": "#A9A9A9", "lightgray": "#D3D3D3",
    "lightgrey": "#D3D3D3", "dimgray": "#696969", "whitesmoke": "#F5F5F5",
    "darkred": "#8B0000", "darkgreen": "#006400", "darkblue": "#00008B",
    "forestgreen": "#228B22", "limegreen": "#32CD32", "seagreen": "#2E8B57",
    "royalblue": "#4169E1", "steelblue": "#4682B4", "dodgerblue": "#1E90FF",
    "deepskyblue": "#00BFFF", "slateblue": "#6A5ACD", "mediumpurple": "#9370DB",
    "firebrick": "#B22222", "orangered": "#FF4500", "darkorange": "#FF8C00",
    "goldenrod": "#DAA520", "yellowgreen": "#9ACD32", "lightpink": "#FFB6C1",
    "peachpuff": "#FFDAB9", "mistyrose": "#FFE4E1", "transparent": "#00000000",
}

SKIPPED = {"text", "image", "use", "filter", "mask", "clipPath", "pattern", "foreignObject",
           "symbol", "marker", "style", "script", "title", "desc", "metadata", "switch"}


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def _num(s, default=0.0) -> float:
    if s is None:
        return default
    m = re.match(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)", str(s))
    return float(m.group(1)) if m else default


def parse_color(s: Optional[str], current="#000000"):
    """SVG colour -> [r, g, b, a] or None for 'none'."""
    if s is None:
        return None
    s = s.strip()
    if not s or s == "none":
        return None
    if s == "currentColor":
        s = current
    low = s.lower()
    if low in CSS_COLORS:
        return rgba(CSS_COLORS[low])
    m = re.match(r"hsla?\(([^)]*)\)", low)
    if m:
        parts = [p.strip() for p in re.split(r"[,\s/]+", m.group(1)) if p.strip()]
        h = _num(parts[0]) / 360.0
        sat = _num(parts[1]) / 100.0
        lig = _num(parts[2]) / 100.0
        a = _num(parts[3], 1.0) if len(parts) > 3 else 1.0
        if len(parts) > 3 and parts[3].endswith("%"):
            a /= 100.0

        def f(n):
            k = (n + h * 12) % 12
            return lig - sat * min(lig, 1 - lig) * max(-1, min(k - 3, 9 - k, 1))
        return [f(0), f(8), f(4), a]
    return rgba(s)


def _style(el) -> Dict[str, str]:
    out = {}
    for key in ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin",
                "opacity", "fill-opacity", "stroke-opacity", "fill-rule", "display",
                "visibility", "color", "stop-color", "stop-opacity", "offset"):
        if el.get(key) is not None:
            out[key] = el.get(key)
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out


INHERITED = ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin",
             "fill-opacity", "stroke-opacity", "fill-rule", "color", "visibility")


class SvgArt:
    """Result of svg.load(): the root Group plus every <g>/shape id as a Group/Shape.

    art["arm"]          -> Group (or Shape) made from the element with id="arm"
    art.ids             -> all ids found
    art.point(x, y)     -> SVG user units -> canvas pixels (for pivots)
    art.length(v)       -> SVG length -> canvas pixels
    art.warnings        -> things that were skipped
    """

    def __init__(self, root: Group, matrix: Matrix):
        self.root = root
        self.matrix = matrix
        self.by_id: Dict[str, object] = {}
        self.warnings: List[str] = []

    def __getitem__(self, key):
        if key not in self.by_id:
            raise KeyError(f"no element with id={key!r}; ids: {sorted(self.by_id)}")
        return self.by_id[key]

    def get(self, key, default=None):
        return self.by_id.get(key, default)

    @property
    def ids(self) -> List[str]:
        return sorted(self.by_id)

    def point(self, x: float, y: float) -> Tuple[float, float]:
        return self.matrix.apply((x, y))

    def length(self, v: float) -> float:
        return v * math.sqrt(abs(self.matrix.a * self.matrix.d - self.matrix.b * self.matrix.c))


class _Loader:
    def __init__(self, art: SvgArt, defs: Dict[str, ET.Element]):
        self.art = art
        self.defs = defs

    # -- gradients ------------------------------------------------------------ #
    def _grad_attr(self, el, name):
        seen = set()
        while el is not None:
            if el.get(name) is not None:
                return el.get(name)
            href = el.get("{http://www.w3.org/1999/xlink}href") or el.get("href")
            if not href or href in seen:
                return None
            seen.add(href)
            el = self.defs.get(href.lstrip("#"))
        return None

    def _grad_stops(self, el):
        seen = set()
        while el is not None:
            stops = [c for c in el if _local(c.tag) == "stop"]
            if stops:
                out = []
                for st in stops:
                    sty = _style(st)
                    off = sty.get("offset", "0")
                    o = _num(off) / (100.0 if off.strip().endswith("%") else 1.0)
                    col = parse_color(sty.get("stop-color", "#000")) or [0, 0, 0, 0]
                    col = list(col)
                    col[3] *= _num(sty.get("stop-opacity"), 1.0)
                    out.append((max(0.0, min(1.0, o)), col))
                return out
            href = el.get("{http://www.w3.org/1999/xlink}href") or el.get("href")
            if not href or href in seen:
                return []
            seen.add(href)
            el = self.defs.get(href.lstrip("#"))
        return []

    def gradient(self, ref: str, m: Matrix, bbox) -> Optional[Gradient]:
        el = self.defs.get(ref)
        if el is None:
            self.art.warnings.append(f"gradient #{ref} not found - used grey")
            return None
        kind = _local(el.tag)
        stops = self._grad_stops(el)
        if not stops:
            return None
        units = self._grad_attr(el, "gradientUnits") or "objectBoundingBox"
        gt = self._grad_attr(el, "gradientTransform")
        gm = parse_svg_transform(gt) if gt else Matrix()
        x0, y0, x1, y1 = bbox
        bw, bh = max(x1 - x0, 1e-6), max(y1 - y0, 1e-6)

        def pt(x, y, frac_default):
            xs = self._grad_attr(el, x[0])
            ys = self._grad_attr(el, y[0])
            fx = _frac(xs, x[1]) if units == "objectBoundingBox" else _num(xs, x[1])
            fy = _frac(ys, y[1]) if units == "objectBoundingBox" else _num(ys, y[1])
            p = gm.apply((fx, fy))
            if units == "objectBoundingBox":
                p = (x0 + p[0] * bw, y0 + p[1] * bh)
            return m.apply(p)

        if kind == "linearGradient":
            s = pt(("x1", 0.0), ("y1", 0.0), True)
            e = pt(("x2", 1.0), ("y2", 0.0), True)
            return Gradient.linear(s, e, stops)
        c = pt(("cx", 0.5), ("cy", 0.5), True)
        r_raw = self._grad_attr(el, "r")
        r = _frac(r_raw, 0.5) if units == "objectBoundingBox" else _num(r_raw, 0.5)
        if units == "objectBoundingBox":
            # circle in bbox space -> use the average axis (ellipses are approximated)
            edge_local = gm.apply((_frac(self._grad_attr(el, "cx"), 0.5) + r,
                                   _frac(self._grad_attr(el, "cy"), 0.5)))
            edge_local = (x0 + edge_local[0] * bw, y0 + edge_local[1] * bh)
            ex, ey = m.apply(edge_local)
            # stretch to the mean of both radii so tall shapes stay covered
            k = math.sqrt(bh / bw) if bw > 0 else 1.0
            ex = c[0] + (ex - c[0]) * k
            e = (ex, ey)
        else:
            cx = _num(self._grad_attr(el, "cx"), 0.5)
            cy = _num(self._grad_attr(el, "cy"), 0.5)
            e = m.apply(gm.apply((cx + r, cy)))
        fx_raw, fy_raw = self._grad_attr(el, "fx"), self._grad_attr(el, "fy")
        highlight, angle = 0.0, 0.0
        if fx_raw is not None or fy_raw is not None:
            if units == "objectBoundingBox":
                f = gm.apply((_frac(fx_raw, 0.5), _frac(fy_raw, 0.5)))
                f = m.apply((x0 + f[0] * bw, y0 + f[1] * bh))
            else:
                f = m.apply(gm.apply((_num(fx_raw, 0), _num(fy_raw, 0))))
            rad = math.hypot(e[0] - c[0], e[1] - c[1]) or 1.0
            dist = math.hypot(f[0] - c[0], f[1] - c[1])
            highlight = max(-99.0, min(99.0, dist / rad * 100))
            angle = math.degrees(math.atan2(f[1] - c[1], f[0] - c[0])) - math.degrees(
                math.atan2(e[1] - c[1], e[0] - c[0]))
        return Gradient.radial(c, e, stops, highlight, angle)

    # -- elements ------------------------------------------------------------- #
    def paths_of(self, el, tag) -> List[Path]:
        g = el.get
        if tag == "path":
            return parse_svg_path(g("d") or "")
        if tag == "circle":
            return [ellipse_path(_num(g("cx")), _num(g("cy")), _num(g("r")))]
        if tag == "ellipse":
            return [ellipse_path(_num(g("cx")), _num(g("cy")), _num(g("rx")), _num(g("ry")))]
        if tag == "rect":
            x, y, w, h = _num(g("x")), _num(g("y")), _num(g("width")), _num(g("height"))
            rx = g("rx") if g("rx") is not None else g("ry")
            return [rect_path(x + w / 2, y + h / 2, w, h, min(_num(rx), w / 2, h / 2))]
        if tag == "line":
            return [Path([(_num(g("x1")), _num(g("y1"))), (_num(g("x2")), _num(g("y2")))],
                         closed=False)]
        if tag in ("polygon", "polyline"):
            nums = [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?",
                                                g("points") or "")]
            pts = list(zip(nums[0::2], nums[1::2]))
            if len(pts) < 2:
                return []
            return [polygon_path(pts, closed=(tag == "polygon"))]
        return []

    def shape(self, parent: Group, el, tag, m: Matrix, sty: Dict[str, str], opacity: float,
              name: str) -> Optional[Shape]:
        raw = self.paths_of(el, tag)
        if not raw:
            return None
        bbox_local = _union([p.bbox() for p in raw])
        paths = [p.transformed(m) for p in raw]
        scale = math.sqrt(abs(m.a * m.d - m.b * m.c))

        fill_val = sty.get("fill", "#000000")
        fill = None
        fill_alpha = 1.0
        if tag in ("line", "polyline") and "fill" not in sty:
            fill_val = "none"
        ref = re.match(r"url\(\s*#([^)]+?)\s*\)", fill_val or "")
        if ref:
            fill = self.gradient(ref.group(1), m, bbox_local) or [0.6, 0.6, 0.6, 1.0]
        else:
            col = parse_color(fill_val, sty.get("color", "#000000"))
            if col is not None:
                fill_alpha = col[3]
                fill = col[:3] + [1.0]
        fill_op = opacity * _num(sty.get("fill-opacity"), 1.0) * fill_alpha

        stroke = None
        sv = sty.get("stroke")
        if sv and sv != "none":
            sref = re.match(r"url\(\s*#([^)]+?)\s*\)", sv)
            if sref:
                # gradient strokes are forbidden on Telegram: use the first stop colour
                g = self.gradient(sref.group(1), m, bbox_local)
                scol = g.stops[0][1] if g else [0, 0, 0, 1]
                self.art.warnings.append(f"{name}: gradient stroke replaced by a solid colour")
            else:
                scol = parse_color(sv, sty.get("color", "#000000"))
            if scol is not None:
                w = _num(sty.get("stroke-width"), 1.0) * scale
                cap = {"round": "round", "square": "square"}.get(sty.get("stroke-linecap", ""), "butt")
                join = {"round": "round", "bevel": "bevel"}.get(sty.get("stroke-linejoin", ""), "miter")
                st_op = opacity * _num(sty.get("stroke-opacity"), 1.0) * scol[3]
                stroke = Stroke(scol[:3] + [1.0], w, cap, join, round(st_op * 100, 2))
        if fill is None and stroke is None:
            return None
        rule = "evenodd" if sty.get("fill-rule") == "evenodd" else "nonzero"
        shp = parent.path(paths, fill=fill, stroke=stroke, name=name,
                          opacity=round(fill_op * 100, 2), fill_rule=rule)
        return shp

    def walk(self, parent: Group, el, m: Matrix, inherited: Dict[str, str], counter: List[int]):
        for child in el:
            tag = _local(child.tag)
            if tag in ("defs",):
                continue
            if tag in SKIPPED:
                if tag not in ("title", "desc", "metadata", "style", "script"):
                    self.art.warnings.append(f"<{tag}> skipped (not allowed in stickers)")
                continue
            sty = dict(inherited)
            own = _style(child)
            sty.update({k: v for k, v in own.items() if k in INHERITED})
            if own.get("display") == "none" or sty.get("visibility") == "hidden":
                continue
            for attr in ("mask", "clip-path", "filter"):
                if child.get(attr) or attr + ":" in (child.get("style") or ""):
                    self.art.warnings.append(f"{child.get('id') or tag}: {attr} ignored")
            tf = child.get("transform")
            cm = m @ parse_svg_transform(tf) if tf else m
            op = _num(own.get("opacity"), 1.0)
            cid = child.get("id")
            counter[0] += 1
            if tag in ("g", "a", "svg"):
                g = parent.group(cid or f"{tag}{counter[0]}")
                if op < 0.999:
                    g.opacity.set(op * 100)
                if tag == "svg" and child is not None:
                    pass
                self.walk(g, child, cm, sty, counter)
                if g.children:
                    _center_pivot(g)
                    if cid:
                        self.art.by_id[cid] = g
                else:
                    parent.children.remove(g)
            else:
                shp = self.shape(parent, child, tag, cm, sty, op, cid or f"{tag}{counter[0]}")
                if shp is not None and cid:
                    self.art.by_id[cid] = shp


def _frac(s, default):
    if s is None:
        return default
    s = str(s).strip()
    return _num(s) / 100.0 if s.endswith("%") else _num(s, default)


def _union(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def _bbox_of(node) -> Optional[Tuple[float, float, float, float]]:
    if isinstance(node, Shape):
        return node.bbox()
    boxes = [b for b in (_bbox_of(c) for c in node.children) if b]
    return _union(boxes) if boxes else None


def _center_pivot(g: Group):
    b = _bbox_of(g)
    if b:
        g.set_pivot((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


def _view_box(root) -> Tuple[float, float, float, float]:
    vb = root.get("viewBox")
    if vb:
        x, y, w, h = (float(v) for v in re.split(r"[\s,]+", vb.strip())[:4])
        return x, y, w, h
    return 0.0, 0.0, _num(root.get("width"), 512), _num(root.get("height"), 512)


def load(parent: Group, source: str, box: Optional[Tuple[float, float, float, float]] = None,
         margin: float = 32, name: str = "art", fit: str = "content", canvas: int = 512) -> SvgArt:
    """Import an SVG file (path) or SVG text into `parent`.

    fit='content' (default): scale the drawn content so it fills `box`
              (default: the canvas minus `margin`), centred, aspect kept.
    fit='viewbox': map the SVG viewBox onto `box` (keeps the artist's padding).
    fit='none':    use SVG units as canvas pixels.
    Returns SvgArt: art['id'] gives the Group / Shape for that element id.
    """
    text = source
    if not source.lstrip().startswith("<"):
        with open(source, "r", encoding="utf-8") as f:
            text = f.read()
    root = ET.fromstring(text)
    defs: Dict[str, ET.Element] = {}
    for el in root.iter():
        if el.get("id") and _local(el.tag) in ("linearGradient", "radialGradient"):
            defs[el.get("id")] = el

    if box is None:
        box = (margin, margin, canvas - margin, canvas - margin)
    vx, vy, vw, vh = _view_box(root)

    def mapping(src):
        sx0, sy0, sw, sh = src
        bw, bh = box[2] - box[0], box[3] - box[1]
        k = min(bw / max(sw, 1e-6), bh / max(sh, 1e-6))
        tx = box[0] + (bw - sw * k) / 2 - sx0 * k
        ty = box[1] + (bh - sh * k) / 2 - sy0 * k
        return Matrix(k, 0, 0, k, tx, ty)

    if fit == "none":
        m0 = Matrix()
    else:
        m0 = mapping((vx, vy, vw, vh))
    top = parent.group(name)
    art = SvgArt(top, m0)
    loader = _Loader(art, defs)
    loader.walk(top, root, m0, {"fill": root.get("fill") or "#000000"}, [0])

    if fit == "content":
        b = _bbox_of(top)
        if b:
            # second pass with a mapping that fits the actual drawing
            inv_k = 1.0 / m0.a
            src = ((b[0] - m0.e) * inv_k, (b[1] - m0.f) * inv_k,
                   (b[2] - b[0]) * inv_k, (b[3] - b[1]) * inv_k)
            parent.children.remove(top)
            m1 = mapping(src)
            top = parent.group(name)
            art = SvgArt(top, m1)
            loader = _Loader(art, defs)
            loader.walk(top, root, m1, {"fill": root.get("fill") or "#000000"}, [0])
    _center_pivot(top)
    return art
