"""stickerkit - build Telegram-quality animated Lottie stickers in Python.

Zero required dependencies (Python 3.8+). Optional: `pip install
rlottie-python pillow` for raster previews and visual QA with the same
renderer Telegram uses.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from stickerkit import *

    s = Sticker("hello", seconds=2)
    bear = chibi.Character(s, "polar", ground=(256, 470), size=290)   # pro kawaii character
    bear.wave(0, s.end)
    s.save("out/hello")          # -> hello.json, hello.tgs, previews, QA report

Layers: core (scene graph) < geometry / ink (pro line work) < kawaii (faces,
emotion marks) < chibi (rigged characters, poses, actions, props) and
lettering (text as shapes). motion / particles animate anything.
"""
from . import (chibi, color, easing, geometry, ink, kawaii, motion, parts, particles, refimage, svg,
               validate)
from .color import PALETTES, EMOJI_YELLOW, hex_of, mix, multiply, rgba, shade, tint, with_alpha
from .core import Gradient, Group, Prop, Shape, Sticker, Stroke, Trim
try:                                   # lettering is optional while it is being built
    from . import lettering
except ImportError:                    # pragma: no cover
    lettering = None
from .ink import brush, brush_path, mochi_path, rounded_polygon_path, squircle_path, toon
from .geometry import (Matrix, Path, arc_path, circle_path, curve_path, drop_path, ellipse_path,
                       heart_path, line_path, match_paths, parse_svg_path, points_on_circle,
                       polygon_path, rect_path, ribbon_path, flag_path, smooth_path,
                       sparkle_path, star_path)

__version__ = "0.2.0"

__all__ = [
    "Sticker", "Group", "Shape", "Prop", "Gradient", "Stroke", "Trim",
    "Path", "Matrix", "ellipse_path", "circle_path", "rect_path", "polygon_path", "smooth_path",
    "star_path", "heart_path", "ribbon_path", "flag_path", "drop_path", "sparkle_path", "arc_path", "line_path", "curve_path",
    "parse_svg_path", "match_paths", "points_on_circle",
    "rgba", "hex_of", "mix", "multiply", "shade", "tint", "with_alpha", "PALETTES", "EMOJI_YELLOW",
    "toon", "brush", "brush_path", "mochi_path", "squircle_path", "rounded_polygon_path",
    "motion", "parts", "particles", "svg", "refimage", "geometry", "color", "easing", "validate",
    "ink", "kawaii", "chibi", "lettering",
]
