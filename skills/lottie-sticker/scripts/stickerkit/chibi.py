"""Chibi characters: a pro kawaii character in one line, rigged and ready to act.

    from stickerkit import Sticker, chibi
    s = Sticker("hi", seconds=2)
    bear = chibi.Character(s, "polar", ground=(256, 468), size=300)
    bear.wave(0, s.end)                    # whole sticker in one call
    s.save("out/hi")

Species: bear, polar, cat, bunny, dog, panda, fox, pig, mouse, chick, blob, frog
(colours overridable). Body: "stand" | "sit" | "head" (head-only sticker).

The rig (all Groups, pivots at the real joints):
    root      travel (moves, jumps)            pivot = ground point
    squash    squash & stretch                 pivot = ground point
    body      breathing                        pivot = bottom of body
    head      tilt / nod / shake               pivot = neck
    ear_l / ear_r, tail, foot_l / foot_r
    arm_l / arm_r                              pivot = shoulder (rotate = pose)
    face      kawaii.Face (expressions, blink, look)
    head_fx   effects that ride on the head (tears, blush, sweat)
    fx        effects that follow the character (hearts, Zzz, marks)
Anchors: ch.at("eye_l"), "eye_r", "mouth", "cheek_l", "cheek_r", "head_top",
"forehead", "head_side_l/r", "hand_l/r", "chest", "ground", "above".

Arms are posed by OUTWARD angle: 0 = hanging down, 90 = straight out to the
side, 180 = straight up, >180 = up and across towards the face, <0 = across
the body. POSES has the named ones (rest, wave, yay, cheeks, cover, hug,
think, point, shrug, fists, hold, clap...).
"""
from __future__ import annotations

import math
from typing import Dict, Optional, Sequence, Tuple, Union  # noqa

from . import kawaii, motion, particles, parts
from .color import multiply, shade, tint
from .core import Group, Prop, Sticker, Stroke
from .geometry import Path, drop_path, ellipse_path, smooth_path
from .ink import brush, brush_path, mochi_path, rounded_polygon_path, squircle_path, toon

Point = Tuple[float, float]
LINE = kawaii.LINE

SPECIES: Dict[str, dict] = {
    "bear":  dict(fill="#C98D5E", inner="#F4B7A4", ears="round", tail="nub"),
    "polar": dict(fill="#FFFFFF", inner="#FFC6D2", ears="round", tail="nub"),
    "cat":   dict(fill="#F7E8D6", inner="#FFC2CC", ears="cat", tail="long", marks="#E6BE94"),
    "bunny": dict(fill="#FFFFFF", inner="#FFBDCB", ears="long", tail="puff"),
    "dog":   dict(fill="#F6DDB4", inner="#B9834F", ears="floppy", tail="wag", nose=True),
    "panda": dict(fill="#FFFFFF", inner="#3D3437", ears="round", tail="nub", dark="#3D3437"),
    "fox":   dict(fill="#FF9F55", inner="#FFF3E4", ears="fox", tail="bushy", light="#FFF6EB"),
    "pig":   dict(fill="#FFC9D3", inner="#F39AB0", ears="pig", tail="curl", snout=True),
    "mouse": dict(fill="#D3CFDD", inner="#FFBACA", ears="mouse", tail="thin"),
    "chick": dict(fill="#FFE36E", inner="#FFB347", ears=None, tail=None, tuft=True, beak=True,
                  wings=True),
    "blob":  dict(fill="#A4E8CF", inner="#FFB8C8", ears=None, tail=None),
    "frog":  dict(fill="#9EDC8C", inner="#FFB8C8", ears="frog", tail=None),
    # chibi humans: hair = short | spiky | long | bob | bun ; outfit = shirt colour
    "boy":   dict(human=True, fill="#FFE3D0", inner="#F6B5A6", ears="human", tail=None, hair="short",
                  hair_color="#3B2A24", outfit="#7DB4F2", shoes="#5B4A44", iris="#6B4A3A"),
    "girl":  dict(human=True, fill="#FFE3D0", inner="#F6B5A6", ears="human", tail=None, hair="long",
                  hair_color="#6B4130", outfit="#FF9EB6", shoes="#8A5A4A", iris="#8A5236"),
    # age="baby": tiny body, big eyes, a curl of hair; age="adult": taller torso, legs when standing
    "baby":  dict(human=True, age="baby", fill="#FFE3D0", inner="#F6B5A6", ears="human", tail=None, hair="tuft",
                  hair_color="#6B4130", outfit="#FFE08A", shoes="#FFE08A", iris="#6B4A3A"),
    "man":   dict(human=True, age="adult", fill="#F2C7A0", inner="#E29C84", ears="human", tail=None, hair="side",
                  hair_color="#2E2424", outfit="#7DB4F2", pants="#4A4E69", shoes="#5B4A44", iris="#5A3A2A"),
    "woman": dict(human=True, age="adult", fill="#F2C7A0", inner="#E29C84", ears="human", tail=None, hair="long",
                  hair_color="#2E2424", outfit="#FF9EB6", pants="#4A4E69", shoes="#8A5A4A", iris="#5A3A2A",
                  dress=True),
    # robot: squircle metal head with a face screen, antenna (ch.antenna), bolt ears, chest light
    "robot": dict(robot=True, fill="#D6DEEC", inner="#8FA3C2", ears="bolt", tail=None, screen="#BFE6FF",
                  led="#FF6F91", shoes="#8FA3C2"),
}

# skin tones for humans: Character(..., "boy", fill=SKIN["wheat"])
SKIN = {"fair": "#FFE3D0", "light": "#F8D5B8", "wheat": "#F2C7A0", "tan": "#DDA77E", "brown": "#B87D55",
        "deep": "#8A5A3C"}

HUMAN_EYES = {"dot": "sparkle", "wide": "sparkle", "bead": "dot", "teary": "teary"}

# outward arm angles (left, right) + arm length factors
POSES: Dict[str, Tuple[float, float, float, float]] = {
    "rest":   (12, 12, 1.0, 1.0),
    "down":   (4, 4, 1.0, 1.0),
    "wave":   (12, 135, 1.0, 1.0),
    "hi":     (12, 160, 1.0, 1.05),
    "yay":    (122, 122, 1.0, 1.0),
    "up":     (150, 150, 1.05, 1.05),
    "cheeks": (176, 176, 0.86, 0.86),
    "cover":  (190, 190, 1.45, 1.45),
    "hug":    (-28, -28, 1.0, 1.0),
    "hold":   (-42, -42, 0.95, 0.95),
    "clap":   (-58, -58, 0.95, 0.95),
    "think":  (12, 232, 1.0, 1.12),
    "point":  (12, 98, 1.0, 1.1),
    "shrug":  (68, 68, 0.9, 0.9),
    "fists":  (32, 32, 0.9, 0.9),
    "open":   (55, 55, 1.0, 1.0),
    "heart":  (205, 205, 1.3, 1.3),
    "mouth":  (212, 212, 0.84, 0.84),      # both paws over the mouth (oops, giggle)
}


