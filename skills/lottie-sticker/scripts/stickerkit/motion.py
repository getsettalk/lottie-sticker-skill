"""Motion presets: physically plausible, loop-safe keyframe generators.

Every preset writes keyframes onto a Node (Group or Shape) channel and
returns the frame where it ends, so you can chain actions:

    t = pop_in(char, 0)
    t = jump(char, t + 10, height=70)
    wave(arm, t, cycles=3)

Design rules baked in (see references/animation-principles.md):
- volume-preserving squash & stretch (sx * sy ~ 1), pivot at the contact point
- anticipation before big actions, overshoot + damped settle after them
- extremes eased with sine, impacts sharp, gravity on vertical travel
- one motion per channel: stack groups (outer = travel, inner = squash,
  innermost = idle breathing) instead of fighting over one property
"""
from __future__ import annotations

import math
import random
from typing import List, Optional, Sequence, Tuple

from .core import Group, Node, Prop

# --------------------------------------------------------------------------- #
#  Low level: damped spring
# --------------------------------------------------------------------------- #


def spring_values(start: float, target: float, frames_per_half: float = 10.0,
                  damping: float = 0.4, min_delta: float = 0.5,
                  max_extremes: int = 8) -> List[Tuple[float, float]]:
    """Extremes of a damped spring released from `start`, settling at `target`.

    Returns [(frame_offset, value), ...]. Velocity is zero at each extreme, so
    ease each segment with 'sine'. damping 0.2 wobbly, 0.4 lively, 0.6 calm.
    frames_per_half = time between extremes (10 f at 60 fps ~ 3 Hz).
    """
    damping = min(max(damping, 0.05), 0.95)
    r = math.exp(-damping * math.pi / math.sqrt(1 - damping ** 2))
    d0 = start - target
    out = [(0.0, start)]
    n = 1
    while n <= max_extremes:
        dev = d0 * (-r) ** n
        if abs(dev) < min_delta:
            break
        out.append((n * frames_per_half, target + dev))
        n += 1
    out.append((n * frames_per_half, target))
    return out


def spring_to(prop: Prop, t0: float, start, target, frames_per_half: float = 10.0,
              damping: float = 0.4, first_ease: str = "out") -> float:
    """Key a damped overshoot from `start` to `target` on prop (num or vec)."""
    is_vec = isinstance(start, (list, tuple))
    if is_vec:
        chans = [spring_values(s, g, frames_per_half, damping) for s, g in zip(start, target)]
        n = max(len(c) for c in chans)
        for c in chans:
            while len(c) < n:
                c.append((c[-1][0] + frames_per_half, c[-1][1]))
        for k in range(n):
            t = t0 + chans[0][k][0]
            ease = first_ease if k == 0 else "sine"
            prop.key(t, [c[k][1] for c in chans], ease)
        return t0 + chans[0][-1][0]
    vals = spring_values(start, target, frames_per_half, damping)
    for k, (dt, v) in enumerate(vals):
        prop.key(t0 + dt, v, first_ease if k == 0 else "sine")
    return t0 + vals[-1][0]


def _vp(s: float) -> List[float]:
    """Volume-preserving scale pair from a vertical factor (1.2 = 120 % tall)."""
    return [100.0 / s, 100.0 * s]


# --------------------------------------------------------------------------- #
#  Entrances / exits
# --------------------------------------------------------------------------- #
def pop_in(node: Node, t: float = 0, frames: float = 10, overshoot: float = 1.15,
           damping: float = 0.45, spin: float = 0.0, fade_frames: float = 4) -> float:
    """Scale 0 -> overshoot -> settle at 100 %. Optional spin-in (degrees)."""
    node.scale.key(t, [0, 0], "expo_out")
    end = spring_to(node.scale, t + frames, [100 * overshoot] * 2, [100, 100], frames * 0.8,
                    damping, first_ease="sine")
    # overwrite the key at t+frames easing into the overshoot
    node.opacity.key(t, 0, "soft_out").key(t + fade_frames, 100, "hold")
    if spin:
        node.rotation.key(t, spin, "out").key(t + frames * 2, 0, "smooth")
    return end


