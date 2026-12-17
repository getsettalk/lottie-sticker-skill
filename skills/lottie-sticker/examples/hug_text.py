"""Example: 'Hug Hug' - bubble lettering pops in letter by letter, waves, hearts float up.

Shows: lettering.text (bubble style: pink letters, dark outline, white
border, all drawn as vector strokes - Telegram allows no text layers),
pop_letters (staggered overshoot), wave_letters (loop-safe travelling bob
with a little rock), pop_out_letters finishing exactly on the loop point,
a two-line stack fitted with max_width / max_height, a 3-D drop
(depth), rising hearts and two heartbeat hearts.

Run:  python examples/hug_text.py      (writes examples/out/hug_text.*)
"""
from _common import out
from stickerkit import Sticker, lettering, motion, parts, particles

PINK, INK = "#FF8FB1", "#5A3A2E"

s = Sticker("hug_text", seconds=3)          # 180 frames @ 60 fps
L = s.end

# hearts drifting up behind the word (seeded, loop-safe)
particles.rise(s, lambda g, c, k: parts.heart(g, c, (30, 24, 34, 26)[k % 4],
                                              ("#FF5C8A", "#FF8FB1", "#FF7096", "#FFA3C0")[k % 4]),
               origin=(256, 360), count=4, t0=0, t1=L, height=220, drift=130, sway_px=12,
               seed=4, start_scale=0.5)

# the word, stacked on two lines and fitted inside a box that leaves room
# for the pop overshoot (letters grow 20 % from their baseline)
txt = lettering.text(s, "Hug\nHug", center=(256, 270), size=150, style="bubble",
                     color=PINK, outline=INK, depth=0.05, jitter=0.9,
                     max_width=360, max_height=320)

# two little hearts beating beside the word
for x, y, sz, rot in ((70, 118, 44, -16), (446, 392, 40, 14)):
    h = parts.heart(s, (x, y), sz, "#FF5C8A", name=f"heart_{x}")
    h.rotation.set(rot)
    motion.pop_in(h, 30 if x < 256 else 36, frames=10, overshoot=1.3)
    motion.heartbeat(h, 70, L - 30, beat=40, big=1.16, small=1.07)
    motion.pop_out(h, L - 14, frames=8)

# 0-40 letters pop in, bob all the way through, 156-180 pop out again
lettering.pop_letters(txt, 0, stagger=5, frames=12, overshoot=1.2)
lettering.wave_letters(txt, 0, L, amp=6, period=60, rock=3)
lettering.pop_out_letters(txt, until=L, stagger=3, frames=9)

if __name__ == "__main__":
    s.save(out("hug_text"), formats=("json", "tgs", "html", "sheet"))
