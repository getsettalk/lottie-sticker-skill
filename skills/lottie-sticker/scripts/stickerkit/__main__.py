"""Command line: python -m stickerkit <command> ...   (run from the skill's scripts/ folder,
or with PYTHONPATH=<skill>/scripts)

  info      FILE                 size, frames, fps, layer / shape / key counts
  validate  FILE [--universal]   Telegram (default) or any-player checks + visual QA
  render    FILE [--out BASE]    contact sheet + GIF (+ --webp, --apng, --onion, --frames DIR)
  convert   FILE --to FMT [-o OUT]   json | tgs | lottie | thumb | html
  optimize  FILE [-o OUT] [--precision N]   smaller JSON/TGS without visible change
  new       NAME [-o DIR]        write a ready-to-edit sticker script from the template
  palette   IMAGE [-n 6]         dominant colours of a reference image (hex + share)
  grid      IMAGE [-o OUT]       reference image on a 512 canvas with a coordinate grid
  compare   FILE IMAGE [--frame N] [-o OUT]   reference | render | overlay sheet

FILE may be .json (Lottie) or .tgs (gzipped Lottie). Exit code 1 if validation fails.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import sys

from . import export, optimize, validate


def _load(path: str) -> dict:
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def _base(path: str, out: str = None) -> str:
    if out:
        return out[:-5] if out.endswith(".json") else out
    b = os.path.splitext(path)[0]
    return b[:-6] if b.endswith(".thumb") else b


def _round(node, n):
    if isinstance(node, float):
        return round(node, n)
    if isinstance(node, list):
        return [_round(v, n) for v in node]
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            # colours and gradient stops need more precision than coordinates
            out[k] = _round(v, max(n, 3)) if k in ("c", "g") else _round(v, n)
        return out
    return node


def cmd_info(a):
    doc = _load(a.file)
    rep = validate.validate(doc, "universal")
    st = rep["stats"]
    print(f"{os.path.basename(a.file)}: {st['w']}x{st['h']}  {st['fps']} fps  {st['frames']} frames "
          f"({st['seconds']} s)")
    print(f"  json {st['json_bytes'] / 1024:.1f} KB   tgs {st['tgs_bytes'] / 1024:.1f} KB")
    for k in ("layers", "shapes", "paths", "vertices", "keyframes"):
        if k in st:
            print(f"  {k:10s} {st[k]}")
    return 0


def cmd_validate(a):
    from . import render
    doc = _load(a.file)
    rep = validate.validate(doc, "universal" if a.universal else "telegram",
                            visual=render.AVAILABLE and not a.no_visual)
    print(validate.format_report(rep, os.path.basename(a.file)))
    if not render.AVAILABLE and not a.no_visual:
        print("  (visual checks skipped: pip install rlottie-python pillow)")
    return 0 if rep["ok"] else 1


def cmd_render(a):
    from . import render
    if not render.AVAILABLE:
        print("rendering needs: pip install rlottie-python pillow", file=sys.stderr)
        return 2
    doc = _load(a.file)
    base = _base(a.file, a.out)
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    print("  wrote", render.contact_sheet(doc, base + ".sheet.png"))
    print("  wrote", render.gif(doc, base + ".preview.gif", size=a.size))
    if a.webp:
        print("  wrote", render.webp(doc, base + ".webp", max_kb=500))
    if getattr(a, "apng", False):
        print("  wrote", render.apng(doc, base + ".apng.png"))
    if a.onion:
        print("  wrote", render.onion_skin(doc, base + ".onion.png"))
    if a.frames:
        files = render.png_frames(doc, a.frames, size=a.size)
        print(f"  wrote {len(files)} frames to {a.frames}")
    return 0


def cmd_convert(a):
    doc = _load(a.file)
    base = _base(a.file, a.out)
    to = a.to
    if to == "json":
        path = base + ".json"
        export.write_json(doc, path)
    elif to == "tgs":
        path = base + ".tgs"
        export.write_tgs(doc, path)
    elif to == "lottie":
        path = base + ".lottie"
        export.write_dotlottie(doc, path)
    elif to == "thumb":
        path = base + ".thumb.tgs"
        export.write_thumb_tgs(doc, path)
    elif to == "html":
        path = base + ".html"
        export.write_html(doc, path)
    else:
        print(f"unknown format {to}", file=sys.stderr)
        return 2
    print("  wrote", path)
    return 0


def cmd_optimize(a):
    doc = _load(a.file)
    before = len(gzip.compress(json.dumps(doc, separators=(",", ":")).encode(), 9))
    doc = optimize.optimize(_round(doc, a.precision))
    out = a.out or a.file
    if out.endswith(".tgs"):
        export.write_tgs(doc, out)
    else:
        export.write_json(doc, out)
    after = len(gzip.compress(json.dumps(doc, separators=(",", ":")).encode(), 9))
    print(f"  {before / 1024:.1f} KB -> {after / 1024:.1f} KB (gzipped)  wrote {out}")
    return 0


def cmd_new(a):
    here = os.path.dirname(os.path.abspath(__file__))
    tpl = os.path.join(here, "..", "..", "templates", "sticker_template.py")
    os.makedirs(a.out, exist_ok=True)
    dst = os.path.join(a.out, f"{a.name}.py")
    if os.path.exists(dst):
        print(f"{dst} already exists", file=sys.stderr)
        return 2
    with open(tpl, encoding="utf-8") as fh:
        text = fh.read().replace("STICKER_NAME", a.name)
    scripts = os.path.abspath(os.path.join(here, ".."))
    text = text.replace("SCRIPTS_DIR", scripts.replace("\\", "/"))
    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("  wrote", dst)
    return 0


def cmd_palette(a):
    from . import refimage
    for hx, share in refimage.palette(a.image, a.n):
        print(f"  {hx}  {share * 100:5.1f} %")
    return 0


def cmd_grid(a):
    from . import refimage
    out = a.out or os.path.splitext(a.image)[0] + ".grid.png"
    print("  wrote", refimage.trace_grid(a.image, out))
    return 0


def cmd_compare(a):
    from . import refimage
    out = a.out or _base(a.file) + ".compare.png"
    print("  wrote", refimage.compare(_load(a.file), a.image, out, a.frame))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="stickerkit", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("info"); p.add_argument("file"); p.set_defaults(fn=cmd_info)
    p = sub.add_parser("validate"); p.add_argument("file")
    p.add_argument("--universal", action="store_true", help="any Lottie player, not Telegram")
    p.add_argument("--no-visual", action="store_true", help="skip rendered checks")
    p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("render"); p.add_argument("file"); p.add_argument("--out")
    p.add_argument("--size", type=int, default=256)
    p.add_argument("--webp", action="store_true"); p.add_argument("--onion", action="store_true")
    p.add_argument("--apng", action="store_true", help="320 px animated PNG (Discord stickers)")
    p.add_argument("--frames", metavar="DIR")
    p.set_defaults(fn=cmd_render)
    p = sub.add_parser("convert"); p.add_argument("file")
    p.add_argument("--to", required=True, choices=["json", "tgs", "lottie", "thumb", "html"])
    p.add_argument("-o", "--out"); p.set_defaults(fn=cmd_convert)
    p = sub.add_parser("optimize"); p.add_argument("file"); p.add_argument("-o", "--out")
    p.add_argument("--precision", type=int, default=2); p.set_defaults(fn=cmd_optimize)
    p = sub.add_parser("new"); p.add_argument("name"); p.add_argument("-o", "--out", default=".")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("palette"); p.add_argument("image"); p.add_argument("-n", type=int, default=6)
    p.set_defaults(fn=cmd_palette)
    p = sub.add_parser("grid"); p.add_argument("image"); p.add_argument("-o", "--out")
    p.set_defaults(fn=cmd_grid)
    p = sub.add_parser("compare"); p.add_argument("file"); p.add_argument("image")
    p.add_argument("--frame", type=int, default=0); p.add_argument("-o", "--out")
    p.set_defaults(fn=cmd_compare)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
