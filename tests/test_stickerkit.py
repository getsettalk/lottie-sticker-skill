"""Unit + regression tests.  python -m unittest discover -s tests -v

Works with the standard library only; tests that need the renderer
(rlottie-python + Pillow) are skipped when it is not installed.
"""
import gzip
import json
import math
import os
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "lottie-sticker")
SCRIPTS = os.path.join(SKILL, "scripts")
EXAMPLES = os.path.join(SKILL, "examples")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, EXAMPLES)

from stickerkit import Gradient, Sticker, export, motion, render, svg, validate  # noqa: E402
from stickerkit.core import Prop  # noqa: E402

EXAMPLE_NAMES = ["bear_hi", "bunny_love", "bear_cry", "cat_cool", "chick_party", "dog_sleep", "panda_laugh",
                 "fox_angry", "couple_hug", "hug_text", "pack_fox", "flag_wave", "cat_svg",
                 "hamster_peek", "bunny_tears", "bear_sup"]


def build_example(name):
    g = runpy.run_path(os.path.join(EXAMPLES, name + ".py"), run_name="stickerkit_test")
    return g["s"]


class TestExamples(unittest.TestCase):
    def test_examples_pass_telegram_rules(self):
        for name in EXAMPLE_NAMES:
            with self.subTest(example=name):
                doc = export._opt.optimize(build_example(name).to_lottie())
                rep = validate.validate(doc, "telegram")
                errors = [i for i in rep["issues"] if i["severity"] == "error"]
                self.assertEqual(errors, [], validate.format_report(rep, name))
                self.assertLess(rep["stats"]["tgs_bytes"], 64 * 1024)

    @unittest.skipUnless(render.AVAILABLE, "rlottie-python + pillow not installed")
    def test_examples_loop_and_margin(self):
        for name in EXAMPLE_NAMES:
            with self.subTest(example=name):
                st = build_example(name)
                rep = validate.validate(st.to_lottie(), visual=True, allow_edges=tuple(st.crop))
                a = rep["visual"]
                self.assertLess(a["loop_seam_ratio"], 1.0, a)
                self.assertGreaterEqual(a["margin_px"], 12, a)   # edges in s.crop are cut on purpose
                self.assertGreater(a["motion"], 0.05, a)


class TestCore(unittest.TestCase):
    def test_tgs_is_gzipped_lottie_with_flag(self):
        s = Sticker("t", seconds=1)
        s.group("a").circle((256, 256), 100, fill="#FF0000")
        with tempfile.TemporaryDirectory() as d:
            p = export.write_tgs(s, os.path.join(d, "t.tgs"))
            with open(p, "rb") as fh:
                doc = json.loads(gzip.decompress(fh.read()))
        self.assertEqual(doc["tgs"], 1)
        self.assertEqual((doc["w"], doc["h"], doc["fr"], doc["op"]), (512, 512, 60, 60))

    def test_vertical_gradient_is_nudged(self):
        g = Gradient.vertical(256, 0, 512, "#FFFFFF", "#000000")
        out = g.to_lottie(Prop(100, "num"))
        self.assertNotEqual(out["s"]["k"][0], out["e"]["k"][0])

    def test_color_alpha_goes_to_opacity(self):
        s = Sticker("t", seconds=1)
        s.group("a").circle((256, 256), 100, fill="#FF000080")
        fills = []

        def walk(n):
            if isinstance(n, dict):
                if n.get("ty") == "fl":
                    fills.append(n)
                for v in n.values():
                    walk(v)
            elif isinstance(n, list):
                for v in n:
                    walk(v)
        walk(s.to_lottie())
        self.assertAlmostEqual(fills[0]["o"]["k"], 50.2, places=1)

    def test_every_non_final_key_has_easing(self):
        doc = build_example("bear_hi").to_lottie()
        bad = []

        def walk(n):
            if isinstance(n, dict):
                if n.get("a") == 1 and isinstance(n.get("k"), list):
                    for kf in n["k"][:-1]:
                        if not kf.get("h") and ("i" not in kf or "o" not in kf):
                            bad.append(kf)
                for v in n.values():
                    walk(v)
            elif isinstance(n, list):
                for v in n:
                    walk(v)
        walk(doc)
        self.assertEqual(bad, [])


class TestMotion(unittest.TestCase):
    def test_oscillate_is_seamless_with_phase(self):
        for phase in (0, 7, 13.5):
            p = Prop(0, "num")
            motion.oscillate(p, 0, 120, 10, period=40, phase=phase)
            self.assertAlmostEqual(p.value_at(0), p.value_at(120), places=4)
            # bezier quarter-waves approximate a true sine within ~1 %
            self.assertAlmostEqual(p.value_at(0), 10 * math.sin(-2 * math.pi * phase / 40), delta=0.15)

    def test_spring_decays(self):
        vals = motion.spring_values(120, 100, 10, 0.4)
        devs = [abs(v - 100) for _, v in vals]
        self.assertTrue(all(a >= b for a, b in zip(devs, devs[1:])))
        self.assertAlmostEqual(vals[-1][1], 100)

    def test_presets_return_end_inside_loop(self):
        s = Sticker("t", seconds=3)
        g = s.group("g", pivot=(256, 400))
        t = motion.jump(g, 0, body=g)
        self.assertLessEqual(t, s.end)


