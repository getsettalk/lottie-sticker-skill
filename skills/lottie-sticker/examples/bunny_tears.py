"""Example: tears fall one by one... then more and more.

Shows: Character.cry(style="drops") - eyes well up, a single tear rolls down the
cheek, drips off and falls with gravity (stretching), splashes (two droplets +
a ring) and feeds a puddle; the gaps between tears shrink while the sobbing
builds, then the puddle soaks away so the loop is seamless.
Run:  python examples/bunny_tears.py      (writes examples/out/bunny_tears.*)
"""
from _common import out
from stickerkit import Sticker, chibi

s = Sticker("bunny_tears", seconds=3)
s.diecut(8)
bun = chibi.Character(s, "bunny", ground=(256, 452), size=262, body="sit", fill="#FFFFFF",
                      button_nose="#F472B6")
bun.wear("bow", "#5BC0EB", side="c")
bun.cry(0, s.end, style="drops", first_gap=46, last_gap=11)

if __name__ == "__main__":
    s.save(out("bunny_tears"), formats=("json", "tgs", "html", "sheet", "gif"))
