"""Size optimisation for Lottie documents (keeps them well under the
64 KB gzipped Telegram limit and fast on low-end phones).

- animated props whose keyframes never change -> static
- consecutive duplicate keyframes inside a hold -> removed
- numbers already rounded at export (3 decimals transforms, 2 for paths)
"""
from __future__ import annotations

import json
from typing import Any


def _same(a, b) -> bool:
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def _simplify_prop(p: dict) -> dict:
    if p.get("a") != 1 or not isinstance(p.get("k"), list):
        return p
    keys = p["k"]
    if not keys or not isinstance(keys[0], dict) or "s" not in keys[0]:
        return p
    vals = [k["s"] for k in keys]
    if all(_same(v, vals[0]) for v in vals[1:]):
        v = vals[0]
        if isinstance(v, list) and len(v) == 1 and isinstance(v[0], dict):
            v = v[0]  # path shape
        elif isinstance(v, list) and len(v) == 1 and isinstance(v[0], (int, float)):
            v = v[0]
        return {"a": 0, "k": v}
    # drop a key whose value equals both neighbours (pure hold, no motion lost)
    out = [keys[0]]
    for k in range(1, len(keys) - 1):
        if _same(keys[k]["s"], out[-1]["s"]) and _same(keys[k]["s"], keys[k + 1]["s"]):
            continue
        out.append(keys[k])
    out.append(keys[-1])
    p = dict(p)
    p["k"] = out
    return p


def _walk(node: Any) -> Any:
    if isinstance(node, dict):
        if "a" in node and "k" in node and len(node) <= 3:
            node = _simplify_prop(node)
            if node.get("a") == 0:
                return node
        return {k: _walk(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_walk(v) for v in node]
    return node


def optimize(doc: dict) -> dict:
    return _walk(doc)
