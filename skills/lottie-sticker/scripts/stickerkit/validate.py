"""Validator: Telegram rules, cross-player safety and animation-quality lint.

Severity:
  error    the file will be rejected (Telegram) or render wrong somewhere
  warning  works, but risky on some player or noticeably lower quality
  info     facts worth knowing (size, duration, counts)

Usage:
  from stickerkit.validate import validate, format_report
  report = validate(doc)                 # doc = Lottie dict
  report = validate(doc, visual=True)    # + rlottie render checks
"""
from __future__ import annotations

import gzip
import json
import math
from typing import Any, Dict, List, Sequence

# Telegram animated sticker limits (core.telegram.org/stickers)
TG = {
    "size": 512,
    "fps": 60,
    "max_frames": 180,          # 3 seconds at 60 fps
    "max_tgs_bytes": 64 * 1024,
}

# Lottie features Telegram's sticker pipeline / rlottie do not accept, or that
# break on one of the major players. key -> (severity, message)
LAYER_TYPES = {0: "precomp", 1: "solid", 2: "image", 3: "null", 4: "shape", 5: "text",
               6: "audio", 13: "camera"}


class Report(dict):
    pass


def _add(rep, sev, code, msg):
    rep["issues"].append({"severity": sev, "code": code, "message": msg})


def _walk(node, fn, path="$"):
    fn(node, path)
    if isinstance(node, dict):
        for k, v in node.items():
            _walk(v, fn, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, fn, f"{path}[{i}]")


