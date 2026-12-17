"""The sticker model: Sticker -> Groups -> Shapes, every number animatable.

Mental model (same as a rig in After Effects, but in code):

    Sticker                      512 x 512 canvas, 60 fps, <= 3 s
    └── Group "character"        a node with a transform (pivot, move, scale, rotate, opacity)
        ├── Shape "body"         geometry + fill/stroke (+ its own transform)
        ├── Group "head"         nest groups to build a hierarchy:
        │   ├── Group "ear_l"    children inherit every parent motion
        │   └── ...
        └── ...

Children are listed back-to-front (painter's order, like SVG): the last
child you add is drawn on top. stickerkit reverses the order on export
because Lottie lists the top-most item first.

All times are in frames (60 fps by default). Use `sticker.sec(0.5)` -> 30.
"""
from __future__ import annotations

import copy
import json
import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from . import easing as _easing
from .color import ColorLike, rgba
from .geometry import Path, ellipse_path, parse_svg_path, rect_path

Number = Union[int, float]
Vec = Sequence[float]

LOTTIE_VERSION = "5.7.4"  # bodymovin version string widely accepted by every player


# --------------------------------------------------------------------------- #
#  Animatable property
# --------------------------------------------------------------------------- #
class Prop:
    """A value that is either static or keyframed.

    kind: 'num' | 'vec' | 'color' | 'path'
    Keyframes are (frame, value, ease). The ease of a key shapes the segment
    that STARTS at that key. 'hold' (or None) = step to the next key.
    """

    def __init__(self, value, kind: str, dims: int = 1):
        self.kind = kind
        self.dims = dims
        self.static = self._norm(value)
        self.keys: List[list] = []

    # ---- value normalisation --------------------------------------------- #
    def _norm(self, v):
        if self.kind == "num":
            return float(v)
        if self.kind == "vec":
            vals = [float(x) for x in v]
            if len(vals) != self.dims:
                raise ValueError(f"expected {self.dims} values, got {vals}")
            return vals
        if self.kind == "color":
            return rgba(v)
        if self.kind == "path":
            if isinstance(v, str):
                ps = parse_svg_path(v)
                if len(ps) != 1:
                    raise ValueError("an animated path needs exactly one subpath")
                return ps[0]
            if not isinstance(v, Path):
                raise TypeError("path value must be a Path or SVG path string")
            return v
        raise ValueError(self.kind)

    # ---- authoring -------------------------------------------------------- #
    def set(self, value) -> "Prop":
        """Set the static value (and drop keyframes)."""
        self.static = self._norm(value)
        self.keys = []
        return self

    def key(self, t: Number, value, ease: _easing.EaseLike = "smooth") -> "Prop":
        """Add (or replace) a keyframe. Chainable:
        prop.key(0, 0).key(12, 20, 'out').key(30, 0)
        """
        t = float(t)
        v = self._norm(value)
        for k in self.keys:
            if abs(k[0] - t) < 1e-6:
                k[1], k[2] = v, ease
                break
        else:
            self.keys.append([t, v, ease])
            self.keys.sort(key=lambda k: k[0])
        return self

    def keys_from(self, frames: Iterable[Sequence]) -> "Prop":
        """Add many keys: [(t, v), (t, v, ease), ...]."""
        for item in frames:
            if len(item) == 2:
                self.key(item[0], item[1])
            else:
                self.key(item[0], item[1], item[2])
        return self

    def clear(self) -> "Prop":
        self.keys = []
        return self

    @property
    def animated(self) -> bool:
        return len(self.keys) >= 2

    def first(self):
        return self.keys[0][1] if self.keys else self.static

    def last(self):
        return self.keys[-1][1] if self.keys else self.static

    # ---- evaluation (num / vec / color) ---------------------------------- #
    def value_at(self, t: float):
        """Value at frame t (used by helpers such as follow-through)."""
        if not self.keys:
            return copy.copy(self.static)
        ks = self.keys
        if t <= ks[0][0]:
            return copy.copy(ks[0][1])
        if t >= ks[-1][0]:
            return copy.copy(ks[-1][1])
        for a, b in zip(ks, ks[1:]):
            if a[0] <= t <= b[0]:
                bz = _easing.resolve(a[2])
                if bz is None:
                    return copy.copy(a[1])
                x = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
                y = _easing.bezier_y(bz, x)
                if self.kind == "num":
                    return a[1] + (b[1] - a[1]) * y
                if self.kind in ("vec", "color"):
                    return [p + (q - p) * y for p, q in zip(a[1], b[1])]
                return a[1] if y < 0.5 else b[1]
        return copy.copy(ks[-1][1])

    # ---- export ------------------------------------------------------------ #
    def _enc(self, v, precision):
        if self.kind == "num":
            return round(v, precision)
        if self.kind == "vec":
            return [round(x, precision) for x in v]
        if self.kind == "color":
            return [round(x, 4) for x in v]
        if self.kind == "path":
            return v.to_lottie(precision)

    def to_lottie(self, precision: int = 3, pad3: bool = False) -> dict:
        if not self.animated:
            v = self.keys[0][1] if self.keys else self.static
            return {"a": 0, "k": self._export_value(v, precision, pad3)}
        keys = self.keys
        if self.kind == "path":
            n = max(len(k[1]) for k in keys)
            closed = keys[0][1].closed
            for k in keys:
                if k[1].closed != closed:
                    raise ValueError("cannot morph between open and closed paths")
                if len(k[1]) != n:
                    k[1] = k[1].with_vertex_count(n)
        out = []
        n_ease = self.dims if self.kind == "vec" else 1
        for idx, (t, v, ease) in enumerate(keys):
            kf: Dict[str, Any] = {"t": round(t, 3)}
            sval = self._export_value(v, precision, pad3)
            kf["s"] = [sval] if self.kind == "path" else (sval if isinstance(sval, list) else [sval])
            if idx < len(keys) - 1:
                bz = _easing.resolve(ease)
                if bz is None:
                    kf["h"] = 1
                else:
                    x1, y1, x2, y2 = bz
                    kf["o"] = {"x": [round(x1, 4)] * n_ease, "y": [round(y1, 4)] * n_ease}
                    kf["i"] = {"x": [round(x2, 4)] * n_ease, "y": [round(y2, 4)] * n_ease}
            out.append(kf)
        return {"a": 1, "k": out}

    _is_scale = False

    def _export_value(self, v, precision, pad3):
        val = self._enc(v, precision)
        if pad3 and self.kind == "vec" and len(val) == 2:
            val = val + [100 if self._is_scale else 0]
        return val