class TestPack(unittest.TestCase):
    def test_every_pack_sticker_passes(self):
        g = runpy.run_path(os.path.join(EXAMPLES, "pack_fox.py"), run_name="stickerkit_test")
        for name, emoji, sec, fn in g["PACK"]:
            with self.subTest(sticker=name):
                s = Sticker(name, seconds=sec)
                fn(s)
                rep = validate.validate(export._opt.optimize(s.to_lottie()), "telegram")
                self.assertTrue(rep["ok"], validate.format_report(rep, name))


class TestCharacters(unittest.TestCase):
    def test_every_species_action_and_expression_is_telegram_safe(self):
        from stickerkit import chibi, kawaii
        actions = ["idle", "wave", "hop", "laugh", "cry", "angry", "love", "shy", "shock", "sleep", "dance",
                   "nod", "no", "clap", "think"]
        for k, kind in enumerate(chibi.SPECIES):
            with self.subTest(kind=kind):
                s = Sticker(kind, seconds=2)
                body = ("stand", "sit", "head")[k % 3]
                ch = chibi.Character(s, kind, ground=(256, 476), size=240, body=body)
                getattr(ch, actions[k % len(actions)])(0, s.end)
                ch.wear(chibi.ACCESSORIES[k % len(chibi.ACCESSORIES)])
                if body != "head":
                    ch.hold(chibi.PROPS[k % len(chibi.PROPS)])
                rep = validate.validate(export._opt.optimize(s.to_lottie()), "telegram")
                self.assertTrue(rep["ok"], validate.format_report(rep, kind))
        s = Sticker("faces", seconds=1)
        face = kawaii.Face(s.group("h"), (256, 256), 300)
        for name in kawaii.EXPRESSIONS:
            face.add(name)
        face.set(0, "happy").set(30, "cry")
        face.blink([10, 40])
        self.assertTrue(validate.validate(s.to_lottie(), "telegram")["ok"])

    def test_clip_follows_curve(self):
        from stickerkit import kawaii
        from stickerkit.geometry import ellipse_path
        p = kawaii.clip_below(ellipse_path(0, 0, 100, 100), lambda x: 20 * math.sin(x / 15))
        self.assertGreater(len(p.v), 12)                      # the wavy edge was followed
        self.assertTrue(all(y >= -21 for _, y in p.v))


class TestSvg(unittest.TestCase):
    SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
      <defs><linearGradient id="g"><stop offset="0" stop-color="red"/><stop offset="1" stop-color="#00f"/></linearGradient></defs>
      <g id="body" transform="translate(50 50)"><circle r="40" fill="url(#g)" stroke="#000" stroke-width="4"/></g>
      <g id="eye"><ellipse cx="40" cy="45" rx="5" ry="7" fill="black" opacity=".5"/></g>
      <text>skip me</text>
    </svg>"""

    def test_ids_fit_and_warnings(self):
        s = Sticker("t", seconds=1)
        art = svg.load(s, self.SVG)
        self.assertEqual(set(art.ids), {"body", "eye"})
        self.assertTrue(any("text" in w for w in art.warnings))
        x, y = art.point(50, 50)
        self.assertTrue(200 < x < 312 and 200 < y < 312)
        rep = validate.validate(s.to_lottie(), "telegram")
        self.assertTrue(rep["ok"], validate.format_report(rep))


class TestValidator(unittest.TestCase):
    def base(self):
        return Sticker("t", seconds=1).to_lottie()

    def test_rejects_forbidden_features(self):
        doc = self.base()
        doc["layers"] = [{
            "ty": 4, "ind": 1, "ip": 0, "op": 60, "st": 0, "sr": 1, "ao": 0, "ddd": 0,
            "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [0, 0]},
                   "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}},
            "hasMask": True, "masksProperties": [{}],
            "shapes": [{"ty": "gr", "it": [{"ty": "sr"}, {"ty": "gs"}, {"ty": "rp"}, {"ty": "mm"},
                                           {"ty": "tr", "o": {"a": 0, "k": 100, "x": "time"}}]}],
        }, {"ty": 5, "ind": 2, "ip": 0, "op": 60, "ks": {}}]
        rep = validate.validate(doc, "telegram")
        codes = {i["code"] for i in rep["issues"] if i["severity"] == "error"}
        for code in ("mask", "star-shape", "gradient-stroke", "repeater", "merge-paths",
                     "layer-type", "expression"):
            self.assertIn(code, codes)
        self.assertFalse(rep["ok"])

    def test_limits(self):
        doc = self.base()
        doc.update({"w": 600, "fr": 24, "op": 400})
        codes = {i["code"] for i in validate.validate(doc)["issues"] if i["severity"] == "error"}
        self.assertTrue({"canvas", "fps", "duration"} <= codes)


class TestCli(unittest.TestCase):
    def test_new_build_validate(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, PYTHONPATH=SCRIPTS)
            run = lambda *a: subprocess.run([sys.executable, "-m", "stickerkit", *a], env=env,
                                            capture_output=True, text=True)
            self.assertEqual(run("new", "demo", "-o", d).returncode, 0)
            r = subprocess.run([sys.executable, os.path.join(d, "demo.py")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            tgs = os.path.join(d, "out", "demo.tgs")
            v = run("validate", tgs, "--no-visual")
            self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
            self.assertIn("[PASS]", v.stdout)
            self.assertEqual(run("convert", tgs, "--to", "thumb").returncode, 0)


if __name__ == "__main__":
    unittest.main()