def pop_out(node: Node, t: float, frames: float = 8, anticipation: float = 1.12) -> float:
    """Small grow (anticipation) then shrink to nothing."""
    node.scale.key(t, [100, 100], "soft_out")
    node.scale.key(t + frames * 0.4, [100 * anticipation] * 2, "in")
    node.scale.key(t + frames, [0, 0], "hold")
    node.opacity.key(t + frames - 2, 100, "soft_in").key(t + frames, 0, "hold")
    return t + frames


# --------------------------------------------------------------------------- #
#  Body mechanics
# --------------------------------------------------------------------------- #
def squash(node: Node, t: float, amount: float = 0.2, frames: float = 6,
           settle_frames: float = 8, damping: float = 0.4) -> float:
    """Impact squash (pivot must be at the contact point) + springy recovery."""
    s = 1 - amount
    node.scale.key(t, [100, 100], "out")
    node.scale.key(t + frames, _vp(s), "smooth")
    return spring_to(node.scale, t + frames, _vp(s), [100, 100], settle_frames, damping,
                     first_ease="out")


def jump(travel: Node, t: float, height: float = 70, body: Optional[Node] = None,
         shadow: Optional[Node] = None, crouch: float = 0.14, stretch: float = 0.14,
         anticipation_frames: float = 12, air_frames: float = 30, land_frames: float = 5,
         settle_frames: float = 9, distance: float = 0.0) -> float:
    """Full jump: crouch -> launch stretch -> parabola -> land squash -> settle.

    travel  group that moves up (pivot at the feet / bottom centre)
    body    inner group that squashes & stretches (pivot at the feet). If None,
            squash is applied to `travel` itself.
    shadow  ground shadow: shrinks + fades while airborne.
    distance  horizontal travel in px (0 = jump in place).
    """
    body = body or travel
    a, up, down = anticipation_frames, air_frames / 2, air_frames / 2
    t_launch = t + a
    t_apex = t_launch + up
    t_land = t_apex + down
    # squash & stretch
    body.scale.key(t, [100, 100], "smooth")
    body.scale.key(t + a * 0.75, _vp(1 - crouch), "smooth")      # crouch, hold briefly
    body.scale.key(t_launch, _vp(1 - crouch * 0.85), "expo_out")
    body.scale.key(t_launch + 5, _vp(1 + stretch), "smooth")      # stretch on take-off
    body.scale.key(t_apex - 2, [100, 100], "smooth")              # round at apex
    body.scale.key(t_land - 3, _vp(1 + stretch * 0.7), "out")     # stretch while falling
    body.scale.key(t_land, _vp(1 - crouch * 1.1), "out")          # impact squash
    end = spring_to(body.scale, t_land + land_frames, _vp(1 - crouch * 1.1), [100, 100],
                    settle_frames, 0.42, first_ease="out")
    # vertical travel: exact gravity halves
    px, py = travel.pivot
    travel.position.key(t_launch, [px, py], "rise")
    travel.position.key(t_apex, [px + distance / 2, py - height], "fall")
    travel.position.key(t_land, [px + distance, py], "hold")
    if shadow is not None:
        shadow.scale.key(t_launch, [100, 100], "rise")
        shadow.scale.key(t_apex, [62, 62], "fall")
        shadow.scale.key(t_land, [100, 100], "smooth")
        shadow.opacity.key(t_launch, 100, "rise").key(t_apex, 45, "fall").key(t_land, 100, "hold")
    return max(end, t_land + land_frames)


def bounce(node: Node, t: float, height: float = 60, bounces: int = 3, elasticity: float = 0.55,
           first_fall: float = 18, body: Optional[Node] = None, squash_amount: float = 0.2) -> float:
    """Drop from `height` above rest and bounce with decaying hops (ball physics).
    Each hop is elasticity^2 as high and elasticity as long as the previous one."""
    px, py = node.pivot
    body = body or node
    node.position.key(t, [px, py - height], "fall")
    tt = t + first_fall
    h = height
    dur = first_fall
    for b in range(bounces + 1):
        node.position.key(tt, [px, py], "rise")
        sq = squash_amount * (h / height)
        body.scale.key(tt - 2, _vp(1 + sq * 0.6), "out")
        body.scale.key(tt, _vp(1 - sq), "out")
        body.scale.key(tt + 3, [100, 100], "smooth")
        h *= elasticity ** 2
        dur *= elasticity
        if b == bounces or h < 2:
            node.position.key(tt, [px, py], "hold")
            return tt + 3
        node.position.key(tt + dur, [px, py - h], "fall")
        tt += dur * 2
    return tt