def _num(v) -> Prop:
    return Prop(v, "num")


def _vec(v) -> Prop:
    return Prop(v, "vec", len(v))


# --------------------------------------------------------------------------- #
#  Transform (shared by groups and shapes)
# --------------------------------------------------------------------------- #
class Transform:
    """pivot = the point the node rotates / scales around (anchor).

    position is absolute: at rest it equals the pivot. Use `offset()` to
    animate relative movement without thinking about absolute numbers.
    """

    def __init__(self, pivot=(0.0, 0.0)):
        px, py = pivot
        self.anchor = _vec([px, py])
        self.position = _vec([px, py])
        self.scale = _vec([100.0, 100.0])
        self.scale._is_scale = True
        self.rotation = _num(0)
        self.opacity = _num(100)
        self.skew = _num(0)
        self.skew_axis = _num(0)

    @property
    def pivot(self):
        return tuple(self.anchor.static)

    def to_lottie(self, precision=3) -> dict:
        out = {
            "ty": "tr",
            "p": self.position.to_lottie(precision),
            "a": self.anchor.to_lottie(precision),
            "s": self.scale.to_lottie(precision),
            "r": self.rotation.to_lottie(precision),
            "o": self.opacity.to_lottie(precision),
        }
        # skew is ignored by rlottie/tlottie (Telegram): only written if used
        if self.skew.keys or self.skew.static:
            out["sk"] = self.skew.to_lottie(precision)
            out["sa"] = self.skew_axis.to_lottie(precision)
        return out