class Character:
    """A rigged chibi animal. See the module docstring for the rig and anchors."""

    def __init__(self, parent: Group, kind: str = "bear", ground: Point = (256, 470), size: float = 300,
                 body: str = "stand", expression: str = "neutral", color=None, inner=None,
                 line=LINE, shade_color=None, gloss: bool = False, name: Optional[str] = None,
                 arms: str = "noodle", weight: float = 1.0, **spec):
        if kind not in SPECIES:
            raise ValueError(f"unknown kind {kind!r}; one of {list(SPECIES)}")
        sp = dict(SPECIES[kind])
        sp.update(spec)
        self.kind, self.sp = kind, sp
        self.parent = parent
        self.sticker = parent if isinstance(parent, Sticker) else Sticker._last
        self.arm_style = "mitten" if sp.get("wings") else arms     # "mitten" | "noodle"
        self._noodles: Dict[str, dict] = {}
        self.fill = color or sp["fill"]
        self.inner = inner or sp.get("inner", "#FFC6D2")
        self.line = line
        self.shade = shade_color or ("#EDE6F2" if self.fill.upper() in ("#FFFFFF", "#FFF") else
                                     multiply(self.fill))
        self.S = S = float(size)
        self.body_kind = body
        gx, gy = self.ground = ground
        self.lw_head = (S * 0.017 * weight, S * 0.034 * weight)
        self.lw_limb = (S * 0.015 * weight, S * 0.03 * weight)
        name = name or kind

        # ---- layout --------------------------------------------------------- #
        human = bool(sp.get("human"))
        self.human = human
        robot = bool(sp.get("robot"))
        self.robot = robot
        age = sp.get("age", "kid") if human else None
        self.age = age
        self.legs = S * 0.56 if (age == "adult" and body == "stand") else 0.0
        hw, hh = S, S * (0.9 if human else 0.84 if robot else 0.82)
        if body == "head":
            Bw = Bh = 0.0
            head_bottom = gy - S * 0.02
            by = gy
        else:
            Bw, Bh = (S * 0.64, S * 0.46) if body == "stand" else (S * 0.74, S * 0.4)
            if human:
                Bw, Bh = {"adult": (S * 0.64, S * 0.92), "baby": (S * 0.52, S * 0.36)}.get(age, (S * 0.5, S * 0.46))
            elif robot:
                Bw, Bh = S * 0.62, S * 0.48
            body_bottom = gy - S * 0.035 - self.legs
            by = body_bottom - Bh / 2
            head_bottom = by - Bh / 2 + S * 0.16
        hx, hy = gx, head_bottom - hh / 2
        self.hx, self.hy, self.head_bottom = hx, hy, head_bottom
        self.Bw, self.Bh, self.by = Bw, Bh, by
        face_c = (hx, hy + S * (0.12 if human else 0.05 if robot else 0.07))

        # ---- rig ------------------------------------------------------------- #
        self.root = parent.group(name, ground)
        self.shadow = parts.shadow(self.root, (gx, gy - S * 0.005), S * (0.62 if body != "head" else 0.7),
                                   S * 0.07, strength=0.16)
        self.squash = self.root.group("squash", ground)
        self.tail = None
        self.tail_shape = None
        if body != "head" and sp.get("tail"):
            self._tail(sp["tail"])
        neck = (hx, head_bottom - S * 0.04)
        self.head_back = self.squash.group("head_back", neck)     # behind the body, moves with the head
        self.body = self.squash.group("body", (gx, by + Bh / 2))
        self.foot_l = self.foot_r = None
        if body != "head":
            self._body()
            self._feet()
        self.head = self.squash.group("head", neck)
        self.head.tf = self.head_back.tf                            # one transform for both
        self.ear_l = self.ear_r = None
        self._ears_back()
        self.head_shape = (mochi_path(hx, hy, hw, hh, bottom=0.0, flat=0.02, n=2.0, points=24) if human else
                           squircle_path(hx, hy, hw, hh, n=3.4, points=24) if robot else
                           mochi_path(hx, hy, hw, hh, bottom=0.04, flat=0.1, n=2.08, points=24))
        if human:
            self._hair_back()
        toon(self.head, self.head_shape, self.fill, line, self.lw_head, shade=S * 0.07,
             shade_color=self.shade, gloss=gloss, name="skull")
        self._markings(face_c)
        mouth_dy = S * (0.2 if sp.get("snout") else 0.12 if sp.get("nose") else 0.13 if human
                        else 0.125 if sp.get("button_nose") else 0.1)
        hkw = dict(eye_size=S * 0.16, spacing=S * 0.42, cheek_dy=S * 0.1, mouth_w=S * 0.11,
                   eye_map=HUMAN_EYES, iris=sp.get("iris", "#7A4E3A")) if human else {}
        if age == "adult":
            hkw.update(eye_size=S * 0.13, spacing=S * 0.44, mouth_w=S * 0.1)
        elif age == "baby":
            hkw.update(eye_size=S * 0.175, spacing=S * 0.44, cheek_dy=S * 0.11)
        elif robot:
            hkw = dict(eye_size=S * 0.14, spacing=S * 0.4, cheek_dy=S * 0.09, mouth_w=S * 0.1)
        for key in ("eye_color", "blush"):          # brand colours for the face
            if sp.get(key):
                hkw[key] = sp[key]
        self.face = kawaii.Face(self.head, face_c, S, line=line, mouth_dy=mouth_dy,
                                mouth_fn=kawaii.beak_mouth(sp.get("inner", "#FFB347")) if sp.get("beak") else None,
                                **hkw)
        self.face.add(expression)
        self._ears_front()
        if human:
            self._hair_front()
        self._extras(face_c, mouth_dy)
        self.head_fx = self.head.group("head_fx", (hx, hy))
        self.arm_l = self.arm_r = None
        if body != "head":
            self._arms()
        self.top = self._top()
        self.fx = self.root.group("fx", (hx, hy))
        self._anchors(face_c, mouth_dy)

    # ------------------------------------------------------------------------ #
    #  construction
    # ------------------------------------------------------------------------ #
    def _toon(self, parent, path, fill=None, name="part", pivot=None, shade_depth=None, weight=None):
        return toon(parent, path, fill or self.fill, self.line, weight or self.lw_limb,
                    shade=shade_depth, shade_color=self.shade if (fill is None or fill == self.fill) else
                    multiply(fill), name=name, pivot=pivot)

    def _body(self):
        S, gx = self.S, self.ground[0]
        if self.robot:
            p = squircle_path(gx, self.by, self.Bw, self.Bh, n=3.0, points=20)
        else:
            p = mochi_path(gx, self.by, self.Bw, self.Bh, bottom=0.16 if not self.human else 0.3, flat=0.3, n=2.2,
                           points=20)
        if self.sp.get("dress") and self.legs:          # kurti / dress flaring over the legs
            bot = self.by + self.Bh / 2
            top = self.by
            skirt = rounded_polygon_path([(gx - self.Bw * 0.42, top), (gx + self.Bw * 0.42, top),
                                          (gx + self.Bw * 0.62, bot + self.legs * 0.5),
                                          (gx - self.Bw * 0.62, bot + self.legs * 0.5)], S * 0.06)
            self._toon(self.body, skirt, self.sp.get("outfit"), name="skirt", shade_depth=S * 0.05,
                       weight=self.lw_head)
            brush(self.body, [(gx - self.Bw * 0.55, bot + self.legs * 0.38), (gx + self.Bw * 0.55, bot + self.legs * 0.38)],
                  tint(self.sp.get("outfit"), 0.5), S * 0.03, (0.2, 0.2), name="hem")
        self._toon(self.body, p, self.sp.get("outfit"), name="torso", shade_depth=S * 0.06, weight=self.lw_head)
        if self.robot:                                  # chest panel + light
            self.body.rect((gx, self.by + self.Bh * 0.05), (self.Bw * 0.5, self.Bh * 0.42), S * 0.04,
                           fill=tint(self.inner, 0.35), name="panel")
            toon(self.body, ellipse_path(gx, self.by + self.Bh * 0.05, S * 0.055, S * 0.055), self.sp.get("led"),
                 self.line, self.lw_limb, name="light")
            for k in (-1, 1):
                self.body.ellipse((gx + k * self.Bw * 0.14, self.by + self.Bh * 0.05), (S * 0.03, S * 0.03),
                                  fill=self.line, name="button")
        if self.age == "adult" and not self.sp.get("dress") and self.legs:   # belt
            yb = self.by + self.Bh / 2 - S * 0.06
            brush(self.body, [(gx - self.Bw * 0.44, yb), (gx + self.Bw * 0.44, yb)], self.sp.get("pants", self.line),
                  S * 0.07, (0.05, 0.05), name="belt")
        if self.human and self.age != "baby":
            top = self.by - self.Bh / 2
            brush(self.body, [(gx - S * 0.09, top + S * 0.07), (gx, top + S * 0.13), (gx + S * 0.09, top + S * 0.07)],
                  self.line, S * 0.02, (0.3, 0.3), name="collar", samples=8)
        sp = self.sp
        if sp.get("light"):         # fox / light belly
            self.body.ellipse((gx, self.by + self.Bh * 0.08), (self.Bw * 0.5, self.Bh * 0.62), fill=sp["light"],
                              name="belly")
        if sp.get("dark"):          # panda shoulders band
            pass

    def _legs(self):
        """Adult standing legs: each foot_* group holds the leg + shoe, pivot at the hip."""
        S, (gx, gy) = self.S, self.ground
        hip_y = gy - S * 0.035 - self.legs - S * 0.05
        lw, sh = S * 0.17, S * 0.11
        for side, m in (("l", -1), ("r", 1)):
            hx = gx + m * S * 0.13
            g = self.squash.group("foot_" + side, (hx, hip_y))
            leg = rounded_polygon_path([(hx - lw / 2, hip_y), (hx + lw / 2, hip_y), (hx + lw * 0.45, gy - sh * 0.6),
                                        (hx - lw * 0.45, gy - sh * 0.6)], lw * 0.3)
            self._toon(g, leg, self.sp.get("pants", self.line), name="leg", shade_depth=S * 0.02)
            self._toon(g, ellipse_path(hx + m * S * 0.03, gy - sh * 0.5, S * 0.1, sh * 0.5), self.sp.get("shoes"),
                       name="shoe")
            g.rotation.set(m * 2)
            kids = self.squash.children                  # legs behind the torso
            kids.remove(g)
            kids.insert(kids.index(self.body), g)
            setattr(self, "foot_" + side, g)

    def _feet(self):
        if self.legs:
            return self._legs()
        S, (gx, gy) = self.S, self.ground
        dark = self.sp.get("dark")
        sit = self.body_kind == "sit"
        fw, fh = (S * 0.22, S * 0.16) if sit else (S * 0.17, S * 0.12)
        fx, fy = (S * 0.2, gy - fh * 0.5) if sit else (S * 0.13, gy - fh * 0.48)
        for side, m in (("l", -1), ("r", 1)):
            c = (gx + m * fx, fy)
            g = self.squash.group("foot_" + side, (c[0], c[1] - fh * 0.4))
            self._toon(g, ellipse_path(c[0], c[1], fw / 2, fh / 2), self.sp.get("shoes", dark), name="foot")
            g.rotation.set(m * (16 if sit else 8))
            if sit and self.kind not in ("chick", "blob", "frog", "robot") and not self.human:
                pad = self.inner if not dark else "#FFB8C8"
                g.ellipse((c[0], c[1] + fh * 0.08), (fw * 0.42, fh * 0.42), fill=pad, name="pad")
                for k in (-1, 0, 1):
                    g.ellipse((c[0] + k * fw * 0.2, c[1] - fh * 0.22 + abs(k) * fh * 0.05), (fw * 0.13, fh * 0.14),
                              fill=pad, name="toe")
            setattr(self, "foot_" + side, g)

    def _arms(self):
        if self.arm_style == "noodle":
            return self._noodle_arms()
        S = self.S
        gx = self.ground[0]
        dark = self.sp.get("dark")
        L, W = S * 0.26, S * 0.13
        self.arm_len = L
        sy = self.head_bottom + S * 0.045
        for side, m in (("l", -1), ("r", 1)):
            sx = gx + m * self.Bw * 0.4
            g = self.squash.group("arm_" + side, (sx, sy))
            if self.sp.get("wings"):
                p = smooth_path([(sx, sy - W * 0.3), (sx + m * W * 0.55, sy + L * 0.35), (sx + m * W * 0.2, sy + L),
                                 (sx - m * W * 0.25, sy + L * 0.75), (sx - m * W * 0.35, sy + L * 0.2)])
            else:
                p = ellipse_path(sx, sy + L * 0.42, W / 2, L * 0.56)
            if self.human:
                self._toon(g, ellipse_path(sx, sy + L * 0.8, S * 0.058, S * 0.062), name="hand")
                self._toon(g, ellipse_path(sx, sy + L * 0.3, W * 0.54, L * 0.38), self.sp["outfit"], name="sleeve")
            else:
                self._toon(g, p, dark, name="arm", shade_depth=S * 0.02 if not dark else None)
            g.rotation.set(POSES["rest"][0] if m < 0 else -POSES["rest"][1])
            setattr(self, "arm_" + side, g)

    # ---- rubber-hose arms --------------------------------------------------- #
    def _noodle_arms(self):
        """Bendy tube arms + round hands. The tube's bend is baked at export from
        how fast the arm turns (the elbow lags behind the motion, then whips
        through), so every pose / wave / clap gets overlap for free."""
        S = self.S
        gx = self.ground[0]
        dark = self.sp.get("dark")
        L = S * {"adult": 0.5, "baby": 0.2}.get(self.age, 0.25)
        tube = S * (0.078 if self.human else 0.092)
        hand_r = S * (0.056 if self.human else 0.066)
        self.arm_len = L
        sy = self.head_bottom + S * 0.055
        lw = self.lw_limb[1] * 0.9
        for side, m in (("l", -1), ("r", 1)):
            sx = gx + m * self.Bw * 0.4
            g = self.squash.group("arm_" + side, (sx, sy))
            n = dict(g=g, sx=sx, sy=sy, L=L, m=m, len=Prop([100.0, 100.0], "vec", 2))
            p0 = self._noodle_path(n, self._noodle_base(n), 1.0)
            line = g.path(p0, stroke=Stroke(self.line, tube + 2 * lw), name="tube_line")
            line.silhouette = True
            col = self.sp.get("fill") if self.human else (dark or self.fill)
            fill = g.path(p0, stroke=Stroke(col, tube), name="tube")
            fill.geoms = line.geoms                      # one shared, keyed path
            n["shapes"] = [line]
            if self.human:                               # sleeve over the upper arm
                sp0 = self._noodle_path(n, self._noodle_base(n), 1.0, upto=0.5)
                sl = g.path(sp0, stroke=Stroke(self.line, tube * 1.3 + 2 * lw), name="sleeve_line")
                sf = g.path(sp0, stroke=Stroke(self.sp["outfit"], tube * 1.3), name="sleeve")
                sf.geoms = sl.geoms
                n["sleeve"] = sl
            hand = g.group("hand_" + side, (sx, sy + L))
            hcol = self.sp.get("fill") if self.human else dark
            self._toon(hand, ellipse_path(sx, sy + L, hand_r, hand_r * 0.95), hcol, name="hand")
            if not self.human and not dark and not self.robot:     # tiny paw pad
                hand.ellipse((sx, sy + L + hand_r * 0.18), (hand_r * 0.75, hand_r * 0.5),
                             fill=tint(self.inner, 0.25), opacity=85, name="pad")
            n["hand"] = hand
            g.rotation.set(POSES["rest"][0] if m < 0 else -POSES["rest"][1])
            self._noodles[side] = n
            setattr(self, "arm_" + side, g)
        self.root._on_export = [self._bake_noodles]

    def _noodle_base(self, n) -> float:
        return 0.16 * n["L"] * n["m"]                    # elbow-out bow at rest

    def _noodle_path(self, n, bend: float, length: float, upto: float = 1.0) -> Path:
        sx, sy, L = n["sx"], n["sy"], n["L"] * length
        p0, p1, p2 = (sx, sy), (sx + bend, sy + L * 0.5), (sx, sy + L)
        c1 = (p0[0] + (p1[0] - p0[0]) * 2 / 3, p0[1] + (p1[1] - p0[1]) * 2 / 3)
        c2 = (p2[0] + (p1[0] - p2[0]) * 2 / 3, p2[1] + (p1[1] - p2[1]) * 2 / 3)
        if upto < 1.0:                                   # de Casteljau split of the cubic
            u = upto
            lerp = lambda a, b: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            a1, a2, a3 = lerp(p0, c1), lerp(c1, c2), lerp(c2, p2)
            b1, b2 = lerp(a1, a2), lerp(a2, a3)
            end = lerp(b1, b2)
            c1, c2, p2 = a1, b1, end
        return Path([p0, p2], [(0.0, 0.0), (c2[0] - p2[0], c2[1] - p2[1])],
                    [(c1[0] - p0[0], c1[1] - p0[1]), (0.0, 0.0)], closed=False)

    def _bake_noodles(self):
        E = float(self.sticker.end) if self.sticker is not None else None
        for side, n in self._noodles.items():
            rot, ln = n["g"].rotation, n["len"]
            times = [k[0] for k in rot.keys] + [k[0] for k in ln.keys]
            shapes = n["shapes"] + ([n["sleeve"]] if "sleeve" in n else [])
            for sh in shapes:
                sh.path.clear()
            base = self._noodle_base(n)
            L = n["L"]

            def rv(t):
                if E and rot.keys:
                    t = t % E
                return rot.value_at(t) if rot.keys else rot.static

            def lv(t):
                # hanging arms read shorter, reaching arms full length (rubber hose)
                reach = min(1.0, abs(rv(t)) / 70.0)
                return (ln.value_at(t) if ln.keys else ln.static)[1] / 100.0 * (0.56 + 0.44 * reach)

            samples = []
            if not times:                                # never moves: one static shape
                samples.append((0.0, base, lv(0.0)))
            else:
                t0 = 0.0 if E else min(times)
                t1 = E if E else max(times) + 8
                t = t0
                while t <= t1 + 1e-6:
                    w = (rv(t - 1.0) - rv(t - 4.0)) / 3.0  # deg / frame, ~2 frames of lag
                    b = base + max(-0.5 * L, min(0.5 * L, 0.075 * L * w))
                    samples.append((t, b, lv(t)))
                    t += 2.0
            keep = samples[:1]
            for i in range(1, len(samples) - 1):
                (ta, ba, la), (tb, bb, lb), (tc, bc, lc) = samples[i - 1], samples[i], samples[i + 1]
                f = (tb - ta) / (tc - ta)
                if abs(bb - (ba + (bc - ba) * f)) > 0.35 or abs(lb - (la + (lc - la) * f)) > 0.002:
                    keep.append(samples[i])
            if len(samples) > 1:
                keep.append(samples[-1])
            for sh in shapes:
                upto = 0.5 if sh is n.get("sleeve") else 1.0
                if len(keep) == 1:
                    sh.path.set(self._noodle_path(n, keep[0][1], keep[0][2], upto))
                for (tk, bk, lk) in (keep if len(keep) > 1 else []):
                    sh.path.key(tk, self._noodle_path(n, bk, lk, upto), "linear")
            hand = n["hand"]
            hand.position.clear()
            if len(keep) == 1:
                hand.position.set([n["sx"], n["sy"] + L * keep[0][2]])
            elif any(abs(lk - 1.0) > 1e-3 for _, _, lk in keep):
                for (tk, _, lk) in keep:
                    hand.position.key(tk, [n["sx"], n["sy"] + L * lk], "linear")
            else:
                hand.position.set([n["sx"], n["sy"] + L])

    def _tail(self, kind):
        S, (gx, gy) = self.S, self.ground
        bx, byy = gx + S * 0.26, gy - S * 0.16
        g = self.squash.group("tail", (bx, byy))
        self.tail = g
        dark = self.sp.get("dark")
        if kind == "nub":
            self._toon(g, ellipse_path(bx + S * 0.03, byy, S * 0.065, S * 0.06), dark, name="tail")
        elif kind == "puff":
            pts = [(bx + S * 0.05 + S * 0.085 * (1 + 0.12 * (k % 2)) * math.cos(a),
                    byy + S * 0.08 * (1 + 0.12 * (k % 2)) * math.sin(a))
                   for k, a in enumerate([2 * math.pi * j / 10 for j in range(10)])]
            self._toon(g, smooth_path(pts), "#FFFFFF", name="tail")
        elif kind in ("long", "thin", "bushy"):
            self.tail_make = lambda ph=0.0: self._tail_path(kind, ph)
            fill = self.fill if kind != "thin" else self.sp.get("inner", self.fill)
            part = toon(g, self.tail_make(0.0), fill, self.line, self.lw_limb, name="tail")
            self.tail_shape = part.find("fill"), part.find("line")
            if kind == "bushy":
                self.tail_tip = g.path(self._tail_path("tip", 0.0), fill=self.sp.get("light", "#FFFFFF"),
                                       name="tip")
        elif kind == "wag":
            p = brush_path([(bx, byy), (bx + S * 0.1, byy - S * 0.08), (bx + S * 0.13, byy - S * 0.2)],
                           S * 0.075, (0.0, 0.5), tip=0.5)
            self._toon(g, p, name="tail")
        elif kind == "curl":
            pts = [(bx + S * 0.02 + S * (0.02 + 0.0042 * k) * math.cos(k * 0.6),
                    byy + S * (0.02 + 0.0042 * k) * math.sin(k * 0.6)) for k in range(16)]
            brush(g, pts, self.line, S * 0.03, (0.0, 0.3), samples=40, name="tail")

    def _tail_path(self, kind, ph):
        S, (gx, gy) = self.S, self.ground
        bx, byy = gx + S * 0.24, gy - S * 0.12
        a = 0.06 * S
        if kind == "tip":
            kind, tip_only = "bushy", True
        else:
            tip_only = False
        if kind == "bushy":
            pts = [(bx, byy), (bx + S * 0.2 + a * 0.3 * math.sin(ph), byy - S * 0.05),
                   (bx + S * 0.3 + a * 0.6 * math.sin(ph - 0.8), byy - S * 0.24),
                   (bx + S * 0.24 + a * math.sin(ph - 1.6), byy - S * 0.42)]
            if tip_only:
                pts = pts[2:]
                pts = [(pts[0][0] + (pts[1][0] - pts[0][0]) * 0.45, pts[0][1] + (pts[1][1] - pts[0][1]) * 0.45),
                       pts[1]]
                return brush_path(pts, S * 0.14, (0.0, 0.75), tip=0.15, samples=12)
            return brush_path(pts, S * 0.2, (0.25, 0.55), tip=0.25, samples=18)
        w = S * (0.07 if kind == "long" else 0.035)
        pts = [(bx, byy), (bx + S * 0.18 + a * 0.3 * math.sin(ph), byy - S * 0.02),
               (bx + S * 0.27 + a * 0.6 * math.sin(ph - 0.8), byy - S * 0.2),
               (bx + S * 0.2 + a * math.sin(ph - 1.6), byy - S * 0.36),
               (bx + S * 0.12 + a * 1.2 * math.sin(ph - 2.4), byy - S * 0.38)]
        return brush_path(pts, w, (0.0, 0.2), tip=0.75, samples=18)

    def _ears_back(self):
        S, hx, hy = self.S, self.hx, self.hy
        kind = self.sp.get("ears")
        dark = self.sp.get("dark")
        for side, m in (("l", -1), ("r", 1)):
            if kind in ("round", "mouse"):
                r = S * (0.15 if kind == "round" else 0.21)
                c = (hx + m * S * (0.34 if kind == "round" else 0.38), hy - S * (0.32 if kind == "round" else 0.27))
                g = self.head.group("ear_" + side, (c[0], c[1] + r))
                self._toon(g, ellipse_path(c[0], c[1], r, r * 0.96), dark, name="ear", weight=self.lw_head)
                if not dark:
                    g.ellipse((c[0] - m * r * 0.05, c[1] + r * 0.08), (r * 1.08, r * 1.0), fill=self.inner, name="inner")
            elif kind in ("cat", "fox", "pig"):
                if kind == "cat":
                    pts = [(m * 0.44, -0.16), (m * 0.40, -0.6), (m * 0.1, -0.38)]
                elif kind == "fox":
                    pts = [(m * 0.46, -0.12), (m * 0.40, -0.7), (m * 0.08, -0.38)]
                else:
                    pts = [(m * 0.44, -0.24), (m * 0.43, -0.52), (m * 0.16, -0.38)]
                P = [(hx + x * S, hy + y * S) for x, y in pts]
                base = ((P[0][0] + P[2][0]) / 2, (P[0][1] + P[2][1]) / 2)
                g = self.head.group("ear_" + side, base)
                self._toon(g, rounded_polygon_path(P, S * 0.07), name="ear", weight=self.lw_head)
                cxy = (sum(p[0] for p in P) / 3, sum(p[1] for p in P) / 3)
                Q = [(cxy[0] + (p[0] - cxy[0]) * 0.55, cxy[1] + (p[1] - cxy[1]) * 0.55 + S * 0.02) for p in P]
                g.path(rounded_polygon_path(Q, S * 0.04), fill=self.inner, name="inner")
            elif kind == "long":
                base = (hx + m * S * 0.17, hy - S * 0.3)
                g = self.head.group("ear_" + side, base)
                c = (base[0], base[1] - S * 0.25)
                self._toon(g, ellipse_path(c[0], c[1], S * 0.09, S * 0.28), name="ear", weight=self.lw_head)
                g.ellipse((c[0], c[1] + S * 0.02), (S * 0.09, S * 0.4), fill=self.inner, name="inner")
                g.rotation.set(m * 12)
            elif kind == "human":
                c = (hx + m * S * 0.48, hy + S * 0.1)
                g = self.head.group("ear_" + side, c)
                self._toon(g, ellipse_path(c[0], c[1], S * 0.065, S * 0.08), name="ear", weight=self.lw_limb)
                brush(g, [(c[0] - m * S * 0.0, c[1] - S * 0.04), (c[0] + m * S * 0.025, c[1]),
                          (c[0], c[1] + S * 0.035)], self.inner, S * 0.018, (0.3, 0.3), name="inner", samples=8)
            elif kind == "bolt":                         # robot side discs
                c = (hx + m * S * 0.5, hy + S * 0.02)
                g = self.head.group("ear_" + side, c)
                self._toon(g, ellipse_path(c[0], c[1], S * 0.08, S * 0.11), self.inner, name="bolt",
                           weight=self.lw_limb)
                brush(g, [(c[0] + m * S * 0.02, c[1] - S * 0.05), (c[0] + m * S * 0.02, c[1] + S * 0.05)],
                      self.line, S * 0.02, (0.1, 0.1), name="slot")
            elif kind == "frog":
                c = (hx + m * S * 0.24, hy - S * 0.33)
                g = self.head.group("ear_" + side, c)
                self._toon(g, ellipse_path(c[0], c[1], S * 0.15, S * 0.13), name="bump", weight=self.lw_head)
            else:
                continue
            setattr(self, "ear_" + side, g)

    def _ears_front(self):
        S, hx, hy = self.S, self.hx, self.hy
        if self.sp.get("ears") == "floppy":
            for side, m in (("l", -1), ("r", 1)):
                base = (hx + m * S * 0.36, hy - S * 0.3)
                g = self.head.group("ear_" + side, base)
                pts = [(0.30, -0.36), (0.45, -0.37), (0.56, -0.12), (0.53, 0.12), (0.44, 0.17), (0.37, 0.02),
                       (0.31, -0.2)]
                p = smooth_path([(hx + m * x * S, hy + y * S) for x, y in pts])
                self._toon(g, p, self.inner, name="ear", weight=self.lw_head)
                setattr(self, "ear_" + side, g)
        if self.sp.get("tuft"):
            g = self.head.group("tuft", (hx, hy - S * 0.38))
            for k, (dx, ang, sz) in enumerate([(-0.04, -28, 0.11), (0.0, 0, 0.14), (0.045, 26, 0.1)]):
                c = (hx + dx * S, hy - S * 0.42)
                p = drop_path(c[0], c[1], S * sz * 0.5).rotated(ang, c[0], c[1] + S * sz * 0.25)
                self._toon(g, p, name="feather", weight=self.lw_limb)
            self.tuft = g

    # ---- hair (humans) ------------------------------------------------------ #
    def _hair_back(self):
        S, hx, hy = self.S, self.hx, self.hy
        style, col = self.sp.get("hair", "short"), self.sp.get("hair_color", "#3B2A24")
        if style == "long":
            half = [(0, -0.53), (0.42, -0.44), (0.57, -0.08), (0.58, 0.32), (0.54, 0.62), (0.42, 0.72), (0.3, 0.64)]
        elif style == "bob":
            half = [(0, -0.53), (0.44, -0.42), (0.57, -0.05), (0.57, 0.26), (0.48, 0.4), (0.3, 0.36)]
        elif style == "bun":
            g = self.head_back.group("bun", (hx, hy - S * 0.5))
            toon(g, ellipse_path(hx, hy - S * 0.52, S * 0.17, S * 0.15), col, self.line, self.lw_head, name="bun")
            return
        elif style == "ponytail":                     # tail swinging out behind the right side
            g = self.head_back.group("ponytail", (hx + S * 0.3, hy - S * 0.3))
            tail = smooth_path([(hx + S * 0.22, hy - S * 0.36), (hx + S * 0.52, hy - S * 0.42),
                                (hx + S * 0.66, hy - S * 0.16), (hx + S * 0.62, hy + S * 0.16),
                                (hx + S * 0.5, hy + S * 0.3), (hx + S * 0.5, hy + S * 0.04),
                                (hx + S * 0.38, hy - S * 0.2)])
            toon(g, tail, col, self.line, self.lw_head, shade=S * 0.04, shade_color=multiply(col), name="tail")
            self.ponytail = g
            return
        elif style == "braid":                        # one long plait down the back, over the left shoulder
            half = [(0, -0.53), (0.43, -0.43), (0.56, -0.08), (0.55, 0.22), (0.45, 0.34), (0.3, 0.3)]
            pts = [(hx + x * S, hy + y * S) for x, y in half] + [(hx - x * S, hy + y * S) for x, y in half[::-1][:-1]]
            toon(self.head_back, smooth_path(pts), col, self.line, self.lw_head, shade=S * 0.05,
                 shade_color=multiply(col), name="hair_back")
            g = self.head_back.group("braid", (hx - S * 0.4, hy + S * 0.2))
            n = 6 if self.legs else 4
            for k in range(n):
                cy = hy + S * (0.32 + k * 0.15)
                toon(g, ellipse_path(hx - S * (0.42 + 0.02 * k), cy, S * 0.1 * (1 - k * 0.05), S * 0.1), col, self.line,
                     self.lw_limb, name="plait")
            tip = hy + S * (0.32 + n * 0.15)
            toon(g, ellipse_path(hx - S * (0.42 + 0.02 * n), tip - S * 0.03, S * 0.05, S * 0.035),
                 self.sp.get("tie", "#FF6F91"), self.line, self.lw_limb, name="tie")
            self.braid = g
            return
        elif style == "curly":                        # big soft curls
            cx0, cy0 = hx, hy - S * 0.08
            pts = []
            for k in range(48):
                a = math.radians(k * 7.5)
                r = 1 + 0.06 * math.cos(a * 11)
                pts.append((cx0 + math.cos(a) * S * 0.6 * r, cy0 + math.sin(a) * S * 0.56 * r))
            toon(self.head_back, smooth_path(pts), col, self.line, self.lw_head, shade=S * 0.05,
                 shade_color=multiply(col), name="hair_back")
            return
        else:
            return
        pts = [(hx + x * S, hy + y * S) for x, y in half] + [(hx - x * S, hy + y * S) for x, y in half[::-1][:-1]]
        toon(self.head_back, smooth_path(pts), col, self.line, self.lw_head, shade=S * 0.05,
             shade_color=multiply(col), name="hair_back")

    def _hair_front(self):
        S, hx, hy = self.S, self.hx, self.hy
        style, col = self.sp.get("hair", "short"), self.sp.get("hair_color", "#3B2A24")
        g = self.head.group("hair", (hx, hy - S * 0.3))
        self.hair = g
        if style in ("none", "bald"):
            return
        if style == "tuft":                            # a baby's single curl
            brush(g, [(hx - S * 0.02, hy - S * 0.42), (hx + S * 0.02, hy - S * 0.52), (hx + S * 0.09, hy - S * 0.5),
                      (hx + S * 0.08, hy - S * 0.43), (hx + S * 0.03, hy - S * 0.45)], col, S * 0.04, (0.1, 0.7),
                  name="curl")
            for k in (-1, 1):
                brush(g, [(hx + k * S * 0.08, hy - S * 0.42), (hx + k * S * 0.12, hy - S * 0.47)], col, S * 0.025,
                      (0.2, 0.6), name="wisp")
            return
        cap = mochi_path(hx, hy - S * 0.015, S * 1.06, S * 0.96, bottom=0.0, flat=0.0, n=2.0, points=28)
        u = lambda x: max(-1.0, min(1.0, (x - hx) / (0.5 * S)))
        if style == "side":                            # neat side part, swept to the right
            def fringe(x):
                uu = u(x)
                return hy - S * 0.2 + S * 0.38 * uu ** 4 + S * 0.08 * (1 - uu) / 2 + S * 0.02 * math.sin(uu * 9)
        elif style == "curly":
            def fringe(x):
                uu = u(x)
                return hy - S * 0.13 + S * 0.42 * uu ** 4 + S * 0.05 * abs(math.sin(uu * math.pi * 3.5))
        elif style in ("short", "spiky"):
            k = 3.5 if style == "short" else 2.6
            amp = 0.05 if style == "short" else 0.09

            def fringe(x):
                uu = u(x)
                tri = 1 - abs(((uu * k) % 1.0) - 0.5) * 2
                return hy - S * 0.1 + S * 0.36 * uu ** 4 + S * amp * tri
        else:
            def fringe(x):
                uu = u(x)
                return hy - S * 0.11 + S * 0.5 * abs(uu) ** 5 + S * 0.045 * abs(math.sin(uu * math.pi * 2.3))
        hair = kawaii.clip_above(cap, fringe, 44)
        if hair is not None:
            toon(g, hair, col, self.line, self.lw_head, shade=S * 0.05, shade_color=multiply(col), name="hair")
        # anime shine band
        brush(g, [(hx - S * 0.3, hy - S * 0.3), (hx - S * 0.12, hy - S * 0.38), (hx + S * 0.08, hy - S * 0.37)],
              tint(col, 0.45), S * 0.045, (0.35, 0.35), name="shine", opacity=80, samples=8)
        if style in ("long", "bob", "braid"):
            for m in ((-1, 1) if style != "braid" else (1,)):
                p = brush_path([(hx + m * S * 0.42, hy - S * 0.12), (hx + m * S * 0.47, hy + S * 0.12),
                                (hx + m * S * 0.43, hy + S * 0.34)], S * 0.13, (0.1, 0.6), tip=0.3)
                toon(g, p, col, self.line, self.lw_limb, name="lock")
        if style in ("short", "spiky"):
            brush(g, [(hx + S * 0.02, hy - S * 0.47), (hx + S * 0.06, hy - S * 0.58), (hx + S * 0.16, hy - S * 0.6)],
                  self.line, S * 0.03, (0.1, 0.6), name="ahoge")
        if style == "ponytail":
            toon(g, ellipse_path(hx + S * 0.33, hy - S * 0.36, S * 0.05, S * 0.06), self.sp.get("tie", "#FF6F91"),
                 self.line, self.lw_limb, name="tie")

    # ---- extras: robot antenna + screen, facial hair, bindi, earrings ------ #
    def _extras(self, face_c, mouth_dy):
        S, hx, hy = self.S, self.hx, self.hy
        sp, fx, fy = self.sp, face_c[0], face_c[1]
        if self.robot:
            a = self.head.group("antenna", (hx, hy - S * 0.42))
            brush(a, [(hx, hy - S * 0.4), (hx, hy - S * 0.6)], self.line, S * 0.035, (0.05, 0.05), name="stick")
            toon(a, ellipse_path(hx, hy - S * 0.64, S * 0.065, S * 0.065), sp.get("led"), self.line, self.lw_limb,
                 name="ball")
            a.ellipse((hx - S * 0.02, hy - S * 0.66), (S * 0.03, S * 0.02), fill="#FFFFFF", opacity=80, name="shine")
            self.antenna = a
        beard = sp.get("beard")
        if beard:
            col = sp.get("hair_color", "#3B2A24")
            mx, my = fx, fy + mouth_dy
            g = self.head.group("beard", (mx, my))
            if beard in ("mustache", "both"):
                for m in (-1, 1):
                    brush(g, [(mx + m * S * 0.01, my - S * 0.05), (mx + m * S * 0.08, my - S * 0.065),
                              (mx + m * S * 0.15, my - S * 0.03)], col, S * 0.07, (0.4, 0.85), name="mustache")
            if beard in ("stubble", "both"):
                for k in range(-3, 4):
                    for j in range(2):
                        g.ellipse((mx + k * S * 0.045 + j * S * 0.02, my + S * (0.08 + j * 0.045) - abs(k) * S * 0.01),
                                  (S * 0.014, S * 0.014), fill=col, opacity=55, name="dot")
            self.beard = g
        if sp.get("bindi"):
            toon(self.head, ellipse_path(fx, fy - S * 0.14, S * 0.026, S * 0.03), sp["bindi"], self.line,
                 (1.2, 2.2), name="bindi")
        if sp.get("earrings"):
            for ear in (self.ear_l, self.ear_r):
                if ear is None:
                    continue
                ex, ey = ear.pivot
                brush(ear, [(ex, ey + S * 0.06), (ex, ey + S * 0.1)], self.line, S * 0.012, (0.1, 0.1), name="hook")
                toon(ear, ellipse_path(ex, ey + S * 0.13, S * 0.035, S * 0.04), sp["earrings"], self.line, (1.4, 2.6),
                     name="earring")

    def _markings(self, face_c):
        S, hx, hy = self.S, self.hx, self.hy
        sp = self.sp
        fx, fy = face_c
        if self.robot:            # face screen
            toon(self.head, squircle_path(fx, fy + S * 0.01, S * 0.78, S * 0.5, n=3.0, points=20), sp.get("screen"),
                 self.line, self.lw_limb, name="screen")
            self.head.ellipse((fx - S * 0.26, fy - S * 0.15), (S * 0.12, S * 0.05), fill="#FFFFFF", opacity=70,
                              name="glare").rotation.set(-12)
        if sp.get("dark"):        # panda eye patches
            for m in (-1, 1):
                p = ellipse_path(fx + m * S * 0.22, fy + S * 0.015, S * 0.09, S * 0.105).rotated(
                    -m * 28, fx + m * S * 0.22, fy + S * 0.015)
                self.head.path(p, fill=sp["dark"], name="patch")
        if sp.get("light"):       # fox cheeks mask
            mask = kawaii.clip_below(self.head_shape,
                                     lambda x: hy - S * 0.02 + S * 0.2 * math.cos(min(1.0, abs(x - hx) / (0.5 * S)) * math.pi / 2)
                                     - S * 0.0, 72)
            if mask is not None:
                self.head.path(mask, fill=sp["light"], name="mask")
        if sp.get("marks"):       # cat forehead stripes
            for k in (-1, 0, 1):
                brush(self.head, [(hx + k * S * 0.07, hy - S * 0.34), (hx + k * S * 0.075, hy - S * 0.24)],
                      sp["marks"], S * 0.03, (0.05, 0.6), name="stripe")
        if sp.get("snout"):
            c = (fx, fy + S * 0.085)
            g = self.head.group("snout", c)
            toon(g, ellipse_path(c[0], c[1], S * 0.1, S * 0.07), self.inner,
                 self.line, self.lw_limb, name="snout")
            for m in (-1, 1):
                g.ellipse((c[0] + m * S * 0.035, c[1]), (S * 0.028, S * 0.04), fill=shade(self.inner, 0.45), name="nostril")
        if sp.get("button_nose"):                    # small coloured nose, no muzzle (bunny, cat, mouse)
            c = (fx, fy + S * 0.062)
            nc = sp["button_nose"]
            self.head.path(rounded_polygon_path([(c[0] - S * 0.046, c[1] - S * 0.022), (c[0] + S * 0.046, c[1] - S * 0.022),
                                                 (c[0], c[1] + S * 0.027)], S * 0.02), fill=nc, name="nose")
            self.head.ellipse((c[0] - S * 0.012, c[1] - S * 0.008), (S * 0.026, S * 0.014), fill="#FFFFFF",
                              opacity=70, name="nose_shine")
        if sp.get("nose"):
            c = (fx, fy + S * 0.055)
            self.head.ellipse((fx, fy + S * 0.11), (S * 0.24, S * 0.15), fill=tint(self.fill, 0.55), name="muzzle")
            self.head.path(rounded_polygon_path([(c[0] - S * 0.04, c[1] - S * 0.02), (c[0] + S * 0.04, c[1] - S * 0.02),
                                                 (c[0], c[1] + S * 0.025)], S * 0.018), fill=self.line, name="nose")

    def _anchors(self, face_c, mouth_dy):
        S, hx, hy = self.S, self.hx, self.hy
        fx, fy = face_c
        f = self.face
        gx, gy = self.ground
        self.anchors = {
            "eye_l": (fx - f.dx, fy), "eye_r": (fx + f.dx, fy),
            "mouth": (fx, fy + mouth_dy),
            "cheek_l": (fx - f.cheek_dx, fy + f.cheek_dy), "cheek_r": (fx + f.cheek_dx, fy + f.cheek_dy),
            "head_top": (hx, hy - S * 0.41), "forehead": (hx, hy - S * 0.2),
            "head_side_l": (hx - S * 0.5, hy), "head_side_r": (hx + S * 0.5, hy),
            "above": (hx, hy - S * 0.62), "corner_r": (hx + S * 0.27, hy - S * 0.2),
            "corner_l": (hx - S * 0.27, hy - S * 0.2), "beside_r": (hx + S * 0.5, hy - S * 0.36),
            "beside_l": (hx - S * 0.5, hy - S * 0.36),
            "chest": (gx, self.head_bottom + S * 0.1), "ground": (gx, gy), "head": (hx, hy),
        }
        if self.arm_l is not None:
            for side, arm in (("l", self.arm_l), ("r", self.arm_r)):
                px, py = arm.pivot
                a = math.radians(arm.rotation.first() if arm.rotation.keys else arm.rotation.static)
                L = self.arm_len * 0.92
                self.anchors["hand_" + side] = (px - math.sin(a) * L, py + math.cos(a) * L)
                self.anchors["shoulder_" + side] = (px, py)

    def _top(self) -> float:
        """Highest drawn point at rest (ears included), for headroom checks."""
        from .core import Shape
        ys = []
        for n in self.squash.walk():
            if isinstance(n, Shape) and n.geoms:
                try:
                    ys.append(n.bbox()[1])
                except Exception:
                    pass
        return min(ys) if ys else self.hy - self.S * 0.41

    def headroom(self, margin: float = 16) -> float:
        """How far the character can rise before leaving the canvas top."""
        return max(0.0, self.top - margin)

    def at(self, name: str) -> Point:
        """Anchor point at rest (canvas px) - for placing effects and props."""
        return self.anchors[name]

    # ------------------------------------------------------------------------ #
    #  posing
    # ------------------------------------------------------------------------ #
    def _arm_target(self, side, outward):
        return outward if side == "l" else -outward

    def arm(self, t: float, side: str, outward: float, length: float = 1.0, frames: float = 10,
            ease="back_out") -> float:
        """Move one arm ('l' / 'r') to an outward angle over `frames`."""
        arm = self.arm_l if side == "l" else self.arm_r
        if arm is None:
            return t
        length *= self._reach(outward)
        r = arm.rotation
        r.key(t, r.value_at(t) if r.keys else r.static, ease)
        r.key(t + frames, self._arm_target(side, outward), "smooth")
        sc = self._noodles[side]["len"] if side in self._noodles else arm.scale
        cur = sc.value_at(t) if sc.keys else sc.static
        if sc.keys or abs(length - 1) > 1e-3 or abs(cur[1] - 100) > 1e-3:
            sc.key(t, cur, ease)
            sc.key(t + frames, [100, 100 * length], "smooth")
        return t + frames

    def _reach(self, outward: float) -> float:
        """Pose lengths are tuned for kid / animal arms. A paw going up to the face
        (cheeks, cover, think, heart: outward >= 170) must travel the same distance
        on a long-armed adult or a short-armed baby, so scale those lengths."""
        if outward < 170 or self.age not in ("adult", "baby"):
            return 1.0
        return 0.56 if self.age == "adult" else 1.2

    def pose(self, t: float, name: Union[str, Sequence[float]], frames: float = 10, ease="back_out") -> float:
        """Both arms to a named pose (POSES) or (left, right[, len_l, len_r])."""
        p = POSES[name] if isinstance(name, str) else tuple(name) + (1.0, 1.0)[len(name) - 2:]
        self.arm(t, "l", p[0], p[2], frames, ease)
        return self.arm(t, "r", p[1], p[3], frames, ease)

    def set_pose(self, name: Union[str, Sequence[float]]) -> "Character":
        """Hold one arm pose for the whole sticker (no transition, loop-safe),
        e.g. set_pose("think") for a chin-on-paw sticker."""
        p = POSES[name] if isinstance(name, str) else tuple(name) + (1.0, 1.0)[len(name) - 2:]
        for side, out, ln in (("l", p[0], p[2]), ("r", p[1], p[3])):
            arm = self.arm_l if side == "l" else self.arm_r
            if arm is None:
                continue
            ln *= self._reach(out)
            arm.rotation.set(self._arm_target(side, out))
            (self._noodles[side]["len"] if side in self._noodles else arm.scale).set([100, 100 * ln])
        return self

    def hold_pose(self, t0: float, t1: float, name, frames: float = 10, back: float = 10,
                  rest: str = "rest") -> float:
        """Go into a pose at t0, hold it, return to `rest` so it is back at t1."""
        self.pose(t0, name, frames)
        self.pose(t1 - back, rest, back, "smooth")
        return t1

    def expression(self, t: float, name: str) -> "Character":
        self.face.set(t, name)
        return self

    def blink(self, times: Sequence[float]):
        self.face.blink(times)

    def auto_blink(self, t0: float, t1: float, every: float = 75, offset: float = 20):
        n = int((t1 - t0 - offset) // every) + 1
        self.face.blink([t0 + offset + k * every for k in range(n) if t0 + offset + k * every + 10 < t1])

    # ------------------------------------------------------------------------ #
    #  secondary motion helpers
    # ------------------------------------------------------------------------ #
    def ears_flop(self, t: float, amount: float = 12, frames: float = 6):
        """Ears lag behind a vertical move (call at take-off / landing)."""
        for m, ear in ((-1, self.ear_l), (1, self.ear_r)):
            if ear is None:
                continue
            base = ear.rotation.static if not ear.rotation.keys else ear.rotation.value_at(t)
            ear.rotation.key(t, base, "out")
            ear.rotation.key(t + frames, base + m * amount, "smooth")
            motion.spring_to(ear.rotation, t + frames, base + m * amount, base, frames, 0.45)
        for flex in (getattr(self, "antenna", None), getattr(self, "ponytail", None), getattr(self, "braid", None)):
            if flex is None:                       # antenna / hair swing with the move too
                continue
            base = flex.rotation.static if not flex.rotation.keys else flex.rotation.value_at(t)
            flex.rotation.key(t, base, "out")
            flex.rotation.key(t + frames, base + amount * 1.3, "smooth")
            motion.spring_to(flex.rotation, t + frames, base + amount * 1.3, base, frames, 0.45)

    def tail_wag(self, t0: float, t1: float, period: float = 30, angle: float = 14):
        if self.tail is None:
            return
        if self.tail_shape:
            motion.ripple(self.tail_shape[0], t0, t1, lambda ph: self._tail_path(self.sp["tail"], ph), period, 6)
            line = self.tail_shape[1]
            if line is not None:
                from .ink import outline_path
                motion.ripple(line, t0, t1, lambda ph: outline_path(self._tail_path(self.sp["tail"], ph),
                                                                    self.lw_limb), period, 6)
            if getattr(self, "tail_tip", None) is not None:
                motion.ripple(self.tail_tip, t0, t1, lambda ph: self._tail_path("tip", ph), period, 6)
        else:
            motion.oscillate(self.tail.rotation, t0, t1, angle, period, wrap=self._wrap(t0, t1))

    # ------------------------------------------------------------------------ #
    #  actions - each fills [t0, t1] and returns to rest at t1 (loop-safe)
    # ------------------------------------------------------------------------ #
    def _period(self, t0, t1, want):
        n = max(1, round((t1 - t0) / want))
        return (t1 - t0) / n

    def _wrap(self, t0, t1) -> bool:
        """oscillate(wrap=True) writes keys a period past both ends: right when the
        window is the whole loop (a phase-shifted wave is already moving at frame 0),
        wrong inside a longer timeline (the wave leaks before t0 / after t1)."""
        E = float(self.sticker.end) if self.sticker is not None else None
        return E is None or (t0 <= 0 and t1 >= E)

    def idle(self, t0: float, t1: float, blink: bool = True, sway: float = 2.0):
        """Breathing, a gentle head sway, tail and blinks."""
        motion.breathe(self.body, t0, t1, 0.03, self._period(t0, t1, 60))
        motion.oscillate(self.head.rotation, t0, t1, sway, self._period(t0, t1, 120), wrap=self._wrap(t0, t1))
        self.tail_wag(t0, t1, self._period(t0, t1, 40))
        if blink:
            self.auto_blink(t0, t1)
        return t1

    def wave(self, t0: float, t1: float, side: str = "r", expression: str = "happy", angle: float = 22,
             period: float = 22):
        """Raise a paw and wave, head tilting towards it, then lower it."""
        self.expression(t0, expression)
        arm = self.arm_r if side == "r" else self.arm_l
        up = POSES["wave"][1]
        self.arm(t0, side, up, 1.0, 10)
        start, end = t0 + 10, t1 - 12
        n = max(1, round((end - start) / period))
        P = (end - start) / n
        base = self._arm_target(side, up)
        sgn = 1 if side == "r" else -1
        for k in range(n):
            a = start + k * P
            arm.rotation.key(a, base, "sine")
            arm.rotation.key(a + P / 4, base - sgn * angle, "sine")
            arm.rotation.key(a + 3 * P / 4, base + sgn * angle * 0.6, "sine")
        arm.rotation.key(end, base, "smooth")
        self.arm(end, side, POSES["rest"][0], 1.0, 12, "smooth")
        tilt = 7 if side == "r" else -7
        self.head.rotation.key(t0, 0, "smooth").key(t0 + 14, tilt, "smooth").key(t1 - 12, tilt, "smooth").key(t1, 0)
        motion.breathe(self.body, t0, t1, 0.025, self._period(t0, t1, 60))
        self.tail_wag(t0, t1, self._period(t0, t1, 30))
        self.auto_blink(t0, t1, 70, 30)
        return t1

    def hop(self, t0: float, t1: float, hops: int = 1, height: Optional[float] = None,
            expression: Optional[str] = "joy", arms: Optional[str] = "yay"):
        """Happy jump(s): crouch, launch, arms up in the air, land, settle.
        arms=None leaves the arms alone (holding something)."""
        if expression:
            self.expression(t0, expression)
        h = height if height is not None else self.S * 0.14
        h = min(h, self.headroom(18) * 0.75)
        tall = self.ground[1] - self.top
        stretch = max(0.03, min(0.12, (self.top - 18 - 0.65 * h) / tall))   # take-off stretch must fit too
        seg = (t1 - t0) / hops
        for k in range(hops):
            a = t0 + k * seg
            air = min(30, seg * 0.42)
            motion.jump(self.root, a, h, body=self.squash, shadow=self.shadow, stretch=stretch,
                        anticipation_frames=min(12, seg * 0.18), air_frames=air)
            launch = a + min(12, seg * 0.18)
            if self.arm_l is not None and arms is not None:
                self.pose(launch - 2, arms, 6, "out")
                self.pose(launch + air - 3, "rest", 10, "back_out")
            self.ears_flop(launch, 14, 5)
            self.ears_flop(launch + air, -10, 4)
        return t1

    def laugh(self, t0: float, t1: float, expression: str = "laugh", tears: bool = False):
        """Belly laugh: bouncing beats, head thrown back, paws on belly."""
        self.expression(t0, expression)
        beats = max(2, int((t1 - t0 - 24) // 10))
        motion.laugh(self.squash, t0 + 4, beats, 5, 0.07, self.S * 0.03)
        self.head.rotation.key(t0, 0, "smooth").key(t0 + 10, -6, "smooth").key(t1 - 10, -6, "smooth").key(t1, 0)
        if self.arm_l is not None:
            self.hold_pose(t0, t1, "hug", 8, 10)
        if tears:
            for side in ("l", "r"):
                e = self.at("eye_" + side)
                kawaii.sweat_drop(self.head_fx, (e[0] + (-1 if side == "l" else 1) * self.S * 0.16, e[1] - self.S * 0.02),
                                  self.S * 0.07, name="joy_tear")
        return t1

    def cry(self, t0: float, t1: float, style: str = "fountain", cover: bool = False,
            first_gap: float = 46, last_gap: float = 11, puddle: bool = True, color=None):
        """Cry. style:
          "drops"    the story version: eyes well up, ONE tear rolls down the cheek
                     and falls (stretch, splash, puddle), then another, then more
                     and more while the sobbing builds; the puddle soaks away at
                     the end so it loops. Gaps go first_gap -> last_gap frames.
          "fountain" comic waterfall tears;  "stream"  rivers down the cheeks."""
        if style == "drops":
            return self._cry_drops(t0, t1, cover, first_gap, last_gap, puddle, color or kawaii.TEAR)
        self.expression(t0, "cry" if style == "fountain" else "sob")
        S = self.S
        for side in ("l", "r"):
            e = self.at("eye_" + side)
            if style == "fountain":
                f = kawaii.tear_fountain(self.head_fx, (e[0], e[1] + S * 0.02), S * 0.3, "left" if side == "l" else "right")
                motion.oscillate(f.scale, t0, t1, [8, 10], self._period(t0, t1, 16), base=[100, 100], wrap=self._wrap(t0, t1))
            else:
                kawaii.tear_stream(self.head_fx, (e[0], e[1] + S * 0.06), S * 0.28, S * 0.09,
                                   "left" if side == "l" else "right", t0=t0, t1=t1, period=self._period(t0, t1, 20))
        P = self._period(t0, t1, 18)
        motion.oscillate(self.squash.scale, t0, t1, [1.5, -2.5], P, base=[100, 100], wrap=self._wrap(t0, t1))
        motion.oscillate(self.head.rotation, t0, t1, 2.5, P * 2, wrap=self._wrap(t0, t1))
        if cover and self.arm_l is not None:
            self.hold_pose(t0, t1, "cover", 10, 12)
        return t1

    def _cry_drops(self, t0, t1, cover, first_gap, last_gap, puddle, color):
        S, (gx, gy) = self.S, self.ground
        D = t1 - t0
        well, peak, calm = t0 + D * 0.12, t0 + D * 0.45, t1 - D * 0.16
        self.expression(t0, "sad")
        self.expression(well, "sob")
        self.expression(peak, "cry")
        self.expression(calm, "sad")
        pud_parent = None
        if puddle:
            pud_parent = Group("puddles", (gx, gy))
            kids = self.root.children
            kids.insert(kids.index(self.shadow) + 1 if self.shadow in kids else 0, pud_parent)
        size = S * 0.12
        for k, side in enumerate(("l", "r")):
            path = self._tear_path(side)
            land = gy + S * 0.012
            spawns = kawaii.tear_schedule(well - 4, calm + 6, first_gap, last_gap, offset=k * first_gap * 0.45,
                                          life=24 + math.sqrt(2 * max(10, land - path[-1][1]) / 1.6), tail=0)
            kawaii.tear_drops(self.fx, path, land, spawns, size, color=color, puddle_parent=pud_parent,
                              puddle_width=S * 0.44, end=t1, name="tears_" + side)
        # sobbing builds: small shudders, then big heaving sobs, then a sniff
        motion.oscillate(self.squash.scale, t0, peak, [1.2, -1.8], self._period(t0, peak, 22),
                         base=[100, 100], wrap=False)
        motion.oscillate(self.squash.scale, peak, calm, [2.6, -4.0], self._period(peak, calm, 16),
                         base=[100, 100], wrap=False)
        motion.oscillate(self.head.rotation, t0, calm, 2.2, self._period(t0, calm, 32), wrap=False)
        self.squash.scale.key(calm + 6, [97, 104], "back_out")
        self.squash.scale.key(calm + 14, [100, 100], "smooth")
        if cover and self.arm_l is not None:
            self.hold_pose(peak, calm, "cover", 10, 12)
        return t1

    def _tear_path(self, side):
        S = self.S
        ex, ey = self.at("eye_" + side)
        out = -1 if side == "l" else 1
        return [(ex + out * S * 0.06, ey + S * 0.045), (ex + out * S * 0.15, ey + S * 0.13),
                (self.hx + out * S * 0.41, self.hy + S * 0.23)]

    def shed_tears(self, times: Sequence[float], side: str = "r", color=None, puddle: bool = True,
                   end: Optional[float] = None):
        """A few single tears (sad, touched): each wells up at the eye at `times`,
        rolls down the cheek, drips and splashes. For the crescendo use cry(style="drops")."""
        S, (gx, gy) = self.S, self.ground
        pud_parent = None
        if puddle:
            pud_parent = Group("puddles", (gx, gy))
            kids = self.root.children
            kids.insert(kids.index(self.shadow) + 1 if self.shadow in kids else 0, pud_parent)
        return kawaii.tear_drops(self.fx, self._tear_path(side), gy + S * 0.012, times, S * 0.12,
                                 color=color or kawaii.TEAR, puddle_parent=pud_parent, puddle_width=S * 0.34,
                                 end=end if end is not None else (self.sticker.end if self.sticker else None),
                                 puddle=puddle, name="tear_" + side)

    def flush(self, t_in: float, t_full: float, t_out: float, t_gone: float, color="#FF5A5A",
              amount: float = 80, direction: str = "up", reach: float = 0.7):
        """Colour fills the face like a thermometer: red rising from the chin with
        anger, pink up to the cheeks when shy (reach ~0.45), pale blue draining
        down from the top in shock (direction="down"). A soft gradient edge moves
        t_in -> t_full, holds, and runs back out t_out -> t_gone. Drawn over the
        fur but under the shading, outline and face. reach = share of the head."""
        from .core import Gradient, Shape
        from .color import with_alpha
        skull = self.head.find("skull")
        fill = skull.find("fill") if skull is not None else None
        if fill is None:
            return t_gone
        S = self.S
        top, bottom = self.hy - S * 0.44, self.hy + S * 0.42
        x = self.hx
        src = bottom if direction == "up" else top
        sign = -1 if direction == "up" else 1
        span = (bottom - top) * reach
        soft = S * 0.16
        grad = Gradient.linear((x, src), (x + 0.5, src + sign * soft),
                               [(0, color), (0.62, color), (1, with_alpha(color, 0))])
        hidden = [x + 0.5, src + sign * soft * 0.5]
        shown = [x + 0.5, src + sign * (span + soft)]
        grad.end.key(t_in, hidden, "soft_out").key(t_full, shown, "hold")
        grad.end.key(t_out, shown, "in_out").key(t_gone, hidden, "hold")
        ov = Shape("flush", "sh", fill=grad, pivot=fill.pivot)
        ov.geoms = fill.geoms
        skull.children.insert(skull.children.index(fill) + 1, ov)
        ov.opacity.key(t_in, 0, "out").key(t_in + 4, amount, "hold")
        ov.opacity.key(t_gone - 4, amount, "in").key(t_gone, 0, "hold")
        return t_gone

    def _head_to_canvas(self, p, t):
        """Where a point drawn on the head is at frame t (head tilt about the neck)."""
        hr = self.head.rotation
        ang = math.radians(hr.value_at(t) if hr.keys else hr.static)
        nx, ny = self.head.pivot
        x, y = p[0] - nx, p[1] - ny
        return (nx + x * math.cos(ang) - y * math.sin(ang), ny + x * math.sin(ang) + y * math.cos(ang))

    def nervous(self, t0: float, t1: float, expression: str = "worried", sweat_color=None,
                first_gap: float = 40, last_gap: float = 14):
        """Nervous laugh: wobbly smile, eyes darting, fidgeting paws, a big anime
        sweat drop that grows on the side of the head, and sweat beads that run
        down and drip off faster and faster. Loops."""
        S, (gx, gy) = self.S, self.ground
        col = sweat_color or kawaii.TEAR
        D = t1 - t0
        self.expression(t0, expression)
        # darting eyes: left, right, left ... back to centre
        for k, t in enumerate([t0 + D * f for f in (0.12, 0.3, 0.48, 0.66, 0.82)]):
            self.face.look(t, (-1 if k % 2 == 0 else 1) * S * 0.035, 0, "strong")
        self.face.look(t1 - 6, 0, 0, "smooth")
        motion.tremble(self.squash, t0 + 6, t1 - 6, 1.2, 6, seed=3)
        if self.arm_l is not None:
            self.hold_pose(t0, t1, "hold", 10, 10)
            motion.oscillate(self.arm_l.rotation, t0 + 10, t1 - 10, 5, 8, base=POSES["hold"][0], wrap=False)
            motion.oscillate(self.arm_r.rotation, t0 + 10, t1 - 10, 5, 8, phase=4, base=-POSES["hold"][1],
                             wrap=False)
        big = kawaii.sweat_drop(self.head_fx, (self.hx + S * 0.33, self.hy - S * 0.22), S * 0.16, col,
                                line=self.line, name="big_sweat")
        big.scale.key(t0, [0, 0], "back_out").key(t0 + 14, [100, 100], "smooth")
        big.position.key(t0 + 14, list(big.pivot), "in_out").key(t1 - 14, [big.pivot[0], big.pivot[1] + S * 0.1], "smooth")
        big.scale.key(t1 - 14, [100, 100], "in").key(t1 - 6, [0, 0], "hold")
        for k, side in enumerate(("l", "r")):
            out = -1 if side == "l" else 1
            path = [(self.hx + out * S * 0.4, self.hy - S * 0.12), (self.hx + out * S * 0.46, self.hy + S * 0.04),
                    (self.hx + out * S * 0.45, self.hy + S * 0.2)]
            spawns = kawaii.tear_schedule(t0 + 8 + k * 14, t1, first_gap, last_gap, life=36, tail=8)
            kawaii.tear_drops(self.fx, path, gy - S * 0.02, spawns, S * 0.075, color=col, puddle=False,
                              splash=True, name="sweat_" + side)
        return t1

    def doze(self, t0: float, t1: float, bubble: bool = True, zzz_color="#8C86D8", bubble_color="#BFE6FF"):
        """Nodding off, the anime way: drowsy, the head droops... snaps awake...
        droops again and falls asleep with a snot bubble that swells with each
        breath, then POP - startled awake (= frame 0 again, loops)."""
        S = self.S
        D = t1 - t0
        self.face.add("snooze", eyes="closed", mouth="o", cheeks="soft", mscale=0.55)
        a1, jerk, a2, deep, pop = (t0 + D * f for f in (0.0, 0.3, 0.38, 0.55, 0.88))
        hr = self.head.rotation
        self.expression(t0, "sleepy")
        hr.key(t0, 0, "in_sine").key(jerk, 13, "expo_out")           # slow droop ...
        hr.key(jerk + 5, -3, "smooth").key(jerk + 14, 0, "smooth")    # ... snaps up
        self.expression(jerk, "surprised")
        self.ears_flop(jerk, -12, 4)
        self.expression(jerk + 12, "sleepy")
        hr.key(a2, 0, "in_sine").key(deep, 14, "smooth")              # droops again
        self.expression(deep - 6, "snooze")
        P = (pop - deep) / 2
        motion.oscillate(hr, deep, pop, 2.5, P, base=14, wrap=False)
        motion.breathe(self.squash, deep, pop, 0.04, P)
        hr.key(pop, 14, "expo_out").key(pop + 5, -4, "smooth").key(t1, 0, "smooth")
        self.expression(pop + 1, "surprised")
        self.ears_flop(pop + 1, -14, 4)
        self.expression(t1 - 6, "sleepy")
        mx, my = self.at("mouth")
        if bubble:
            bx, by = mx + S * 0.07, my - S * 0.06
            b = self.head_fx.group("snot", (bx, by))
            b.circle((bx, by), S * 0.075, fill=bubble_color, stroke=Stroke(shade(bubble_color, 0.35), S * 0.012),
                     name="bubble").fill_opacity.set(80)
            b.ellipse((bx - S * 0.025, by - S * 0.03), (S * 0.04, S * 0.028), fill="#FFFFFF", opacity=90,
                      name="shine").rotation.set(-30)
            b.scale.key(t0, [0, 0], "hold").key(deep, [0, 0], "smooth")
            for k in range(2):
                a = deep + k * P
                b.scale.key(a + P * 0.5, [100 + 40 * k, 100 + 40 * k], "smooth")
                b.scale.key(a + P, [45 + 20 * k, 45 + 20 * k], "smooth")
            b.scale.key(pop - 4, [190, 190], "in").key(pop, [230, 230], "expo_out")
            b.scale.key(pop + 1, [0, 0], "hold")
            def droplet(g, c, k):
                d = g.group("spray", c)
                d.circle(c, S * 0.022, fill=bubble_color, stroke=Stroke(shade(bubble_color, 0.35), S * 0.008))
                return d
            particles.burst(self.fx, droplet, self._head_to_canvas((bx, by), pop), t=pop, count=6,
                            distance=S * 0.18, frames=12, gravity=S * 0.08)
        zz = self.fx.group("doze_z", (self.hx, self.hy))
        particles.rise(zz, lambda g, c, k: parts.zzz(g, c, S * (0.12 + 0.04 * k), zzz_color, outline=self.line),
                       (self.hx + S * 0.56, self.hy - S * 0.36), 2, deep, pop, height=S * 0.3, drift=S * 0.08,
                       seed=2, sway_px=6)
        zz.opacity.key(deep - 1, 0, "hold").key(deep, 100, "hold").key(pop, 0, "hold")
        return t1

    def angry(self, t0: float, t1: float, expression: str = "angry", mark: bool = True, steam: bool = True,
              mark_color="#FF4F5E", steam_color="#FFFFFF"):
        """Fuming: vein mark throbbing, trembling, fists, steam puffs. The mark
        and steam exist only inside [t0, t1] (pop in, gone at t1)."""
        self.expression(t0, expression)
        S = self.S
        if mark:
            m = kawaii.anger_mark(self.head_fx, self.at("corner_r"), S * 0.17, mark_color)
            motion.heartbeat(m, t0 + 8, t1 - 6, self._period(t0, t1, 30), 1.25, 1.1)
            m.opacity.key(t0 - 1, 0, "hold").key(t0, 100, "hold").key(t1 - 6, 100, "hold").key(t1 - 5, 0, "hold")
            m.scale.key(t0, [0, 0], "back_out").key(t0 + 8, [100, 100], "hold")
        motion.tremble(self.root, t0, t1, S * 0.006, 4)
        if self.arm_l is not None:
            self.hold_pose(t0, t1, "fists", 6, 10)
            motion.oscillate(self.arm_l.rotation, t0 + 6, t1 - 10, 4, 6, base=POSES["fists"][0], wrap=False)
            motion.oscillate(self.arm_r.rotation, t0 + 6, t1 - 10, 4, 6, phase=3, base=-POSES["fists"][1], wrap=False)
        if steam:
            for k, side in enumerate((-1, 1)):
                c = (self.hx + side * S * 0.13, self.hy - S * 0.44)
                particles.rise(self.fx, lambda g, cc, j: parts.puff(g, cc, S * 0.2, steam_color, self.line), c,
                               2, t0, t1, life=(t1 - t0) * 0.5, height=S * 0.22, drift=side * S * 0.14,
                               seed=5 + k, start_scale=0.35, name="steam")
        return t1

    def love(self, t0: float, t1: float, expression: str = "love", hearts: int = 3, pose: Optional[str] = "cheeks"):
        """In love: heart eyes, hearts floating up, swaying."""
        self.expression(t0, expression)
        S = self.S
        particles.rise(self.fx, lambda g, c, k: parts.heart(g, c, S * (0.14 + 0.03 * (k % 2)), "#FF5C7A"),
                       (self.hx, self.hy - S * 0.42), hearts, t0, t1, height=S * 0.35, drift=S * 0.22, seed=4)
        motion.oscillate(self.squash.rotation, t0, t1, 5, self._period(t0, t1, 60), wrap=self._wrap(t0, t1))
        if pose and self.arm_l is not None:
            self.hold_pose(t0, t1, pose, 10, 12)
        self.auto_blink(t0, t1, 90, 40)
        return t1

    def shy(self, t0: float, t1: float, expression: str = "shy"):
        """Bashful: paws to cheeks, sway, looking away."""
        self.expression(t0, expression)
        if self.arm_l is not None:
            self.hold_pose(t0, t1, "cheeks", 12, 12)
        motion.oscillate(self.squash.rotation, t0, t1, 6, self._period(t0, t1, 50), wrap=self._wrap(t0, t1))
        motion.oscillate(self.head.rotation, t0, t1, 4, self._period(t0, t1, 50), phase=6, wrap=self._wrap(t0, t1))
        return t1

    def shock(self, t0: float, t1: float, expression: str = "shock"):
        """Startle: jolt up with arms out, shock lines, then frozen tremble."""
        self.expression(t0, expression)
        S = self.S
        px, py = self.root.pivot
        self.root.position.key(t0, [px, py], "out").key(t0 + 5, [px, py - S * 0.08], "in")
        self.root.position.key(t0 + 11, [px, py], "hold")
        motion.squash(self.squash, t0 + 11, 0.12, 3, 8)
        lines = kawaii.shock_lines(self.fx, (self.hx, self.hy), S * 0.56, 5, S * 0.12, 60, color=self.line)
        motion.pop_in(lines, t0 + 3, 8)
        lines.opacity.key(t1 - 8, 100, "smooth").key(t1, 0, "hold")
        g = kawaii.gloom(self.head_fx, (self.hx, self.hy - S * 0.22), S * 0.36, S * 0.16)
        g.opacity.key(t0, 0, "smooth").key(t0 + 12, 85, "hold").key(t1 - 8, 85, "smooth").key(t1, 0, "hold")
        if self.arm_l is not None:
            self.pose(t0, "yay", 5, "out")
            self.pose(t0 + 22, "open", 10, "smooth")
            self.pose(t1 - 10, "rest", 10, "smooth")
        motion.tremble(self.head, t0 + 16, t1 - 10, S * 0.004, 3)
        return t1

    def sleep(self, t0: float, t1: float, expression: str = "sleepy", color="#8C86D8"):
        """Dozing: slow deep breaths, head drooping, Zzz drifting up."""
        self.expression(t0, expression)
        S = self.S
        P = self._period(t0, t1, 60 if (t1 - t0) < 150 else 90)
        motion.breathe(self.squash, t0, t1, 0.05, P)
        motion.oscillate(self.head.rotation, t0, t1, 3, P, base=6, wrap=self._wrap(t0, t1))
        particles.rise(self.fx, lambda g, c, k: parts.zzz(g, c, S * (0.09 + 0.03 * k), color, outline=self.line),
                       self.at("corner_r"), 3, t0, t1, height=S * 0.3, drift=S * 0.18, seed=2, sway_px=8)
        return t1

    def dance(self, t0: float, t1: float, expression: str = "joy", beat: float = 30):
        """Side-to-side groove: body sways on the beat, arms alternate, little bobs."""
        self.expression(t0, expression)
        n = max(2, round((t1 - t0) / beat))
        B = (t1 - t0) / n
        px, py = self.root.pivot
        for k in range(n + 1):
            t = t0 + k * B
            side = 1 if k % 2 else -1
            last = k == n
            self.squash.rotation.key(t, 0 if (k == 0 or last) else side * 8, "smooth")
            self.root.position.key(t, [px, py], "out")
            if not last:
                self.root.position.key(t + B / 2, [px, py - self.S * 0.04], "in")
            if self.arm_l is not None and not last:
                self.pose(t, (150, 20) if side > 0 else (20, 150), min(8, B * 0.4), "back_out")
        if self.arm_l is not None:
            self.pose(t1 - 8, "rest", 8, "smooth")
        motion.oscillate(self.head.rotation, t0, t1, 5, B * 2, phase=B * 0.3, wrap=self._wrap(t0, t1))
        return t1

    # ---- framing: use the canvas edges ------------------------------------ #
    def _canvas(self) -> float:
        return float(self.sticker.size) if self.sticker is not None else 512.0

    def _crop(self, *edges):
        names = {"l": "left", "r": "right", "t": "top", "b": "bottom"}
        if self.sticker is not None:
            self.sticker.crop.update(names.get(e, e) for e in edges)

    def _edge_dx(self, side, vis, edge):
        """Root x offset that leaves `vis` x S of the head showing past `edge`."""
        S = self.S
        if side == "l":
            return (0.0 if edge is None else edge) + vis * S - (self.hx + 0.5 * S)
        return (self._canvas() if edge is None else edge) - vis * S - (self.hx - 0.5 * S)

    def peek(self, t0: float, t1: float, side: str = "l", wall=None, tilt: float = 14,
             expression: str = "joy", shy: str = "neutral", wave: bool = True, hiding: float = 0.4,
             shown: float = 0.78, wall_width: Optional[float] = None, paws: Optional[str] = None):
        """Peek in from a side of the sticker: hiding with one eye showing, lean
        out, wave with the inner paw, duck back (loops).
        side     'l' | 'r' - which edge it hides behind.
        wall     None: the canvas edge is the hiding place (cropped on purpose);
                 a colour: a wall / door-frame slab is drawn in front at that edge.
        hiding / shown  how much of the head (x size) shows hidden / leaning out."""
        S, W = self.S, self._canvas()
        ww = wall_width if wall_width is not None else S * 0.26
        edge = ((ww if side == "l" else W - ww) if wall else None)
        m = 1 if side == "l" else -1
        px, py = self.root.pivot
        d_in, d_out = self._edge_dx(side, hiding, edge), self._edge_dx(side, shown, edge)
        D = t1 - t0
        a, b = t0 + D * 0.12, t1 - D * 0.2
        pos, rot = self.root.position, self.root.rotation
        lift = lambda deg: py - math.sin(math.radians(abs(deg) * 1.1)) * self.Bw * 0.55   # tilted feet stay on the floor
        y_in, y_out = lift(6), lift(tilt * 1.1)
        pos.key(t0, [px + d_in, y_in], "smooth")
        pos.key(a, [px + d_in, y_in], "back_out")
        pos.key(a + 16, [px + d_out, y_out], "smooth")
        pos.key(b, [px + d_out, y_out], "in_out")
        pos.key(b + 14, [px + d_in, y_in], "smooth")
        pos.key(t1, [px + d_in, y_in], "smooth")
        rot.key(t0, m * 3, "sine")
        rot.key(a, m * 6, "back_out")
        rot.key(a + 16, m * tilt, "smooth")
        rot.key(b, m * tilt, "in_out")
        rot.key(b + 14, m * 3, "sine")
        rot.key(t1, m * 3, "sine")
        self.expression(t0, shy)
        self.expression(a + 4, expression)
        self.expression(b + 6, shy)
        self.blink([a - 8, (a + b) / 2 + 9])
        self.ears_flop(a + 2, -m * 8, 6)
        if paws and self.arm_l is not None:            # e.g. "cheeks" for a shy peek
            self.hold_pose(a + 8, b + 6, paws, 10, 10)
        elif wave and self.arm_l is not None:
            self.wave(a + 12, b + 4, side="r" if side == "l" else "l", expression=expression)
        if wall:
            col = wall if isinstance(wall, str) else "#FFD45C"
            x0, x1 = (-S * 0.3, edge) if side == "l" else (edge, W + S * 0.3)
            g = self.parent.group("wall", ((x0 + x1) / 2, W / 2))
            r = S * 0.07
            pts = [(x0, -S * 0.3), (x1, -S * 0.3), (x1, W + S * 0.3), (x0, W + S * 0.3)]
            toon(g, rounded_polygon_path(pts, r), col, self.line, self.lw_head, shade=S * 0.05,
                 shade_color=multiply(col), name="slab")
            fx = edge - m * S * 0.075
            g.path(brush_path([(fx, W * 0.1), (fx, W * 0.9)], S * 0.03, (0.4, 0.4), samples=8),
                   fill="#FFFFFF", opacity=55, name="shine")
            self.wall = g
            self._crop(side, "t", "b")
        else:
            self._crop(side)
        return t1

    def _travel(self, t0: float, t1: float, points: Sequence[Sequence[float]], height: Optional[float] = None,
                lean: float = 9, arms: Optional[str] = "dance", spin_leg: Optional[int] = None):
        """Hop from point to point (ground positions): crouch, airborne glide,
        squash on landing. Root carries the travel, squash the hop, shadow shrinks."""
        S = self.S
        px, py = self.root.pivot
        h = height if height is not None else S * 0.16
        legs = len(points) - 1
        L = (t1 - t0) / legs
        pos, sq, ss = self.root.position, self.squash.position, self.squash.scale
        for k in range(legs):
            a = t0 + k * L
            ta, tl = a + L * 0.2, a + L * 0.74
            p0, p1 = list(points[k]), list(points[k + 1])
            pos.key(a, p0, "linear")
            pos.key(ta, p0, "sine")
            pos.key(tl, p1, "linear")
            sq.key(a, [px, py], "linear")
            sq.key(ta, [px, py], "rise")
            sq.key((ta + tl) / 2, [px, py - h], "fall")
            sq.key(tl, [px, py], "linear")
            ss.key(a, [100, 100], "out")
            ss.key(ta - 1, [113, 88], "expo_out")
            ss.key(ta + 4, [92, 109], "smooth")
            ss.key(tl - 1, [96, 104], "out")
            ss.key(tl + 2, [114, 87], "back_out")
            ss.key(min(a + L - 1, tl + 9), [100, 100], "smooth")
            if self.shadow is not None:
                self.shadow.scale.key(ta, [100, 100], "rise")
                self.shadow.scale.key((ta + tl) / 2, [66, 66], "fall")
                self.shadow.scale.key(tl, [100, 100], "smooth")
            dirx = (p1[0] - p0[0])
            tilt = lean * (1 if dirx > 0 else -1 if dirx < 0 else (1 if k % 2 else -1))
            self.squash.rotation.key(a, 0, "smooth")
            self.squash.rotation.key(ta + 2, tilt, "smooth")
            self.squash.rotation.key(tl + 2, -tilt * 0.4, "smooth")
            self.squash.rotation.key(a + L, 0, "smooth")
            if spin_leg == k:
                self.root.scale.key(ta, [100, 100], "in_sine")
                self.root.scale.key((ta + tl) / 2, [-100, 100], "out_sine")
                self.root.scale.key(tl, [100, 100], "smooth")
            if arms == "dance" and self.arm_l is not None:
                self.pose(a + 2, (155, 25) if k % 2 == 0 else (25, 155), min(10, L * 0.3), "back_out")
            elif arms and self.arm_l is not None:
                self.pose(ta - 2, arms, 6, "out")
                self.pose(tl - 3, "rest", 10, "back_out")
            self.ears_flop(ta, 14, 5)
            self.ears_flop(tl, -10, 4)
        pos.key(t1, list(points[-1]), "linear")
        if arms == "dance" and self.arm_l is not None:
            self.pose(t1 - 8, "rest", 8, "smooth")
        return t1

    def dance_around(self, t0: float, t1: float, spots: Optional[Sequence[Sequence[float]]] = None,
                     expression: str = "joy", height: Optional[float] = None, spin: bool = True):
        """Dance ALL AROUND the sticker: hop from spot to spot (ground points),
        arms swapping up, leaning into each hop, one twirl. Default spots make a
        loop (centre -> left -> right -> centre); give your own to fit the frame."""
        S = self.S
        px, py = self.root.pivot
        if spots is None:
            spots = [(px, py), (px - S * 0.48, py - S * 0.04), (px, py - S * 0.2), (px + S * 0.48, py - S * 0.04),
                     (px, py)]
        self.expression(t0, expression)
        motion.oscillate(self.head.rotation, t0, t1, 6, self._period(t0, t1, 30), wrap=False)
        return self._travel(t0, t1, spots, height, spin_leg=(len(spots) - 1) // 2 if spin else None)

    def enter(self, t0: float, t1: float, frm: str = "l", hops: int = 2, expression: str = "joy",
              height: Optional[float] = None):
        """Hop in from off the canvas ('l' | 'r' | 'b') to the ground spot."""
        return self._enter_exit(t0, t1, frm, hops, expression, height, entering=True)

    def exit(self, t0: float, t1: float, to: str = "r", hops: int = 2, expression: str = "joy",
             height: Optional[float] = None):
        """Hop off the canvas ('l' | 'r' | 'b') from the ground spot."""
        return self._enter_exit(t0, t1, to, hops, expression, height, entering=False)

    def _enter_exit(self, t0, t1, edge, hops, expression, height, entering):
        S, W = self.S, self._canvas()
        px, py = self.root.pivot
        if edge == "l":
            far = [px - (self.hx + 0.62 * S), py]
        elif edge == "r":
            far = [px + (W - self.hx + 0.62 * S), py]
        else:
            far = [px, py + (py - self.top) + S * 0.1]
        pts = [[far[0] + (px - far[0]) * k / hops, far[1] + (py - far[1]) * k / hops] for k in range(hops + 1)]
        if not entering:
            pts = pts[::-1]
        self.expression(t0, expression)
        self._crop(edge)
        return self._travel(t0, t1, pts, height, arms="yay")

    # ---- lying down: sleep on the floor ----------------------------------- #
    def _lie_target(self, side):
        S = self.S
        px, py = self.root.pivot
        m = 1 if side == "r" else -1
        H = py - self.top
        return [px - m * H * 0.4, py - S * 0.52], m * 90

    def _lie_point(self, p, side):
        """Where rest-pose point p ends up once lying (for effects outside the rig)."""
        (tx, ty), ang = self._lie_target(side)
        px, py = self.root.pivot
        a = math.radians(ang)
        x, y = p[0] - px, p[1] - py
        return (x * math.cos(a) - y * math.sin(a) + tx, x * math.sin(a) + y * math.cos(a) + ty)

    def lie_down(self, t: float, frames: float = 20, side: str = "r", expression: Optional[str] = "sleepy"):
        """Flop over onto one side ('r' = head to the right) and stay down."""
        (tx, ty), ang = self._lie_target(side)
        px, py = self.root.pivot
        pos, rot = self.root.position, self.root.rotation
        cur_p = pos.value_at(t) if pos.keys else pos.static
        cur_r = rot.value_at(t) if rot.keys else rot.static
        pos.key(t, list(cur_p), "in")
        pos.key(t + frames * 0.7, [tx, ty - self.S * 0.03], "out")      # a little bounce up on impact
        pos.key(t + frames, [tx, ty], "smooth")
        rot.key(t, cur_r, "in")
        rot.key(t + frames * 0.7, ang * 1.04, "out")
        rot.key(t + frames, ang, "smooth")
        if expression:
            self.expression(t + frames * 0.5, expression)
        self._lying = side
        return t + frames

    def nap(self, t0: float, t1: float, expression: str = "sleepy", zzz: bool = True, color="#8C86D8"):
        """Sleep while lying (after lie_down): slow breaths + Zzz rising straight up."""
        side = getattr(self, "_lying", "r")
        S = self.S
        self.expression(t0, expression)
        P = self._period(t0, t1, 70)
        motion.breathe(self.squash, t0, t1, 0.045, P)
        if zzz:
            hx, hy = self._lie_point((self.hx + S * 0.1, self.hy), side)
            g = self.parent.group("nap_fx", (hx, hy))
            particles.rise(g, lambda gg, c, k: parts.zzz(gg, c, S * (0.1 + 0.035 * k), color),
                           (hx, hy - S * 0.42), 3, t0, t1, height=S * 0.36, drift=S * 0.12, seed=2, sway_px=8)
            g.opacity.key(t0 - 1, 0, "hold")          # only while napping
            g.opacity.key(t0, 100, "hold")
            g.opacity.key(t1, 0, "hold")
        return t1

    def get_up(self, t: float, frames: float = 16, expression: Optional[str] = "happy"):
        """Spring back up from lying."""
        px, py = self.root.pivot
        pos, rot = self.root.position, self.root.rotation
        cur_p = pos.value_at(t) if pos.keys else pos.static
        cur_r = rot.value_at(t) if rot.keys else rot.static
        pos.key(t, list(cur_p), "out")                 # no overshoot: it must not sink below the floor
        pos.key(t + frames, [px, py], "smooth")
        rot.key(t, cur_r, "out")
        rot.key(t + frames, 0, "smooth")
        if expression:
            self.expression(t + 2, expression)
        self._lying = None
        return t + frames

    def nod(self, t0: float, t1: float, expression: str = "happy", times: int = 2):
        self.expression(t0, expression)
        motion.nod(self.head, t0 + 2, times, 10, 8)
        return t1

    def no(self, t0: float, t1: float, expression: str = "pout", swings: int = 4):
        self.expression(t0, expression)
        motion.shake(self.head, t0 + 2, 10, swings, 6)
        return t1

    def clap(self, t0: float, t1: float, expression: str = "joy", every: float = 10):
        """Clapping paws in front of the chest."""
        self.expression(t0, expression)
        if self.arm_l is None:
            return t1
        self.pose(t0, "hold", 8)
        t = t0 + 8
        while t + every <= t1 - 10:
            self.pose(t, (-62, -62, 0.95, 0.95), every * 0.4, "in")
            self.pose(t + every * 0.4, "hold", every * 0.6, "out")
            t += every
        self.pose(t1 - 10, "rest", 10, "smooth")
        motion.oscillate(self.squash.scale, t0, t1, [0, 2], every, base=[100, 100], wrap=self._wrap(t0, t1))
        return t1

    def think(self, t0: float, t1: float, expression: str = "neutral", mark: str = "?", mark_color="#7C83FD"):
        self.expression(t0, expression)
        if self.arm_l is not None:
            self.hold_pose(t0, t1, "think", 12, 12)
        self.head.rotation.key(t0, 0, "smooth").key(t0 + 14, -8, "smooth").key(t1 - 12, -8, "smooth").key(t1, 0)
        q = parts.mark(self.fx, self.at("beside_r"), self.S * 0.2, mark, mark_color, outline=self.line)
        motion.pop_in(q, t0 + 10, 10)
        q.opacity.key(t1 - 8, 100, "smooth").key(t1, 0, "hold")
        motion.oscillate(q.rotation, t0 + 20, t1 - 8, 8, 30, wrap=False)
        self.auto_blink(t0, t1, 60, 30)
        return t1


# ---------------------------------------------------------------------------- #
#  accessories & props
# ---------------------------------------------------------------------------- #
ACCESSORIES = ("bow", "flower", "crown", "party_hat", "nightcap", "sunglasses", "glasses", "headband")
PROPS = ("heart", "gift", "cup", "balloon", "sign", "flower", "star", "phone")


def _wear(ch: "Character", kind: str, color=None, side: str = "r") -> Group:
    S, hx, hy, L = ch.S, ch.hx, ch.hy, ch.line
    m = 0 if side in ("c", "center") else 1 if side == "r" else -1     # "c" = top centre, between the ears
    fx, fy = ch.face.cx, ch.face.cy
    w = (S * 0.012, S * 0.024)
    g = ch.head.group(kind, (hx, hy - S * 0.4))
    if kind == "bow":
        c = color or "#FF6F91"
        bx, by = hx + m * S * 0.28, hy - S * (0.34 if m else 0.385)
        for k in (-1, 1):
            toon(g, rounded_polygon_path([(bx, by), (bx + k * S * 0.16, by - S * 0.09), (bx + k * S * 0.16, by + S * 0.09)],
                                         S * 0.04), c, L, w, shade=S * 0.025, shade_color=multiply(c), name="loop")
        toon(g, ellipse_path(bx, by, S * 0.045, S * 0.05), shade(c, 0.1), L, w, name="knot")
    elif kind == "flower":
        c = color or "#FFB3C7"
        bx, by = hx + m * S * 0.3, hy - S * (0.33 if m else 0.39)
        for k in range(5):
            a = math.radians(-90 + 72 * k)
            toon(g, ellipse_path(bx + math.cos(a) * S * 0.06, by + math.sin(a) * S * 0.06, S * 0.05, S * 0.05), c, L,
                 w, name="petal")
        toon(g, ellipse_path(bx, by, S * 0.035, S * 0.035), "#FFD45C", L, w, name="centre")
    elif kind == "crown":
        c = color or "#FFD45C"
        y0 = hy - S * 0.36
        pts = [(hx - S * 0.18, y0), (hx - S * 0.2, y0 - S * 0.17), (hx - S * 0.09, y0 - S * 0.08), (hx, y0 - S * 0.2),
               (hx + S * 0.09, y0 - S * 0.08), (hx + S * 0.2, y0 - S * 0.17), (hx + S * 0.18, y0)]
        toon(g, rounded_polygon_path(pts, S * 0.02), c, L, w, shade=S * 0.03, shade_color=multiply(c), name="crown")
        for x in (-0.09, 0, 0.09):
            g.ellipse((hx + x * S, y0 - S * 0.04), (S * 0.04, S * 0.04), fill="#FF6F91", name="gem")
    elif kind == "party_hat":
        c = color or "#7FC8F8"
        base_y = hy - S * 0.33
        tip = (hx + m * S * 0.06, hy - S * 0.72)
        cone = rounded_polygon_path([(hx - S * 0.15, base_y), tip, (hx + S * 0.15, base_y)], S * 0.03)
        toon(g, cone, c, L, w, shade=S * 0.03, shade_color=multiply(c), name="cone")
        for k, yy in enumerate((0.42, 0.55)):
            y = hy - S * yy
            half = S * 0.15 * (hy - S * 0.72 - y) / (hy - S * 0.72 - base_y)
            brush(g, [(hx - half + m * S * 0.02, y), (hx + half + m * S * 0.02, y)], "#FFFFFF", S * 0.025, (0.2, 0.2),
                  name="stripe")
        toon(g, ellipse_path(tip[0], tip[1], S * 0.04, S * 0.04), "#FFD45C", L, w, name="pom")
    elif kind == "nightcap":
        c = color or "#8F9BFF"
        base_y = hy - S * 0.3
        body = smooth_path([(hx - S * 0.36, base_y), (hx - S * 0.2, hy - S * 0.56), (hx + S * 0.12, hy - S * 0.62),
                            (hx + m * S * 0.4, hy - S * 0.42), (hx + m * S * 0.46, hy - S * 0.22),
                            (hx + m * S * 0.3, hy - S * 0.42), (hx + S * 0.36, base_y)])
        toon(g, body, c, L, w, shade=S * 0.04, shade_color=multiply(c), name="cap")
        toon(g, rounded_polygon_path([(hx - S * 0.4, base_y - S * 0.04), (hx + S * 0.4, base_y - S * 0.04),
                                      (hx + S * 0.4, base_y + S * 0.05), (hx - S * 0.4, base_y + S * 0.05)], S * 0.045),
             "#FFFFFF", L, w, name="brim")
        toon(g, ellipse_path(hx + m * S * 0.47, hy - S * 0.18, S * 0.05, S * 0.05), "#FFFFFF", L, w, name="pom")
    elif kind in ("sunglasses", "glasses"):
        g.set_pivot(fx, fy)
        dx, es = ch.face.dx, ch.face.eye_size
        for k in (-1, 1):
            c = (fx + k * dx, fy)
            if kind == "sunglasses":
                lens = rounded_polygon_path([(c[0] - es * 0.95, c[1] - es * 0.5), (c[0] + es * 0.95, c[1] - es * 0.5),
                                             (c[0] + es * 0.75, c[1] + es * 0.6), (c[0] - es * 0.75, c[1] + es * 0.6)],
                                            es * 0.3)
                toon(g, lens, "#2B2530", L, w, name="lens")
                brush(g, [(c[0] - es * 0.5, c[1] - es * 0.1), (c[0] - es * 0.1, c[1] - es * 0.32)], "#FFFFFF",
                      es * 0.14, (0.3, 0.3), opacity=70, name="glint")
            else:
                g.path(ellipse_path(c[0], c[1], es * 0.85, es * 0.8), stroke=(L, S * 0.018), name="rim")
        brush(g, [(fx - dx + es * 0.75, fy - es * 0.25), (fx, fy - es * 0.4), (fx + dx - es * 0.75, fy - es * 0.25)],
              L if kind == "glasses" else "#2B2530", S * 0.022, (0.1, 0.1), name="bridge")
    elif kind == "headband":
        c = color or "#FF6F91"
        band = kawaii.clip_above(mochi_path(hx, hy, S * 1.02, S * 0.86, n=2.08), lambda x: hy - S * 0.26, 64)
        inner = kawaii.clip_above(mochi_path(hx, hy, S * 0.94, S * 0.78, n=2.08), lambda x: hy - S * 0.2, 64)
        if band is not None:
            g.path(band, fill=c, name="band")
            if inner is not None:
                g.path(inner, fill=ch.fill, name="gap")
    else:
        raise ValueError(f"unknown accessory {kind!r}; one of {ACCESSORIES}")
    return g


def draw_prop(parent: Group, kind: str, center: Point, size: float = 100, color=None, line=LINE,
              label: Optional[str] = None) -> Group:
    """Pro-styled props: heart | gift | cup | balloon | sign | flower | star | phone.
    Returns a Group with its pivot at the centre."""
    cx, cy = center
    s = size
    w = (s * 0.025, s * 0.05)
    g = parent.group(kind, center)
    if kind == "heart":
        c = color or "#FF5C7A"
        from .geometry import heart_path
        toon(g, heart_path(cx, cy, s), c, line, w, shade=s * 0.12, shade_color=multiply(c), name="heart")
        g.ellipse((cx - s * 0.2, cy - s * 0.15), (s * 0.18, s * 0.12), fill="#FFFFFF", opacity=80,
                  name="shine").rotation.set(-35)
    elif kind == "gift":
        c = color or "#7FC8F8"
        box = rounded_polygon_path([(cx - s * 0.42, cy - s * 0.18), (cx + s * 0.42, cy - s * 0.18),
                                    (cx + s * 0.42, cy + s * 0.45), (cx - s * 0.42, cy + s * 0.45)], s * 0.06)
        toon(g, box, c, line, w, shade=s * 0.1, shade_color=multiply(c), name="box")
        lid = rounded_polygon_path([(cx - s * 0.48, cy - s * 0.32), (cx + s * 0.48, cy - s * 0.32),
                                    (cx + s * 0.48, cy - s * 0.12), (cx - s * 0.48, cy - s * 0.12)], s * 0.05)
        toon(g, lid, c, line, w, name="lid")
        g.rect((cx, cy + s * 0.06), (s * 0.16, s * 0.76), fill="#FF6F91", name="ribbon")
        for k in (-1, 1):
            toon(g, rounded_polygon_path([(cx, cy - s * 0.32), (cx + k * s * 0.26, cy - s * 0.5),
                                          (cx + k * s * 0.22, cy - s * 0.3)], s * 0.05), "#FF6F91", line, w, name="bow")
    elif kind == "cup":
        c = color or "#FFFFFF"
        body = rounded_polygon_path([(cx - s * 0.34, cy - s * 0.3), (cx + s * 0.34, cy - s * 0.3),
                                     (cx + s * 0.28, cy + s * 0.38), (cx - s * 0.28, cy + s * 0.38)], s * 0.08)
        handle = ellipse_path(cx + s * 0.38, cy, s * 0.14, s * 0.16)
        toon(g, handle, c, line, w, name="handle")
        g.ellipse((cx + s * 0.38, cy), (s * 0.12, s * 0.16), fill="#00000000", name="hole")
        toon(g, body, c, line, w, shade=s * 0.1, shade_color=multiply(c), name="cup")
        g.ellipse((cx, cy - s * 0.27), (s * 0.58, s * 0.1), fill="#9B6A4A", name="drink")
        for k in (-1, 1):
            brush(g, [(cx + k * s * 0.1, cy - s * 0.42), (cx + k * s * 0.06, cy - s * 0.56), (cx + k * s * 0.12, cy - s * 0.7)],
                  "#C9C3D9", s * 0.05, (0.3, 0.5), name="steam")
    elif kind == "balloon":
        c = color or "#FF6F91"
        brush(g, [(cx, cy + s * 0.48), (cx - s * 0.06, cy + s * 0.75), (cx + s * 0.03, cy + s * 1.0)], line, s * 0.025,
              (0.0, 0.0), name="string")
        toon(g, ellipse_path(cx, cy, s * 0.36, s * 0.44), c, line, w, shade=s * 0.1, shade_color=multiply(c),
             gloss=True, name="balloon")
        toon(g, rounded_polygon_path([(cx - s * 0.06, cy + s * 0.5), (cx, cy + s * 0.42), (cx + s * 0.06, cy + s * 0.5)],
                                     s * 0.02), c, line, w, name="knot")
    elif kind == "sign":
        c = color or "#FFF3D6"
        brush(g, [(cx, cy + s * 0.2), (cx, cy + s * 0.75)], "#B9834F", s * 0.08, (0.0, 0.0), name="stick")
        board = rounded_polygon_path([(cx - s * 0.6, cy - s * 0.3), (cx + s * 0.6, cy - s * 0.3),
                                      (cx + s * 0.6, cy + s * 0.25), (cx - s * 0.6, cy + s * 0.25)], s * 0.08)
        toon(g, board, c, line, w, shade=s * 0.06, shade_color=multiply(c), name="board")
        if label:
            try:
                from . import lettering
                lettering.text(g, label, center=(cx, cy - s * 0.02), size=s * 0.24, style="plain", color=line)
            except Exception:
                pass
    elif kind == "flower":
        c = color or "#FF8FB1"
        brush(g, [(cx, cy), (cx + s * 0.04, cy + s * 0.4), (cx, cy + s * 0.75)], "#6BBF59", s * 0.06, (0, 0), name="stem")
        toon(g, ellipse_path(cx + s * 0.12, cy + s * 0.42, s * 0.12, s * 0.06).rotated(-30, cx + s * 0.12, cy + s * 0.42),
             "#8FD67A", line, w, name="leaf")
        for k in range(6):
            a = math.radians(60 * k)
            toon(g, ellipse_path(cx + math.cos(a) * s * 0.14, cy + math.sin(a) * s * 0.14, s * 0.11, s * 0.11), c, line,
                 w, name="petal")
        toon(g, ellipse_path(cx, cy, s * 0.09, s * 0.09), "#FFD45C", line, w, name="centre")
    elif kind == "star":
        c = color or "#FFD45C"
        from .geometry import star_path
        toon(g, star_path(cx, cy, 5, s * 0.5, s * 0.25, roundness=0.35), c, line, w, shade=s * 0.1,
             shade_color=multiply(c), name="star")
    elif kind == "phone":
        c = color or "#5B5F7A"
        toon(g, rounded_polygon_path([(cx - s * 0.25, cy - s * 0.45), (cx + s * 0.25, cy - s * 0.45),
                                      (cx + s * 0.25, cy + s * 0.45), (cx - s * 0.25, cy + s * 0.45)], s * 0.08), c, line, w,
             name="phone")
        g.rect((cx, cy - s * 0.02), (s * 0.38, s * 0.66), s * 0.04, fill="#BFE6FF", name="screen")
    else:
        raise ValueError(f"unknown prop {kind!r}; one of {PROPS}")
    return g


def _wear_method(self, kind: str, color=None, side: str = "r") -> Group:
    """Put on an accessory (moves with the head): bow, flower, crown, party_hat,
    nightcap, sunglasses, glasses, headband."""
    g = _wear(self, kind, color, side)
    self.top = self._top()
    return g


def _hold_method(self, kind: str, size: Optional[float] = None, color=None, label=None,
                 pose: str = "hold") -> Group:
    """Hold a prop in front of the chest, paws over it (arms stay in front)."""
    S = self.S
    size = size or S * 0.42
    c = (self.ground[0], self.head_bottom + S * 0.12)
    side_held = kind in ("sign", "balloon", "flower") and pose == "hold" and self.arm_r is not None
    if side_held:                      # raised beside the body in the right paw
        pose = (POSES["rest"][0], 112, 1.0, 1.0)
        a = math.radians(112)
        sx, sy = self.arm_r.pivot
        hand = (sx + math.sin(a) * self.arm_len * 0.9, sy - math.cos(a) * self.arm_len * 0.9)
        drop = {"sign": 0.62, "balloon": 0.85, "flower": 0.55}[kind]
        c = (hand[0], hand[1] - size * drop)
    g = draw_prop(self.squash, kind, c, size, color, self.line, label)
    # move the prop just in front of the body, behind the arms
    kids = self.squash.children
    kids.remove(g)
    idx = kids.index(self.arm_l) if self.arm_l in kids else len(kids)
    kids.insert(idx, g)
    if self.arm_l is not None:
        p = POSES[pose] if isinstance(pose, str) else pose
        self.arm_l.rotation.set(p[0])
        self.arm_r.rotation.set(-p[1])
    self.prop = g
    self.top = self._top()
    return g


Character.wear = _wear_method
Character.hold = _hold_method
