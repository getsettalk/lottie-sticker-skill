"""Example: a cool cat in sunglasses bobbing to a beat, glints twinkling.

Shows: custom motion on the rig (head bob on the beat with motion.oscillate,
tail ripple), sunglasses accessory, kawaii.sparkle4 twinkles, a custom
expression (smirk), 'cool' pose.
"""
from _common import out
from stickerkit import Sticker, chibi, kawaii, motion

s = Sticker("cat_cool", seconds=2)
L = s.end
cat = chibi.Character(s, "cat", ground=(256, 480), size=280, expression="cool")
cat.wear("sunglasses")
cat.arm_l.rotation.set(28)                                   # relaxed paws out
cat.arm_r.rotation.set(-28)
beat = L / 4
motion.oscillate(cat.head.rotation, 0, L, 7, beat * 2)                       # side to side
motion.oscillate(cat.squash.scale, 0, L, [0, -3], beat, base=[100, 100])     # bob down on every beat
motion.oscillate(cat.arm_l.rotation, 0, L, 6, beat * 2, base=28)
motion.oscillate(cat.arm_r.rotation, 0, L, 6, beat * 2, phase=beat, base=-28)
cat.tail_wag(0, L, period=beat * 2)
for k, (x, y) in enumerate([(cat.face.cx - cat.face.dx - 20, cat.face.cy - 22),
                            (cat.face.cx + cat.face.dx + 26, cat.face.cy - 10)]):
    g = kawaii.sparkle4(cat.head, (x, y), 34, "#FFFFFF", line=kawaii.LINE)
    t = k * L / 2
    g.scale.key(t, [0, 0], "back_out").key(t + 10, [110, 110], "smooth").key(t + 22, [0, 0], "hold")
    g.rotation.key(t, -30, "out").key(t + 22, 30, "hold")

if __name__ == "__main__":
    s.save(out("cat_cool"), formats=("json", "tgs", "html", "sheet", "gif"))
