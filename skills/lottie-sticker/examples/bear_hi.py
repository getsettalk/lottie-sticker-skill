"""Example: 'Hi!' - a polar bear pops up, waves, and the greeting bounces in.

Shows: chibi.Character in one line, a built-in action (wave), expression
change + blinks handled by the action, bubble lettering popping per letter.
Run:  python examples/bear_hi.py      (writes examples/out/bear_hi.*)
"""
from _common import out
from stickerkit import Sticker, chibi, lettering, motion

s = Sticker("bear_hi", seconds=2.5)
bear = chibi.Character(s, "polar", ground=(236, 482), size=290, body="sit", expression="happy")
bear.wear("bow", "#FF8FB1", side="l")
bear.wave(0, s.end, side="r")

hi = lettering.text(s, "Hi!", center=(392, 92), size=70, style="bubble", color="#FF8FB1")
lettering.pop_letters(hi, 8, stagger=5)
lettering.wave_letters(hi, 30, s.end - 16, amp=5, period=s.end - 46)
lettering.pop_out_letters(hi, until=s.end, stagger=2)          # gone again at the loop point

if __name__ == "__main__":
    s.save(out("bear_hi"), formats=("json", "tgs", "html", "sheet", "gif"))
