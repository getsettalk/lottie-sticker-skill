"""Example: a party chick hopping with a confetti burst.

Shows: the 'hop' action (crouch, stretch, airtime arms, landing squash,
ear/tuft flop, shadow), party hat accessory, particles.burst + fall.
"""
from _common import out
from stickerkit import Sticker, chibi, particles, parts

s = Sticker("chick_party", seconds=2)
L = s.end
chick = chibi.Character(s, "chick", ground=(256, 484), size=250)
chick.wear("party_hat", "#8FD3FF")
chick.hop(0, L, hops=1)
colors = ["#FF6F91", "#FFD45C", "#7FC8F8", "#9BE38B", "#B9A2F5"]
particles.burst(s, lambda g, c, k: parts.confetti_piece(g, c, 16, colors[k % 5], "rect" if k % 2 else "circle"),
                (256, 200), t=26, count=12, distance=120, frames=40, spread=220, start_deg=-90, seed=5)

if __name__ == "__main__":
    s.save(out("chick_party"), formats=("json", "tgs", "html", "sheet", "gif"))
