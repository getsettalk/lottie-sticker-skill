"""Example: a chibi couple - he hugs her, she leans in, hearts float up.

Shows: two characters (build order = z-order: the one built later is in
front, so his arm wraps over her), posing one arm, leaning with squash
rotation, blinks, shared heart particles, bubble lettering.
"""
from _common import out
from stickerkit import Sticker, chibi, lettering, motion, particles, parts

s = Sticker("couple_hug", seconds=2.5)
L = s.end
girl = chibi.Character(s, "girl", ground=(168, 474), size=200, expression="content")   # behind
boy = chibi.Character(s, "boy", ground=(340, 474), size=200, expression="content")     # in front
boy.arm_l.rotation.set(74)                       # his left arm around her
girl.squash.rotation.set(5)                      # she leans her head on his shoulder
girl.head.rotation.set(10)
motion.oscillate(girl.squash.rotation, 0, L, 2.5, L / 2, base=5)
motion.oscillate(boy.squash.rotation, 0, L, 2.0, L / 2, phase=8, base=-3)
motion.breathe(boy.body, 0, L, 0.03, L / 2)
motion.breathe(girl.body, 0, L, 0.03, L / 2)
girl.face.blink([40, 130])
boy.face.blink([70])
particles.rise(s, lambda g, c, k: parts.heart(g, c, 40 + 10 * (k % 2), "#FF5C7A"), (254, 230), 3, 0, L,
               height=110, drift=40, seed=9)
txt = lettering.text(s, "Hug Hug", center=(256, 70), size=56, style="bubble", color="#FF8FB1")
lettering.wave_letters(txt, 0, L, amp=5, period=L / 2)

if __name__ == "__main__":
    s.save(out("couple_hug"), formats=("json", "tgs", "html", "sheet", "gif"))