def breathe(node: Node, t0: float, t1: float, amount: float = 0.025, period: float = 90) -> float:
    """Idle breathing between t0 and t1 (sy up, sx slightly in). Loop-safe if
    (t1 - t0) is a multiple of `period`. Pivot at the bottom."""
    n = max(1, round((t1 - t0) / period))
    step = (t1 - t0) / n
    for k in range(n):
        a = t0 + k * step
        node.scale.key(a, [100, 100], "sine")
        node.scale.key(a + step / 2, [100 - amount * 50, 100 + amount * 100], "sine")
    node.scale.key(t1, [100, 100], "sine")
    return t1


def float_idle(node: Node, t0: float, t1: float, amp: float = 10, period: float = 90,
               tilt: float = 2.5, shadow: Optional[Node] = None) -> float:
    """Hover up/down with a slight out-of-phase tilt. Loop-safe."""
    px, py = node.pivot
    n = max(1, round((t1 - t0) / period))
    step = (t1 - t0) / n
    for k in range(n):
        a = t0 + k * step
        node.position.key(a, [px, py], "sine")
        node.position.key(a + step / 2, [px, py - amp], "sine")
        if tilt:
            node.rotation.key(a + step / 4, tilt, "sine")
            node.rotation.key(a + 3 * step / 4, -tilt, "sine")
        if shadow is not None:
            shadow.scale.key(a, [100, 100], "sine")
            shadow.scale.key(a + step / 2, [86, 86], "sine")
    node.position.key(t1, [px, py], "sine")
    if tilt:
        node.rotation.key(t0, 0, "sine")
        node.rotation.key(t1, 0, "sine")
    if shadow is not None:
        shadow.scale.key(t1, [100, 100], "sine")
    return t1


def oscillate(prop: Prop, t0: float, t1: float, amp, period: float = 60, phase: float = 0.0,
              base=None, wrap: bool = True) -> float:
    """True sine oscillation on any num/vec channel: base + amp * sin(2pi (t - t0 - phase) / P).

    Keys sit on every peak and zero crossing with matching sine eases, so the
    speed is continuous everywhere (no stall at the loop seam). P is rounded so
    a whole number of cycles fits in [t0, t1] -> seamless loop.

    phase (frames) delays the wave: give each link of a chain a larger phase
    and the motion travels down it (tails, hair, flags, tentacles).
    wrap=True writes keys up to one period outside [t0, t1] so a phase-shifted
    wave is already moving at t0. Use it when this channel owns the whole loop;
    use wrap=False (phase is then ignored at the ends) inside a longer timeline.
    """
    n = max(1, round((t1 - t0) / period))
    P = (t1 - t0) / n
    vec = prop.kind == "vec"
    if base is None:
        base = prop.static if not prop.keys else prop.first()
    amps = amp if isinstance(amp, (list, tuple)) else ([amp] * prop.dims if vec else amp)

    def val(t):
        s_ = math.sin(2 * math.pi * (t - t0 - phase) / P)
        if vec:
            return [b + a * s_ for b, a in zip(base, amps)]
        return base + amps * s_

    q = P / 4
    # quarter points (peaks / zero crossings) of the shifted wave
    first = t0 + phase - math.ceil((phase + (P if wrap else 0)) / q) * q
    k = 0
    while True:
        t = first + k * q
        k += 1
        if t > t1 + (P if wrap else 0) + 1e-6:
            break
        if not wrap and (t < t0 - 1e-6 or t > t1 + 1e-6):
            continue
        idx = round((t - t0 - phase) / q) % 4      # 0: centre rising, 1: peak, 2: centre, 3: trough
        ease = "out_sine" if idx in (0, 2) else "in_sine"
        prop.key(t, val(t), ease)
    if not wrap:
        have = {round(k[0], 4) for k in prop.keys}
        for t in (t0, t1):
            if round(t, 4) not in have:
                prop.key(t, val(t), "sine")
    return t1


