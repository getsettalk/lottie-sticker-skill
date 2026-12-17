"""Build every example and tile them into docs/gallery.gif (for the README).

    python docs/make_gallery.py        # needs: pip install rlottie-python pillow
"""
import glob
import os
import runpy
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "lottie-sticker")
EX = os.path.join(SKILL, "examples")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, EX)

from PIL import Image  # noqa: E402

from stickerkit import render  # noqa: E402

ORDER = ["hamster_peek", "bear_sup", "bunny_tears", "bear_hi", "bunny_love", "cat_cool", "couple_hug",
         "panda_laugh", "chick_party", "fox_angry"]
CELL, COLS, FPS, SECONDS = 180, 5, 15, 3

for name in ORDER:
    print("building", name)
    runpy.run_path(os.path.join(EX, name + ".py"), run_name="__main__")

anims = []
for name in ORDER:
    a = render.load(os.path.join(EX, "out", name + ".json"))
    anims.append((a, render.frame_count(a)))

rows = (len(anims) + COLS - 1) // COLS
frames = []
for k in range(FPS * SECONDS):
    sheet = Image.new("RGB", (COLS * CELL, rows * CELL), (255, 255, 255))
    for idx, (a, n) in enumerate(anims):
        f = int(k * 60 / FPS) % n                     # every sticker loops on its own length
        im = render.render(a, f, CELL)
        x, y = (idx % COLS) * CELL, (idx // COLS) * CELL
        sheet.paste(im, (x, y), im)
    frames.append(sheet.quantize(colors=128, method=Image.MEDIANCUT, dither=Image.Dither.NONE))

out = os.path.join(ROOT, "docs", "gallery.gif")
frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0,
               optimize=True, disposal=1)
print("wrote", out, os.path.getsize(out) // 1024, "KB")
