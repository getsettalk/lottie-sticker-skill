"""Writers: Lottie JSON, Telegram .tgs, dotLottie, 100 px set thumbnail, previews.

All writers take either a Sticker or an already-built Lottie dict.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import zipfile
from typing import Dict, Sequence, Union

from . import optimize as _opt
from . import validate as _val

DocLike = Union[dict, "object"]


def _doc(sticker_or_doc, tgs=False) -> dict:
    if isinstance(sticker_or_doc, dict):
        doc = json.loads(json.dumps(sticker_or_doc))
        if tgs:
            doc["tgs"] = 1
        else:
            doc.pop("tgs", None)
        return doc
    return sticker_or_doc.to_lottie(tgs=tgs)


def dumps(doc: dict) -> str:
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False)


def tgs_bytes(doc: dict) -> bytes:
    """gzip(JSON) with a fixed mtime so identical stickers give identical files."""
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=9, mtime=0) as gz:
        gz.write(dumps(doc).encode("utf-8"))
    return buf.getvalue()


def write_json(sticker, path: str) -> str:
    doc = _opt.optimize(_doc(sticker))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(dumps(doc))
    return path


def write_tgs(sticker, path: str) -> str:
    doc = _opt.optimize(_doc(sticker, tgs=True))
    with open(path, "wb") as fh:
        fh.write(tgs_bytes(doc))
    return path


def thumb_doc(doc: dict, size: int = 100) -> dict:
    """Rescale a 512 sticker to a 100 x 100 canvas - the animated sticker-SET
    THUMBNAIL format (Telegram: 100x100 TGS, <= 32 KB). Uses a null parent
    layer, so no geometry is touched and it stays crisp.
    Note: animated custom emoji are NOT this - they are normal 512 x 512 TGS."""
    out = json.loads(json.dumps(doc))
    src = out["w"]
    k = round(100.0 * size / src, 4)
    ind = max([l.get("ind", 0) for l in out["layers"]] + [0]) + 1
    for l in out["layers"]:
        if "parent" not in l:
            l["parent"] = ind
    out["layers"].append({
        "ddd": 0, "ind": ind, "ty": 3, "nm": "thumb scale", "sr": 1,
        "ks": {"o": {"a": 0, "k": 0}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [0, 0, 0]},
               "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [k, k, 100]}},
        "ao": 0, "ip": out["ip"], "op": out["op"], "st": 0, "bm": 0,
    })
    out["w"] = out["h"] = size
    return out


def write_thumb_tgs(sticker, path: str) -> str:
    doc = thumb_doc(_opt.optimize(_doc(sticker, tgs=True)))
    with open(path, "wb") as fh:
        fh.write(tgs_bytes(doc))
    return path


def write_dotlottie(sticker, path: str, name: str = None) -> str:
    """dotLottie (.lottie) = zip with manifest + animation JSON."""
    doc = _opt.optimize(_doc(sticker))
    anim_id = (name or doc.get("nm") or "sticker").replace(" ", "_")
    manifest = {
        "version": "1", "generator": "stickerkit",
        "animations": [{"id": anim_id, "loop": True, "autoplay": True, "speed": 1}],
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest))
        z.writestr(f"animations/{anim_id}.json", dumps(doc))
    return path


HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>{name} - stickerkit preview</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/lottie-web/5.12.2/lottie.min.js"></script>
<style>
 body{{font:14px system-ui,sans-serif;margin:24px;background:#f4f4f7;color:#222}}
 .row{{display:flex;gap:18px;flex-wrap:wrap;align-items:flex-end}}
 .box{{border-radius:18px;display:flex;align-items:center;justify-content:center}}
 .light{{background:#fff}} .dark{{background:#18212d}}
 .chk{{background:repeating-conic-gradient(#e8e8ec 0 25%,#fff 0 50%) 0 0/24px 24px}}
 .lab{{font-size:12px;color:#667;margin-top:6px}}
 input[type=range]{{width:512px}}
</style></head><body>
<h3>{name}</h3>
<div class="row">
 <div><div id="big" class="box chk" style="width:512px;height:512px"></div><div class="lab">512 px (canvas)</div></div>
 <div><div id="m1" class="box light" style="width:160px;height:160px"></div><div class="lab">chat, light</div>
      <div id="m2" class="box dark" style="width:160px;height:160px;margin-top:12px"></div><div class="lab">chat, dark</div>
      <div id="m3" class="box light" style="width:40px;height:40px;margin-top:12px"></div><div class="lab">40 px</div></div>
</div>
<p><button id="pp">Pause</button> frame <input id="sc" type="range" min="0" max="{last}" value="0"> <span id="fn">0</span></p>
<script>
const data = {data};
const mk = (id,r) => lottie.loadAnimation({{container:document.getElementById(id),renderer:r,loop:true,autoplay:true,animationData:JSON.parse(JSON.stringify(data))}});
const big = mk('big','svg'); mk('m1','svg'); mk('m2','canvas'); mk('m3','svg');
const sc=document.getElementById('sc'), fn=document.getElementById('fn'), pp=document.getElementById('pp');
big.addEventListener('enterFrame',()=>{{ if(!big.isPaused){{ sc.value=Math.floor(big.currentFrame); fn.textContent=sc.value; }} }});
sc.oninput=()=>{{ big.goToAndStop(+sc.value,true); fn.textContent=sc.value; pp.textContent='Play'; }};
pp.onclick=()=>{{ if(big.isPaused){{big.play();pp.textContent='Pause';}} else {{big.pause();pp.textContent='Play';}} }};
</script></body></html>
"""


