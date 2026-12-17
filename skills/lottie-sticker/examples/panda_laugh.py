"""Example: a panda laughing so hard it tears up, 'HAHA' popping beside it.

Shows: the 'laugh' action (beats with squash, head thrown back, paws on
belly), joy tears, marker-style lettering with a per-letter bounce.
"""
from _common import out
from stickerkit import Sticker, chibi, lettering

s = Sticker("panda_laugh", seconds=2)
panda = chibi.Character(s, "panda", ground=(236, 484), size=270, body="sit")
panda.laugh(0, s.end, tears=True)
ha = lettering.text(s, "HAHA", center=(392, 110), size=44, style="marker", color="#4A3426", arc=0.35)
ha.rotation.set(12)
lettering.pop_letters(ha, 4, stagger=4)
lettering.wave_letters(ha, 24, s.end - 14, amp=6, period=(s.end - 38) / 3)
lettering.pop_out_letters(ha, until=s.end, stagger=2)

if __name__ == "__main__":
    s.save(out("panda_laugh"), formats=("json", "tgs", "html", "sheet", "gif"))