def sway(node: Node, t0: float, t1: float, angle: float = 6, period: float = 60,
         phase: float = 0.0) -> float:
    """Pendulum sway around the node pivot (loop-safe). phase in frames delays
    the cycle for overlapping parts - see chain_sway for whole chains."""
    return oscillate(node.rotation, t0, t1, angle, period, phase, base=0.0, wrap=bool(phase))


def chain_sway(nodes: Sequence[Node], t0: float, t1: float, angle: float = 8, period: float = 60,
               lag: float = 6, grow: float = 1.25) -> float:
    """Wave travelling down a chain of NESTED groups (tail, hair strand, tentacle,
    scarf, plant stem). nodes[0] is the root; each link is the child of the one
    before. Each link swings `lag` frames later and `grow` times more, which is
    exactly how follow-through looks on a soft appendage. Loop-safe."""
    a = angle
    for i, n in enumerate(nodes):
        oscillate(n.rotation, t0, t1, a, period, phase=i * lag, base=0.0, wrap=True)
        a *= grow
    return t1


def ripple(shape, t0: float, t1: float, make_path, period: float = 40, steps: int = 8) -> float:
    """Animate a path through one full wave cycle, repeated to fill [t0, t1].

    make_path(phase) -> Path, phase in radians 0..2pi; it must return the same
    vertex count every time (ribbon_path / flag_path do). 8 steps per cycle with
    linear easing look smooth because the shapes themselves are sine-shaped.
    This is the 'lahrana' effect: flags, capes, ribbons, flames, water, hair.
    """
    n = max(1, round((t1 - t0) / period))
    P = (t1 - t0) / n
    total = n * steps
    for k in range(total + 1):
        t = t0 + k * P / steps
        shape.path.key(t, make_path(2 * math.pi * (k % steps) / steps), "linear")
    return t1


def wave(node: Node, t: float, cycles: int = 3, angle: float = 22, half: float = 11,
         raise_angle: float = 0.0, lag_node: Optional[Node] = None, lag: float = 4) -> float:
    """Hand / arm wave: swings +-angle around the pivot (wrist or elbow).

    raise_angle: rotate up into the wave first (e.g. -110 for an arm at rest).
    lag_node: a child (hand) that swings later and further (follow-through).
    """
    base = raise_angle
    if raise_angle:
        node.rotation.key(t, 0, "back_out")
        t += 10
    node.rotation.key(t, base, "sine")
    tt = t
    for c in range(cycles):
        node.rotation.key(tt + half, base + angle, "sine")
        node.rotation.key(tt + 2 * half, base - angle * 0.6, "sine")
        tt += 2 * half
    node.rotation.key(tt + half, base, "out")
    end = tt + half
    if lag_node is not None:
        lag_node.rotation.key(t + lag, 0, "sine")
        tt = t + lag
        for c in range(cycles):
            lag_node.rotation.key(tt + half, angle * 0.6, "sine")
            lag_node.rotation.key(tt + 2 * half, -angle * 0.5, "sine")
            tt += 2 * half
        end = spring_to(lag_node.rotation, tt + half, angle * 0.3, 0, half * 0.8, 0.4, "sine")
    if raise_angle:
        node.rotation.key(end + 12, 0, "smooth")
        end += 12
    return end


def nod(node: Node, t: float, times: int = 2, angle: float = 10, half: float = 9) -> float:
    """Yes-nod around the neck pivot with a small rebound."""
    tt = t
    node.rotation.key(tt, 0, "smooth")
    for _ in range(times):
        node.rotation.key(tt + half, angle, "out")
        node.rotation.key(tt + 2 * half, -angle * 0.3, "sine")
        tt += 2 * half
    node.rotation.key(tt + half * 0.7, 0, "smooth")
    return tt + half * 0.7