def write_html(sticker, path: str) -> str:
    """Self-contained browser preview (lottie-web from CDN): 512 px on a
    checkerboard, chat sizes on light / dark, frame scrubber."""
    doc = _opt.optimize(_doc(sticker))
    html = HTML.format(name=doc.get("nm", "sticker"), data=dumps(doc), last=int(doc["op"]) - 1)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return path


def save(sticker, out_base: str, formats: Sequence[str] = ("json", "tgs"), check: bool = True,
         preview: bool = True, quiet: bool = False) -> Dict[str, str]:
    """Write the requested formats; optionally validate and render previews."""
    from . import render as _render

    folder = os.path.dirname(os.path.abspath(out_base))
    os.makedirs(folder, exist_ok=True)
    out: Dict[str, str] = {}
    fmts = list(formats)
    raster = {"gif", "webp", "apng", "sheet", "onion"}
    if not _render.AVAILABLE and raster & set(fmts):
        skipped = [f for f in fmts if f in raster]
        fmts = [f for f in fmts if f not in raster]
        if not quiet:
            print(f"  note: skipped {', '.join(skipped)} (no renderer) - pip install rlottie-python pillow; "
                  "open the .html preview instead")
    if preview and _render.AVAILABLE:
        for extra in ("sheet", "gif"):
            if extra not in fmts:
                fmts.append(extra)
    doc = _opt.optimize(_doc(sticker))
    for f in fmts:
        if f == "json":
            out[f] = write_json(sticker, out_base + ".json")
        elif f == "tgs":
            out[f] = write_tgs(sticker, out_base + ".tgs")
        elif f == "lottie":
            out[f] = write_dotlottie(sticker, out_base + ".lottie")
        elif f == "thumb":
            out[f] = write_thumb_tgs(sticker, out_base + ".thumb.tgs")
        elif f == "html":
            out[f] = write_html(sticker, out_base + ".html")
        elif f == "gif":
            out[f] = _render.gif(doc, out_base + ".preview.gif")
        elif f == "apng":
            out[f] = _render.apng(doc, out_base + ".apng.png")
        elif f == "webp":
            out[f] = _render.webp(doc, out_base + ".webp", max_kb=500)
        elif f == "sheet":
            out[f] = _render.contact_sheet(doc, out_base + ".sheet.png",
                                           backgrounds=getattr(sticker, "backgrounds", None))
        elif f == "onion":
            out[f] = _render.onion_skin(doc, out_base + ".onion.png")
        else:
            raise ValueError(f"unknown format {f!r}")
    if check:
        report = _val.validate(doc, visual=_render.AVAILABLE, allow_edges=tuple(getattr(sticker, "crop", ())))
        if not quiet:
            print(_val.format_report(report, name=os.path.basename(out_base)))
        out["_report"] = report  # type: ignore
    if not quiet:
        for k, v in out.items():
            if not k.startswith("_"):
                print(f"  wrote {k:6s} {v}")
    return out
