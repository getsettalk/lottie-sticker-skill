"""Rendering + visual QA with rlottie (the renderer Telegram itself uses).

Optional dependency:  pip install rlottie-python pillow
Without it, stickerkit still builds, validates and exports; you just get
no raster previews (use the HTML preview instead).

What you get:
  contact_sheet()  grid of evenly spaced frames + small-size row -> PNG
  onion_skin()     every Nth frame overlaid -> shows arcs and spacing
  gif()/webp()     animated previews
  analyze()        loop seam, clipping at the canvas edge, dead (static)
                   animation, sudden jumps (pops)
"""
from __future__ import annotations

import json
import math
from typing import Dict, List, Optional, Tuple, Union

try:  # optional
    from rlottie_python import LottieAnimation  # type: ignore
    from PIL import Image, ImageChops, ImageDraw, ImageStat  # type: ignore
    AVAILABLE = True
except Exception:  # pragma: no cover
    LottieAnimation = None
    AVAILABLE = False

INSTALL_HINT = "pip install rlottie-python pillow"


def _need():
    if not AVAILABLE:
        raise RuntimeError(f"renderer not installed - run: {INSTALL_HINT}")


def load(doc: Union[dict, str]):
    """dict / JSON string / path to .json or .tgs -> LottieAnimation."""
    _need()
    if isinstance(doc, dict):
        return LottieAnimation.from_data(json.dumps(doc))
    if isinstance(doc, str) and doc.endswith(".tgs"):
        return LottieAnimation.from_tgs(doc)
    if isinstance(doc, str) and doc.lstrip().startswith("{"):
        return LottieAnimation.from_data(doc)
    return LottieAnimation.from_file(doc)


def frame_count(anim) -> int:
    return int(anim.lottie_animation_get_totalframe())


def render(anim, frame: int, size: int = 512) -> "Image.Image":
    return anim.render_pillow_frame(frame_num=int(frame), width=size, height=size).convert("RGBA")


def _checker(size: int, cell: int = 16) -> "Image.Image":
    img = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, size, cell):
        for x in range(0, size, cell):
            if (x // cell + y // cell) % 2:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(232, 232, 236, 255))
    return img


def _on(bg: "Image.Image", fg: "Image.Image") -> "Image.Image":
    out = bg.copy()
    out.alpha_composite(fg)
    return out


def contact_sheet(doc, path: str, n: int = 12, cell: int = 220, backgrounds=None) -> str:
    """Evenly spaced frames with frame numbers, on light + dark chat colours,
    plus a row at real chat size (~100 px) to judge readability - on white,
    dark, and every extra colour in `backgrounds` (e.g. the app's bubbles)."""
    _need()
    anim = load(doc)
    total = frame_count(anim)
    cols = 6
    rows = math.ceil(n / cols)
    pad = 6
    label_h = 16
    small = 100
    W = cols * (cell + pad) + pad
    H = rows * (cell + label_h + pad) + pad + small + 2 * pad + label_h
    sheet = Image.new("RGBA", (W, H), (250, 250, 252, 255))
    draw = ImageDraw.Draw(sheet)
    picks = [round(k * (total - 1) / max(1, n - 1)) for k in range(n)]
    for k, f in enumerate(picks):
        r, c = divmod(k, cols)
        x = pad + c * (cell + pad)
        y = pad + r * (cell + label_h + pad)
        bg = _checker(cell) if (r + c) % 2 == 0 else Image.new("RGBA", (cell, cell), (24, 33, 45, 255))
        sheet.paste(_on(bg, render(anim, f, cell)), (x, y + label_h))
        draw.text((x + 2, y + 2), f"frame {f}", fill=(60, 60, 70, 255))
    y0 = pad + rows * (cell + label_h + pad)
    bgs = [(255, 255, 255, 255), (24, 33, 45, 255)]
    for hexc in backgrounds or ():
        h = hexc.lstrip("#")
        bgs.append((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255))
    label = "chat size (100 px), light / dark" + (" / app colours" if backgrounds else "") + ":"
    draw.text((pad, y0), label, fill=(60, 60, 70, 255))
    nb = len(bgs)
    for k, f in enumerate(picks[: cols]):
        for j, bgc in enumerate(bgs):
            x = pad + k * (nb * small + (nb + 1) * pad) + j * (small + pad)
            if x + small > W:
                break
            bg = Image.new("RGBA", (small, small), bgc)
            sheet.paste(_on(bg, render(anim, f, small)), (x, y0 + label_h))
    sheet.convert("RGB").save(path)
    return path


def onion_skin(doc, path: str, every: int = 4, size: int = 512) -> str:
    """Overlay frames (older = fainter). Smooth motion shows as evenly spaced,
    curved ghosts; bunched ghosts = slow (ease), wide gaps = fast."""
    _need()
    anim = load(doc)
    total = frame_count(anim)
    acc = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    frames = list(range(0, total, every))
    for k, f in enumerate(frames):
        im = render(anim, f, size)
        alpha = 0.12 + 0.6 * (k / max(1, len(frames) - 1))
        a = im.split()[3].point(lambda v: int(v * alpha))
        im.putalpha(a)
        acc.alpha_composite(im)
    acc.convert("RGB").save(path)
    return path


def _frames(anim, fps_out: int, size: int, bg=None):
    total = frame_count(anim)
    fps = anim.lottie_animation_get_framerate()
    step = max(1, round(fps / fps_out))
    out = []
    for f in range(0, total, step):
        im = render(anim, f, size)
        if bg is not None:
            im = _on(Image.new("RGBA", (size, size), bg), im)
        out.append(im)
    return out, 1000.0 * step / fps


def gif(doc, path: str, size: int = 256, fps: int = 30, bg=(255, 255, 255, 255)) -> str:
    """GIF preview on a solid background (GIF has no smooth alpha)."""
    _need()
    frames, ms = _frames(load(doc), fps, size, bg)
    frames = [f.convert("RGB") for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(ms),
                   loop=0, disposal=2, optimize=False)
    return path


def _all_frames(anim, size: int):
    return [render(anim, f, size) for f in range(frame_count(anim))], anim.lottie_animation_get_framerate()


def webp(doc, path: str, size: int = 512, fps: int = 30, max_kb: Optional[float] = None) -> str:
    """Animated WebP with real transparency. max_kb: step quality / fps down
    until the file fits (WhatsApp animated stickers: 512 x 512, max_kb=500)."""
    import os
    _need()
    allf, src = _all_frames(load(doc), size)
    tries = [(fps, 90)] if not max_kb else [(30, 80), (30, 65), (20, 60), (15, 55), (12, 50), (10, 40)]
    for f, q in tries:
        step = max(1, round(src / f))
        frames = allf[::step]
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000.0 * step / src),
                       loop=0, lossless=False, quality=q, method=4)
        if not max_kb or os.path.getsize(path) <= max_kb * 1024:
            break
    return path