class Node:
    """Common transform helpers for Group and Shape."""

    name: str
    tf: Transform

    # direct access to the animatable channels
    @property
    def position(self) -> Prop:
        return self.tf.position

    @property
    def scale(self) -> Prop:
        return self.tf.scale

    @property
    def rotation(self) -> Prop:
        return self.tf.rotation

    @property
    def opacity(self) -> Prop:
        return self.tf.opacity

    @property
    def skew(self) -> Prop:
        return self.tf.skew

    @property
    def skew_axis(self) -> Prop:
        return self.tf.skew_axis

    @property
    def pivot(self):
        return self.tf.pivot

    def set_pivot(self, x: float, y: float) -> "Node":
        """Move the pivot without moving the drawing."""
        self.tf.anchor.set([x, y])
        if not self.tf.position.keys:
            self.tf.position.set([x, y])
        return self

    # relative movement in px from the rest position
    def offset(self, t: Number, dx: float, dy: float, ease: _easing.EaseLike = "smooth") -> "Node":
        px, py = self.tf.anchor.static
        self.tf.position.key(t, [px + dx, py + dy], ease)
        return self

    def rotate(self, t: Number, deg: float, ease: _easing.EaseLike = "smooth") -> "Node":
        self.tf.rotation.key(t, deg, ease)
        return self

    def scale_to(self, t: Number, sx: float, sy: Optional[float] = None,
                 ease: _easing.EaseLike = "smooth") -> "Node":
        """Scale in percent: scale_to(10, 110, 90) = 110 % wide, 90 % tall."""
        self.tf.scale.key(t, [sx, sx if sy is None else sy], ease)
        return self

    def fade(self, t: Number, opacity: float, ease: _easing.EaseLike = "smooth") -> "Node":
        self.tf.opacity.key(t, opacity, ease)
        return self

    def show_between(self, start: Number, end: Number, fade_frames: float = 0) -> "Node":
        """Visible only in [start, end] (hold keys; optional fade)."""
        o = self.tf.opacity
        o.clear()
        if start > 0:
            o.key(0, 0, "hold")
        if fade_frames > 0:
            o.key(start, 0, "soft_out").key(start + fade_frames, 100, "hold")
            o.key(end - fade_frames, 100, "soft_in").key(end, 0, "hold")
        else:
            o.key(start, 100, "hold").key(end, 0, "hold")
        return self


# --------------------------------------------------------------------------- #
#  Paints
# --------------------------------------------------------------------------- #
class Gradient:
    """Linear or radial gradient. Points are canvas coordinates.

    stops: [(offset 0..1, colour), ...]
    Gradient.linear((x0, y0), (x1, y1), [(0, '#FFE36E'), (1, '#FFB830')])
    Gradient.radial(center, radius_point, stops, highlight=0..99, angle=deg)
    """

    def __init__(self, kind, start, end, stops, highlight=0.0, angle=0.0):
        self.kind = kind
        self.start = _vec(start)
        self.end = _vec(end)
        self.stops = [(float(o), rgba(c)) for o, c in stops]
        self.highlight = highlight
        self.angle = angle

    @staticmethod
    def linear(start, end, stops):
        return Gradient("linear", start, end, stops)

    @staticmethod
    def radial(center, edge, stops, highlight=0.0, angle=0.0):
        return Gradient("radial", center, edge, stops, highlight, angle)

    @staticmethod
    def vertical(cx, top, bottom, c_top, c_bottom):
        """Most common sticker shading: light on top, deeper at the bottom."""
        return Gradient("linear", (cx, top), (cx, bottom), [(0, c_top), (1, c_bottom)])

    def to_lottie(self, opacity: Prop, precision=3) -> dict:
        colors: List[float] = []
        alphas: List[float] = []
        for off, c in self.stops:
            colors += [round(off, 4), round(c[0], 4), round(c[1], 4), round(c[2], 4)]
            alphas += [round(off, 4), round(c[3], 4)]
        k = colors + (alphas if any(a < 0.999 for a in alphas[1::2]) else [])
        # rlottie (Telegram's renderer) draws NOTHING for a linear gradient whose
        # start and end share the same x (perfectly vertical). A 0.5 px nudge is
        # invisible and fixes it, so we always apply it.
        if self.kind == "linear" and not self.start.animated and not self.end.animated:
            (sx, sy), (ex, ey) = self.start.first(), self.end.first()
            if abs(sx - ex) < 0.25:
                self.end.set([ex + 0.5, ey])
        return {
            "ty": "gf", "nm": "Gradient Fill", "o": opacity.to_lottie(precision), "r": 1, "bm": 0,
            "g": {"p": len(self.stops), "k": {"a": 0, "k": k}},
            "s": self.start.to_lottie(precision), "e": self.end.to_lottie(precision),
            "t": 1 if self.kind == "linear" else 2,
            "h": {"a": 0, "k": self.highlight}, "a": {"a": 0, "k": self.angle},
        }


