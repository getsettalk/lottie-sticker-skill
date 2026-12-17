"""'Lahrana' - a flag ripples in the wind.

Shows: motion.ripple (path morph through a travelling sine, seamless), flag_path /
ribbon_path riding the same wave, gradient cloth. (Tails / hair: motion.chain_sway, see references/api.md)
"""
from _common import out

from stickerkit import Gradient, Sticker, flag_path, motion, ribbon_path

s = Sticker("flag_wave", seconds=2)
L = s.end
TOP = (150, 118)

pole = s.group("pole")
pole.rect((142, 300), (18, 360), 9, fill="#9A6B47", stroke=("#4A2E1E", 8), name="stick")
pole.circle((142, 108), 18, fill="#FFD23F", stroke=("#4A2E1E", 8), name="knob")

flag = s.group("flag")
mk = lambda ph: flag_path(TOP, 250, 160, ph, amp=18, waves=1.2)
cloth = flag.path(mk(0), fill=Gradient.linear((150, 118), (400, 278), [(0, "#FF6F8B"), (1, "#E0234A")]),
                  stroke=("#7A1029", 10), name="cloth")
motion.ripple(cloth, 0, L, mk, period=40)
# white band rides the same wave as the cloth (same amp and wavelength, same start)
mk2 = lambda ph: ribbon_path((150, 198), 0, 236, 26, ph, amp=18, wavelength=250 / 1.2, taper=0.35,
                             segments=8)
band = flag.path(mk2(0), fill="#FFFFFF", opacity=85, name="band")
motion.ripple(band, 0, L, mk2, period=40)

if __name__ == "__main__":
    s.save(out("flag_wave"), formats=("json", "tgs", "html"))
