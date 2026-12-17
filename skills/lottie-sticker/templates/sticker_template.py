"""STICKER_NAME - one sticker = one small script. Edit, run, look, repeat.

    python STICKER_NAME.py            -> out/STICKER_NAME.{json,tgs,html} + sheet + gif + QA report

Plan first (write it here before coding):
  idea     : <one line - what happens, what emotion it sells>
  cast     : <kind, body, size, colours, accessories, props>  (same for every sticker of a pack)
  beats    : 0-10 settle | 10-40 action | 40-60 hold / react | ... | last frames return to frame 0
  text     : <optional lettering, style, where>
"""
import os
import sys

sys.path.insert(0, "SCRIPTS_DIR")     # the skill's scripts/ folder

from stickerkit import Sticker, chibi, kawaii, lettering, motion, particles, parts  # noqa: E402,F401

s = Sticker("STICKER_NAME", seconds=2)     # <= 3 s; 60 fps; 512 x 512
s.diecut(8)                                 # white sticker border: reads on dark mode + coloured bubbles
# s.backgrounds = ["#7C3AED", "#0F0C17"]    # preview on the app's own chat colours
L = s.end                                  # last frame (= loop point)

# ---- cast --------------------------------------------------------------------
ch = chibi.Character(s, "bear", ground=(256, 476), size=280, body="sit", expression="happy")
# ch.wear("bow", "#FF8FB1")                # bow flower crown party_hat nightcap sunglasses glasses headband
# ch.hold("heart")                         # heart gift cup star phone | sign balloon flower (beside)

# ---- acting: one call fills the loop, or chain several ----------------------
ch.wave(0, L)                              # idle wave hop laugh cry angry love shy shock sleep dance nod no clap think

# ---- extras: text, marks, particles -----------------------------------------
# txt = lettering.text(s, "Hi!", center=(390, 90), size=64, style="bubble", color="#FF8FB1")
# lettering.pop_letters(txt, 8); lettering.pop_out_letters(txt, until=L)

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    s.save(os.path.join(here, "out", "STICKER_NAME"), formats=("json", "tgs", "html", "sheet", "gif"))