def _alpha_into_opacity(color: "Prop", opacity: "Prop", precision=3) -> dict:
    """Players ignore the 4th colour channel of fills/strokes: fold a static
    colour alpha (e.g. '#FFFFFF80') into the opacity channel instead."""
    if not color.animated and not opacity.animated:
        a = color.first()[3] if len(color.first()) > 3 else 1.0
        o = opacity.first()
        return {"a": 0, "k": round(o * a, 2)}
    return opacity.to_lottie(precision)


class Stroke:
    """Outline. cap/join: 'round' (default, friendliest), 'butt', 'square' / 'miter', 'bevel'."""

    CAPS = {"butt": 1, "round": 2, "square": 3}
    JOINS = {"miter": 1, "round": 2, "bevel": 3}

    def __init__(self, color: ColorLike = "#000", width: float = 8, cap="round", join="round",
                 opacity: float = 100):
        self.color = Prop(color, "color")
        self.width = _num(width)
        self.opacity = _num(opacity)
        self.cap = cap
        self.join = join

    def to_lottie(self, precision=3) -> dict:
        return {
            "ty": "st", "nm": "Stroke", "c": self.color.to_lottie(precision),
            "o": _alpha_into_opacity(self.color, self.opacity, precision),
            "w": self.width.to_lottie(precision),
            "lc": self.CAPS[self.cap], "lj": self.JOINS[self.join], "ml": 4, "bm": 0,
        }


def _as_stroke(s) -> Optional[Stroke]:
    """Accepts a Stroke, (colour, width), or just a colour (width 8)."""
    if s is None or isinstance(s, Stroke):
        return s
    if (isinstance(s, (tuple, list)) and len(s) == 2
            and isinstance(s[1], (int, float)) and not isinstance(s[0], (int, float))):
        return Stroke(s[0], s[1])
    return Stroke(s)


class Trim:
    """Trim paths: draw-on / draw-off effect for strokes (0..100 %)."""

    def __init__(self, start=0.0, end=100.0, offset=0.0):
        self.start = _num(start)
        self.end = _num(end)
        self.offset = _num(offset)

    def to_lottie(self, precision=3) -> dict:
        return {"ty": "tm", "nm": "Trim", "s": self.start.to_lottie(precision),
                "e": self.end.to_lottie(precision), "o": self.offset.to_lottie(precision), "m": 1}


