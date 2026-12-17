"""Example: a bunny in love hugging a big heart, hearts floating up.

Shows: accessories (bow), props held in front with paws over them
(Character.hold), the 'love' action (heart eyes, rising hearts, sway),
a heartbeat on the prop.
"""
from _common import out
from stickerkit import Sticker, chibi, motion

s = Sticker("bunny_love", seconds=2)
bunny = chibi.Character(s, "bunny", ground=(256, 470), size=262, body="sit", expression="love")
bunny.wear("bow", "#FF6F91")
heart = bunny.hold("heart", size=118)
bunny.love(0, s.end, pose=None)                 # keep the paws on the heart
motion.heartbeat(heart, 0, s.end, beat=60, big=1.1, small=1.05)

if __name__ == "__main__":
    s.save(out("bunny_love"), formats=("json", "tgs", "html", "sheet", "gif"))