def validate(doc: Dict[str, Any], profile: str = "telegram", visual: bool = False,
             allow_edges: Sequence[str] = ()) -> Report:
    """profile: 'telegram' (strict, default) or 'universal' (any Lottie player).
    allow_edges: canvas edges the art is meant to be cut by ("left", "right",
    "top", "bottom" - a peek or a bust shot); margins are measured on the others."""
    rep = Report(issues=[], stats={}, profile=profile)
    strict = profile == "telegram"
    sev_tg = "error" if strict else "warning"

    # ---- canvas / timing ---------------------------------------------------
    w, h, fr = doc.get("w"), doc.get("h"), doc.get("fr")
    ip, op = doc.get("ip", 0), doc.get("op", 0)
    frames = op - ip
    rep["stats"].update({"w": w, "h": h, "fps": fr, "frames": frames,
                         "seconds": round(frames / fr, 3) if fr else None})
    thumb = (w, h) == (100, 100)
    if strict:
        if thumb:
            _add(rep, "info", "thumbnail", "100x100 = sticker-set thumbnail (limit 32 KB); "
                 "stickers and animated custom emoji must be 512x512")
        elif (w, h) != (TG["size"], TG["size"]):
            _add(rep, "error", "canvas", f"canvas must be 512x512 for Telegram, got {w}x{h}")
        if fr == 30:
            _add(rep, "warning", "fps", "Telegram's sticker docs ask for 60 fps (30 is accepted by "
                 "the old exporter and the import page, but looks choppier)")
        elif fr != TG["fps"]:
            _add(rep, "error", "fps", f"Telegram stickers must be 60 fps, got {fr}")
        if frames > TG["max_frames"]:
            _add(rep, "error", "duration", f"max 3 s (180 frames at 60 fps), got {frames} frames")
    if ip != 0:
        _add(rep, "warning", "ip", "animation should start at frame 0")
    if frames <= 0:
        _add(rep, "error", "op", "op must be greater than ip")
    if doc.get("ddd"):
        _add(rep, sev_tg, "3d", "3-D layers are not supported (ddd must be 0)")

    # ---- size --------------------------------------------------------------
    raw = json.dumps(doc, separators=(",", ":")).encode()
    gz = len(gzip.compress(raw, 9))
    rep["stats"].update({"json_bytes": len(raw), "tgs_bytes": gz})
    limit = 32 * 1024 if thumb else TG["max_tgs_bytes"]
    if gz > limit:
        _add(rep, sev_tg, "filesize", f".tgs is {gz/1024:.1f} KB, limit {limit // 1024} KB - "
             "simplify paths / keys")
    elif gz > limit * 0.8:
        _add(rep, "warning", "filesize", f".tgs is {gz/1024:.1f} KB, close to the {limit // 1024} KB limit")

    # ---- assets / layers ---------------------------------------------------
    for a in doc.get("assets", []):
        if "p" in a and "layers" not in a:
            _add(rep, sev_tg, "image-asset", f"embedded image asset {a.get('id')} (vectors only)")
    counts = {"layers": 0, "shapes": 0, "keyframes": 0, "paths": 0, "vertices": 0}

    def layer_checks(layers, where):
        for l in layers:
            counts["layers"] += 1
            ty = l.get("ty")
            name = l.get("nm", "?")
            if ty in (1, 2, 5, 6, 9, 13):
                sev = sev_tg if ty in (1, 2, 5, 9, 13) else "warning"
                _add(rep, sev, "layer-type",
                     f"{where} layer '{name}' is a {LAYER_TYPES.get(ty, ty)} layer (not allowed)")
            if l.get("ddd"):
                _add(rep, sev_tg, "3d", f"layer '{name}' is 3-D")
            if l.get("ef"):
                _add(rep, sev_tg, "effects", f"layer '{name}' uses After Effects effects")
            if l.get("tm"):
                _add(rep, sev_tg, "time-remap", f"layer '{name}' uses time remapping")
            if l.get("sr", 1) != 1:
                _add(rep, sev_tg, "time-stretch", f"layer '{name}' uses time stretching (sr != 1)")
            if l.get("ao") == 1:
                _add(rep, sev_tg, "auto-orient", f"layer '{name}' is auto-oriented")
            if l.get("hasMask") or l.get("masksProperties"):
                _add(rep, sev_tg, "mask", f"layer '{name}' uses masks (Telegram forbids masks; draw the shape instead)")
            if l.get("tt"):
                _add(rep, "warning", "matte",
                     f"layer '{name}' uses a track matte (not on Telegram's forbidden list, but costly "
                     "and luma mattes fail on Android/iOS; prefer plain shapes)")
            if "ks" not in l:
                _add(rep, "error", "no-transform", f"layer '{name}' has no 'ks' (rlottie drops it)")
            if l.get("bm", 0) not in (0, None):
                _add(rep, "warning", "blend", f"layer '{name}' uses blend mode {l.get('bm')} (ignored by rlottie)")
            if ty == 0 and "refId" in l:
                for a in doc.get("assets", []):
                    if a.get("id") == l["refId"] and "layers" in a:
                        layer_checks(a["layers"], f"precomp {a['id']}:")

    layer_checks(doc.get("layers", []), "")

    # ---- deep scan ---------------------------------------------------------
    def scan(node, path):
        if isinstance(node, dict):
            if "x" in node and isinstance(node.get("x"), str):
                _add(rep, sev_tg, "expression", f"expression at {path} (not supported)")
            ty = node.get("ty")
            if ty == "gr":
                its = node.get("it", [])
                if its and its[-1].get("ty") != "tr":
                    _add(rep, "error", "group-transform", f"group '{node.get('nm')}' must end with its transform")
            if ty in ("sh", "el", "rc", "sr"):
                counts["shapes"] += 1
            if ty == "sh":
                counts["paths"] += 1
                ks = node.get("ks", {})
                k = ks.get("k")
                if isinstance(k, dict):
                    counts["vertices"] += len(k.get("v", []))
                elif isinstance(k, list):
                    nv = {len(kf["s"][0]["v"]) for kf in k if isinstance(kf, dict) and "s" in kf}
                    if len(nv) > 1:
                        _add(rep, "error", "morph", f"path morph with different vertex counts at {path}")
            if ty == "mm":
                _add(rep, sev_tg, "merge-paths", "merge paths are forbidden by Telegram and unsupported "
                     "by rlottie / lottie-web / iOS - use a compound path with fill_rule='evenodd'")
            if ty == "rp":
                _add(rep, sev_tg, "repeater", "repeaters are forbidden by Telegram - duplicate the shapes")
            if ty == "sr":
                _add(rep, sev_tg, "star-shape", "star shapes are forbidden by Telegram - use star_path()")
            if ty == "gs":
                _add(rep, sev_tg, "gradient-stroke", "gradient strokes are forbidden by Telegram")
            if ty in ("op", "zz", "pb", "tw", "rd"):
                _add(rep, "warning", "modifier",
                     f"shape modifier '{ty}' is ignored by rlottie or other players - bake it into the path")
            if ty == "tr":
                for key in ("sk",):
                    v = node.get(key)
                    if isinstance(v, dict) and (v.get("a") == 1 or v.get("k", 0) not in (0, 0.0)):
                        _add(rep, "warning", "skew", f"skew at {path} is ignored by rlottie/tlottie "
                             "(Telegram) - use scale + rotation or a path morph")
            if ty == "gf" and node.get("t", 1) == 1:
                s_, e_ = node.get("s", {}), node.get("e", {})
                if s_.get("a") == 0 and e_.get("a") == 0:
                    if abs(s_["k"][0] - e_["k"][0]) < 0.25:
                        _add(rep, "error", "vertical-gradient",
                             f"perfectly vertical linear gradient at {path}: rlottie draws nothing - "
                             "offset the end point x by 0.5 px")
            if node.get("a") == 1 and isinstance(node.get("k"), list):
                keys = node["k"]
                counts["keyframes"] += len(keys)
                ts = [kf.get("t", 0) for kf in keys if isinstance(kf, dict)]
                if ts != sorted(ts):
                    _add(rep, "error", "key-order", f"keyframes out of order at {path}")
                for kf in keys[:-1]:
                    if isinstance(kf, dict) and not kf.get("h") and ("i" not in kf or "o" not in kf):
                        _add(rep, "error", "key-easing",
                             f"keyframe at {path} t={kf.get('t')} has no i/o easing: rlottie treats it "
                             "as the last key and drops the rest")
                        break
        elif isinstance(node, float):
            if math.isnan(node) or math.isinf(node):
                _add(rep, "error", "nan", f"NaN/Inf number at {path}")

    _walk(doc.get("layers", []), scan, "$.layers")
    _walk(doc.get("assets", []), scan, "$.assets")
    rep["stats"].update(counts)
    if counts["keyframes"] == 0:
        _add(rep, "warning", "static", "no keyframes: this is a still image, not an animation")
    if counts["vertices"] > 2500:
        _add(rep, "warning", "vertices", f"{counts['vertices']} path vertices - heavy for low-end phones")

    # ---- visual checks (rlottie) -------------------------------------------
    if visual:
        try:
            from . import render as _render
            if _render.AVAILABLE:
                a = _render.analyze(doc)
                if allow_edges and a.get("bbox"):
                    W, H = doc.get("w", 512), doc.get("h", 512)
                    x0, y0, x1, y1 = a["bbox"]
                    dist = {"left": x0, "top": y0, "right": W - x1, "bottom": H - y1}
                    rest = [v for k, v in dist.items() if k not in set(allow_edges)]
                    a["margin_px"] = min(rest) if rest else None
                    a["edge_touch"] = bool(rest and min(rest) <= max(2, W * 0.01))
                    a["crop"] = sorted(set(allow_edges))
                rep["visual"] = a
                if a["motion"] < 0.05:
                    _add(rep, "warning", "no-motion", "almost nothing moves between frames")
                if a["loop_seam_ratio"] > 2.5:
                    _add(rep, "warning", "loop-seam",
                         f"last->first frame jump is {a['loop_seam_ratio']}x a normal frame step "
                         "- make the final pose equal the first pose")
                if a["max_pop_ratio"] > 9:
                    _add(rep, "info", "pop",
                         f"frame {a['pop_frame']} changes {a['max_pop_ratio']}x more than a busy frame - "
                         "fine for an intended swap (expression cut), otherwise a glitch")
                if a["edge_touch"]:
                    _add(rep, "warning", "clipping", f"content touches the canvas edge (bbox {a['bbox']})")
                elif a["margin_px"] is not None and a["margin_px"] < 12:
                    _add(rep, "info", "margin", f"only {a['margin_px']} px margin to the edge")
        except Exception as e:  # never let QA crash an export
            _add(rep, "warning", "render-failed", f"renderer could not draw the file: {e}")

    rep["ok"] = not any(i["severity"] == "error" for i in rep["issues"])
    return rep


def format_report(rep: Report, name: str = "sticker") -> str:
    st = rep["stats"]
    lines = [
        f"[{'PASS' if rep['ok'] else 'FAIL'}] {name}  ({rep['profile']})  "
        f"{st.get('w')}x{st.get('h')} {st.get('fps')}fps {st.get('frames')}f "
        f"({st.get('seconds')} s)  tgs {st.get('tgs_bytes', 0)/1024:.1f} KB  "
        f"shapes {st.get('shapes')}  keys {st.get('keyframes')}",
    ]
    v = rep.get("visual")
    if v:
        lines.append(f"  visual: motion {v['motion']}  loop-seam x{v['loop_seam_ratio']}  "
                     f"max-pop x{v['max_pop_ratio']} @f{v.get('pop_frame')}  bbox {v['bbox']}  "
                     f"margin {v['margin_px']} px")
    for i in rep["issues"]:
        lines.append(f"  {i['severity'].upper():7s} {i['code']}: {i['message']}")
    return "\n".join(lines)