# --------------------------------------------------------------------------- #
#  Shapes
# --------------------------------------------------------------------------- #
class Shape(Node):
    """One drawable: geometry + optional fill + optional stroke (+ trim).

    Geometry props are animatable too:
      ellipse  -> .center, .size
      rect     -> .center, .size, .radius
      path     -> .path   (keyframe other Paths to morph; vertex counts are matched)
    """

    def __init__(self, name, geom_kind, fill=None, stroke=None, opacity=100.0, pivot=None,
                 fill_rule="nonzero"):
        self.name = name
        self.geom_kind = geom_kind
        self.geoms: List[Dict[str, Prop]] = []
        self.fill_color: Optional[Prop] = None
        self.gradient: Optional[Gradient] = None
        if isinstance(fill, Gradient):
            self.gradient = fill
        elif fill is not None:
            self.fill_color = Prop(fill, "color")
        self.fill_opacity = _num(opacity)
        self.stroke = _as_stroke(stroke)
        self.trim: Optional[Trim] = None
        self.fill_rule = 2 if fill_rule == "evenodd" else 1
        self.tf = Transform(pivot or (0.0, 0.0))
        self._pivot_auto = pivot is None

    # convenient handles to the first geometry's props
    @property
    def center(self) -> Prop:
        return self.geoms[0]["p"]

    @property
    def size(self) -> Prop:
        return self.geoms[0]["s"]

    @property
    def radius(self) -> Prop:
        return self.geoms[0]["r"]

    @property
    def path(self) -> Prop:
        return self.geoms[0]["ks"]

    @property
    def fill(self) -> Prop:
        if self.fill_color is None:
            raise AttributeError("shape has no solid fill")
        return self.fill_color

    def add_trim(self, start=0.0, end=100.0, offset=0.0) -> Trim:
        self.trim = Trim(start, end, offset)
        return self.trim

    def bbox(self):
        boxes = []
        for g in self.geoms:
            if "ks" in g:
                boxes.append(g["ks"].first().bbox())
            else:
                (cx, cy), (w, h) = g["p"].first(), g["s"].first()
                boxes.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
        return (min(b[0] for b in boxes), min(b[1] for b in boxes),
                max(b[2] for b in boxes), max(b[3] for b in boxes))

    def _auto_pivot(self):
        if self._pivot_auto and self.geoms:
            x0, y0, x1, y1 = self.bbox()
            c = ((x0 + x1) / 2, (y0 + y1) / 2)
            self.tf.anchor.set(c)
            if not self.tf.position.keys:
                self.tf.position.set(c)

    def to_lottie(self, precision=3) -> dict:
        items = []
        for g in self.geoms:
            if "ks" in g:
                items.append({"ty": "sh", "nm": "Path", "d": 1, "ks": g["ks"].to_lottie(2)})
            elif "r" in g:
                items.append({"ty": "rc", "nm": "Rect", "d": 1, "p": g["p"].to_lottie(precision),
                              "s": g["s"].to_lottie(precision), "r": g["r"].to_lottie(precision)})
            else:
                items.append({"ty": "el", "nm": "Ellipse", "d": 1, "p": g["p"].to_lottie(precision),
                              "s": g["s"].to_lottie(precision)})
        if self.trim:
            items.append(self.trim.to_lottie(precision))
        if self.stroke:
            items.append(self.stroke.to_lottie(precision))
        if self.gradient:
            gf = self.gradient.to_lottie(self.fill_opacity, precision)
            gf["r"] = self.fill_rule
            items.append(gf)
        elif self.fill_color is not None:
            items.append({"ty": "fl", "nm": "Fill", "c": self.fill_color.to_lottie(precision),
                          "o": _alpha_into_opacity(self.fill_color, self.fill_opacity, precision),
                          "r": self.fill_rule, "bm": 0})
        items.append(self.tf.to_lottie(precision))
        return {"ty": "gr", "nm": self.name, "it": items, "np": len(items) - 1, "bm": 0}


