"""Example: a three-beat story in 3 s - dance all around, flop down, nap, "SUP?".

Shows: story beats on one timeline - dance_around() hops from spot to spot
(lean, arm swaps, a twirl), lie_down() flops onto one side, nap() breathes with
Zzz rising straight up, get_up() returns to the first pose for the loop, and
big bubble lettering pops in while it sleeps.
Run:  python examples/bear_sup.py      (writes examples/out/bear_sup.*)
"""
from _common import out
from stickerkit import Sticker, chibi, lettering

s = Sticker("bear_sup", seconds=3)
s.diecut(8)
bear = chibi.Character(s, "bear", ground=(256, 470), size=200, body="sit", expression="joy")
# beat 1 (0-84): dance around the frame      beat 2 (84-104): flop down
bear.dance_around(0, 84, spots=[(256, 470), (176, 462), (256, 434), (336, 462), (256, 470)])
t = bear.lie_down(84, 20, side="r")
# beat 3 (104-166): nap while the text lands   beat 4 (166-180): pop back up = frame 0
bear.nap(t, 168)
bear.get_up(166, 14, expression="joy")

sup = lettering.text(s, "SUP?", (256, 108), 84, style="bubble", color="#33D1C4", outline="#123B3A")
lettering.pop_letters(sup, 112, stagger=4)
lettering.pop_out_letters(sup, until=s.end)

if __name__ == "__main__":
    s.save(out("bear_sup"), formats=("json", "tgs", "html", "sheet", "gif"))
