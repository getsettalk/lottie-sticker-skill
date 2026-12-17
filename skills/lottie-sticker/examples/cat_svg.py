"""SVG workflow: a cat drawn as a layered SVG (assets/cat.svg), animated by id.

Shows: svg.load (fits the art, keeps gradients / strokes / opacity), setting pivots
in SVG units with art.point(), head tilt, tail sway with phase, ear twitch, blink.
This is the path to use when the user gives an image: trace it as a layered SVG
(one <g id> per moving part), then animate exactly like this.
"""
import os

from _common import HERE, out

from stickerkit import Sticker, motion, svg

s = Sticker("cat_svg", seconds=2)
L = s.end
art = svg.load(s, os.path.join(HERE, "assets", "cat.svg"))

head = art["head"]
head.set_pivot(*art.point(100, 128))       # neck
motion.sway(head, 0, L, angle=5, period=L)
tail = art["tail"]
tail.set_pivot(*art.point(140, 150))       # where the tail meets the body
motion.sway(tail, 0, L, angle=16, period=60, phase=10)
ear = art["ear_r"]
ear.set_pivot(*art.point(124, 70))
ear.rotate(70, 0, "out").rotate(74, 14, "sine").rotate(80, -4, "sine").rotate(88, 0)
eyes = art["eyes"]
motion.blink(eyes, 36)
motion.breathe(art["body"], 0, L, amount=0.02, period=60)

if __name__ == "__main__":
    s.save(out("cat_svg"), formats=("json", "tgs", "html"))