# --------------------------------------------------------------------------- #
#  Group
# --------------------------------------------------------------------------- #
class Group(Node):
    """A transform node holding shapes and sub-groups (back-to-front order)."""

    def __init__(self, name="group", pivot=(0.0, 0.0)):
        self.name = name
        self.children: List[Union["Group", Shape]] = []
        self.tf = Transform(pivot)

    # ---- tree building ---------------------------------------------------- #
    def group(self, name: str, pivot: Optional[Sequence[float]] = None) -> "Group":
        """Child group. pivot = joint / contact point (shoulder, neck, feet...)."""
        g = Group(name, tuple(pivot) if pivot is not None else (0.0, 0.0))
        self.children.append(g)
        return g

    def add(self, node):
        self.children.append(node)
        return node

    def find(self, name: str):
        """Depth-first search by name (groups and shapes)."""
        for c in self.children:
            if c.name == name:
                return c
            if isinstance(c, Group):
                r = c.find(name)
                if r is not None:
                    return r
        return None

    def walk(self):
        for c in self.children:
            yield c
            if isinstance(c, Group):
                yield from c.walk()

    # ---- drawing ---------------------------------------------------------- #
    def _shape(self, name, kind, fill, stroke, opacity, pivot, fill_rule="nonzero") -> Shape:
        s = Shape(name, kind, fill, stroke, opacity, pivot, fill_rule)
        self.children.append(s)
        return s

    def ellipse(self, center, size, fill=None, stroke=None, name="ellipse", opacity=100.0,
                pivot=None) -> Shape:
        """Ellipse by centre and full size (w, h)."""
        s = self._shape(name, "el", fill, stroke, opacity, pivot)
        s.geoms.append({"p": _vec(center), "s": _vec(size)})
        s._auto_pivot()
        return s

    def circle(self, center, radius, fill=None, stroke=None, name="circle", opacity=100.0,
               pivot=None) -> Shape:
        return self.ellipse(center, (radius * 2, radius * 2), fill, stroke, name, opacity, pivot)

    def rect(self, center, size, radius=0.0, fill=None, stroke=None, name="rect", opacity=100.0,
             pivot=None) -> Shape:
        """Rounded rectangle by centre and size."""
        s = self._shape(name, "rc", fill, stroke, opacity, pivot)
        s.geoms.append({"p": _vec(center), "s": _vec(size), "r": _num(radius)})
        s._auto_pivot()
        return s

    def path(self, path: Union[Path, str, Sequence[Path]], fill=None, stroke=None, name="path",
             opacity=100.0, pivot=None, fill_rule="nonzero") -> Shape:
        """Any Path, list of Paths (compound shape, holes with fill_rule='evenodd')
        or SVG path data string ('M10 10 C ...')."""
        s = self._shape(name, "sh", fill, stroke, opacity, pivot, fill_rule)
        if isinstance(path, str):
            paths = parse_svg_path(path)
        elif isinstance(path, Path):
            paths = [path]
        else:
            paths = list(path)
        for p in paths:
            s.geoms.append({"ks": Prop(p, "path")})
        s._auto_pivot()
        return s

    def line(self, p0, p1, stroke, name="line") -> Shape:
        return self.path(Path([p0, p1], closed=False), None, stroke, name)

    # ---- export ------------------------------------------------------------ #
    def to_lottie(self, precision=3) -> dict:
        items = [c.to_lottie(precision) for c in reversed(self.children)]
        items.append(self.tf.to_lottie(precision))
        return {"ty": "gr", "nm": self.name, "it": items, "np": len(items) - 1, "bm": 0}


# --------------------------------------------------------------------------- #
#  Sticker
# --------------------------------------------------------------------------- #
def _silhouette_clone(group: "Group", width: float, color: str, top: bool = False) -> "Group":
    """Mirror of `group` holding only silhouette shapes (flagged `.silhouette`),
    re-drawn as a solid `color` band `width` px wide. Transforms and geometry
    are SHARED with the originals, so every animation applies to the band too."""
    g = Group("diecut" if top else group.name + "~cut", (0.0, 0.0))
    if not top:
        g.tf = group.tf
    for c in group.children:
        if isinstance(c, Group):
            if c.name == "diecut":
                continue
            cc = _silhouette_clone(c, width, color)
            if cc.children:
                g.children.append(cc)
        elif getattr(c, "silhouette", False):
            stroke_w = 2 * width + (float(c.stroke.width.static) if c.stroke else 0.0)
            fill = None if (c.stroke and c.fill_color is None and c.gradient is None) else color
            sh = Shape(c.name + "~cut", c.geom_kind, fill=fill, stroke=Stroke(color, stroke_w), pivot=(0, 0),
                       fill_rule="evenodd" if c.fill_rule == 2 else "nonzero")
            sh.geoms = c.geoms
            sh.tf = c.tf
            sh.fill_opacity = c.fill_opacity
            g.children.append(sh)
    return g