def shake(node: Node, t: float, angle: float = 12, swings: int = 4, half: float = 8,
          decay: float = 0.7, axis: str = "rotation", px: float = 18) -> float:
    """'No' head shake / jiggle: alternating swings that decay to rest."""
    prop = node.rotation if axis == "rotation" else node.position
    rest = node.pivot
    prop.key(t, 0 if axis == "rotation" else list(rest), "out")
    a = angle if axis == "rotation" else px
    tt = t
    for k in range(swings):
        val = a * (decay ** k) * (1 if k % 2 == 0 else -1)
        tt += half
        if axis == "rotation":
            prop.key(tt, val, "sine")
        else:
            prop.key(tt, [rest[0] + val, rest[1]], "sine")
    tt += half * 0.8
    prop.key(tt, 0 if axis == "rotation" else list(rest), "smooth")
    return tt


def tremble(node: Node, t0: float, t1: float, amp: float = 1.5, period: float = 6, seed: int = 1,
            axis: str = "rotation") -> float:
    """Small nervous trembling (keep amp tiny; > 12 Hz reads as jitter)."""
    rnd = random.Random(seed)
    rest = node.pivot
    if axis == "rotation":                         # start from rest, so the frames before t0 stay still
        node.rotation.key(t0, 0, "sine")
    else:
        node.position.key(t0, list(rest), "sine")
    tt = t0 + period / 2
    sign = 1
    while tt < t1 - period / 2:
        v = amp * (0.7 + 0.3 * rnd.random()) * sign
        if axis == "rotation":
            node.rotation.key(tt, v, "sine")
        else:
            node.position.key(tt, [rest[0] + v, rest[1]], "sine")
        sign = -sign
        tt += period / 2
    if axis == "rotation":
        node.rotation.key(t1, 0, "sine")
    else:
        node.position.key(t1, list(rest), "sine")
    return t1


def jelly(node: Node, t: float, amount: float = 0.14, frames_per_half: float = 8,
          damping: float = 0.3) -> float:
    """Volume-preserving wobble after an impact (pivot at the bottom)."""
    s0 = _vp(1 - amount)
    node.scale.key(t, [100, 100], "out")
    node.scale.key(t + frames_per_half * 0.6, s0, "sine")
    return spring_to(node.scale, t + frames_per_half * 0.6, s0, [100, 100], frames_per_half,
                     damping, first_ease="sine")


def laugh(node: Node, t: float, times: int = 5, half: float = 5, amount: float = 0.07,
          lift: float = 10) -> float:
    """'Ha-ha-ha': quick hops with squash on every beat (pivot at the bottom).
    Each beat lasts 2*half frames; keep half 4-6 for a belly laugh."""
    px, py = node.pivot
    node.scale.key(t, [100, 100], "in")
    node.position.key(t, [px, py], "smooth")
    tt = t + half
    for k in range(times):
        node.position.key(tt, [px, py], "out")
        node.position.key(tt + half, [px, py - lift], "in")
        node.scale.key(tt, _vp(1 - amount), "out")
        node.scale.key(tt + half, _vp(1 + amount * 0.6), "in")
        tt += 2 * half
    node.position.key(tt, [px, py], "out")
    return spring_to(node.scale, tt, _vp(1 - amount), [100, 100], half * 1.4, 0.4, first_ease="out")


def heartbeat(node: Node, t0: float, t1: float, beat: float = 60, big: float = 1.14,
              small: float = 1.07) -> float:
    """Lub-dub pulse loop: up 6, down 6, up 5, down 8, rest. Loop-safe."""
    n = max(1, round((t1 - t0) / beat))
    step = (t1 - t0) / n
    for k in range(n):
        a = t0 + k * step
        node.scale.key(a, [100, 100], "out")
        node.scale.key(a + 6, [100 * big] * 2, "soft_in")
        node.scale.key(a + 12, [100, 100], "out")
        node.scale.key(a + 17, [100 * small] * 2, "soft_in")
        node.scale.key(a + 25, [100, 100], "hold")
    node.scale.key(t1, [100, 100], "hold")
    return t1