def apng(doc, path: str, size: int = 320, fps: int = 20, max_kb: Optional[float] = 512) -> str:
    """Animated PNG with alpha - Discord server stickers (320 x 320, <= 512 KB).
    Frames are palette-quantised; fps / colours step down until it fits max_kb."""
    import os
    _need()
    allf, src = _all_frames(load(doc), size)
    tries = [(fps, 128), (15, 96), (12, 64), (10, 48), (10, 32), (8, 32)] if max_kb else [(fps, 256)]
    for f, colors in tries:
        step = max(1, round(src / f))
        q = [im.quantize(colors=colors, method=Image.Quantize.FASTOCTREE) for im in allf[::step]]
        q[0].save(path, format="PNG", save_all=True, append_images=q[1:], duration=round(1000.0 * step / src),
                  loop=0, disposal=0, blend=0, optimize=True)
        if not max_kb or os.path.getsize(path) <= max_kb * 1024:
            break
    return path


def png_frames(doc, folder: str, size: int = 512) -> List[str]:
    """Every frame as PNG (for WebM/VP9 encoding with ffmpeg)."""
    import os
    _need()
    os.makedirs(folder, exist_ok=True)
    anim = load(doc)
    paths = []
    for f in range(frame_count(anim)):
        p = os.path.join(folder, f"f{f:04d}.png")
        render(anim, f, size).save(p)
        paths.append(p)
    return paths


# --------------------------------------------------------------------------- #
#  Visual analysis
# --------------------------------------------------------------------------- #
def _diff(a: "Image.Image", b: "Image.Image") -> float:
    """Mean absolute difference over RGBA (0..255)."""
    d = ImageChops.difference(a, b)
    return sum(ImageStat.Stat(d).mean) / 4.0


def analyze(doc, size: int = 256) -> Dict[str, object]:
    """Render every frame at `size` and measure what the eye would notice.

    Returns a dict with:
      loop_seam_ratio  diff(last -> first) / median frame-to-frame diff.
                       <= ~2.5 reads as a seamless loop; higher = visible jump.
      max_pop_ratio    largest single-frame change / 90th percentile change.
                       > ~6 = something pops (a hold-cut swap is fine if intended).
      pop_frame        frame where that largest change lands.
      motion           median frame-to-frame diff (0 = nothing moves).
      bbox             union of all visible pixels across frames (canvas px).
      edge_touch       True if anything is drawn in the outer 1 % (clipping risk).
      margin_px        smallest distance from content to the canvas edge.
    """
    _need()
    anim = load(doc)
    total = frame_count(anim)
    w, _ = anim.lottie_animation_get_size()
    scale = w / size
    prev = None
    first = None
    diffs: List[float] = []
    union = None
    for f in range(total):
        im = render(anim, f, size)
        if first is None:
            first = im
        if prev is not None:
            diffs.append(_diff(prev, im))
        bb = im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox()
        if bb:
            union = bb if union is None else (min(union[0], bb[0]), min(union[1], bb[1]),
                                              max(union[2], bb[2]), max(union[3], bb[3]))
        prev = im
    seam = _diff(prev, first) if prev is not None else 0.0
    srt = sorted(diffs) or [0.0]
    med = srt[len(srt) // 2]
    p90 = srt[int(len(srt) * 0.9)]
    base = max(med, 1e-3)
    pop_frame = (diffs.index(max(diffs)) + 1) if diffs else 0
    bbox = tuple(round(v * scale) for v in union) if union else None
    margin = min(bbox[0], bbox[1], w - bbox[2], w - bbox[3]) if bbox else None
    return {
        "frames": total,
        "motion": round(med, 3),
        "loop_seam_ratio": round(seam / base, 2),
        "max_pop_ratio": round(max(diffs) / max(p90, 1e-3), 2) if diffs else 0.0,
        "pop_frame": pop_frame,
        "bbox": bbox,
        "margin_px": margin,
        "edge_touch": bool(margin is not None and margin <= max(2, w * 0.01)),
    }