class Sticker(Group):
    """The canvas. Defaults follow Telegram animated stickers:
    512 x 512 px, 60 fps, max 3 s, must loop seamlessly.
    """
    _last: Optional["Sticker"] = None

    def __init__(self, name="sticker", seconds: float = 2.0, fps: int = 60, size: int = 512,
                 frames: Optional[int] = None):
        super().__init__(name, (0.0, 0.0))
        self.fps = int(fps)
        self.size = int(size)
        self.frames = int(frames if frames is not None else round(seconds * fps))
        self.meta: Dict[str, Any] = {}
        # edges the art is MEANT to be cut by (peek from the side, bust from the bottom):
        # the validator then stops flagging them. Any of "left", "right", "top", "bottom".
        self.crop: set = set()
        # extra preview backgrounds for the chat-size row of the contact sheet,
        # e.g. the app's own chat bubble colours: ["#7C3AED", "#F3EFFC"]
        self.backgrounds: List[str] = []
        self._diecut: Optional[Tuple[float, str]] = None
        self._diecut_node = None
        Sticker._last = self

    def diecut(self, width: float = 10.0, color: str = "#FFFFFF") -> "Sticker":
        """Classic die-cut sticker border: a `width` px band around every inked
        silhouette (toon outlines, noodle limbs), drawn behind everything and
        moving with the art. Makes stickers readable on ANY chat background
        (dark mode, coloured bubbles). Built at export time, so call it any time."""
        self._diecut = (float(width), color)
        return self

    def prepare(self) -> "Sticker":
        """Run export-time hooks (noodle limbs, die-cut border). Idempotent;
        to_lottie() calls it, so you rarely need to."""
        for node in list(self.walk()):
            for fn in getattr(node, "_on_export", ()):
                fn()
        if self._diecut_node is not None and self._diecut_node in self.children:
            self.children.remove(self._diecut_node)
            self._diecut_node = None
        if self._diecut:
            w, color = self._diecut
            cut = _silhouette_clone(self, w, color, top=True)
            if cut.children:
                self.children.insert(0, cut)
                self._diecut_node = cut
        return self

    # helpers --------------------------------------------------------------- #
    def sec(self, s: float) -> float:
        """Seconds -> frames."""
        return s * self.fps

    @property
    def end(self) -> int:
        """Last frame index you should key (== first frame of the next loop)."""
        return self.frames

    @property
    def center(self) -> Tuple[float, float]:
        return (self.size / 2, self.size / 2)

    # export ---------------------------------------------------------------- #
    def to_lottie(self, precision: int = 3, tgs: bool = False) -> dict:
        self.prepare()
        layers = []
        tops = list(reversed(self.children))  # Lottie: first layer = top-most
        for idx, node in enumerate(tops, start=1):
            grp = node.to_lottie(precision)
            layers.append({
                "ddd": 0, "ind": idx, "ty": 4, "nm": node.name, "sr": 1,
                "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0},
                       "p": {"a": 0, "k": [0, 0, 0]}, "a": {"a": 0, "k": [0, 0, 0]},
                       "s": {"a": 0, "k": [100, 100, 100]}},
                "ao": 0, "shapes": [grp], "ip": 0, "op": self.frames, "st": 0, "bm": 0,
            })
        doc = {
            "v": LOTTIE_VERSION, "fr": self.fps, "ip": 0, "op": self.frames,
            "w": self.size, "h": self.size, "nm": self.name, "ddd": 0,
            "assets": [], "layers": layers,
        }
        if tgs:
            doc["tgs"] = 1
        return doc

    def to_json(self, precision: int = 3, tgs: bool = False) -> str:
        return json.dumps(self.to_lottie(precision, tgs), separators=(",", ":"), ensure_ascii=False)

    def save(self, out_base: str, formats: Sequence[str] = ("json", "tgs"),
             check: bool = True, preview: bool = True, quiet: bool = False) -> Dict[str, str]:
        """Write files next to out_base (no extension). Returns {format: path}.

        formats: any of 'json', 'tgs', 'lottie' (dotLottie), 'thumb' (100 px set-thumbnail TGS),
        'gif', 'webp', 'sheet' (contact sheet PNG), 'html' (browser preview).
        check=True runs the validator and prints its report.
        preview=True also writes sheet + gif when the renderer is installed.
        """
        from . import export as _export
        return _export.save(self, out_base, formats, check=check, preview=preview, quiet=quiet)
