"""Example: a furious fox - vein mark throbbing, steam puffs, trembling fists.

Shows: the 'angry' action and a stronger custom expression (teeth).
"""
from _common import out
from stickerkit import Sticker, chibi

s = Sticker("fox_angry", seconds=2)
fox = chibi.Character(s, "fox", ground=(256, 484), size=255)
fox.angry(0, s.end, expression="furious")

if __name__ == "__main__":
    s.save(out("fox_angry"), formats=("json", "tgs", "html", "sheet", "gif"))
