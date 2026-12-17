"""Example: a brown bear bawling - fountain tears, sobbing shoulders.

Shows: the 'cry' action (squeezed eyes + wailing mouth, comic tear
fountains that pulse, sob rhythm on squash & head), a sitting body with paw pads.
"""
from _common import out
from stickerkit import Sticker, chibi

s = Sticker("bear_cry", seconds=2)
bear = chibi.Character(s, "bear", ground=(256, 480), size=280, body="sit")
bear.cry(0, s.end, style="fountain")

if __name__ == "__main__":
    s.save(out("bear_cry"), formats=("json", "tgs", "html", "sheet", "gif"))
