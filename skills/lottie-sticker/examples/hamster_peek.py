"""Example: a hamster peeks out from behind a wall, leans out, waves, ducks back.

Shows: framing that USES the canvas edge - Character.peek() with a wall slab in
front (the art is cut by the edges on purpose, so peek() marks them in s.crop),
rubber-hose arms bending as the paw waves, and a die-cut white border so the
sticker reads on any chat background.
Run:  python examples/hamster_peek.py      (writes examples/out/hamster_peek.*)
"""
from _common import out
from stickerkit import Sticker, chibi

s = Sticker("hamster_peek", seconds=3)
s.diecut(8)                                       # white sticker border around the character
s.backgrounds = ["#5865F2", "#313338"]            # also preview on these chat colours
ham = chibi.Character(s, "mouse", ground=(150, 474), size=280, body="sit",
                      fill="#F2B880", inner="#FFD3C2", line="#2A1E3D")
ham.wear("headband", "#7C6CF2")
ham.peek(0, s.end, side="l", wall="#FFD24D")      # hide one eye -> lean out + wave -> duck back

if __name__ == "__main__":
    s.save(out("hamster_peek"), formats=("json", "tgs", "html", "sheet", "gif"))
