"""Example: a consistent 8-sticker pack of one character (the pack workflow).

One CAST dict = the character's identity (kind, size, colours, accessories).
Every sticker reuses it and only changes the acting, expression, props, text.
Writes out/pack_fox/<name>.{tgs,json} and out/pack_fox/pack.png (overview).

    python examples/pack_fox.py
"""
import os

from _common import out
from stickerkit import Sticker, chibi, lettering, render

CAST = dict(kind="fox", ground=(256, 480), size=250, body="sit")
ACCENT = "#FF8FB1"


def fox(s, **kw):
    ch = chibi.Character(s, **{**CAST, **kw})
    ch.wear("flower", ACCENT, side="l")          # signature accessory in every sticker
    return ch


def text(s, word, y=70):
    t = lettering.text(s, word, center=(256, y), size=52, style="bubble", color=ACCENT)
    lettering.pop_letters(t, 6, stagger=3)
    lettering.pop_out_letters(t, until=s.end)
    return t


PACK = []


def sticker(name, emoji, seconds=2.0):
    def deco(fn):
        PACK.append((name, emoji, seconds, fn))
        return fn
    return deco


@sticker("hi", "👋")
def _hi(s):
    fox(s).wave(0, s.end)
    text(s, "Hi!")


@sticker("love", "😍")
def _love(s):
    ch = fox(s, expression="love")
    ch.hold("heart", size=100)
    ch.love(0, s.end, pose=None)


@sticker("cry", "😭")
def _cry(s):
    fox(s).cry(0, s.end)


@sticker("lol", "😂")
def _lol(s):
    fox(s).laugh(0, s.end, tears=True)


@sticker("angry", "😡")
def _angry(s):
    fox(s).angry(0, s.end)


@sticker("shy", "😳")
def _shy(s):
    fox(s).shy(0, s.end)


@sticker("sleep", "😴", 3.0)
def _sleep(s):
    ch = fox(s)
    ch.wear("nightcap", "#8F9BFF")
    ch.sleep(0, s.end)


@sticker("thanks", "🙏")
def _thanks(s):
    fox(s).nod(0, s.end, expression="content", times=2)
    text(s, "Thanks!")


def build(names=None):
    folder = out("pack_fox")
    os.makedirs(folder, exist_ok=True)
    built = []
    for name, emoji, sec, fn in PACK:
        if names and name not in names:
            continue
        s = Sticker(name, seconds=sec)
        fn(s)
        s.save(os.path.join(folder, name), formats=("json", "tgs"), quiet=True)
        built.append((name, emoji, s))
    if render.AVAILABLE:                         # one overview image of the whole pack
        from PIL import Image
        cell = 180
        sheet = Image.new("RGBA", (cell * 4, cell * ((len(built) + 3) // 4)), (255, 255, 255, 255))
        for i, (name, emoji, s) in enumerate(built):
            im = render.render(render.load(s.to_lottie()), int(s.end * 0.4), cell)
            sheet.alpha_composite(im, ((i % 4) * cell, (i // 4) * cell))
        sheet.save(os.path.join(folder, "pack.png"))
    return built


s = Sticker("pack_fox_hi", seconds=2)               # the test-suite / gallery entry: the first sticker
PACK[0][3](s)

if __name__ == "__main__":
    for name, emoji, st in build():
        print(f"{emoji}  {name}")
