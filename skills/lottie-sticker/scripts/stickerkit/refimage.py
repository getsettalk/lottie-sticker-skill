"""Helpers for the 'make a sticker from this image' workflow (needs Pillow).

  palette(img)          dominant colours of a reference picture -> hex list
  compare(doc, img)     reference | your render | overlay, side by side -> PNG
  trace_grid(img)       the reference with a 512-px coordinate grid, so you can
                        read positions off it while writing shapes / SVG

The agent still does the drawing (by building shapes or writing a layered SVG);
these tools only make the look -> build -> compare loop fast and objective.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageOps  # type: ignore
    PIL_OK = True
except Exception:  # pragma: no cover
    PIL_OK = False


def _need():
    if not PIL_OK:
        raise RuntimeError("needs Pillow: pip install pillow")


def _open_square(path: str, size: int = 512, bg=(0, 0, 0, 0)) -> "Image.Image":
    """Open any image and fit it (aspect kept) into a size x size RGBA square."""
    _need()
    im = Image.open(path)
    im = ImageOps.exif_transpose(im).convert("RGBA")
    im = ImageOps.contain(im, (size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), bg)
    out.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    return out


def palette(path: str, n: int = 6, ignore_bg: bool = True) -> List[Tuple[str, float]]:
    """Dominant colours as [(hex, share 0..1), ...], biggest first.

    ignore_bg drops transparent pixels and the colour of the image corners
    (usually a flat background), so you get the subject's colours.
    """
    _need()
    im = _open_square(path, 256)
    px = list(im.getdata())
    corners = [im.getpixel(p) for p in ((0, 0), (255, 0), (0, 255), (255, 255))]

    def near(a, b, d=28):
        return all(abs(x - y) <= d for x, y in zip(a[:3], b[:3]))

    keep = []
    for p in px:
        if p[3] < 128:
            continue
        if ignore_bg and any(c[3] > 128 and near(p, c) for c in corners):
            continue
        keep.append(p[:3])
    if not keep:
        keep = [p[:3] for p in px]
    tmp = Image.new("RGB", (len(keep), 1))
    tmp.putdata(keep)
    q = tmp.quantize(colors=n, method=Image.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = float(len(keep))
    out = []
    for count, idx in counts:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        out.append(("#%02X%02X%02X" % (r, g, b), round(count / total, 3)))
    return out


def trace_grid(path: str, out: str, size: int = 512, step: int = 32) -> str:
    """Reference image on a 512 canvas with a labelled grid (every `step` px).
    Read coordinates off it to place shapes / write SVG in canvas units."""
    _need()
    im = _open_square(path, size, (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    for v in range(0, size + 1, step):
        major = v % (step * 4) == 0
        col = (255, 0, 80, 150) if major else (0, 120, 255, 70)
        d.line([(v, 0), (v, size)], fill=col, width=1)
        d.line([(0, v), (size, v)], fill=col, width=1)
        if major:
            d.text((v + 2, 2), str(v), fill=(255, 0, 80, 255))
            d.text((2, v + 2), str(v), fill=(255, 0, 80, 255))
    im.convert("RGB").save(out)
    return out


def _subject_bbox(im: "Image.Image"):
    """Bounding box of the subject: non-transparent pixels that differ from
    the corner (background) colour."""
    from PIL import ImageChops
    rgba = im.convert("RGBA")
    alpha = rgba.getchannel("A")
    if alpha.getextrema()[0] < 250:                       # has transparency
        return alpha.point(lambda a: 255 if a > 20 else 0).getbbox()
    bg = Image.new("RGBA", rgba.size, rgba.getpixel((0, 0)))
    diff = ImageChops.difference(rgba, bg).convert("L").point(lambda v: 255 if v > 30 else 0)
    return diff.getbbox()


def _fit_subject(im: "Image.Image", size: int, pad: int) -> "Image.Image":
    box = _subject_bbox(im) or (0, 0, im.width, im.height)
    crop = im.crop(box)
    crop = ImageOps.contain(crop, (size - 2 * pad, size - 2 * pad), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    out.alpha_composite(crop.convert("RGBA"), ((size - crop.width) // 2, (size - crop.height) // 2))
    return out


def compare(doc, path: str, out: str, frame: int = 0, size: int = 360, align: bool = True) -> str:
    """Side-by-side: reference | rendered frame | 50 % overlay (needs rlottie).

    align=True crops both to their subject and fits them to the same box, so the
    overlay shows shape / proportion / colour differences, not placement.
    Use it after every iteration until the overlay looks like one picture."""
    from . import render as _r
    _need()
    src = Image.open(path)
    src = ImageOps.exif_transpose(src).convert("RGBA")
    anim = _r.load(doc)
    frm = _r.render(anim, frame, 512)
    if align:
        ref = _fit_subject(src, size, 12)
        rendered = _fit_subject(frm, size, 12)
    else:
        ref = _open_square(path, size, (255, 255, 255, 255))
        rendered = Image.new("RGBA", (size, size), (255, 255, 255, 255))
        rendered.alpha_composite(frm.resize((size, size), Image.LANCZOS))
    overlay = Image.blend(ref, rendered, 0.5)
    sheet = Image.new("RGB", (size * 3 + 40, size + 34), (245, 245, 248))
    d = ImageDraw.Draw(sheet)
    for k, (img, label) in enumerate(((ref, "reference"), (rendered, f"sticker f{frame}"),
                                      (overlay, "overlay 50%"))):
        x = 10 + k * (size + 10)
        sheet.paste(img.convert("RGB"), (x, 26))
        d.text((x, 8), label, fill=(40, 40, 50))
    sheet.save(out)
    return out