def roll(node: Node, t0: float, t1: float, start, end, bounces: int = 3, height: float = 40,
         size: float = 80, squash: float = 0.12) -> float:
    """Roll and bounce a ball-like node from `start` to `end` (tumbleweed, ball):
    turns match the distance (2 pi r per turn), each bounce arcs up `height`
    with gravity eases and squashes on landing. Start/end off-canvas for a
    pass-by that loops (both ends empty)."""
    (x0, y0), (x1, y1) = start, end
    n = max(1, bounces)
    seg = (t1 - t0) / n
    for k in range(n):
        a, b = t0 + k * seg, t0 + (k + 1) * seg
        fa, fb = k / n, (k + 1) / n
        pa = [x0 + (x1 - x0) * fa, y0 + (y1 - y0) * fa]
        pm = [x0 + (x1 - x0) * (fa + fb) / 2, y0 + (y1 - y0) * (fa + fb) / 2 - height * (0.8 ** k)]
        node.position.key(a, pa, "rise")
        node.position.key((a + b) / 2, pm, "fall")
        node.scale.key(a, [100 + squash * 100, 100 - squash * 100], "out")
        node.scale.key(a + 4, [100, 100], "smooth")
    node.position.key(t1, [x1, y1], "linear")
    turns = (x1 - x0) / (math.pi * max(1.0, size))
    node.rotation.key(t0, 0, "linear").key(t1, 360 * turns, "linear")
    return t1


def spin(node: Node, t0: float, t1: float, turns: float = 1.0) -> float:
    """Constant rotation (the one place linear easing is right)."""
    node.rotation.key(t0, 0, "linear").key(t1, 360 * turns, "linear")
    return t1


def blink(eye: Node, t: float, close: float = 4, hold: float = 2, open_: float = 6,
          closed_scale: float = 8) -> float:
    """Eye blink via vertical scale (pivot at the eye centre or slightly below)."""
    eye.scale.key(t, [100, 100], "in")
    eye.scale.key(t + close, [104, closed_scale], "hold")
    eye.scale.key(t + close + hold, [104, closed_scale], "out")
    eye.scale.key(t + close + hold + open_, [100, 100], "hold")
    return t + close + hold + open_


def blinks(eyes: Sequence[Node], times: Sequence[float], **kw) -> None:
    """Blink several eyes together (eyes may be 1 frame apart for life)."""
    for t in times:
        for k, e in enumerate(eyes):
            blink(e, t + (1 if k else 0) * 0, **kw)


def follow(child: Node, parent_prop: Prop, delay: float = 5, gain: float = 0.8,
           settle: bool = True, channel: str = "rotation") -> None:
    """Overlapping action: copy the parent's keys onto a child channel, later
    and scaled (ears, hair, tails, antennae). Use a different delay per part."""
    target = getattr(child, channel)
    rest = target.static if not target.keys else target.first()
    for t, v, e in parent_prop.keys:
        if isinstance(v, list):
            val = [r + (x - (100 if channel == "scale" else 0)) * gain
                   for r, x in zip(rest, v)]
        else:
            val = rest + v * gain
        target.key(t + delay, val, e)
    if settle and parent_prop.keys:
        last_t = parent_prop.keys[-1][0] + delay
        # tiny extra swing past rest
        if not isinstance(rest, list) and len(parent_prop.keys) > 1:
            prev = parent_prop.keys[-2][1]
            if not isinstance(prev, list):
                swing = -(prev * gain) * 0.25
                if abs(swing) > 0.5:
                    target.key(last_t + 7, rest + swing, "sine")
                    target.key(last_t + 14, rest, "sine")


def hold_pose(node: Node, t0: float, t1: float, drift: float = 1.0) -> None:
    """'Moving hold': instead of freezing, drift scale by ~1 % so it stays alive."""
    node.scale.key(t0, [100, 100], "sine")
    node.scale.key((t0 + t1) / 2, [100 + drift, 100 + drift], "sine")
    node.scale.key(t1, [100, 100], "sine")


def stagger(nodes: Sequence[Node], fn, t: float, gap: float = 4, **kw) -> float:
    """Run the same preset on several nodes, each `gap` frames later."""
    end = t
    for k, n in enumerate(nodes):
        end = max(end, fn(n, t + k * gap, **kw))
    return end
