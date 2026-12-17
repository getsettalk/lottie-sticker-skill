"""Example: a sleepy puppy in a nightcap dozing, Zzz drifting up.

Shows: the 'sleep' action (slow deep breaths on squash, drooping head,
rising Zzz), nightcap accessory, floppy ears, a 3-second loop.
"""
from _common import out
from stickerkit import Sticker, chibi, motion

s = Sticker("dog_sleep", seconds=3)
dog = chibi.Character(s, "dog", ground=(256, 478), size=270, body="sit")
dog.wear("nightcap", "#8F9BFF")
dog.sleep(0, s.end)
motion.oscillate(dog.ear_l.rotation, 0, s.end, 3, s.end / 2, phase=10)
motion.oscillate(dog.ear_r.rotation, 0, s.end, -3, s.end / 2, phase=10)

if __name__ == "__main__":
    s.save(out("dog_sleep"), formats=("json", "tgs", "html", "sheet", "gif"))
